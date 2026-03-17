from __future__ import annotations

import os
import requests

from services.image_service import call_image_api


def generate_and_save_image(
    *,
    model_name: str,
    prompt: str,
    init_image_data_uri: str | None,
    base_dir: str,
    user_id: str,
) -> str:
    """
    RQ worker 任务函数：
    - 调用指定 provider 生图（返回 URL）
    - 下载图片并保存为 static/user_images/<user_id>.png
    - 返回相对路径（用于前端展示 & 写回 session）
    """
    image_url = call_image_api(model_name, prompt, init_image_data_uri)

    resp = requests.get(image_url, timeout=120)
    resp.raise_for_status()

    out_dir = os.path.join(base_dir, "static", "user_images")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{user_id}.png")

    with open(out_path, "wb") as f:
        f.write(resp.content)

    return os.path.relpath(out_path, base_dir)

