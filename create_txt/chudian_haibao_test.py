from itertools import count
import os 
from volcenginesdkarkruntime import Ark 
from volcenginesdkarkruntime.types.images.images import SequentialImageGenerationOptions
from model_config import Config_model
import requests
import sys
import json
from openai import OpenAI
from pathlib import Path
from chudian_haibao_opencv import detect_bottom_left_square
from chudian_haibao_qr2cover import cover_region_with_qr as qr2cover
import cv2
import time
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB


# 变量
hospital = "欧慈医美"

config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
client = Ark( 
    base_url=config_model['url'], 
    api_key=config_model['api_key'], 
) 

zaoan_prompt_text = """
## 海报
- 商业海报,真实人像+平面设计合成，高清无水印。

## 布局
- 顶部左上角为“欧慈医美”
- 顶部右上角为手写体小字 “愿美好占据你的一天”
- 主体为折纸票样式，整体折纸票占海报 3/4，票的上半部分为女性人像，人像下方为手写字“变美是一种态度 更是一种习惯”
- 折纸票下半部分左侧为日期“2025/9/28”，“让我们从现在开始，遇见更美的自己”，右侧为手写体“早安”
- 背景为高斯模糊的放大人像
- 底部左侧为联系电话“Tel:13146803031”,底部右侧为“北京市朝阳区东四环北路6号二区1号楼1层2-03”，整体字号偏小，不折行

## 色光
- 主色为淡金色；侧后主光晕为Rim light；轻胶片颗粒。
- 文字与底色对比≥4.5:1；拍摄视角为35–50mm视角、浅景深；面部/手部自然无畸变，边缘干净。
## 字体
- 使用思源黑体，使用高饱和色彩
## 负向
- 低质量、模糊、变形、水印、文字错误
"""

chanpin_prompt_text = """
## 海报
- 商业海报,平面设计合成，高清无水印。

## 布局
- 顶部左上角为“欧慈医美”
- 顶部右上角为手写体小字 “艾维岚｜上瘾红”
- 主体为一个女性手托着一个红色医疗用瓶子平盖头，背光，女性和瓶体为背光黑色，瓶子周围围绕手写体标签“直补胶原蛋白”，“激活重塑蛋白网”，“细嫩肌肤”，瓶身无字
- 瓶子下方为小字“让镜头 对你的肌肤上瘾”
- 瓶子下方为大字“水光+童颜二合一”
- 底部整体字号偏小，不折行，左侧为联系电话“Tel:13146803031”,底部右侧为“北京市朝阳区东四环北路6号二区1号楼1层2-03”，

## 字体
- 使用思源黑体，使用高饱和色彩
## 色光
- 主色为红色；侧后主光晕为Rim light；轻胶片颗粒。
- 文字与底色对比≥4.5:1；拍摄视角为35–50mm视角、浅景深；面部/手部自然无畸变，边缘干净。

## 负向
- 低质量、模糊、变形、水印、文字错误、文字重复
"""
# print(prompt_text)
# exit()
# imagesResponse = client.images.generate( 
#     model=config_model["model_name"], 
#     prompt=chanpin_prompt_text,  
#     size="4K",
#     sequential_image_generation="auto",
#     sequential_image_generation_options=SequentialImageGenerationOptions(max_images=4),
#     response_format="url",
#     watermark=False
# )  
# print(imagesResponse.data[0].url)
# for i, image in enumerate(imagesResponse.data):
#     response = requests.get(image.url)
#     with open(f"create_txt/海报外宣/上瘾红2.jpeg", "wb") as f:
#         f.write(response.content)

url = "https://api.evolink.ai/v1/images/generations"

payload = {
    "model": "doubao-seedream-4.0",
    "prompt": zaoan_prompt_text
}
headers = {
    "Authorization": "",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)

print("----开始生成----\n",response.json())
# task_id = "ta"
task_id = response.json()['id']
complete = False
while not complete:
    url = f"https://api.evolink.ai/v1/tasks/{task_id}"
    headers = {"Authorization": ""}

    response = requests.get(url, headers=headers)
    
    if response.json()['status'] == 'completed':
        print("----生成完成----\n",response.json())
        complete = True
        break
    time.sleep(1)
print("----返回链接----\n",response.json()['results'])

for i, image in enumerate(response.json()['results']):
    response = requests.get(image)
    with open(f"create_txt/海报外宣/zaoan_{i}.jpeg", "wb") as f:
        f.write(response.content)
        