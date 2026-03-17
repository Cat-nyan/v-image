from __future__ import annotations

from typing import Optional, Literal

from openai import OpenAI

from .base import ImageProvider
from config import setting


class OpenAIProvider(ImageProvider):
    """
    OpenAI DALL·E 3 Provider.

    说明：
    - DALL·E 3 不支持以图生图（init_image），因此如果传入 init_image 会直接报错提示。
    - 返回图片 URL（response_format='url'）。
    """

    name = "openai"

    def __init__(self) -> None:
        if setting.OPENAI_BASE_URL:
            self.client = OpenAI(api_key=setting.OPENAI_API_KEY, base_url=setting.OPENAI_BASE_URL)
        else:
            self.client = OpenAI(api_key=setting.OPENAI_API_KEY)

    def generate(
        self,
        prompt: str,
        init_image: Optional[str] = None,
        *,
        size: Literal["1024x1024", "1024x1792", "1792x1024"] = "1024x1024",
        quality: Literal["standard", "hd"] = "standard",
        style: Literal["vivid", "natural"] = "natural",
        **kwargs,
    ) -> str:
        if init_image:
            raise ValueError("DALL·E 3 不支持以图生图（init_image）。请改用支持以图生图的平台，或不传图片。")

        resp = self.client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            quality=quality,
            style=style,
            response_format="url",
        )
        return resp.data[0].url

