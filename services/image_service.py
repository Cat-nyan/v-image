from typing import Optional, Dict

from providers.huoshan import HuoShanProvider
from providers.openai import OpenAIProvider
from providers.base import ImageProvider


# 这里注册所有可用的 Provider
_PROVIDERS: Dict[str, ImageProvider] = {
    "huoshan": HuoShanProvider(),
    "openai": OpenAIProvider(),
    # 以后接入其他平台时，在这里新增即可，例如：
    # "ali": AliProvider(),
    # "tencent": TencentProvider(),
}


def get_provider(model_name: str) -> ImageProvider:
    """
    根据前端传入的模型/平台名，返回对应的 Provider 实例。
    """
    key = (model_name or "").strip().lower() or "huoshan"
    if key not in _PROVIDERS:
        raise ValueError(f"不支持的图片模型/平台: {model_name}")
    return _PROVIDERS[key]


def call_image_api(
    model_name: str,
    prompt: str,
    init_image: Optional[str] = None,
    **kwargs,
) -> str:
    """
    统一的图片生成入口：
    - model_name: 前端选择的大模型/平台标识（如 'huoshan'）
    - prompt: 提示词
    - init_image: data:image/...;base64,... 或 None
    - 返回值：图片 URL（当前 HuoShanProvider 返回 URL）
    """
    provider = get_provider(model_name)
    return provider.generate(prompt=prompt, init_image=init_image, **kwargs)



