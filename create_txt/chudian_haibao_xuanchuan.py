from itertools import count
from math import prod
import time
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

# 根据商品 Id 查询商品和百科内容
core_db = PostgresDB(env_prefix="CORE")
content_db = PostgresDB(env_prefix="CONTENT")
# goods_ids = [3628,3639,3631,3632,3633,3634,3650,3636,3646]
goods_ids = [3646]
os.makedirs("create_txt/海报外宣", exist_ok=True)

LAYOUT_OPTIONS = [
    "右人像，左信息区,人像占比2/3",
    "对角切分背景，信息区贴对角线",
    "左窄栏信息，右侧全高人像,人像占比2/3",
    "左右黄金分割,人像占比2/3",
    "斜切双层信息卡，主副信息错层阴影",
    "负形留白勾出人像轮廓，信息填充空腔",
]

COLORWAY_OPTIONS = [
    "色系为沙色底 + 墨黑文字",
    "色系为米白 + 翡翠绿点缀",
    "色系为雾灰 + 高定紫",
    "色系为砾石灰 + 琥珀橙",
    "色系为骨白 + 钴蓝",
    "色系为灰褐 + 青柠点",
    "色系为奶油米 + 玫瑰金点缀",
    "色系为晨雾蓝 + 墨灰文字",
    "色系为冷灰 + 孔雀绿点缀",
    "色系为石墨黑底 + 象牙白文字",
    "色系为奶咖色 + 酒红强调",
    "色系为轻雾粉 + 深墨蓝",
    "色系为鼠尾草绿 + 暖米白",
    "色系为海盐蓝 + 银灰金属质感",
    "色系为雪松绿 + 铜金细线",
    "色系为薄荷青 + 珍珠白",
    "色系为香槟金珠光 + 炭黑文字",
    "色系为云杉蓝 + 砂岩米",
    "色系为云母灰 + 柠檬黄标签",
    "色系为陶土橙 + 骨白",
    "色系为胭脂红 + 骨白",
    "色系为勃艮第酒红 + 暖米白",
    "色系为朱砂红 + 石墨灰",
    "色系为玉米黄 + 炭黑",
    "色系为奶油黄 + 石墨蓝",
    "色系为蒂芙尼青 + 珍珠白",
    "色系为湖蓝青 + 骨白",
    "色系为普鲁士蓝 + 象牙白",
    "色系为藏青墨 + 冷灰",
    "色系为摩卡棕 + 骨白",
    "色系为沙岩褐 + 香槟金细线",
    "色系为炭黑底 + 香槟金",
    "色系为铂金银 + 云母灰",
    "色系为紫罗兰→钴蓝渐变 + 骨白文字",
    "色系为玫红品红 + 象牙白"
]

PORTRAIT_STYLE_OPTIONS = [
    "东方女性侧脸，细腻皮肤，轻高光",
    "纯侧脸，发丝干净，耳后顺发，极简背景",
    "靠近颧骨的近景裁切，质感皮肤",
    "轻微发丝动感，增加活力",
    "女模清爽医美氛围",
    "不同样貌姿势的双人女性出镜",
    "正面微仰角，锁骨至半胸构图，肤质通透",
    "下颌线与颈部线条特写，冷色侧逆光",
    "湿发清洁感，水润皮肤微高光",
    "发髻后梳露耳，五官干净，极简背景",
    "女模医生白袍半身",
    "模特 + 设备操作场景",
    "下颌—锁骨S曲线，肩颈延展",
]

TEXTURE_OPTIONS = [
    "细纸纹",
    "微颗粒",
    "轻麻布肌理",
    "玻璃远景模糊块",
    "哑光灰泥墙",
    "纯净无纹理",
    "珐琅釉面微高光",
    "绒面麂皮哑光触感",
    "胶片颗粒",
    "贝母珠光细闪",
    "磨砂玻璃雾化层",
    "清水混凝土细孔稀疏",
    "细腻皮革纹理",
    "厚纸板压纹",
    "水波折射条纹",
    "缎面丝绸微反光"
]

