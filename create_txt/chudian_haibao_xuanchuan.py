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

# 根据商品 Id 查询商品和百科内容
core_db = PostgresDB(env_prefix="CORE")
content_db = PostgresDB(env_prefix="CONTENT")
goods_id = "157"

query = f"SELECT * FROM tb_goods WHERE id = {goods_id}"
goods_info = core_db.execute_query(query)
goods_info = goods_info[0]
sell_point = goods_info['sell_point']
goods_name = goods_info['name']

activity_goods_query = f"SELECT * FROM tb_activity_goods WHERE goods_id = {goods_id}"
activity_goods_info = core_db.execute_query(activity_goods_query)
activity_goods_info = activity_goods_info[0]
price = activity_goods_info['price'] // 100

corp_query = f"SELECT * FROM tb_corp_core WHERE id = {goods_info['corp_id']}"
corp_info = core_db.execute_query(corp_query)
corp_info = corp_info[0]
corp_name = corp_info['corp_name']



config_model = Config_model["volcengine"]["doubao-seedream-4-0-250828-public"]
client = Ark( 
    base_url=config_model['url'], 
    api_key=config_model['api_key'], 
) 

LAYOUT_OPTIONS = [
    "左 40% 人像，右 60% 信息区",
    "右人像，左信息区",
    "人像上半区通栏，信息区下栅格排",
    "人像置于大圆形或椭圆遮罩内，信息绕排",
    "对角切分背景，信息区贴对角线",
    "人像居中小比例，四周网格与信息环绕",
    "左窄栏信息，右侧全高人像",
    "黄金分割：左 38% 人像右 62% 信息",
    "上下三栏卡片式信息，人像打破卡片边界",
    "中轴对称布局，两侧等宽留白+细分割线",
    "大幅贴边特写，人像越界，文字跨越人物",
    "环形排版围绕面部区域",
    "九宫格信息，人像跨2×2宫格打破栅格",
    "斜切双层信息卡，主副信息错层阴影",
    "负形留白勾出人像轮廓，信息填充空腔",
    "纵向时间轴布局",
    "抽屉式信息条自下而上伸出",
    "拼色背景左右对分，人像跨界衔接",
    "顶部横幅人像带，底部三列规格/价格区"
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
    "色系为陶土橙 + 骨白"
]

PORTRAIT_STYLE_OPTIONS = [
    "东方女性3/4侧脸，细腻皮肤，轻高光",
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
    "下颌—锁骨“S”曲线，肩颈延展",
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

ORNAMENT_OPTIONS = [
    "12 列淡网格",
    "大圆形遮罩或描边",
    "微型矩形模块点缀",
    "小色块标记与 CTA 同色",
    "细虚线描边框与圆角卡片",
    "半透明色卡标签,与 CTA 同色系",
    "角标折页效果,翻折投影",
    "细网点 Halftone 点阵",
    "极细圆环 + 刻度标记,仪表感",
    "纵向毫米刻度尺式标注",
    "箭头/注解式说明线,医学感",
    "斜角切角标签,工业切边",
    "悬浮投影卡片,软阴影",
    "等距小圆阵列作肌理带",
    "超轻渐变扫光条",
    "圆角矩形为主,亲和感",
    "锐角斜切,科技专业感",
    "大圆形/环形,聚焦与能量",
    "细线+小圆点,仪表/医学",
    "半圆+直角混搭,动静结合",
    "菱形/六边形,结构稳定感",
    "波浪线/等高线,修复/再生",
    "扇形出光，高光隐喻",
    "模块化 4×6 网格，跨格布局",
    "黄金分割辅助线",
    "对角线构图辅助，信息贴线排列",
    "不对称栅格,左窄右宽",
    "自由栅格,关键元素对齐但不等宽",
    "柔和几何块,圆/矩形低不透明度",
    "等距网格极淡导视",
    "放大毛细孔抽象纹理,极淡",
    "丝绸褶皱走向与排版平行",
    "玻璃折射斑块衬底",
    "微粒飘散",
    "扩散圆环",
    "线性条带向信息区指引"
]


# 原始提示词
origin_prompt_text = """
[角色/任务]
高级编辑风医美海报，干净留白、强排版、杂志感、整体轻奢。使用适合海报的字体。

[品牌锚点]
极简、理性、无廉价滤镜、边缘干净、低饱和中性色背景、圆点/细格网微装饰。

[海报元素] 
{options}，侧下方为二维码

[文字]
“{corp_name}”
“{goods_name}”
“{sell_point}”
“¥{price}”

[整体风格关键词]
editorial layout, magazine cover, clean vector edges, neat kerning, grid-based composition, soft neutral palette, premium cosmetic advertising, high-end skincare campaign, sharp typography shapes, minimal shadows, professional retouch

【负面约束】
海报上只出现双引号“”内的文字并且不要重复和错误,Duplicate Text,low quality, wrong text, misspelling, cheesy gradient, harsh shadow, oversaturated colors, warped letters, watermark
"""

# 拼接 options，LAYOUT_OPTIONS随机一个，COLORWAY_OPTIONS随机一个，PORTRAIT_STYLE_OPTIONS随机一个，TEXTURE_OPTIONS随机一个，LIGHTING_OPTIONS随机一个，ORNAMENT_OPTIONS随机2个
options = f"{random.choice(LAYOUT_OPTIONS)},{random.choice(COLORWAY_OPTIONS)},{random.choice(PORTRAIT_STYLE_OPTIONS)},{random.choice(TEXTURE_OPTIONS)},{random.choice(LIGHTING_OPTIONS)},{random.choice(ORNAMENT_OPTIONS)},{random.choice(ORNAMENT_OPTIONS)}"

origin_prompt_text = origin_prompt_text.replace("{options}", options)
origin_prompt_text = origin_prompt_text.replace("{corp_name}", corp_name)
origin_prompt_text = origin_prompt_text.replace("{goods_name}", goods_name)
origin_prompt_text = origin_prompt_text.replace("{sell_point}", sell_point)
origin_prompt_text = origin_prompt_text.replace("{price}", str(price))

print(origin_prompt_text)