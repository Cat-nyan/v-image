# v-image（Flask + RQ + Redis 生图 Demo）

一个简单的 AI 生图 Web 应用：

- 前端输入提示词，可选上传参考图（会转成 `data:image/*;base64,...`）
- 后端按用户选择的平台/模型调用对应 Provider
- 通过 **RQ + Redis** 异步执行生图任务，前端轮询任务状态
- 每个浏览器会话只保留 **最近一张** 图片（作为后续以图生图来源）

## 安装依赖(python 3.11+)

```bash
pip install -r requirements.txt
```

## 环境变量（.env）

示例（按需填写）：

```bash
HUOSHAN_API_KEY=...
FLASK_SECRET_KEY=...

OPENAI_API_KEY=...              # 选择 DALL·E 3 时需要
OPENAI_BASE_URL=                # 可选（代理/兼容服务）

REDIS_URL=

# 安全/风控（可选）
MAX_UPLOAD_MB=8
MAX_IMAGE_PIXELS=25000000
PROMPT_MAX_CHARS=1000
RATE_LIMIT_PER_MINUTE=10
IMAGE_TTL_SECONDS=3600
```

## 启动

1) 启动 Redis（本地已安装时）：

```bash
redis-server
```

2) 启动 RQ worker（在项目根目录运行）：

```bash
rq worker image
```

3) 启动 Web：

```bash
python app.py
```

访问 `http://127.0.0.1:5000/`。

## Docker 启动（推荐）

使用 docker compose 一次启动 Web + Worker + Redis。

1) 准备 `.env`（与上文环境变量一致，按需填写）：

```bash
FLASK_SECRET_KEY=...
HUOSHAN_API_KEY=...
OPENAI_API_KEY=...
```

2) 构建并启动：

```bash
docker compose up --build -d
```

3) 访问：

- `http://127.0.0.1:5000/`

补充：

- 图片会写入 `./static/user_images`，已通过 volume 挂载到容器内以便持久化
- 停止服务：`docker compose down`