LIGHTING_OPTIONS = [
    "柔光箱侧光，颧骨高光",
    "背光微晕圈，高级氛围",
    "美妆棚拍光，肤质通透",
    "自然窗光，真实质感",
    "低对比，杂志感",
    "侧背双灯环形补光，轮廓边缘提亮",
    "顶光 + 底部反光板回填，面中通透",
    "日出/日落斜逆光，轻暖边缘高光",
    "蜂巢格栅定向硬光 + 柔反综合",
    "负填充突出面部体积",
    "环形灯眼神光",
    "双色温对比,冷前景,暖背景",
    "单点顶光 + 低位辅光，雕塑感",
    "低色温暖光包裹，肤感柔和",
    "高键明调，全域均匀无重阴影",
    "电影式 Rembrandt 三角光",
    "窗棂投影斑驳",
    "侧窗柔光 + 背景渐隐雾化",
    "背光微晕圈 + 皮肤低对比"
]

LAYOUT_OPTIONS_TEXT = '","'.join(LAYOUT_OPTIONS)
COLORWAY_OPTIONS_TEXT = '","'.join(COLORWAY_OPTIONS)
PORTRAIT_STYLE_OPTIONS_TEXT = '","'.join(PORTRAIT_STYLE_OPTIONS)
TEXTURE_OPTIONS_TEXT = '","'.join(TEXTURE_OPTIONS)
LIGHTING_OPTIONS_TEXT = '","'.join(LIGHTING_OPTIONS)

tag_config_model = Config_model["kimi"]["k2-turbo-public"]
tag_client = OpenAI(
    base_url=tag_config_model['url'],
    api_key=tag_config_model['api_key'],
)

# 请求模型获取海报元素
choose_config_model = Config_model["volcengine"]["thinking-public"]
choose_client = Ark( 
    base_url=choose_config_model['url'], 
    api_key=choose_config_model['api_key'], 
) 

