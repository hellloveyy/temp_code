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
import random
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB


# 变量
activity_id = 34
goods_id = "" # 这里查询商品逻辑： 主推品>低价引流品>普通品
series_name = "人生不止一面"
hospital = "梅朵医疗美容"

config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
client = Ark( 
    base_url=config_model['url'], 
    api_key=config_model['api_key'], 
) 
# ======================== 获取商品信息 ========================
temps = [

    
    
    {
        "skuid": 3632,
        "color": "玫红色",
        "solgen": "社交大场面，稳稳拿捏",
        "product": "《海菲秀》两次海菲秀 毛孔直接隐身",
        "title": "#社交达人",
        "series": "人生不止一面",
        "price": "活动到手¥1111",
        "role": "一群人在精致的咖啡厅或聚会场所愉快交谈，中心 人物展现出自信和优雅的社交风采。她与周围的人互动，展现出无与伦比的社交魅力。"
    },
    
]

if len(temps) == 0:    
    core_db = PostgresDB(env_prefix="CORE")
    if goods_id:
        activity = f"SELECT * FROM tb_activity_goods WHERE activity_id = {activity_id} AND goods_id in ({goods_id})"
    else:
        activity = f"SELECT * FROM tb_activity_goods WHERE activity_id = {activity_id}"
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
            "一句话卖点": result[0]['sell_point'],
            "描述": result[0]['description'],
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
    config_model_1 = Config_model["volcengine"]["thinking-public"]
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
    temps = json.loads(completion1v1.choices[0].message.content)
# ============================= 生成海报 ========================

# 遍历
for variable in temps:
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
    # 遍历所有图片数据，增加数字后缀
    for i, image in enumerate(imagesResponse.data):
        # 输出当前图片的url和size
        print(f"skuid: {variable['skuid']}, title: {variable['title']}, URL: {image.url}, Size: {image.size}")
        random_name = random.randint(100000, 999999)
        response = requests.get(image.url)
        with open(f"create_txt/海报外宣/{variable['skuid']}_{i}_{random_name}.jpeg", "wb") as f:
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