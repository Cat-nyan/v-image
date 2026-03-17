import os
from dotenv import load_dotenv
from typing import Optional

# 1. 加载环境变量（指定路径，避免运行目录不一致导致加载失败）
# 优先加载当前文件所在目录的 .env 文件
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"), override=True)


class Setting:
    """API 密钥配置类（火山引擎/OpenAI等）"""
    
    # -------------------------- 核心：必填 API Key 校验 --------------------------
    @property
    def HUOSHAN_API_KEY(self) -> str:
        """火山引擎 API Key（必填）"""
        api_key = os.getenv("HUOSHAN_API_KEY")
        self._validate_api_key("HUOSHAN_API_KEY", api_key)
        return api_key

    
    @property
    def FLASK_SECRET_KEY(self) -> str:
        """Flask secret_key （必填）"""
        secret_key = os.getenv("FLASK_SECRET_KEY")
        self._validate_api_key("FLASK_SECRET_KEY",secret_key)
        return secret_key

    @property
    def OPENAI_API_KEY(self) -> str:
        """OpenAI API Key（必填，用于 DALL·E 3）"""
        api_key = os.getenv("OPENAI_API_KEY")
        self._validate_api_key("OPENAI_API_KEY", api_key)
        return api_key

    @property
    def OPENAI_BASE_URL(self) -> Optional[str]:
        """OpenAI Base URL（可选，用于代理/兼容服务）"""
        base_url = os.getenv("OPENAI_BASE_URL")
        return base_url.strip() if base_url and base_url.strip() else None

    @property
    def REDIS_URL(self) -> str:
        """Redis 访问地址"""
        redis_url = "redis://redis:6379/0" if os.path.exists("/.dockerenv") else os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
        return redis_url

    @property
    def MAX_UPLOAD_MB(self) -> int:
        return int(os.getenv("MAX_UPLOAD_MB", "8"))

    @property
    def MAX_IMAGE_PIXELS(self) -> int:
        # 防“压缩炸弹”，默认 25MP（约 5000x5000）
        return int(os.getenv("MAX_IMAGE_PIXELS", "25000000"))

    @property
    def PROMPT_MAX_CHARS(self) -> int:
        return int(os.getenv("PROMPT_MAX_CHARS", "1000"))

    @property
    def RATE_LIMIT_PER_MINUTE(self) -> int:
        # 每 IP 每分钟允许提交生图任务次数
        return int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))

    @property
    def IMAGE_TTL_SECONDS(self) -> int:
        # 生成/上传图片保留时间（秒）
        return int(os.getenv("IMAGE_TTL_SECONDS", "3600"))

    # -------------------------- 通用校验方法（复用逻辑） --------------------------
    def _validate_api_key(self, key_name: str, api_key: Optional[str]) -> None:
        """
        通用 API Key 校验：非空 + 基础格式检查
        :param key_name: 环境变量名（如 HUOSHAN_API_KEY）
        :param api_key: 待校验的 API Key 值
        :raise ValueError: 校验失败时抛出明确错误
        """
        # 1. 非空校验（核心）
        if not api_key or api_key.strip() == "":
            raise ValueError(
                f"❌ 环境变量 {key_name} 未配置或值为空！\n"
                f"请检查 .env 文件中是否配置了 {key_name}=xxx"
            )
        
        # 2. 可选：基础格式校验（根据实际 API Key 规则调整）
        # 示例：API Key 至少 10 位（可根据火山/DeepSeek 实际规则修改）
        if len(api_key.strip()) < 10:
            raise ValueError(
                f"❌ 环境变量 {key_name} 配置无效！\n"
                f"API Key 长度不足（当前 {len(api_key.strip())} 位），请检查是否配置正确"
            )



# 单例实例（全局唯一，首次访问时触发所有校验）
setting = Setting()

