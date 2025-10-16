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
from PIL import Image, ImageDraw, ImageFont
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB

BASE_DIR = Path(__file__).resolve().parent
FONT_PATHS = {
    "bold": BASE_DIR / "SourceHanSansSC-Bold-2.otf",
    "medium": BASE_DIR / "SourceHanSansSC-Medium-2.otf",
    "normal": BASE_DIR / "SourceHanSansSC-Normal-2.otf",
}
TEXT_COLOR_PALETTE = [
    (34, 34, 34),
    (22, 58, 75),
    (65, 23, 72),
    (111, 46, 25),
    (21, 70, 48),
    (126, 38, 38),
    (58, 30, 89),
    (99, 54, 15),
    (20, 52, 94),
    (94, 24, 58),
]

# 根据商品 Id 查询商品和百科内容
core_db = PostgresDB(env_prefix="CORE")
content_db = PostgresDB(env_prefix="CONTENT")
goods_id = "157"

# query = f"SELECT * FROM tb_goods WHERE id = {goods_id}"
# goods_info = core_db.execute_query(query)
# goods_info = goods_info[0]
# sell_point = goods_info['sell_point']
# goods_name = goods_info['name']

# activity_goods_query = f"SELECT * FROM tb_activity_goods WHERE goods_id = {goods_id}"
# activity_goods_info = core_db.execute_query(activity_goods_query)
# activity_goods_info = activity_goods_info[0]
# price = activity_goods_info['price'] // 100

# corp_query = f"SELECT * FROM tb_corp_core WHERE id = {goods_info['corp_id']}"
# corp_info = core_db.execute_query(corp_query)
# corp_info = corp_info[0]
# corp_name = corp_info['corp_name']

# # 商品产品信息
# # print(vardsku)
# # exit()
# # 打印商品信息
# if activity_goods_info['limit_quantity'] and activity_goods_info['limit_quantity'] > 0 :
#     limit_quantity = f"每人限购{activity_goods_info['limit_quantity']}单"
# else:
#     limit_quantity = "不限购"

# if activity_goods_info['stock'] and activity_goods_info['stock'] > 0:
#     stock = f"库存{activity_goods_info['stock']}单"
# else:
#     stock = "不限库存"

# sku_baike_ids = []
# product_baike_info = []
# # 拼接商品百科信息
# if goods_info['goods_type'] == 1:
#     sku_baike_ids.append(goods_info['product_id'])
# elif goods_info['goods_type'] == 2:
#     itemsubid = []
#     for itemsub in goods_info['sub_sku_ids']:
#         itemsubid.append(itemsub['sku_id'])
#     # 数组转为 ',' 间隔的字符串
#     itemsubid = ",".join(map(str, itemsubid))
#     query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
#     result_sub = core_db.execute_query(query)
#     for result_sub_sub in result_sub:
#         if result_sub_sub['product_id'] not in sku_baike_ids:
#             sku_baike_ids.append(result_sub_sub['product_id'])
# elif goods_info['goods_type'] == 3:
#     itemsubid = []
#     for itemsub in goods_info['sub_sku_ids'][0]['goods_list']:
#         if 'id' in itemsub['data'] and itemsub['data']['id']:
#             itemsubid.append(itemsub['data']['id'])
#     itemsubid = ",".join(map(str, itemsubid))
#     query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
#     result_sub = core_db.execute_query(query)
#     for result_sub_sub in result_sub:
#         if result_sub_sub['product_id'] not in sku_baike_ids:
#             sku_baike_ids.append(result_sub_sub['product_id'])
# elif goods_info['goods_type'] == 4:
#     itemsubid = []
#     for itemsub in goods_info['sub_sku_ids']:
#         itemsubid.append(itemsub['sku_id'])
#     itemsubid = ",".join(map(str, itemsubid))
#     query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
#     result_sub = core_db.execute_query(query)
#     for result_sub_sub in result_sub:
#         if result_sub_sub['product_id'] not in sku_baike_ids:
#             sku_baike_ids.append(result_sub_sub['product_id'])
# # 去重并查询百科（按单个商品维度）
# # print(sku_baike_ids)
# sku_baike_ids = list(set(sku_baike_ids))
# sku_baike_ids_csv = ",".join(map(str, sku_baike_ids))
# if sku_baike_ids_csv:
#     query = f"SELECT * FROM content_library_baike WHERE product_id in ({sku_baike_ids_csv})"
# # print(query)
#     result_baike = content_db.execute_query(query)
# else:
#     result_baike = []
# for result_baike_sub in result_baike:
#     product_baike_info.append({
#         "id": result_baike_sub['id'],
#         "产品名称": result_baike_sub['product_name'],
#         "生产厂家": result_baike_sub['manufacturer'],
#         "产地": result_baike_sub['origin'],
#         "品牌商|代理商": result_baike_sub['brand'],
#         "上市时间": result_baike_sub['available_time'],
#         "认证情况": result_baike_sub['certification'],
#         "认证编号": result_baike_sub['cert_no'],
#         "价格区间": result_baike_sub['price_range'],
#         "产品成分": result_baike_sub['ingredients'],
#         "产品特点": result_baike_sub['features'],
#         "市场定位": result_baike_sub['market'],
#         "产品功效": result_baike_sub['effects'],
#         "使用部位": result_baike_sub['body_parts'],
#         "治疗方法": result_baike_sub['method'],
#         "技术要点": result_baike_sub['tech_points'],
#         "使用人群": result_baike_sub['group'],
#         "操作前注意事项": result_baike_sub['before_op'],
#         "操作后注意事项": result_baike_sub['after_op'],
#         "限购": activity_goods_info['limit_quantity'],
#         "库存": activity_goods_info['stock'],
#     })

