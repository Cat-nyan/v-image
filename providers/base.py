from abc import ABC, abstractmethod  # 导入ABC和抽象方法装饰器
from typing import Optional  # 补充类型注解（替代 str | None 的写法，更兼容）

class ImageProvider(ABC):  # 继承ABC，标记为抽象基类
    @abstractmethod  # 装饰为抽象方法
    def generate(
        self, 
        prompt: str, 
        init_image: Optional[str] = None,  # str | None 的标准写法（兼容低版本Python）
        **kwargs
    ) -> str:
        """
        抽象方法：生成图片，子类必须实现此方法
        
        参数：
            prompt: 图片生成提示词
            init_image: 初始图片（URL/Base64/DataURI，可为None）
            **kwargs: 扩展参数（如图片尺寸、风格、数量等）
        
        返回：图片的 URL。
        """
        pass