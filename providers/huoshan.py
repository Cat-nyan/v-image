from .base import ImageProvider
from typing import Optional
from openai import OpenAI
from config import setting


class HuoShanProvider(ImageProvider):
    
    def __init__(self) -> None:
        super().__init__()
        self.client =  OpenAI(
            # 此为默认路径，您可根据业务所在地域进行配置
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            # 从环境变量中获取您的 API Key。此为默认方式，您可根据需要进行修改
            api_key=setting.HUOSHAN_API_KEY
        )



    def generate(
        self, 
        prompt: str, 
        init_image: Optional[str] = None,  # str | None 的标准写法（兼容低版本Python）
        **kwargs
        ):
        pass
        extra_body = {
            "watermark": False
        }
        if init_image:
            extra_body["image"] = init_image
        imagesResponse = self.client.images.generate(
        model="doubao-seedream-4-5-251128",
        prompt=prompt,
        size="2K",
        response_format="url",
        extra_body = extra_body
        )
        return imagesResponse.data[0].url