# # exit()
# ## 使用模型总结 4 字tag
# product_baike_info_text = json.dumps(product_baike_info, ensure_ascii=False, indent=2)
# tag_prompt_text = f"""
# ## 角色
# 你非常擅长根据一段内容，我将给你提供商品的关联百科内容，你需要根据商品的关联百科内容总结出 3 个4字短标签文字
# ## 百科内容
# {product_baike_info_text}
# ## 返回格式
# 直接返回使用“｜”拼接的3个4字短标签文字
# """
# tag_prompt_text = tag_prompt_text.replace("{product_baike_info_text}", product_baike_info_text)

# config_model = Config_model["kimi"]["k2-turbo-public"]
# client = OpenAI(
#     base_url=config_model['url'],
#     api_key=config_model['api_key'],
# )
# response = client.chat.completions.create(
#     model=config_model['model_name'],
#     messages=[{"role": "user", "content": tag_prompt_text}],
#     response_format={"type": "text"}
# )
# tag = response.choices[0].message.content
# # print(tag)
# # exit()

# LAYOUT_OPTIONS = [
#     "右人像，左信息区",
#     "人像置于大圆形或椭圆遮罩内",
#     "对角切分背景，信息区贴对角线",
#     "左右黄金分割,人像占比2/3",
#     "斜切双层信息卡，主副信息错层阴影",
#     "负形留白勾出人像轮廓，信息填充空腔",
# ]
# random_layout = random.choice(LAYOUT_OPTIONS)

# COLORWAY_OPTIONS = [
#     "色系为沙色底 + 墨黑文字",
#     "色系为米白 + 翡翠绿点缀",
#     "色系为雾灰 + 高定紫",
#     "色系为砾石灰 + 琥珀橙",
#     "色系为骨白 + 钴蓝",
#     "色系为灰褐 + 青柠点",
#     "色系为奶油米 + 玫瑰金点缀",
#     "色系为晨雾蓝 + 墨灰文字",
#     "色系为冷灰 + 孔雀绿点缀",
#     "色系为石墨黑底 + 象牙白文字",
#     "色系为奶咖色 + 酒红强调",
#     "色系为轻雾粉 + 深墨蓝",
#     "色系为鼠尾草绿 + 暖米白",
#     "色系为海盐蓝 + 银灰金属质感",
#     "色系为雪松绿 + 铜金细线",
#     "色系为薄荷青 + 珍珠白",
#     "色系为香槟金珠光 + 炭黑文字",
#     "色系为云杉蓝 + 砂岩米",
#     "色系为云母灰 + 柠檬黄标签",
#     "色系为陶土橙 + 骨白",
#     "色系为胭脂红 + 骨白",
#     "色系为勃艮第酒红 + 暖米白",
#     "色系为朱砂红 + 石墨灰",
#     "色系为玉米黄 + 炭黑",
#     "色系为奶油黄 + 石墨蓝",
#     "色系为蒂芙尼青 + 珍珠白",
#     "色系为湖蓝青 + 骨白",
#     "色系为普鲁士蓝 + 象牙白",
#     "色系为藏青墨 + 冷灰",
#     "色系为摩卡棕 + 骨白",
#     "色系为沙岩褐 + 香槟金细线",
#     "色系为炭黑底 + 香槟金",
#     "色系为铂金银 + 云母灰",
#     "色系为紫罗兰→钴蓝渐变 + 骨白文字",
#     "色系为玫红品红 + 象牙白"
# ]

