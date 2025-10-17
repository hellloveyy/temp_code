import sys
from pathlib import Path
from openai import OpenAI
import http.client
import json
import random
import os
import time
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB
from model_config import Config_model

# 根据百科或者文字生成视频


import requests

url = "https://api.evolink.ai/v1/videos/generations"

payload = {
    "model": "sora-2",
    "prompt": "视频中的人物面向镜头，一直在讲话，时不时有一些流畅的手部动作",
    "aspect_ratio": "9:16",
    "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E6%A2%85%E6%9C%B5-%E8%8D%86%E5%B8%B8%E6%B5%B7-%E4%BA%BA%E5%83%8F.jpg"],
    "remove_watermark": True
}
headers = {
    "Authorization": "",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)

print("----开始生成----\n",response.json())
task_id = response.json()['id']
# task_id = "ta"  ta
complete = False
while not complete:
    url = f"https://api.evolink.ai/v1/tasks/{task_id}"
    headers = {"Authorization": ""}

    response = requests.get(url, headers=headers)
    print(response.json())    
    if response.json()['status'] == 'completed':
        print("----生成完成----\n",response.json())
        complete = True
        break
    time.sleep(3)
print("----返回成功----\n",response.json())

# for i, image in enumerate(response.json()['results']):
#     print(f"skuid: {goods_id}, title: {goods_name}, URL: {image}")
#     image_response = requests.get(image)
#     timestamp = int(time.time())
#     with open(f"create_txt/海报外宣/xc_{goods_id}_{i}_{timestamp}.jpeg", "wb") as f:
#         f.write(image_response.content)