image_config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
image_client = Ark( 
    base_url=image_config_model['url'], 
    api_key=image_config_model['api_key'], 
) 
for goods_id in goods_ids:
    print(f"Processing goods_id: {goods_id}")
    query = f"SELECT * FROM tb_goods WHERE id = {goods_id}"
    goods_info_result = core_db.execute_query(query)
    if not goods_info_result:
        print(f"goods_id {goods_id} 未查询到商品信息，跳过。")
        continue
    goods_info = goods_info_result[0]
    sell_point = goods_info['sell_point']
    # 去掉逗号 变为空格
    sell_point = sell_point.replace("，", " ")
    goods_name = goods_info['name']

    activity_goods_query = f"SELECT * FROM tb_activity_goods WHERE goods_id = {goods_id}"
    activity_goods_info_result = core_db.execute_query(activity_goods_query)
    if not activity_goods_info_result:
        print(f"goods_id {goods_id} 未查询到活动商品信息，跳过。")
        continue
    activity_goods_info = activity_goods_info_result[0]
    price = activity_goods_info['price'] // 100

    corp_query = f"SELECT * FROM tb_corp_core WHERE id = {goods_info['corp_id']}"
    corp_info_result = core_db.execute_query(corp_query)
    if not corp_info_result:
        print(f"goods_id {goods_id} 未查询到机构信息，跳过。")
        continue
    corp_info = corp_info_result[0]
    corp_name = corp_info['corp_name']

    if activity_goods_info['limit_quantity'] and activity_goods_info['limit_quantity'] > 0 :
        limit_quantity = f"每人限购{activity_goods_info['limit_quantity']}单"
    else:
        limit_quantity = "不限购"

    if activity_goods_info['stock'] and activity_goods_info['stock'] > 0:
        stock = f"库存{activity_goods_info['stock']}单"
    else:
        stock = "不限库存"

    if activity_goods_info['is_main'] == 1:
        is_main = "是主推品"
    else:
        is_main = "非主推品"

    sku_baike_ids = []
    product_baike_info = []
    # 拼接商品百科信息
    if goods_info['goods_type'] == 1:
        sku_baike_ids.append(goods_info['product_id'])
    elif goods_info['goods_type'] == 2:
        itemsubid = []
        for itemsub in goods_info['sub_sku_ids']:
            itemsubid.append(itemsub['sku_id'])
        # 数组转为 ',' 间隔的字符串
        itemsubid = ",".join(map(str, itemsubid))
        query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
        result_sub = core_db.execute_query(query)
        for result_sub_sub in result_sub:
            if result_sub_sub['product_id'] not in sku_baike_ids:
                sku_baike_ids.append(result_sub_sub['product_id'])
    elif goods_info['goods_type'] == 3:
        itemsubid = []
        for itemsub in goods_info['sub_sku_ids'][0]['goods_list']:
            if 'id' in itemsub['data'] and itemsub['data']['id']:
                itemsubid.append(itemsub['data']['id'])
        itemsubid = ",".join(map(str, itemsubid))
        query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
        result_sub = core_db.execute_query(query)
        for result_sub_sub in result_sub:
            if result_sub_sub['product_id'] not in sku_baike_ids:
                sku_baike_ids.append(result_sub_sub['product_id'])
    elif goods_info['goods_type'] == 4:
        itemsubid = []
        for itemsub in goods_info['sub_sku_ids']:
            itemsubid.append(itemsub['sku_id'])
        itemsubid = ",".join(map(str, itemsubid))
        query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
        result_sub = core_db.execute_query(query)
        for result_sub_sub in result_sub:
            if result_sub_sub['product_id'] not in sku_baike_ids:
                sku_baike_ids.append(result_sub_sub['product_id'])
    # 去重并查询百科（按单个商品维度）
    sku_baike_ids = list(set(sku_baike_ids))
    sku_baike_ids_csv = ",".join(map(str, sku_baike_ids))
    if sku_baike_ids_csv:
        query = f"SELECT * FROM content_library_baike WHERE product_id in ({sku_baike_ids_csv})"
        result_baike = content_db.execute_query(query)
    else:
        result_baike = []

    for result_baike_sub in result_baike:
        product_baike_info.append({
            "id": result_baike_sub['id'],
            "产品名称": result_baike_sub['product_name'],
            "生产厂家": result_baike_sub['manufacturer'],
            "产地": result_baike_sub['origin'],
            "品牌商|代理商": result_baike_sub['brand'],
            "上市时间": result_baike_sub['available_time'],
            "认证情况": result_baike_sub['certification'],
            "认证编号": result_baike_sub['cert_no'],
            "价格区间": result_baike_sub['price_range'],
            "产品成分": result_baike_sub['ingredients'],
            "产品特点": result_baike_sub['features'],
            "市场定位": result_baike_sub['market'],
            "产品功效": result_baike_sub['effects'],
            "使用部位": result_baike_sub['body_parts'],
            "治疗方法": result_baike_sub['method'],
            "技术要点": result_baike_sub['tech_points'],
            "使用人群": result_baike_sub['group'],
            "操作前注意事项": result_baike_sub['before_op'],
            "操作后注意事项": result_baike_sub['after_op'],
        })

    # 使用模型总结 4 字tag
    product_baike_info_text = json.dumps(product_baike_info, ensure_ascii=False, indent=2)
    tag_prompt_text = f"""
## 角色
- 你非常擅长根据一段内容，我将给你提供商品的关联百科内容，你需要根据商品的关联百科内容总结出3个，功效4字短标签文字
- 如果有多个百科内容，融合返回功效标签，最终只有 3 个短标签文字
## 百科内容
{product_baike_info_text}
## 返回格式
直接返回空格间隔的3个4字短标签文字
"""
    tag_response = tag_client.chat.completions.create(
        model=tag_config_model['model_name'],
        messages=[{"role": "user", "content": tag_prompt_text}],
        response_format={"type": "text"}
    )
    tag = tag_response.choices[0].message.content

    # 使用模型总结商品名称，去掉次数
    goods_name_config_model = Config_model["kimi"]["k2-turbo-public"]
    goods_name_client = OpenAI(
        base_url=goods_name_config_model['url'],
        api_key=goods_name_config_model['api_key'],
    )
    goods_name_prompt_text = f"""
## 任务
我将给你提供商品名称，如果商品名称中包含次数，你需要根据商品名称，去掉次数
## 商品名称
{goods_name}
## 返回格式
直接返回去掉次数的商品名称
"""
    goods_name_response = goods_name_client.chat.completions.create(
        model=goods_name_config_model['model_name'],
        messages=[{"role": "user", "content": goods_name_prompt_text}],
        response_format={"type": "text"}
    )
    goods_name = goods_name_response.choices[0].message.content
    # print(goods_name)
    # exit()


    # 使用以上的数组元素，请求模型根据商品名称进行选择，选择出最适合的元素
    choose_prompt_text = f"""
## 角色
你是一个专业的海报设计师，我将给你提供商品名称，你需要根据商品名称选择最适合的元素,并输出优化过的提示词

## 元素
版式选择：["{LAYOUT_OPTIONS_TEXT}"]
色彩主题：["{COLORWAY_OPTIONS_TEXT}"]
人像风格：["{PORTRAIT_STYLE_OPTIONS_TEXT}"]
质感材质：["{TEXTURE_OPTIONS_TEXT}"]
光线：["{LIGHTING_OPTIONS_TEXT}"]

## 要求
- 请根据商品名称【{goods_name}】，在每一个元素类型中，选择出最适合的一个
    + 如果没有商品中提及的颜色，则随机选择一个色彩主题
- 然后参照你选择的元素，生成适合文生图的提示词，提示词中不包含商品名

## 输出
- 直接输出你生成的中文提示词文本
## 禁止
- 不要输出原始元素信息，只输出你优化过的中文提示词文本
"""
    choose_response = choose_client.chat.completions.create(
        model=choose_config_model['model_name'],
        messages=[{"role": "user", "content": choose_prompt_text}],
        response_format={"type": "text"}
    )
    options = choose_response.choices[0].message.content
    # print(options)
    # exit()

    origin_prompt_text = f"""
[角色/任务]
高级编辑风医美海报,干净留白、强排版、杂志感、整体轻奢。使用适合海报的字体。图片比例2:3

[品牌锚点]
极简、理性、无廉价滤镜、边缘干净、低饱和中性色背景、圆点/细格网微装饰。

[海报元素] 
{options}侧下方包含小二维码

[文字]
“{corp_name}”
“{sell_point}”
“{goods_name}”
“{tag}”
“¥{price}”

【负面约束】
海报上只出现双引号“”内的文字并且不要重复和错误,文字不要折行如果太大就缩小文字，cheesy gradient, harsh shadow, oversaturated colors, watermark
"""
    print(origin_prompt_text)

    #调用官方seedream4.0生成海报图片，并存储入海报外宣文件夹
    images_response = image_client.images.generate( 
        model=image_config_model["model_name"], 
        prompt=origin_prompt_text,  
        size="4K",
        sequential_image_generation="auto",
        sequential_image_generation_options=SequentialImageGenerationOptions(max_images=4),
        response_format="url",
        watermark=False
    )
    # print(images_response.data[0].url)
    #遍历所有图片数据，增加数字后缀
    for i, image in enumerate(images_response.data):
        print(f"skuid: {goods_id}, title: {goods_name}, URL: {image.url}, Size: {image.size}")
        # 时间戳
        timestamp = int(time.time())
        image_response = requests.get(image.url)
        with open(f"create_txt/海报外宣/xc_{goods_id}_{i}_{timestamp}.jpeg", "wb") as f:
            f.write(image_response.content)
   
    # url = "https://api.evolink.ai/v1/images/generations"

    # payload = {
    #     "model": "doubao-seedream-4.0",
    #     "prompt": origin_prompt_text,
    #     "size": "4K",
    # }
    # headers = {
    #     "Authorization": "",
    #     "Content-Type": "application/json"
    # }

    # response = requests.post(url, json=payload, headers=headers)

    # print("----开始生成----\n",response.json())
    # # task_id = "ta"
    # task_id = response.json()['id']
    # complete = False
    # while not complete:
    #     url = f"https://api.evolink.ai/v1/tasks/{task_id}"
    #     headers = {"Authorization": ""}

    #     response = requests.get(url, headers=headers)
        
    #     if response.json()['status'] == 'completed':
    #         print("----生成完成----\n",response.json())
    #         complete = True
    #         break
    #     time.sleep(1)
    # print("----返回链接----\n",response.json()['results'])

    # for i, image in enumerate(response.json()['results']):
    #     print(f"skuid: {goods_id}, title: {goods_name}, URL: {image}")
    #     image_response = requests.get(image)
    #     timestamp = int(time.time())
    #     with open(f"create_txt/海报外宣/xc_{goods_id}_{i}_{timestamp}.jpeg", "wb") as f:
    #         f.write(image_response.content)

# 根据提示词修改