# PORTRAIT_STYLE_OPTIONS = [
#     "东方女性侧脸，细腻皮肤，轻高光",
#     "纯侧脸，发丝干净，耳后顺发，极简背景",
#     "靠近颧骨的近景裁切，质感皮肤",
#     "轻微发丝动感，增加活力",
#     "女模清爽医美氛围",
#     "不同样貌姿势的双人女性出镜",
#     "正面微仰角，锁骨至半胸构图，肤质通透",
#     "下颌线与颈部线条特写，冷色侧逆光",
#     "湿发清洁感，水润皮肤微高光",
#     "发髻后梳露耳，五官干净",
#     "女模医生白袍半身",
#     "模特 + 设备操作场景",
#     "下颌—锁骨S曲线，肩颈延展",
# ]
# random_portrait_style = random.choice(PORTRAIT_STYLE_OPTIONS)

# TEXTURE_OPTIONS = [
#     "珐琅釉面微高光",
#     "绒面麂皮哑光触感",
#     "胶片颗粒",
#     "贝母珠光细闪",
#     "细腻皮革纹理",
#     "水波折射条纹",
#     "缎面丝绸微反光"
# ]
# random_texture = random.choice(TEXTURE_OPTIONS)

# LIGHTING_OPTIONS = [
#     "柔光箱侧光，颧骨高光",
#     "背光微晕圈，高级氛围",
#     "美妆棚拍光，肤质通透",
#     "自然窗光，真实质感",
#     "低对比，杂志感",
#     "侧背双灯环形补光，轮廓边缘提亮",
#     "顶光 + 底部反光板回填，面中通透",
#     "日出/日落斜逆光，轻暖边缘高光",
#     "蜂巢格栅定向硬光 + 柔反综合",
#     "负填充突出面部体积",
#     "环形灯眼神光",
#     "双色温对比,冷前景,暖背景",
#     "单点顶光 + 低位辅光，雕塑感",
#     "低色温暖光包裹，肤感柔和",
#     "高键明调，全域均匀无重阴影",
#     "电影式 Rembrandt 三角光",
#     "窗棂投影斑驳",
#     "侧窗柔光 + 背景渐隐雾化",
#     "背光微晕圈 + 皮肤低对比"
# ]
# random_lighting = random.choice(LIGHTING_OPTIONS)

# # 请求模型获取海报元素
# choose_config_model = Config_model["volcengine"]["thinking-public"]
# client = Ark( 
#     base_url=choose_config_model['url'], 
#     api_key=choose_config_model['api_key'], 
# ) 

# # 使用以上的数组元素，请求模型根据商品名称进行选择，选择出最适合的元素
# ## 把数组元素置于提示词中
# choose_prompt_text = """
# ## 角色
# 你是一个专业的海报设计师，我将给你提供商品名称，你需要根据商品名称选择最适合的元素
# ## 要求
# - 请根据商品名称【{goods_name}】，在色彩主题中，选择出最适合的一个，如果没有商品中提及的颜色，则随机选择一个色彩主题
# - 然后参照海报元素，只返回适合文生图的提示词，提示词中不包含商品名

# ## 元素
# 版式选择："{random_layout}"
# 色彩主题：["{COLORWAY_OPTIONS}"]
# 人像风格："{random_portrait_style}"
# 质感材质："{random_texture}"
# 光线："{random_lighting}"
# """
# choose_prompt_text = choose_prompt_text.replace("{goods_name}", goods_name)
# choose_prompt_text = choose_prompt_text.replace("{COLORWAY_OPTIONS}", "\",\"".join(COLORWAY_OPTIONS))
# choose_prompt_text = choose_prompt_text.replace("{random_layout}", random_layout)
# choose_prompt_text = choose_prompt_text.replace("{random_portrait_style}", random_portrait_style)
# choose_prompt_text = choose_prompt_text.replace("{random_texture}", random_texture)
# choose_prompt_text = choose_prompt_text.replace("{random_lighting}", random_lighting)

# response = client.chat.completions.create(
#     model=choose_config_model['model_name'],
#     messages=[{"role": "user", "content": choose_prompt_text}],
#     response_format={"type": "text"}
# )
# options = response.choices[0].message.content
# # print(options)
# # exit()


