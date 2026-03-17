import os
import io
import base64
from uuid import uuid4
from flask import Flask, session, request, render_template, redirect, url_for, flash, jsonify
from werkzeug.utils import secure_filename
from config import setting
from rq.job import Job
from PIL import Image
from werkzeug.exceptions import RequestEntityTooLarge

from services.queue import get_redis, get_queue
from services.security import rate_limit_fixed_window
from services.cleanup import cleanup_user_images
from services.tasks import generate_and_save_image

app = Flask(__name__)

app.secret_key = setting.FLASK_SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = setting.MAX_UPLOAD_MB * 1024 * 1024

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "user_images")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def get_user_id() -> str:
    if "user_id" not in session:
        session["user_id"] = str(uuid4())
    return session["user_id"]


def get_user_image_path(user_id: str) -> str:
    filename = f"{user_id}.png"
    return os.path.join(UPLOAD_FOLDER, filename)


def _client_ip() -> str:
    return request.headers.get("X-Real-IP") or request.remote_addr or "unknown"


@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(_e):
    flash(f"上传文件过大（最大 {setting.MAX_UPLOAD_MB}MB）。")
    return redirect(url_for("query"))


@app.before_request
def apply_rate_limit():
    if request.endpoint == "query" and request.method == "POST":
        redis = get_redis()
        ip = _client_ip()
        user_id = session.get("user_id", "anon")
        key = f"imggen:{ip}:{user_id}"
        res = rate_limit_fixed_window(
            redis=redis,
            key=key,
            limit=setting.RATE_LIMIT_PER_MINUTE,
            window_seconds=60,
        )
        if not res.allowed:
            flash(f"请求过于频繁，请 {res.reset_in_seconds}s 后再试。")
            return redirect(url_for("query"))


@app.route("/", methods=["GET"])
def index():
    return redirect(url_for("query"))


@app.route("/query", methods=["GET", "POST"])
def query():
    user_id = get_user_id()
    last_image_relative = session.get("last_image_relative")
    generated_image_url = None
    task_id = None

    # 轻量定时清理：每次进入页面/提交任务时尝试清理（Redis 锁会防抖）
    try:
        cleanup_user_images(
            base_dir=BASE_DIR,
            ttl_seconds=setting.IMAGE_TTL_SECONDS,
            redis=get_redis(),
        )
    except Exception:
        pass

    if request.method == "POST":
        prompt = (request.form.get("prompt") or "").strip()
        model_name = (request.form.get("model") or "huoshan").strip()
        upload_file = request.files.get("image")

        if len(prompt) > setting.PROMPT_MAX_CHARS:
            flash(f"提示词过长（最多 {setting.PROMPT_MAX_CHARS} 字）。")
            return redirect(url_for("query"))

        if not prompt and not upload_file and not last_image_relative:
            flash("请输入提示词，或上传一张图片。")
            return redirect(url_for("query"))

        user_image_path = get_user_image_path(user_id)

        init_image_b64 = None
        def fix_image_format(image_bytes: bytes) -> bytes:
            """
            修复图片格式：不管上传什么，都转成标准 JPEG
            解决 Seedream 格式不支持问题
            """
            with Image.open(io.BytesIO(image_bytes)) as im:
                # 强制转成 RGB + 标准 JPEG 编码
                output = io.BytesIO()
                im.convert("RGB").save(output, format="JPEG", quality=95)
                return output.getvalue()

        def to_data_uri(image_path: str, image_data: bytes) -> str:
            ext = image_path.split(".")[-1].lower() if "." in image_path else "png"
            if ext == "jpg":
                ext = "jpeg"
                image_data = fix_image_format(image_data)
            return f"data:image/{ext};base64,{base64.b64encode(image_data).decode('utf-8')}"

        if upload_file and upload_file.filename:
            filename = secure_filename(upload_file.filename)
            _, ext = os.path.splitext(filename)
            ext = ext or ".png"
            ext = ext.lower()
            if ext not in ALLOWED_EXTS:
                flash(f"不支持的图片格式：{ext}（仅支持 png/jpg/jpeg/webp）。")
                return redirect(url_for("query"))
            user_image_path = os.path.join(UPLOAD_FOLDER, f"{user_id}{ext}")

            upload_file.save(user_image_path)

            # 读取并验证图片，避免伪装文件/压缩炸弹
            try:
                Image.MAX_IMAGE_PIXELS = setting.MAX_IMAGE_PIXELS
                with Image.open(user_image_path) as im:
                    im.verify()
            except Exception:
                try:
                    os.remove(user_image_path)
                except Exception:
                    pass
                flash("图片文件无效或过大，请换一张图片。")
                return redirect(url_for("query"))

            with open(user_image_path, "rb") as f:
                image_data = f.read()
            init_image_b64 = to_data_uri(user_image_path, image_data)

            last_image_relative = os.path.relpath(user_image_path, BASE_DIR)
        elif last_image_relative:
            existing_path = os.path.join(BASE_DIR, last_image_relative)
            if os.path.exists(existing_path):
                with open(existing_path, "rb") as f:
                    image_data = f.read()
                init_image_b64 = to_data_uri(existing_path, image_data)
            else:
                # 若图片已被 TTL 清理，避免后续引用无效路径
                session.pop("last_image_relative", None)
                last_image_relative = None

        try:
            q = get_queue()
            job = q.enqueue(
                generate_and_save_image,
                model_name=model_name,
                prompt=prompt or "根据参考图生成一张新图片",
                init_image_data_uri=init_image_b64,
                base_dir=BASE_DIR,
                user_id=user_id,
            )
            task_id = job.id
        except Exception as e:
            flash(f"提交生成任务失败: {e}")
            return redirect(url_for("query"))

    if last_image_relative and not generated_image_url:
        # 若图片已过期被清理，避免展示 404
        if not os.path.exists(os.path.join(BASE_DIR, last_image_relative)):
            session.pop("last_image_relative", None)
            last_image_relative = None
        else:
            generated_image_url = "/" + last_image_relative.replace(os.path.sep, "/")

    return render_template(
        "query.html",
        generated_image_url=generated_image_url,
        task_id=task_id,
    )


@app.route("/tasks/<task_id>", methods=["GET"])
def task_status(task_id: str):
    try:
        job = Job.fetch(task_id, connection=get_redis())
    except Exception as e:
        return jsonify({"status": "not_found", "error": str(e)}), 404

    if job.is_finished:
        rel_path = job.result
        if isinstance(rel_path, str) and rel_path:
            session["last_image_relative"] = rel_path
            image_url = "/" + rel_path.replace(os.path.sep, "/")
            return jsonify({"status": "finished", "image_url": image_url})
        return jsonify({"status": "finished", "error": "empty result"}), 500

    if job.is_failed:
        return jsonify({"status": "failed", "error": str(job.exc_info)[:2000]}), 500

    return jsonify({"status": "queued"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)