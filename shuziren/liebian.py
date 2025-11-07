from model_config import Config_model
from volcenginesdkarkruntime import Ark
from volcenginesdkarkruntime.types.images.images import SequentialImageGenerationOptions
import time
import requests


image_config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
image_client = Ark( 
    base_url=image_config_model['url'], 
    api_key=image_config_model['api_key'], 
)

one2more_prompt_text = """
表情改为闭眼享受，姿势调整为双手自然垂放微微后仰，拍摄角度为正面45°；写实风格，人物轮廓与原图一致，光线柔和无畸变，背景为纯色白墙室内光。
"""

images_response = image_client.images.generate( 
    model=image_config_model["model_name"],
    image="https://picaso-static.oss-cn-beijing.aliyuncs.com/shuziren/cd6f5ebf-6ba8-4df9-8b71-6b4b41114c82.png",
    prompt=one2more_prompt_text,  
    size="4K",
    sequential_image_generation="auto",
    sequential_image_generation_options=SequentialImageGenerationOptions(max_images=4),
    response_format="url",
    watermark=False
)

name = "用户1"
for i, image in enumerate(images_response.data):
        # 时间戳
        timestamp = int(time.time())
        image_response = requests.get(image.url)
        with open(f"shuziren/裂变照片/{name}_{i}_{timestamp}.jpeg", "wb") as f:
            f.write(image_response.content)