# origin_prompt_text = f"""
# [角色/任务]
# 高级编辑风医美海报,干净留白、强排版、杂志感、整体轻奢。图片比例2:3,生成2张图片

# [品牌锚点]
# 极简、理性、无廉价滤镜、边缘干净、低饱和中性色背景

# [海报元素] 
# {options}

# 【负面约束】
# 海报上不要出现任何文字，cheesy gradient, harsh shadow, oversaturated colors, watermark
# """

# origin_prompt_text = origin_prompt_text.replace("{options}", options)
# # origin_prompt_text = origin_prompt_text.replace("{corp_name}", corp_name)
# # origin_prompt_text = origin_prompt_text.replace("{goods_name}", goods_name)
# # origin_prompt_text = origin_prompt_text.replace("{sell_point}", sell_point)
# # origin_prompt_text = origin_prompt_text.replace("{price}", str(price))
# # origin_prompt_text = origin_prompt_text.replace("{tag}", tag)
# print(origin_prompt_text)

# config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
# client = Ark( 
#     base_url=config_model['url'], 
#     api_key=config_model['api_key'], 
# ) 
# # 调用seedream4.0生成海报图片，并存储入海报外宣文件夹
# imagesResponse = client.images.generate( 
#     model=config_model["model_name"], 
#     prompt=origin_prompt_text,  
#     size="4K",
#     sequential_image_generation="auto",
#     sequential_image_generation_options=SequentialImageGenerationOptions(max_images=4),
#     response_format="url",
#     watermark=False
# )
# print(imagesResponse.data[0].url)
# # exit()
# # 遍历所有图片数据，增加数字后缀
# for i, image in enumerate(imagesResponse.data):
#     # 输出当前图片的url和size
#     print(f"skuid: {goods_id}, title: {goods_name}, URL: {image.url}, Size: {image.size}")
#     # 时间戳
#     timestamp = int(time.time())
#     response = requests.get(image.url)
#     with open(f"create_txt/海报外宣/xc_{goods_name}_{goods_id}_{i}_{timestamp}.jpeg", "wb") as f:
#         f.write(response.content)


# 根据文字生成只包含文字的图片
corp_name = "欧慈医疗美容"
sell_point = "革命性童颜水光，修护弹润双管齐下"
goods_name = "艾维岚上瘾红*3"
tag = "童颜再生｜胶原刺激｜浅层水光"
price = "9999"

def _load_font(font_key: str, size: int) -> ImageFont.FreeTypeFont:
    font_path = FONT_PATHS[font_key]
    if not font_path.exists():
        raise FileNotFoundError(f"字体文件不存在: {font_path}")
    return ImageFont.truetype(str(font_path), size)


def _normalize_single_line_text(content: str) -> str:
    if not content:
        return ""
    # 替换换行，压缩多余空白，保持中文字符紧凑
    parts = content.replace("\n", " ").split()
    return " ".join(parts) if parts else ""


def _normalize_tag_text(raw_tag: str) -> str:
    raw_tag = (raw_tag or "").replace("\n", " ").strip()
    if not raw_tag:
        return ""
    if "｜" in raw_tag or "|" in raw_tag:
        segments = []
        for part in raw_tag.replace("|", "｜").split("｜"):
            part = part.strip()
            if part:
                segments.append(part)
        if segments:
            return "｜".join(segments)
    return " ".join(raw_tag.split())


def _pick_random_color():
    return random.choice(TEXT_COLOR_PALETTE)


def _fit_font_to_width(
    measure_draw: ImageDraw.ImageDraw,
    text: str,
    font_key: str,
    min_size: int,
    max_size: int,
    target_width: int,
) -> tuple[ImageFont.FreeTypeFont, tuple[int, int, int, int]]:
    low, high = min_size, max_size
    best_font = _load_font(font_key, min_size)
    best_bbox = measure_draw.textbbox((0, 0), text, font=best_font)
    best_width = best_bbox[2] - best_bbox[0]
    while low <= high:
        mid = (low + high) // 2
        font = _load_font(font_key, mid)
        bbox = measure_draw.textbbox((0, 0), text, font=font)
        width = bbox[2] - bbox[0]
        if width <= target_width:
            best_font = font
            best_bbox = bbox
            best_width = width
            low = mid + 1
        else:
            high = mid - 1
    # 若仍偏差较大，尝试向上逼近目标
    if best_width < target_width and best_font.size < max_size:
        for size in range(best_font.size + 1, max_size + 1):
            font = _load_font(font_key, size)
            bbox = measure_draw.textbbox((0, 0), text, font=font)
            width = bbox[2] - bbox[0]
            if width > target_width:
                break
            best_font, best_bbox, best_width = font, bbox, width
    return best_font, best_bbox


