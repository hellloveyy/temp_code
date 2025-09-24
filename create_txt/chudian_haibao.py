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
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB


config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]

# 请确保您已将 API Key 存储在环境变量 ARK_API_KEY 中 
# 初始化Ark客户端，从环境变量中读取您的API Key 
client = Ark( 
    base_url=config_model['url'], 
    api_key=config_model['api_key'], 
) 
# 变量
activity_id = 28
goods_id = "471,474,476,478,483,484,490,493,497,501"
series_name = "人生不止一面"
hospital = "宝鸡第三人民医院"

# 变量数组
# variables = [
#     {
#         "color": "红色",
#         "solgen": "当了妈妈后 也别忘了做自己",
#         "product": "《飞顿钛提升》肤质+轮廓+深层支撑三重提升",
#         "title": "#超人妈妈",
#         "series": "人生不止一面",
#         "price": "¥3980 带给妈妈高能复位全维度抗衰！",
#         "role": "一位温柔的妈妈抱着自己的小孩，背景是温馨的家庭环境。妈妈看起来充满自信和光彩，展现出自己照顾孩子同时也不忘关爱自己的状态。",
#     },
# ]
core_db = PostgresDB(env_prefix="CORE")
activity = f"SELECT * FROM tb_activity_goods WHERE activity_id = {activity_id} AND goods_id in ({goods_id})"
activity = core_db.execute_query(activity)

product_paipin = []

for item in activity:
  skuid = item['goods_id']
  query = f"SELECT * FROM tb_goods WHERE id = {skuid}"
  # 执行查询
  result = core_db.execute_query(query)
  if not result:
    raise RuntimeError(f"未在核心库找到商品: id={skuid}")

  # 拼接商品信息
  product_paipin.append({
    "skuid": result[0]['id'],
    "商品名": result[0]['name'],
    "卖点": result[0]['sell_point'],
    "描述": result[0]['description'],
    "原价": result[0]['price']/100,
    "活动价": item['price']/100,
  })
# print(product_paipin)
# exit()
script_dir = os.path.dirname(os.path.abspath(__file__))
md_path = os.path.join(script_dir, "chudian_haibao宣传文字.md")
with open(md_path, "r", encoding="utf-8") as f:
    prompt_text = f.read()
prompt_text = prompt_text.replace("{product_info}", json.dumps(product_paipin, ensure_ascii=False, indent=2))
prompt_text = prompt_text.replace("{series_name}", series_name)
# print(prompt_text)
# exit()
config_model_1 = Config_model["kimi"]["k2-turbo-public"]
OpenAIclient = OpenAI(
    base_url=config_model_1['url'],
    api_key=config_model_1['api_key'],
)
completion1v1 = OpenAIclient.chat.completions.create(
timeout=None,
extra_body={"temperature": 0.8},
model=config_model_1['model_name'],
messages=[
    {
    "role": "user",
    "content": [
        {
        "type": "text",
        "text": prompt_text
        }
    ]
    }
]
)
print(completion1v1.choices[0].message.content)
# exit()
# 遍历
for variable in json.loads(completion1v1.choices[0].message.content):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    md_path = os.path.join(script_dir, "chudian_haibao宣传图.md")
    with open(md_path, "r", encoding="utf-8") as f:
        prompt_text = f.read()
    # print(variable["color"])
    # exit()
    prompt_text = prompt_text.replace("{color}", variable["color"])
    prompt_text = prompt_text.replace("{solgen}", variable["solgen"])
    prompt_text = prompt_text.replace("{product}", variable["product"])
    prompt_text = prompt_text.replace("{title}", variable["title"])
    prompt_text = prompt_text.replace("{series}", variable["series"])
    prompt_text = prompt_text.replace("{price}", variable["price"])
    prompt_text = prompt_text.replace("{role}", variable["role"])
    prompt_text = prompt_text.replace("{hospital}", hospital)
    # print(prompt_text)
    # exit()
    imagesResponse = client.images.generate( 
        model=config_model["model_name"], 
        prompt=prompt_text,  
        size="4K",
        sequential_image_generation="auto",
        sequential_image_generation_options=SequentialImageGenerationOptions(max_images=4),
        response_format="url",
        watermark=False
    )  
    # 遍历所有图片数据
    for image in imagesResponse.data:
        # 输出当前图片的url和size
        print(f"title: {variable['title']}, URL: {image.url}, Size: {image.size}")

        response = requests.get(image.url)
        with open(f"create_txt/海报外宣/{variable['skuid']}.jpeg", "wb") as f:
            f.write(response.content)
        
        # 使用opencv 处理图片获取坐标
        # img_path = f"create_txt/海报外宣/{variable['skuid']}.jpeg"
        # squares = detect_bottom_left_square(img_path)
        # print(squares)
        # # exit()
        # # 使用qr2cover 处理图片
        # qr_image = f"create_txt/chudian_二维码.png"
        # result = qr2cover(qr_image=qr_image, background_image=img_path, coordinates=squares)
        # # 保存处理后的图片
        # cv2.imwrite(f"create_txt/海报外宣/{variable['skuid']}_with_qr.jpeg", result.image)
        # exit()