def _collect_text_layout():
    normalized_corp_name = _normalize_single_line_text(corp_name)
    normalized_sell_point = _normalize_single_line_text(sell_point)
    normalized_goods_name = _normalize_single_line_text(goods_name)
    normalized_tag = _normalize_tag_text(tag)
    price_text = f"¥{price}"

    items = [
        {
            "label": "corp_name",
            "text": normalized_corp_name,
            "font_key": "bold",
            "min_size": 80,
            "max_size": 180,
            "use_shared_target": True,
            "spacing_after": 160,
        },
        {
            "label": "sell_point",
            "text": normalized_sell_point,
            "font_key": "medium",
            "min_size": 52,
            "max_size": 150,
            "use_shared_target": True,
            "spacing_after": 150,
        },
        {
            "label": "goods_name",
            "text": normalized_goods_name,
            "font_key": "bold",
            "min_size": 70,
            "max_size": 170,
            "use_shared_target": True,
            "spacing_after": 150,
        },
        {
            "label": "tag",
            "text": normalized_tag,
            "font_key": "normal",
            "min_size": 56,
            "max_size": 150,
            "use_shared_target": True,
            "spacing_after": 180,
        },
        {
            "label": "price",
            "text": price_text,
            "font_key": "bold",
            "min_size": 84,
            "max_size": 180,
            "use_shared_target": False,
            "spacing_after": 0,
        },
    ]
    # 过滤空文本，避免生成空行
    return [item for item in items if item["text"]]


def generate_text_images(output_dir: Path, base_name: str, timestamp=None):
    text_items = _collect_text_layout()
    if not text_items:
        print("未获取到有效的文字内容，跳过文字图生成。")
        return

    # 预创建测量用的画布
    measure_image = Image.new("RGBA", (1, 1), color=(255, 255, 255, 0))
    measure_draw = ImageDraw.Draw(measure_image)

    shared_items = [item for item in text_items if item.get("use_shared_target")]
    shared_target_width = None
    if shared_items:
        max_widths = []
        for item in shared_items:
            font = _load_font(item["font_key"], item["max_size"])
            bbox = measure_draw.textbbox((0, 0), item["text"], font=font)
            width = bbox[2] - bbox[0]
            if width > 0:
                max_widths.append(width)
        if max_widths:
            shared_target_width = min(max_widths)

    if timestamp is None:
        timestamp = int(time.time())

    output_dir.mkdir(parents=True, exist_ok=True)

    for item in text_items:
        if shared_target_width and item.get("use_shared_target"):
            target_width = shared_target_width
            font, bbox = _fit_font_to_width(
                measure_draw,
                item["text"],
                item["font_key"],
                item["min_size"],
                item["max_size"],
                target_width,
            )
            content_box_width = target_width
        else:
            font = _load_font(item["font_key"], item["max_size"])
            bbox = measure_draw.textbbox((0, 0), item["text"], font=font)
            content_box_width = bbox[2] - bbox[0]
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        fill_color = _pick_random_color()
        fill_rgba = (*fill_color, 255)

        font_size = font.size if hasattr(font, "size") else 60
        padding_horizontal = max(40, font_size // 2)
        padding_top = max(40, font_size // 2)
        padding_bottom = max(60, font_size // 2)
        image_width = int(content_box_width + padding_horizontal * 2)
        image_height = height + padding_top + padding_bottom

        image = Image.new("RGBA", (image_width, image_height), color=(255, 255, 255, 0))
        draw = ImageDraw.Draw(image)

        x = padding_horizontal - bbox[0]
        y = padding_top - bbox[1]
        draw.text((x, y), item["text"], font=font, fill=fill_rgba)

        label = item["label"]
        output_file = output_dir / f"{base_name}_{label}_{timestamp}.png"
        image.save(output_file, format="PNG")
        print(f"文字海报已生成: {output_file}")


safe_goods_name = goods_name.replace("/", "_").replace("\\", "_").strip()
text_timestamp = int(time.time())
text_output_dir = Path("create_txt/海报外宣")
base_filename = f"xc_{safe_goods_name}_{goods_id}"
generate_text_images(text_output_dir, base_filename, text_timestamp)
