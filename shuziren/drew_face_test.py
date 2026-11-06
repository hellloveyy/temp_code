import os
import re
import argparse

import cv2
import mediapipe as mp
from mediapipe.framework.formats import landmark_pb2
import numpy as np
import math
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

try:
  from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:
  Image = None
  ImageDraw = None
  ImageFont = None
  ImageOps = None

# IMAGE_PATH = "shuziren/美女.jpeg"
# IMAGE_PATH = "shuziren/用户3.jpg"
# IMAGE_PATH = "shuziren/用户10.jpg"
IMAGE_PATH = "shuziren/用户11.jpg"
# IMAGE_PATH = "shuziren/用户6.jpg"
# IMAGE_PATH = "shuziren/千鹤5.jpeg"
ANNOTATED_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_points.jpg"
ANNOTATED_ANIM_PATH = os.path.splitext(IMAGE_PATH)[0] + "_points.webp"
ANGLE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_angle.jpg"
SEVEN_LINE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_7line.jpg"
SEVEN_REGIONS_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_seven_regions.jpg"
CIRCLE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_circle.jpg"
SEVEN_CIRCLE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_7line_circle.jpg"
NOSE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_nose.jpg"
CURVE_43_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_curve_43.jpg"
GENERATE_ONLY_SEVEN_REGIONS = True  # 暂时关闭其他图片输出；改为 False 可恢复原流程
POINTS_VARIANT_IMAGE_PATHS = {
    1: os.path.splitext(IMAGE_PATH)[0] + "_points_1.jpg",
    2: os.path.splitext(IMAGE_PATH)[0] + "_points_2.jpg",
    3: os.path.splitext(IMAGE_PATH)[0] + "_points_3.jpg",
}

# 四高三低图关键点
CURVE_43_INDICES = [10,151,9,8,168,6,197,195,5,4,1,19,94,2,164,0,11,12,13,14,15,16,17,18,200,199,175,152]
CURVE_43_INDICES_SPECIAL = [
    
]


# 动图相关配置
ANIM_CROSSFADE_STEPS = 10      # 渐变帧更少，前段更快
ANIM_FRAME_DURATION_MS = 40   # 单帧更短，过渡更快
ANIM_HOLD_END_FRAMES = 20     # 末帧停留更久

# 角度比图参数（虚线、粗点与折角小弧均可独立调节）
ANGLE_INDICES_DEFAULT = (349, 346, 264)  # 角度三点顺序：起点->折点->终点
ANGLE_LINE_COLOR = (255, 255, 255)  # 主线/弧线/圆点统一颜色（BGR）
ANGLE_LINE_MIN_THICKNESS = 4  # 线条最小粗细，保证低分辨率下也有足够宽度
ANGLE_LINE_BASE_DIVISOR = 250   # 线宽缩放系数；线宽 = max_dim / 此值，越小越粗
ANGLE_DASH_MIN = 12  # 虚线最小实线段长度
ANGLE_GAP_MIN = 8    # 虚线最小空隙长度
ANGLE_DASH_MULT = 4  # 实线段随线宽的倍数增长系数
ANGLE_GAP_MULT = 2   # 空隙段随线宽的倍数增长系数
ANGLE_DOT_RADIUS_MULT = 2       # 折点圆半径相对线宽的倍数
ANGLE_DOT_RADIUS_MIN_EXTRA = 4  # 折点圆附加半径（确保在细线时也清晰）
ANGLE_ARC_RADIUS_MULT = 3       # 折角小弧半径相对线宽的倍数
ANGLE_ARC_RADIUS_EXTRA = 2      # 折角小弧附加半径（避免与折点圆重叠）
ANGLE_ARC_RADIUS_CLAMP_RATIO = 0.12  # 折角小弧半径上限占长边比例，防止大图半径过大
ANGLE_ARC_THICKNESS_MIN = 1     # 折角小弧最小粗细
ANGLE_ARC_THICKNESS_OFFSET = -1  # 折角小弧粗细相对线宽的偏移；负数使弧略细

# 渐变双箭头配置
GRADIENT_ARROW_START_COLOR = (245, 245, 245)   # 顶端颜色（BGR，偏青）
GRADIENT_ARROW_END_COLOR = (6, 140, 183)    # 底端颜色（BGR，偏粉）
GRADIENT_ARROW_EXT_RATIO = 0.06               # 箭头尖端超出两点的比例
GRADIENT_ARROW_TIP_LENGTH = 0.6            # 箭头尖长度占整段长度的比例
GRADIENT_ARROW_THICKNESS_DIVISOR = 450        # 线宽缩放基准
GRADIENT_ARROW_THICKNESS_MIN = 3              # 线宽下限

# 七线图用的曲线双箭头，每项: [[起点, 终点], 弧度系数, 方向]
SEVEN_LINE_CURVED_DOUBLE_ARROWS = [
    [[117, 501], 0.18, -1],
    [[117, 176], 0.17, 1],
    [[116, 503], 0.17, -1],
    [[116, 150], 0.15, 1],
    [[227, 505], 0.12, -1],
    [[227, 136], 0.12, 1],

    [[346, 502], 0.18, 1],
    [[346, 400], 0.17, -1],
    [[345, 504], 0.17, 1],
    [[345, 379], 0.15, -1],
    [[447, 506], 0.12, 1],
    [[447, 365], 0.12, -1],
]
# 七线图基点：仅作为起始点，不绘制箭头
SEVEN_LINE_ANCHOR_POINTS = {"117", "116", "227", "346", "345", "447"}

# 七弧面部区域：颜色均为 OpenCV BGR，标签置于区域靠面部外侧。
SEVEN_REGION_CONFIGS = [
    {
        "name": "额颞弧｜王冠弧",
        "indices": [509,162, "162-139-0.5","502-500-0.3",509],
        "curves": [
            [[509,162],0.5,1],
            [[162, "162-139-0.5"], 0.5, 1],
            [["162-139-0.5","502-500-0.3"], 0.4, -1],
            [["502-500-0.3",509], 0.4, 1],
        ],
        "color": (255, 116, 24),
        "fill_alpha": 0.25,
        "label_side": "left",
        "label_offset": (0, -24),
    },
    {
        "name": "眉眼弧｜眼神弧",
        "indices": [107,"105-104-0.45","162-139-0.5",229,"26-231-0.5","35-113-0.4","224-223-0.5",124,107],
        "curves": [
            [[107,"105-104-0.45"],0.2,1],
            [["105-104-0.45","162-139-0.5"],0.35,1],
            [["162-139-0.5",229],0.45,1],
            [[229,"26-231-0.5"],0.2,1],
            [["26-231-0.5","35-113-0.4"],0.3,-1],
            [["35-113-0.4","224-223-0.5"],0.3,-1],
            [["224-223-0.5",124],0.25,1],
            [[124,107],0.4,-1],
        ],
        "color": (207, 193, 16),
        "fill_alpha": 0.25,
        "label_side": "left",
        "label_offset": (0, 4),
    },
    {
        "name": "额鼻弧｜中轴弧",
        "indices": ["10-337-0.2",3,"44-1-0.4","274-4-0.4",248],
        "curves": [
            [["10-337-0.2",3],0.1,1],
            [[3,"44-1-0.4"],0.1,1],
            [["44-1-0.4","274-4-0.4"],0.5,1],
            [["274-4-0.4",248],0.1,1],
            [[248,"10-337-0.2"],0.08,-1],
        ],
        "color": (83, 190, 78),
        "fill_alpha": 0.25,
        "label_side": "right",
        "label_offset": (0, -205),
    },
    {
        "name": "颞颧弧｜天光弧",
        "indices": [389,"301-251-0.3","301-298-0.15",265,"280-352-0.7",352,389],
        "curves": [
            [[389,"301-251-0.3"], 0.1, 1],
            [["301-251-0.3","301-298-0.15"], 0.4, 1],
            [["301-298-0.15",265], 0.2, -1],
            [[265,"280-352-0.7"], 0.2, -1],
            [["280-352-0.7",352], 0.8, 1],
            [[352,389], 0.2, 1],
        ],
        "color": (221, 102, 159),
        "fill_alpha": 0.25,
        "label_side": "right",
        "label_offset": (0, -8),
    },
    {
        "name": "额颞弧｜高光弧",
        "indices": [116,187,165,"129-142-0.5",142,101,116],
        "curves": [
            [[116,187], 0.2, 1],
            [[187,165], 0.2, 1],
            [[165,"129-142-0.5"], 0.2, -1],
            [["129-142-0.5",142], 0.2, 1],
            [[142,101], 0.1, 1],
            [[101,116], 0.2, -1],
        ],
        "color": (35, 151, 255),
        "fill_alpha": 0.25,
        "label_side": "left",
        "label_offset": (0, 20),
    },
    {
        "name": "鼻唇弧｜柔光弧",
        "indices": ["429-371-0.5","391-326-0.3","421-313-0.5",421,431,"322-436-0.5"],
        "curves": [
            [["429-371-0.5","391-326-0.3"], 0.7, -1],
            [["391-326-0.3","421-313-0.5"], 0.8, -1],
            [["421-313-0.5",421], 0.8, 1],
            [[421,431], 0.15, 1],
            [[431,"322-436-0.5"], 0.55, 1],
            [["322-436-0.5","429-371-0.5"], 0.5, 1],
        ],
        "color": (166, 86, 247),
        "fill_alpha": 0.25,
        "label_side": "right",
        "label_offset": (0, 30),
    },
    {
        "name": "颏颌弧｜轮廓弧",
        "indices": ["227-93-0.5",172,148,"152-377-0.7","175-377-0.7","170-211-0.4","138-192-0.3","227-93-0.5"],
        "curves": [
            [["227-93-0.5",172],0.1,1],
            [[172,148],0.1,1],
            [[148,"152-377-0.7"],0.2,1],
            [["152-377-0.7","175-377-0.7"],0.5,1],
            [["175-377-0.7","170-211-0.4"],0.1,-1],
            [["170-211-0.4","138-192-0.3"],0.05,-1],
            [["138-192-0.3","227-93-0.5"],0.1,-1],
        ],
        "color": (255, 181, 100),
        "fill_alpha": 0.25,
        "label_side": "left",
        "label_offset": (0, 48),
    },
]

SEVEN_REGION_FONT_CANDIDATES = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
]


def _calculate_seven_region_dash_pattern(image_width, image_height):
  """根据画布最长边计算七区域轮廓的长虚线节奏。"""
  max_dim = max(1, int(image_width), int(image_height))
  dash_length = max(2, int(round(max_dim * 0.002)))
  gap_length = max(1, int(round(max_dim * 0.002)))
  return dash_length, gap_length


# 环形图用的曲线双箭头，每项: [[起点, 终点], 弧度系数, 方向]
CIRCLE_LINE_CURVED_DOUBLE_ARROWS = [
    [[10, 501], 0.3, -1],
    [[10, 502], 0.3, 1],
    [[151, "505-503-0.5"], 0.2, -1],
    [[151, "506-504-0.5"], 0.2, 1],
    [[9, "505-21-0.4"], 0.15, -1],
    [[9, "506-251-0.4"], 0.15, 1],
    [[197, 162], 0.2, -1],
    [[197, 389], 0.2, 1],
    [[1, 227], 0.2, -1],
    [[1, 447], 0.2, 1],
    [[13, 177], 0.2, -1],
    [[13, 401], 0.2, 1],
    [[199, 172], 0.2, -1],
    [[199, 397], 0.2, 1],
]
CIRCLE_LINE_ANCHOR_POINTS = {"10", "151", "9","197","1","13","199"}

## 环形图附加点
CIRCLE_LINE_EXTRA_LEFT_POINTS = [116,136,148,84,61,50]
CIRCLE_LINE_EXTRA_RIGHT_POINTS = [345,365,377,314,291,280]
CIRCLE_LINE_EXTRA_LEFT_POINTS_SPECIAL = [
  [[116,136],0.1,1],
  [[136,148],0.1,1],
  [[148,84],0.8,-1],
  [[84,61],0.1,-1],
  [[61,50],0.1,-1],
  [[50,116],0.1,1],
]
CIRCLE_LINE_EXTRA_RIGHT_POINTS_SPECIAL = [
  [[345,365],0.1,-1],
  [[365,377],0.1,-1],
  [[377,314],0.8,1],
  [[314,291],0.1,1],
  [[291,280],0.1,1],
  [[280,345],0.1,-1],
]

# 鼻部三段关键点
NOSE_UPPER_POINT_SETS = [343,"346-347-0.5","425-280-0.3",343]
NOSE_UPPER_POINT_SETS_SPECIAL = [
  [[343,"346-347-0.5"],0.2,1],
  [["346-347-0.5","425-280-0.3"],0.1,1],
  [["425-280-0.3",343],0.3,-1],
]
NOSE_MIDDLE_POINT_SETS = ["355-429-0.2","425-280-0.2","436-425-0.1","355-429-0.2"]
NOSE_MIDDLE_POINT_SETS_SPECIAL = [
  [["355-429-0.2","425-280-0.2"],0.2,1],
  [["425-280-0.2","436-425-0.1"],0.2,-1],
  [["436-425-0.1","355-429-0.2"],0.15,-1],
]
NOSE_LOWER_POINT_SETS = [429,436,"410-273-0.5",327,429]
NOSE_LOWER_POINT_SETS_SPECIAL = [
  [[429,436],0.1,1],
  [["436","410-273-0.5"],0.1,-1],
  [["410-273-0.5",327],0.4,1],
  [[327,429],0.3,1],
]
NOSE_SECTION_COLOR = (255, 255, 255)  # 统一白色
NOSE_SECTION_ALPHAS = {
    "upper": 0.45,   # 上段更透
    "middle": 0.85,  # 中段适中
    "lower": 0.55,   # 下段最实
}

# 光区-T区闭合关键点 
T_ZONE_INDICES = [66, 107, "55-9-0.5", "8-55-0.3", '45-220-0.3', 1, '275-440-0.3',"8-285-0.3","285-9-0.5", 336, 296, "334-296-0.25","334-299-0.25", "10-151-0.3", "105-69-0.25","105-66-0.25"]
# 每个子项: [[起点, 终点], 弧度系数, 方向]。方向>0 沿起点->终点向右手法线偏移，<0 向左偏移。
T_ZONE_INDICES_SPECIAL = [
    [["10-151-0.3", "105-69-0.25"], 0.2, 1],
    [["105-69-0.25","105-66-0.25"], 0.2, 1],
    [['45-220-0.3',1],0.5,1],
    [[1,'275-440-0.3'],0.5,1], 
    [["334-296-0.25","334-299-0.25"],0.2,1],
    [["334-299-0.25", "10-151-0.3"],0.2,1],
    [["8-55-0.3", '45-220-0.3'],0.06,-1],
    [['275-440-0.3',"8-285-0.3"],0.06,-1],
]
 
# 光区-双颊闭合关键点1 [117,50,205,36,47,128,233,232,231,230,229,117] 
# DOUBLE_CHEEK_LEFT_INDICES = [36,128,233,232,228,"31-111-0.3",50] # 旧版
# DOUBLE_CHEEK_LEFT_INDICES_SPECIAL = [
#     [[128,233],0.5,1],
#     [[228,"31-111-0.3"],0.3,1],
#     [["31-111-0.3",50],0.3,1],
#     [[50,36],0.5,1],
#     [[36,128],0.07,1],
#     [[232,228],0.3,-1],
# ]
DOUBLE_CHEEK_LEFT_INDICES = [36,128,233,232,229,"228-117-0.4","50-101-0.2"]
DOUBLE_CHEEK_LEFT_INDICES_SPECIAL = [
    [[128,233],0.5,1],
    [[229,"228-117-0.4"],0.2,1],
    [["228-117-0.4","50-101-0.2"],0.3,1],
    [["50-101-0.2",36],0.5,1],
    [[36,128],0.07,1],
    [[232,229],0.3,-1],
    
]
# 光区-双颊闭合关键点2 [346,280,425,266,277,357,453,452,451,450,449,346]  
# DOUBLE_CHEEK_RIGHT_INDICES = [266,357,453,452,448,"261-340-0.3",280]
# DOUBLE_CHEEK_RIGHT_INDICES_SPECIAL = [
#     [[357,453],0.5,-1],
#     [[280,266],0.5,-1],
#     [[266,357],0.07,-1],
#     [[448,"261-340-0.3"],0.3,-1],
#     [["261-340-0.3",280],0.3,-1],
#     [[452,448],0.3,1],
# ]
DOUBLE_CHEEK_RIGHT_INDICES = [266,357,453,452,449,"448-346-0.4","280-330-0.2"]
DOUBLE_CHEEK_RIGHT_INDICES_SPECIAL = [
    [[357,453],0.5,-1],
    [["280-330-0.2",266],0.5,-1],
    [[266,357],0.07,-1],
    [[449,"448-346-0.4"],0.2,-1],
    [["448-346-0.4","280-330-0.2"],0.3,-1],
    [[452,449],0.3,1],
]
# 光区-上唇闭合关键点 [0,37,11,267,0]
UPPER_LIP_INDICES = [0,37,11,267]
UPPER_LIP_INDICES_SPECIAL = [
    [[11,37],0.2,-1],
    [[11,267],0.2,1],
    [[0,37],0.1,1],
    [[0,267],0.1,-1],
]
# 光区-下唇闭合关键点 [179,180,85,16,315,404,403,316,15,86,179]
LOWER_LIP_INDICES = [179,180,404,403,316,15,86]
LOWER_LIP_INDICES_SPECIAL = [
    [[179,180],0.6,1],
    [[404,180],0.3,-1],
    [[404,403],0.6,1],
]
# 光区-颏部闭合关键点 [32,201,200,421,262,175,32]
CHIN_INDICES = ["32-208-0.4",201,421,"262-428-0.4","175-152-0.5"]
CHIN_INDICES_SPECIAL = [
    [["32-208-0.4",201],0.2,-1],
    [[421,201],0.1,1],
    [[421,"262-428-0.4"],0.2,-1],
    [["175-152-0.5","262-428-0.4"],0.3,1],
    [["175-152-0.5","32-208-0.4"],0.3,-1],
]

# 内轮廓线 [69,105,63,46,124,35,31-111-0.4,118-117-0.3,50,207,212-214-0.5,202,204,32,208,152,428,262,424,422,432-434-0.5,427,280,347-346-0.3,346-261-0.4,265,353,276,293,334,299,338,10,109]
INNER_CONTOUR_INDICES = ["10-151-0.28", "105-104-0.1",63,111,"187-205-0.4","212-214-0.5", 152 ,"434-432-0.5","411-425-0.4",340,293, "334-333-0.1"]
INNER_CONTOUR_INDICES_SPECIAL = [
    # 顶部左右
    [["10-151-0.28","105-104-0.1"],0.22,1],
    [["10-151-0.28","334-333-0.1"],0.22,-1],

    # 眼部左右大弧线
    [[63,111],0.35,1],
    [[340,293],0.35,1],

    # 脸部左右微弧线
    [[111,"187-205-0.4"],0.08,-1],

    [["434-432-0.5","411-425-0.4"],0.08,1],
    [["411-425-0.4",340],0.09,-1],
    
    # 下巴左右弧线
    [["212-214-0.5",152],0.3,1],
    [[152,"434-432-0.5"],0.3,1],
]

# 内外轮廓交界线 [10-151-0.5,69,63,70,111,187,214,210,211,32,152,262,431,430,434,411,346,300,293,299,10-151-0.5]
INNER_CONTOUR_EDGE_INDICES = []
INNER_CONTOUR_EDGE_INDICES_SPECIAL = [
  
]

# 外轮廓线 [10,104,71,116,147,213,135,169,152,431,430,416,352,372,300,333,10]
OUTER_CONTOUR_INDICES = ["500-10-0.35","34-156-0.3","187-123-0.3","214-192-0.5",152,"434-416-0.5","411-352-0.3","264-383-0.3"]
OUTER_CONTOUR_INDICES_SPECIAL = [
    # 顶部-左眼
    [["500-10-0.35","34-156-0.3"],0.4,1],
    # 右眼-顶部
    [["264-383-0.3","500-10-0.35"],0.4,1],

    # 左眼角-左脸
    [["34-156-0.3","187-123-0.3"],0.1,1],
    # 有脸-右眼角
    [["411-352-0.3","264-383-0.3"],0.05,1],

    # 左脸-左嘴角
    [["187-123-0.3","214-192-0.5"],0.05,-1],
    # 右嘴角-右脸
    [["434-416-0.5","411-352-0.3"],0.05,1],

    # 左嘴角-下巴
    [["214-192-0.5",152],0.32,1],
    # 下巴-右嘴角
    [[152,"434-416-0.5"],0.32,1],
]

# 最外阴影线
OUTER_SHADOW_INDICES = [500,501,503,"505-103-0.2",21,162,127,227,137,177,215,172,136,150,149,176,148,152,377,400,378,379,365,397,435,401,366,447,356,389,251,"506-332-0.2",504,502]
OUTER_SHADOW_INDICES_SPECIAL = [
    [[500,501],0.05,1],
    [[500,502],0.05,-1],

    [[501,503],0.1,1],
    [[502,504],0.1,-1],

    [[503,"505-103-0.2"],0.1,1],
    [["506-332-0.2",504],0.1,1],

    [["505-103-0.2",21],0.1,1],
    [[251,"506-332-0.2"],0.1,1],
]

# 每个区域的填充透明度，方便独立调整
T_ZONE_FILL_ALPHA = 0.7
DOUBLE_CHEEK_LEFT_FILL_ALPHA = 0.7
DOUBLE_CHEEK_RIGHT_FILL_ALPHA = 0.7
UPPER_LIP_FILL_ALPHA = 0.7
LOWER_LIP_FILL_ALPHA = 0.7
CHIN_FILL_ALPHA = 0.7
INNER_CONTOUR_FILL_ALPHA = 0.0
INNER_CONTOUR_EDGE_FILL_ALPHA = 0.0
OUTER_CONTOUR_FILL_ALPHA = 0.0
OUTER_SHADOW_FILL_ALPHA = 0.0

# 内外轮廓之间环形填充的透明度与颜色
INNER_OUTER_RING_FILL_ALPHA = 0.25
INNER_OUTER_RING_FILL_COLOR = (240, 240, 240)

# 外轮廓与最外阴影之间环形填充的透明度与颜色
OUTER_SHADOW_RING_FILL_ALPHA = 0.1
OUTER_SHADOW_RING_FILL_COLOR = (42, 32, 26)

REGION_CONFIGS = {
    "T_ZONE": {
        "indices": T_ZONE_INDICES,
        "special": T_ZONE_INDICES_SPECIAL,
        "fill_alpha": T_ZONE_FILL_ALPHA,
    },
    "DOUBLE_CHEEK_LEFT": {
        "indices": DOUBLE_CHEEK_LEFT_INDICES,
        "special": DOUBLE_CHEEK_LEFT_INDICES_SPECIAL,
        "fill_alpha": DOUBLE_CHEEK_LEFT_FILL_ALPHA,
    },
    "DOUBLE_CHEEK_RIGHT": {
        "indices": DOUBLE_CHEEK_RIGHT_INDICES,
        "special": DOUBLE_CHEEK_RIGHT_INDICES_SPECIAL,
        "fill_alpha": DOUBLE_CHEEK_RIGHT_FILL_ALPHA,
    },
    "UPPER_LIP": {
        "indices": UPPER_LIP_INDICES,
        "special": UPPER_LIP_INDICES_SPECIAL,
        "fill_alpha": UPPER_LIP_FILL_ALPHA,
    },
    "LOWER_LIP": {
        "indices": LOWER_LIP_INDICES,
        "special": LOWER_LIP_INDICES_SPECIAL,
        "fill_alpha": LOWER_LIP_FILL_ALPHA,
    },
    "CHIN": {
        "indices": CHIN_INDICES,
        "special": CHIN_INDICES_SPECIAL,
        "fill_alpha": CHIN_FILL_ALPHA,
    },
    "INNER_CONTOUR": {
        "indices": INNER_CONTOUR_INDICES,
        "special": INNER_CONTOUR_INDICES_SPECIAL,
        "color": (255, 255, 255),
        "fill_alpha": INNER_CONTOUR_FILL_ALPHA,
    },
    "INNER_CONTOUR_EDGE": {
        "indices": INNER_CONTOUR_EDGE_INDICES,
        "special": INNER_CONTOUR_EDGE_INDICES_SPECIAL,
        "color": (255, 255, 255),
        "fill_alpha": INNER_CONTOUR_EDGE_FILL_ALPHA,
    },
    "OUTER_CONTOUR": {
        "indices": OUTER_CONTOUR_INDICES,
        "special": OUTER_CONTOUR_INDICES_SPECIAL,
        "color": (255, 255, 255),
        "fill_alpha": OUTER_CONTOUR_FILL_ALPHA,
    }, 
    "OUTER_SHADOW": {
        "indices": OUTER_SHADOW_INDICES,
        "special": OUTER_SHADOW_INDICES_SPECIAL,
        "color": (0, 0, 0),
        "fill_alpha": OUTER_SHADOW_FILL_ALPHA,
    },
}

REGIONS_TO_DRAW = [
    "T_ZONE",
    "DOUBLE_CHEEK_LEFT",
    "DOUBLE_CHEEK_RIGHT",
    "UPPER_LIP",
    "LOWER_LIP",
    "CHIN",
    "INNER_CONTOUR", 
    "INNER_CONTOUR_EDGE",
    "OUTER_CONTOUR",
    "OUTER_SHADOW",
]

POINTS_VARIANT_REGIONS = {
    1: [
        "T_ZONE",
        "DOUBLE_CHEEK_LEFT",
        "DOUBLE_CHEEK_RIGHT",
        "UPPER_LIP",
        "LOWER_LIP",
        "CHIN",
    ],
    2: ["INNER_CONTOUR", "OUTER_CONTOUR"],
    3: ["OUTER_CONTOUR", "OUTER_SHADOW"],
}

CUSTOM_POINT_PATTERN = re.compile(r"^(\d+)\s*-\s*(\d+)\s*-\s*([0-9]*\.?[0-9]+)\s*$")

# 468 原始点位之外的派生点，规则：起点 -> 基准点，长度等于起点到基准点的距离。
# 未提供方向点时，自动找“基准点下方最近”的原始点作为方向参考。
EXTRA_LANDMARK_RULES = {
    500: {"anchor": 10, "ref": 151},   # 示例：151 -> 10 的方向，距离等长
    501: {"anchor": 109, "ref": 108},
    502: {"anchor": 338, "ref": 337},
    503: {"anchor": 67, "ref": 69},
    504: {"anchor": 297, "ref": 299},
    505: {"anchor": 103, "ref": 104},
    506: {"anchor": 332, "ref": 333},
    507: {"anchor": 10, "ref": 9},
    508: {"anchor": 109, "ref": 107},
    509: {"anchor": 338, "ref": 336},
}


def _normalize_point_spec(point_spec):
  """将点位定义规范化为便于比较的字符串键。"""
  if isinstance(point_spec, str):
    return point_spec.strip()
  if isinstance(point_spec, (int, np.integer)):
    return str(int(point_spec))
  return str(point_spec)


def _find_nearest_lower_idx(face_landmarks, anchor_idx):
  """查找 anchor_idx 下方最近的关键点（y 更大视为更低）。"""
  if face_landmarks is None or anchor_idx is None:
    return None

  try:
    anchor = face_landmarks[int(anchor_idx)]
  except (IndexError, TypeError, ValueError):
    return None

  best_idx = None
  best_dist_sq = None
  for idx, lm in enumerate(face_landmarks):
    if idx == anchor_idx:
      continue
    dy = lm.y - anchor.y
    if dy <= 0:
      continue  # 只考虑 anchor 下方的点
    dx = lm.x - anchor.x
    dist_sq = dx * dx + dy * dy
    if best_dist_sq is None or dist_sq < best_dist_sq:
      best_dist_sq = dist_sq
      best_idx = idx

  # 若不存在下方点（极端情况），退回到最近点
  if best_idx is None:
    best_idx = min(
        (i for i in range(len(face_landmarks)) if i != anchor_idx),
        key=lambda i: (face_landmarks[i].x - anchor.x) ** 2 +
        (face_landmarks[i].y - anchor.y) ** 2,
        default=None)
  return best_idx


def _mirror_landmark(anchor_lm, ref_lm):
  """沿 ref->anchor 的方向对称生成一个等长的新点。"""
  if anchor_lm is None or ref_lm is None:
    return None
  nlm = landmark_pb2.NormalizedLandmark()
  nlm.x = anchor_lm.x + (anchor_lm.x - ref_lm.x)
  nlm.y = anchor_lm.y + (anchor_lm.y - ref_lm.y)
  nlm.z = anchor_lm.z + (anchor_lm.z - ref_lm.z)
  return nlm


def _compute_virtual_landmark(face_landmarks, virtual_idx, rules=None):
  """依据规则对关键点做镜像计算，生成派生点。"""
  rules = rules or EXTRA_LANDMARK_RULES
  rule = rules.get(virtual_idx)
  if not rule:
    return None

  anchor_idx = rule.get("anchor")
  if anchor_idx is None:
    return None
  try:
    anchor_idx = int(anchor_idx)
  except (TypeError, ValueError):
    return None
  if anchor_idx < 0 or anchor_idx >= len(face_landmarks):
    return None

  ref_idx = rule.get("ref")
  if ref_idx is not None:
    try:
      ref_idx = int(ref_idx)
    except (TypeError, ValueError):
      ref_idx = None
  if ref_idx is None or ref_idx < 0 or ref_idx >= len(face_landmarks):
    ref_idx = _find_nearest_lower_idx(face_landmarks, anchor_idx)

  if ref_idx is None or ref_idx == anchor_idx:
    return None

  anchor_lm = face_landmarks[anchor_idx]
  ref_lm = face_landmarks[ref_idx]
  return _mirror_landmark(anchor_lm, ref_lm)


def build_virtual_landmarks(face_landmarks, rules=None):
  """批量计算配置好的所有虚拟关键点。"""
  virtual = {}
  if face_landmarks is None:
    return virtual

  for vid in (rules or EXTRA_LANDMARK_RULES):
    lm = _compute_virtual_landmark(face_landmarks, vid, rules)
    if lm is not None:
      virtual[vid] = lm
  return virtual


def _parse_pair_spec(pair_spec):
  """从成对定义中解析起点与终点的描述。"""
  if isinstance(pair_spec, (list, tuple)) and len(pair_spec) >= 2:
    return pair_spec[0], pair_spec[1]

  if isinstance(pair_spec, str):
    separators = ("->", "|", ",", "-")
    for sep in separators:
      if sep in pair_spec:
        parts = [p.strip() for p in pair_spec.split(sep) if p.strip()]
        if sep == "-" and len(parts) != 2:
          continue
        if len(parts) >= 2:
          return parts[0], parts[1]
  return None, None


def _parse_direction(val):
  """将方向提示映射成 -1/0/1，控制垂直偏移方向。"""
  if isinstance(val, str):
    key = val.strip().lower()
    if key in ("left", "inner", "inside", "ccw", "counterclockwise", "-", "negative", "in"):
      return -1.0
    if key in ("right", "outer", "outside", "cw", "clockwise", "+", "positive", "out"):
      return 1.0
  try:
    num = float(val)
    if num < 0:
      return -1.0
    if num == 0:
      return 0.0
    return 1.0
  except (TypeError, ValueError):
    return 1.0


def _build_special_lookup(special_rules):
  """构建特殊规则查询表：(起点,终点) -> {'curvature':..., 'direction':...}。"""
  lookup = {}
  for rule in special_rules:
    if not isinstance(rule, (list, tuple)):
      continue

    start_spec = end_spec = None
    curvature = None
    direction = 1.0

    if len(rule) >= 4:
      start_spec, end_spec, curvature, direction = rule[0], rule[1], rule[2], rule[3]
    elif len(rule) == 3:
      pair_spec, curvature, direction = rule
      start_spec, end_spec = _parse_pair_spec(pair_spec)
    else:
      continue

    if start_spec is None or end_spec is None:
      continue

    try:
      curvature_val = float(curvature)
    except (TypeError, ValueError):
      continue

    lookup[(_normalize_point_spec(start_spec), _normalize_point_spec(end_spec))] = {
        "curvature": curvature_val,
        "direction": _parse_direction(direction)
    }
  return lookup


def draw_curved_segment(image, start_pt, end_pt, curvature, direction, color, thickness):
  """在两点间绘制可调弯曲度的二次贝塞尔弧线。"""
  curve_pts = sample_curved_segment(start_pt, end_pt, curvature, direction)
  if not curve_pts:
    cv2.line(image, tuple(start_pt), tuple(end_pt), color, thickness, lineType=cv2.LINE_AA)
    return

  cv2.polylines(
      image,
      [np.array(curve_pts, dtype=np.int32)],
      False,
      color,
      thickness,
      lineType=cv2.LINE_AA)


def sample_curved_segment(start_pt, end_pt, curvature, direction):
  """返回二次贝塞尔弧线的离散整数采样点。"""
  start = np.array(start_pt, dtype=np.float32)
  end = np.array(end_pt, dtype=np.float32)
  vec = end - start
  dist = float(np.linalg.norm(vec))

  if dist < 1e-3 or abs(curvature) < 1e-4 or abs(direction) < 1e-4:
    return [list(map(int, start_pt)), list(map(int, end_pt))]

  perp = np.array([-vec[1], vec[0]], dtype=np.float32)
  norm = np.linalg.norm(perp)
  if norm == 0:
    return [list(map(int, start_pt)), list(map(int, end_pt))]

  perp /= norm
  ctrl = (start + end) * 0.5 + perp * (dist * curvature) * np.sign(direction)
  steps = max(10, int(dist / 6))
  ts = np.linspace(0.0, 1.0, steps)
  curve_pts = []
  for t in ts:
    pt = ((1 - t) ** 2) * start + 2 * (1 - t) * t * ctrl + (t ** 2) * end
    curve_pts.append([int(round(pt[0])), int(round(pt[1]))])

  return curve_pts


def resolve_landmark_point(face_landmarks, point_spec, virtual_landmarks=None):
  """解析点位描述，支持原始索引或'31-111-0.3'这类插值格式。"""
  if point_spec is None or face_landmarks is None:
    return None

  if isinstance(point_spec, (int, np.integer)):
    idx = int(point_spec)
    if 0 <= idx < len(face_landmarks):
      return face_landmarks[idx]
    if virtual_landmarks and idx in virtual_landmarks:
      return virtual_landmarks[idx]
    return _compute_virtual_landmark(face_landmarks, idx)

  if isinstance(point_spec, str):
    text = point_spec.strip()
    if not text:
      return None

    match = CUSTOM_POINT_PATTERN.match(text)
    if match:
      a_idx, b_idx, ratio_str = match.groups()
      try:
        a_idx = int(a_idx)
        b_idx = int(b_idx)
      except ValueError:
        return None
      ratio = max(0.0, min(1.0, float(ratio_str)))
      a = resolve_landmark_point(face_landmarks, a_idx, virtual_landmarks)
      b = resolve_landmark_point(face_landmarks, b_idx, virtual_landmarks)
      if a is None or b is None:
        return None
      interp = landmark_pb2.NormalizedLandmark()
      interp.x = a.x + (b.x - a.x) * ratio
      interp.y = a.y + (b.y - a.y) * ratio
      interp.z = a.z + (b.z - a.z) * ratio
      return interp

    try:
      idx = int(text)
    except ValueError:
      return None
    if 0 <= idx < len(face_landmarks):
      return face_landmarks[idx]
    if virtual_landmarks and idx in virtual_landmarks:
      return virtual_landmarks[idx]
    return _compute_virtual_landmark(face_landmarks, idx)

  return None


def resolve_pixel_point(face_landmarks, point_spec, w, h, virtual_landmarks=None):
  """将点位描述转换为像素坐标，支持插值点格式。"""
  lm = resolve_landmark_point(face_landmarks, point_spec, virtual_landmarks)
  if lm is None:
    return None
  return (int(lm.x * w), int(lm.y * h))


def draw_dashed_path(image,
                     points,
                     color,
                     thickness,
                     dash_length,
                     gap_length,
                     line_type=cv2.LINE_AA):
  """沿给定点集绘制虚线路径，跨线段保持统一的虚线节奏。"""
  if image is None or points is None or len(points) < 2:
    return

  dash_length = max(1, int(dash_length))
  gap_length = max(1, int(gap_length))

  pts = [tuple(map(int, p)) for p in points]
  dash_on = True
  remaining = dash_length
  cur = pts[0]

  for idx in range(len(pts) - 1):
    start = cur
    end = pts[idx + 1]
    x1, y1 = start
    x2, y2 = end
    seg_len = math.hypot(x2 - x1, y2 - y1)
    if seg_len == 0:
      cur = end
      continue

    dx = (x2 - x1) / seg_len
    dy = (y2 - y1) / seg_len
    traveled = 0.0

    while traveled < seg_len:
      run = min(remaining, seg_len - traveled)
      next_pt = (
          int(round(x1 + dx * (traveled + run))),
          int(round(y1 + dy * (traveled + run))),
      )
      if dash_on:
        cv2.line(
            image,
            (int(round(x1 + dx * traveled)),
             int(round(y1 + dy * traveled))),
            next_pt,
            color,
            thickness,
            lineType=line_type)

      traveled += run
      remaining -= run
      if remaining <= 0:
        dash_on = not dash_on
        remaining = dash_length if dash_on else gap_length

    cur = end


def draw_gradient_double_arrow(image,
                               face_landmarks,
                               start_spec,
                               end_spec,
                               anchor_spec=None,
                               anchor_color=None,
                               virtual_landmarks=None,
                               start_color=GRADIENT_ARROW_START_COLOR,
                               end_color=GRADIENT_ARROW_END_COLOR,
                               thickness=None,
                               extend_ratio=GRADIENT_ARROW_EXT_RATIO,
                               tip_length=GRADIENT_ARROW_TIP_LENGTH):
  """从锚点向两端绘制渐变双箭头，颜色由锚点向外过渡。"""
  if image is None or face_landmarks is None:
    return

  h, w, _ = image.shape
  pt_a = resolve_pixel_point(face_landmarks, start_spec, w, h, virtual_landmarks)
  pt_b = resolve_pixel_point(face_landmarks, end_spec, w, h, virtual_landmarks)
  anchor_pt = resolve_pixel_point(face_landmarks,
                                  anchor_spec if anchor_spec is not None else start_spec,
                                  w,
                                  h,
                                  virtual_landmarks)
  if anchor_pt is None or pt_a is None or pt_b is None:
    return

  max_dim = max(h, w)
  if thickness is None:
    thickness_px = max(
        GRADIENT_ARROW_THICKNESS_MIN,
        int(max_dim / GRADIENT_ARROW_THICKNESS_DIVISOR))
  else:
    thickness_px = max(1, int(thickness))

  anchor_c = np.array(anchor_color if anchor_color is not None else start_color,
                      dtype=np.float32)
  end_c = np.array(end_color, dtype=np.float32)

  def _draw_one_leg(target_pt):
    """绘制从锚点到单个目标点的渐变箭头。"""
    anchor = np.array(anchor_pt, dtype=np.float32)
    target = np.array(target_pt, dtype=np.float32)
    vec = target - anchor
    dist = float(np.linalg.norm(vec))
    if dist < 1.0:
      return
    dir_vec = vec / dist
    steps = max(10, int(dist / 5))
    for i in range(steps):
      t0 = i / steps
      t1 = (i + 1) / steps
      seg_start = anchor + vec * t0
      seg_end = anchor + vec * t1
      mix = (t0 + t1) * 0.5
      color_vec = anchor_c * (1.0 - mix) + end_c * mix
      color = tuple(int(round(c)) for c in np.clip(color_vec, 0, 255))
      cv2.line(
          image,
          tuple(np.round(seg_start).astype(int)),
          tuple(np.round(seg_end).astype(int)),
          color,
          thickness_px,
          lineType=cv2.LINE_AA)

    extend_len = max(dist * extend_ratio, thickness_px * 4.0)
    arrow_start = target - dir_vec * min(dist * 0.2, thickness_px * 3.0)
    arrow_end = target + dir_vec * extend_len
    cv2.arrowedLine(
        image,
        tuple(np.round(arrow_start).astype(int)),
        tuple(np.round(arrow_end).astype(int)),
        tuple(int(c) for c in end_color),
        thickness_px,
        line_type=cv2.LINE_AA,
        tipLength=tip_length)

  _draw_one_leg(pt_a)
  _draw_one_leg(pt_b)


def draw_gradient_curved_double_arrow_line(image,
                                           start_pt,
                                           end_pt,
                                           curvature,
                                           direction,
                                           start_color=GRADIENT_ARROW_START_COLOR,
                                           end_color=GRADIENT_ARROW_END_COLOR,
                                           thickness=1,
                                           extend_ratio=GRADIENT_ARROW_EXT_RATIO,
                                           tip_length=GRADIENT_ARROW_TIP_LENGTH,
                                           show_start_arrow=True,
                                           show_end_arrow=True):
  """在两点间绘制渐变色曲线双箭头，可按需隐藏任一端箭头。"""
  if image is None or start_pt is None or end_pt is None:
    return

  curve_pts = sample_curved_segment(start_pt, end_pt, curvature, direction)
  if len(curve_pts) < 2:
    curve_pts = [start_pt, end_pt]

  pts = [np.array(p, dtype=np.float32) for p in curve_pts]
  seg_lens = []
  total_len = 0.0
  for i in range(len(pts) - 1):
    l = float(np.linalg.norm(pts[i + 1] - pts[i]))
    seg_lens.append(l)
    total_len += l

  start_c = np.array(start_color, dtype=np.float32)
  end_c = np.array(end_color, dtype=np.float32)
  thickness_px = max(1, int(thickness))

  if total_len < 1e-3:
    if show_start_arrow:
      cv2.arrowedLine(
          image,
          tuple(np.round(pts[0]).astype(int)),
          tuple(np.round(pts[-1]).astype(int)),
          tuple(int(c) for c in start_color),
          thickness_px,
          line_type=cv2.LINE_AA,
          tipLength=tip_length)
    if show_end_arrow:
      cv2.arrowedLine(
          image,
          tuple(np.round(pts[-1]).astype(int)),
          tuple(np.round(pts[0]).astype(int)),
          tuple(int(c) for c in end_color),
          thickness_px,
          line_type=cv2.LINE_AA,
          tipLength=tip_length)
    return

  acc = 0.0
  for i, seg_len in enumerate(seg_lens):
    if seg_len <= 0:
      continue
    p0 = pts[i]
    p1 = pts[i + 1]
    mid_t = (acc + seg_len * 0.5) / total_len
    color_vec = start_c * (1.0 - mid_t) + end_c * mid_t
    color = tuple(int(round(c)) for c in np.clip(color_vec, 0, 255))
    cv2.line(
        image,
        tuple(np.round(p0).astype(int)),
        tuple(np.round(p1).astype(int)),
        color,
        thickness_px,
        lineType=cv2.LINE_AA)
    acc += seg_len

  arrow_len = max(int(total_len * extend_ratio), thickness_px * 4)

  def _draw_tip(anchor, direction_vec, color):
    norm = float(np.linalg.norm(direction_vec))
    if norm < 1e-3 or arrow_len <= 0:
      return
    unit = direction_vec / norm
    tail = anchor + unit * arrow_len
    cv2.arrowedLine(
        image,
        tuple(np.round(tail).astype(int)),
        tuple(np.round(anchor).astype(int)),
        tuple(int(c) for c in color),
        thickness_px,
        line_type=cv2.LINE_AA,
        tipLength=tip_length)

  if show_start_arrow:
    _draw_tip(pts[0], pts[1] - pts[0], start_c)
  if show_end_arrow:
    _draw_tip(pts[-1], pts[-2] - pts[-1], end_c)


def draw_corner_arc(image, center, pt_a, pt_b, radius, color, thickness):
  """在 pt_a-center-pt_b 形成的夹角处绘制小弧线标记。"""
  if image is None or center is None or pt_a is None or pt_b is None:
    return
  if radius is None or radius <= 0 or thickness is None or thickness <= 0:
    return

  c = np.array(center, dtype=np.float32)
  a_vec = np.array(pt_a, dtype=np.float32) - c
  b_vec = np.array(pt_b, dtype=np.float32) - c
  if np.linalg.norm(a_vec) < 1e-3 or np.linalg.norm(b_vec) < 1e-3:
    return

  ang_a = math.atan2(a_vec[1], a_vec[0])
  ang_b = math.atan2(b_vec[1], b_vec[0])
  sweep = ang_b - ang_a
  while sweep <= -math.pi:
    sweep += 2 * math.pi
  while sweep > math.pi:
    sweep -= 2 * math.pi

  steps = max(6, int(abs(sweep) / (math.pi / 36)))  # ~5° per segment
  angles = np.linspace(ang_a, ang_a + sweep, num=steps)
  arc_pts = []
  for ang in angles:
    arc_pts.append((
        int(round(c[0] + radius * math.cos(ang))),
        int(round(c[1] + radius * math.sin(ang))),
    ))

  if len(arc_pts) >= 2:
    cv2.polylines(
        image,
        [np.array(arc_pts, dtype=np.int32)],
        False,
        color,
        thickness,
        lineType=cv2.LINE_AA)


def draw_region_polygon(annotated_image,
                        face_landmarks,
                        region_indices,
                        special_rules,
                        color,
                        fill_color,
                        fill_alpha,
                        line_thickness,
                        dash_length,
                        gap_length,
                        virtual_landmarks=None):
  """按点位描述绘制闭合区域，可应用弧线规则，并返回实际路径。"""
  if annotated_image is None or face_landmarks is None or not region_indices:
    return []

  h, w, _ = annotated_image.shape
  special_lookup = _build_special_lookup(special_rules or [])

  points = []
  specs = []
  for spec in region_indices:
    pt = resolve_pixel_point(face_landmarks, spec, w, h, virtual_landmarks)
    if pt is not None:
      points.append(pt)
      specs.append(_normalize_point_spec(spec))

  if len(points) >= 2 and points[0] == points[-1]:
    points = points[:-1]
    specs = specs[:-1]

  n = len(points)
  if n < 2:
    return []

  fill_path = []
  for i in range(n):
    start = points[i]
    end = points[(i + 1) % n]

    special = None
    invert_dir = False
    if special_lookup:
      key = (specs[i], specs[(i + 1) % n])
      special = special_lookup.get(key)
      if special is None:
        rev_key = (key[1], key[0])
        special = special_lookup.get(rev_key)
        invert_dir = special is not None

    if special is not None:
      dir_sign = -special["direction"] if invert_dir else special["direction"]
      curve_pts = sample_curved_segment(
          start,
          end,
          curvature=special["curvature"],
          direction=dir_sign)
      if curve_pts:
        fill_path.extend(curve_pts[:-1])
        draw_dashed_path(
            annotated_image,
            curve_pts,
            color=color,
            thickness=line_thickness,
            dash_length=dash_length,
            gap_length=gap_length)
        continue

    fill_path.append(start)
    draw_dashed_path(
        annotated_image,
        [start, end],
        color=color,
        thickness=line_thickness,
        dash_length=dash_length,
        gap_length=gap_length)

  fill_path.append(points[0])
  if len(fill_path) >= 3:
    overlay = annotated_image.copy()
    pts_arr = np.array(fill_path, dtype=np.int32).reshape(-1, 1, 2)
    cv2.fillPoly(overlay, [pts_arr], fill_color)
    cv2.addWeighted(overlay, fill_alpha, annotated_image, 1 - fill_alpha, 0, annotated_image)
  return fill_path


def calculate_region_label_position(polygon,
                                    text_size,
                                    image_size,
                                    side="right",
                                    gap=16,
                                    margin=12):
  """计算区域外侧标签左上角，并将完整文字限制在原画布内。"""
  if not polygon:
    return (int(margin), int(margin))

  image_w, image_h = map(int, image_size)
  text_w, text_h = map(int, text_size)
  xs = [int(point[0]) for point in polygon]
  ys = [int(point[1]) for point in polygon]
  min_x, max_x = min(xs), max(xs)
  min_y, max_y = min(ys), max(ys)
  center_x = (min_x + max_x) // 2
  center_y = (min_y + max_y) // 2

  side_key = str(side).strip().lower()
  if side_key == "left":
    x = min_x - int(gap) - text_w
    y = center_y - text_h // 2
  elif side_key == "top":
    x = center_x - text_w // 2
    y = min_y - int(gap) - text_h
  elif side_key == "bottom":
    x = center_x - text_w // 2
    y = max_y + int(gap)
  else:
    x = max_x + int(gap)
    y = center_y - text_h // 2

  max_x_pos = max(int(margin), image_w - text_w - int(margin))
  max_y_pos = max(int(margin), image_h - text_h - int(margin))
  x = min(max(int(margin), int(x)), max_x_pos)
  y = min(max(int(margin), int(y)), max_y_pos)
  return (x, y)


def _load_seven_region_font(font_size):
  """加载项目运行环境中的中文字体。"""
  if ImageFont is None:
    raise RuntimeError("绘制七区域中文标签需要 Pillow，请先安装 Pillow。")

  for font_path in SEVEN_REGION_FONT_CANDIDATES:
    if os.path.exists(font_path):
      return ImageFont.truetype(font_path, size=max(12, int(font_size)))
  raise RuntimeError(
      "未找到可用中文字体，请在 SEVEN_REGION_FONT_CANDIDATES 中配置字体路径。")


def _resolve_region_polygon(face_landmarks,
                            point_specs,
                            image_width,
                            image_height,
                            virtual_landmarks):
  """将一个区域的点位配置解析成闭合像素多边形。"""
  points = []
  for point_spec in point_specs:
    point = resolve_pixel_point(
        face_landmarks,
        point_spec,
        image_width,
        image_height,
        virtual_landmarks)
    if point is not None:
      points.append(point)

  if len(points) >= 2 and points[0] == points[-1]:
    points.pop()
  return points


def _build_curved_region_path(face_landmarks,
                              point_specs,
                              curve_rules,
                              image_width,
                              image_height,
                              virtual_landmarks):
  """按逐段曲率配置构建闭合区域路径，未配置的边保持直线。"""
  points = []
  specs = []
  for point_spec in point_specs:
    point = resolve_pixel_point(
        face_landmarks,
        point_spec,
        image_width,
        image_height,
        virtual_landmarks)
    if point is not None:
      points.append(point)
      specs.append(_normalize_point_spec(point_spec))

  if len(points) >= 2 and points[0] == points[-1]:
    points.pop()
    specs.pop()
  if len(points) < 2:
    return points

  special_lookup = _build_special_lookup(curve_rules or [])
  path = []
  for index, start in enumerate(points):
    end_index = (index + 1) % len(points)
    end = points[end_index]
    key = (specs[index], specs[end_index])
    special = special_lookup.get(key)
    invert_direction = False
    if special is None:
      special = special_lookup.get((key[1], key[0]))
      invert_direction = special is not None

    if special is None:
      segment = [start, end]
    else:
      direction = special["direction"]
      if invert_direction:
        direction = -direction
      segment = sample_curved_segment(
          start,
          end,
          curvature=special["curvature"],
          direction=direction)
    path.extend(segment[:-1])

  if path:
    path.append(path[0])
  return path


def draw_seven_regions_image(rgb_image,
                             detection_result,
                             region_configs=SEVEN_REGION_CONFIGS):
  """绘制七个彩色闭合区域及其中文外侧标签，返回 BGR 图像。"""
  bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  image_h, image_w = bgr_image.shape[:2]
  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)
  dash_length, gap_length = _calculate_seven_region_dash_pattern(
      image_w, image_h)
  resolved_regions = []

  for config in region_configs:
    polygon = _build_curved_region_path(
        face_landmarks,
        config.get("indices", []),
        config.get("curves", []),
        image_w,
        image_h,
        virtual_landmarks)
    if len(polygon) < 3:
      continue

    color = tuple(int(channel) for channel in config.get("color", (255, 255, 255)))
    fill_alpha = max(0.0, min(1.0, float(config.get("fill_alpha", 0.25))))
    polygon_array = np.array(polygon, dtype=np.int32).reshape(-1, 1, 2)
    overlay = bgr_image.copy()
    cv2.fillPoly(overlay, [polygon_array], color, lineType=cv2.LINE_AA)
    cv2.addWeighted(
        overlay,
        fill_alpha,
        bgr_image,
        1.0 - fill_alpha,
        0,
        bgr_image)
    draw_dashed_path(
        bgr_image,
        polygon,
        color,
        thickness=2,
        dash_length=dash_length,
        gap_length=gap_length,
        line_type=cv2.LINE_8)
    resolved_regions.append((config, polygon, color))

  if not resolved_regions:
    return bgr_image

  font_size = max(20, int(max(image_h, image_w) / 52))
  font = _load_seven_region_font(font_size)
  label_image = Image.fromarray(cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB))
  draw = ImageDraw.Draw(label_image)
  label_gap = max(12, int(max(image_h, image_w) / 85))
  label_margin = max(10, int(max(image_h, image_w) / 150))
  stroke_width = max(1, font_size // 14)

  for config, polygon, color in resolved_regions:
    label = str(config.get("name", "")).strip()
    if not label:
      continue
    bbox = draw.textbbox((0, 0), label, font=font, stroke_width=stroke_width)
    text_size = (bbox[2] - bbox[0], bbox[3] - bbox[1])
    label_pos = calculate_region_label_position(
        polygon,
        text_size,
        (image_w, image_h),
        side=config.get("label_side", "right"),
        gap=label_gap,
        margin=label_margin)
    offset_x, offset_y = config.get("label_offset", (0, 0))
    max_label_x = max(label_margin, image_w - text_size[0] - label_margin)
    max_label_y = max(label_margin, image_h - text_size[1] - label_margin)
    label_x = min(max(label_margin, label_pos[0] + int(offset_x)), max_label_x)
    label_y = min(max(label_margin, label_pos[1] + int(offset_y)), max_label_y)
    rgb_color = (color[2], color[1], color[0])
    draw.text(
        (label_x, label_y),
        label,
        font=font,
        fill=rgb_color,
        stroke_width=stroke_width,
        stroke_fill=(248, 248, 248))

  return cv2.cvtColor(np.asarray(label_image), cv2.COLOR_RGB2BGR)


def save_seven_regions_image(rgb_image,
                             detection_result,
                             save_path=SEVEN_REGIONS_IMAGE_PATH,
                             region_configs=SEVEN_REGION_CONFIGS):
  """绘制并保存独立七区域效果图。"""
  seven_regions_image = draw_seven_regions_image(
      rgb_image,
      detection_result,
      region_configs=region_configs)
  if not cv2.imwrite(save_path, seven_regions_image):
    raise RuntimeError(f"七区域效果图写入失败: {save_path}")
  return save_path


def fill_between_paths(annotated_image, path_a, path_b, fill_color, fill_alpha):
  """填充两个闭合路径之间的环形区域（外减内）。"""
  if (annotated_image is None or not path_a or not path_b or
      fill_alpha is None or fill_alpha <= 0):
    return

  def _contour_area(path):
    """计算单个路径的轮廓面积，返回绝对值。"""
    if not path:
      return 0.0
    cnt = np.array(path, dtype=np.float32).reshape(-1, 1, 2)
    return abs(cv2.contourArea(cnt))

  area_a = _contour_area(path_a)
  area_b = _contour_area(path_b)
  outer = path_a
  inner = path_b
  if area_b > area_a:
    outer, inner = inner, outer

  overlay = annotated_image.copy()
  outer_pts = np.array(outer, dtype=np.int32).reshape(-1, 1, 2)
  inner_pts = np.array(inner, dtype=np.int32).reshape(-1, 1, 2)
  cv2.fillPoly(overlay, [outer_pts], fill_color)

  mask = np.zeros(annotated_image.shape[:2], dtype=np.uint8)
  cv2.fillPoly(mask, [outer_pts], 255)
  cv2.fillPoly(mask, [inner_pts], 0)

  blended = cv2.addWeighted(overlay, fill_alpha, annotated_image, 1 - fill_alpha, 0)
  annotated_image[mask == 255] = blended[mask == 255]


def crop_face_region(rgb_image, padding_ratio=0.25, top_extra_ratio=0.2, min_crop_size=256):
  """裁剪人脸区域并添加可选留白，使输出构图更规整。"""
  if rgb_image.size == 0:
    return rgb_image

  h, w, _ = rgb_image.shape
  with mp.solutions.face_detection.FaceDetection(
      model_selection=1,
      min_detection_confidence=0.4) as detector:
    results = detector.process(rgb_image)

  if not results or not results.detections:
    return rgb_image

  bbox = results.detections[0].location_data.relative_bounding_box
  x_min = max(0.0, bbox.xmin)
  y_min = max(0.0, bbox.ymin)
  x_max = min(1.0, x_min + bbox.width)
  y_max = min(1.0, y_min + bbox.height)

  x_min_px = int(x_min * w)
  y_min_px = int(y_min * h)
  x_max_px = int(x_max * w)
  y_max_px = int(y_max * h)

  if x_max_px <= x_min_px or y_max_px <= y_min_px:
    return rgb_image

  pad_x = int((x_max_px - x_min_px) * padding_ratio)
  pad_y = int((y_max_px - y_min_px) * padding_ratio)
  x_min_px = max(0, x_min_px - pad_x)
  y_min_px = max(0, y_min_px - pad_y)
  x_max_px = min(w, x_max_px + pad_x)
  y_max_px = min(h, y_max_px + pad_y)

  if top_extra_ratio > 0:
    extra_top = int((y_max_px - y_min_px) * top_extra_ratio)
    if extra_top > 0:
      y_min_px = max(0, y_min_px - extra_top)

  def _ensure_min(cur_min, cur_max, limit, max_bound):
    """确保裁剪区域达到最小尺寸，不足时按需扩展。"""
    span = cur_max - cur_min
    if span >= limit:
      return cur_min, cur_max
    deficit = limit - span
    extend = deficit // 2 + (deficit % 2)
    cur_min = max(0, cur_min - extend)
    cur_max = min(max_bound, cur_max + extend)
    return cur_min, cur_max

  x_min_px, x_max_px = _ensure_min(x_min_px, x_max_px, min_crop_size, w)
  y_min_px, y_max_px = _ensure_min(y_min_px, y_max_px, min_crop_size, h)

  crop = rgb_image[y_min_px:y_max_px, x_min_px:x_max_px]
  return crop if crop.size else rgb_image


def load_image_rgb_upright(image_path: str,
                           do_crop: bool = False,
                           padding_ratio: float = 0.25,
                           top_extra_ratio: float = 0.2,
                           min_crop_size: int = 256):
  """加载 RGB 图像并修正 EXIF 旋转，可选自动裁脸保持构图紧凑。"""
  if Image is not None and ImageOps is not None:
    with Image.open(image_path) as img:
      img = ImageOps.exif_transpose(img)
      rgb_image = np.array(img.convert("RGB"))
  else:
    mp_image_raw = mp.Image.create_from_file(image_path)
    rgb_image = mp_image_raw.numpy_view().copy()

  if do_crop:
    rgb_image = crop_face_region(
        rgb_image,
        padding_ratio=padding_ratio,
        top_extra_ratio=top_extra_ratio,
        min_crop_size=min_crop_size)
  mp_image = mp.Image(
      image_format=mp.ImageFormat.SRGB,
      data=np.ascontiguousarray(rgb_image))
  return rgb_image, mp_image


def draw_landmarks_on_image(rgb_image, detection_result, regions=None):
  """按配置绘制面部区域（含 T 区与闭合区域，支持弧线规则）。"""
  annotated_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
  if not detection_result.face_landmarks:
    return annotated_image

  regions_to_draw = REGIONS_TO_DRAW if regions is None else regions
  if isinstance(regions_to_draw, (str, bytes)):
    regions_to_draw = [regions_to_draw]

  line_scale = max(1, int(max(annotated_image.shape[:2]) / 4000))
  line_thickness = line_scale
  dash_length = max(6, line_scale * 12)
  gap_length = max(4, line_scale * 8)
  default_color = (235, 235, 235)  # 淡白色虚线
  default_fill_color = (255, 255, 255)
  default_fill_alpha = 0.25
  ring_fill_color = INNER_OUTER_RING_FILL_COLOR
  ring_fill_alpha = INNER_OUTER_RING_FILL_ALPHA
  outer_ring_fill_color = OUTER_SHADOW_RING_FILL_COLOR
  outer_ring_fill_alpha = OUTER_SHADOW_RING_FILL_ALPHA

  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)
  regions_set = set(regions_to_draw)
  inner_contour_path = []
  outer_contour_path = []
  outer_shadow_path = []

  for region_name in regions_to_draw:
    config = REGION_CONFIGS.get(region_name)
    if not config:
      continue

    path = draw_region_polygon(
        annotated_image,
        face_landmarks,
        config.get("indices", []),
        config.get("special", []),
        color=config.get("color", default_color),
        fill_color=config.get("fill_color", default_fill_color),
        fill_alpha=config.get("fill_alpha", default_fill_alpha),
        line_thickness=line_thickness,
        dash_length=config.get("dash_length", dash_length),
        gap_length=config.get("gap_length", gap_length),
        virtual_landmarks=virtual_landmarks)

    if region_name == "INNER_CONTOUR":
      inner_contour_path = path
    elif region_name == "OUTER_CONTOUR":
      outer_contour_path = path
    elif region_name == "OUTER_SHADOW":
      outer_shadow_path = path

  if (inner_contour_path and outer_contour_path and
      {"INNER_CONTOUR", "OUTER_CONTOUR"}.issubset(regions_set)):
    fill_between_paths(
        annotated_image,
        outer_contour_path,
        inner_contour_path,
        fill_color=ring_fill_color,
        fill_alpha=ring_fill_alpha)

  if (outer_shadow_path and outer_contour_path and
      {"OUTER_SHADOW", "OUTER_CONTOUR"}.issubset(regions_set)):
    fill_between_paths(
        annotated_image,
        outer_shadow_path,
        outer_contour_path,
        fill_color=outer_ring_fill_color,
        fill_alpha=outer_ring_fill_alpha)

  return annotated_image


def draw_angle_compare_image(rgb_image, detection_result, angle_indices=ANGLE_INDICES_DEFAULT):
  """生成用于角度比对的粗白色虚线路径图。"""
  bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  h, w, _ = bgr_image.shape
  face_landmarks = detection_result.face_landmarks[0]
  angle_points = []
  for spec in angle_indices:
    pt = resolve_pixel_point(face_landmarks, spec, w, h)
    if pt is not None:
      angle_points.append(pt)

  if len(angle_points) < 3:
    return bgr_image

  base = max(h, w)
  line_thickness = max(ANGLE_LINE_MIN_THICKNESS, int(base / ANGLE_LINE_BASE_DIVISOR))
  dash_length = max(ANGLE_DASH_MIN, line_thickness * ANGLE_DASH_MULT)
  gap_length = max(ANGLE_GAP_MIN, line_thickness * ANGLE_GAP_MULT)

  draw_dashed_path(
      bgr_image,
      angle_points,
      color=ANGLE_LINE_COLOR,
      thickness=line_thickness,
      dash_length=dash_length,
      gap_length=gap_length)

  corner_pt = angle_points[1]
  dot_radius = max(line_thickness * ANGLE_DOT_RADIUS_MULT,
                   line_thickness + ANGLE_DOT_RADIUS_MIN_EXTRA)
  cv2.circle(
      bgr_image,
      corner_pt,
      dot_radius,
      ANGLE_LINE_COLOR,
      thickness=-1,
      lineType=cv2.LINE_AA)

  arc_radius = max(line_thickness * ANGLE_ARC_RADIUS_MULT,
                   dot_radius + ANGLE_ARC_RADIUS_EXTRA)
  arc_radius = min(arc_radius, int(base * ANGLE_ARC_RADIUS_CLAMP_RATIO))  # clamp to keep arc subtle on large images
  draw_corner_arc(
      bgr_image,
      corner_pt,
      angle_points[0],
      angle_points[2],
      arc_radius,
      ANGLE_LINE_COLOR,
      max(ANGLE_ARC_THICKNESS_MIN, line_thickness + ANGLE_ARC_THICKNESS_OFFSET))

  return bgr_image


def create_face_landmarker():
  """创建并返回 MediaPipe 人脸关键点检测器。"""
  base_options = python.BaseOptions(model_asset_path="shuziren/face_landmarker.task")
  options = vision.FaceLandmarkerOptions(
      base_options=base_options,
      output_face_blendshapes=True,
      output_facial_transformation_matrixes=True,
      num_faces=1)
  return vision.FaceLandmarker.create_from_options(options)


def build_crossfade_frames(start_rgb, end_rgb, steps=10, hold_end=0):
  """生成从起始帧到结束帧的渐变过渡序列。"""
  if not isinstance(start_rgb, np.ndarray) or not isinstance(end_rgb, np.ndarray):
    return []
  if start_rgb.shape != end_rgb.shape:
    return []

  steps = max(2, int(steps))
  alphas = np.linspace(0.0, 1.0, steps)
  frames = []
  for a in alphas:
    blended = ((1.0 - a) * start_rgb + a * end_rgb).clip(0, 255).astype(np.uint8)
    frames.append(blended)
  for _ in range(max(0, int(hold_end))):
    frames.append(end_rgb.copy())
  return frames


def append_crossfade_sequence(frames, start_rgb, end_rgb, steps, hold_end=0):
  """在现有帧列表后追加淡入淡出序列，自动去重首帧。"""
  seq = build_crossfade_frames(start_rgb, end_rgb, steps=steps, hold_end=hold_end)
  if not seq:
    return
  if frames:
    frames.extend(seq[1:])  # skip duplicate start frame
  else:
    frames.extend(seq)


def save_animated_webp(frames_rgb, save_path, duration_ms=600):
  """将 RGB 帧序列保存为 WebP 动图。"""
  if Image is None:
    print("Pillow 未安装，跳过 WebP 动图输出。")
    return
  valid_frames = [Image.fromarray(f) for f in frames_rgb if isinstance(f, np.ndarray) and f.size > 0]
  if len(valid_frames) < 2:
    print("可用帧不足，跳过 WebP 动图输出。")
    return
  valid_frames[0].save(
      save_path,
      format="WEBP",
      save_all=True,
      append_images=valid_frames[1:],
      duration=duration_ms,
      loop=0,
      optimize=True)
  print(f"动图已保存到: {save_path}")

def draw_seven_line_image(rgb_image,
                          detection_result,
                          rules=SEVEN_LINE_CURVED_DOUBLE_ARROWS,
                          anchor_points=SEVEN_LINE_ANCHOR_POINTS,
                          base_bgr_image=None):
  """绘制七线图。"""
  if base_bgr_image is not None:
    bgr_image = base_bgr_image.copy()
  else:
    bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  h, w, _ = bgr_image.shape
  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)
  line_thickness = max(
      GRADIENT_ARROW_THICKNESS_MIN,
      int(max(h, w) / GRADIENT_ARROW_THICKNESS_DIVISOR))

  for rule in rules:
    if not isinstance(rule, (list, tuple)) or len(rule) < 3:
      continue
    pair_spec, curvature, direction = rule[0], rule[1], rule[2]
    start_spec, end_spec = _parse_pair_spec(pair_spec)
    if start_spec is None or end_spec is None:
      continue
    try:
      curvature_val = float(curvature)
      direction_val = float(direction)
    except (TypeError, ValueError):
      continue

    start_pt = resolve_pixel_point(
        face_landmarks,
        start_spec,
        w,
        h,
        virtual_landmarks)
    end_pt = resolve_pixel_point(
        face_landmarks,
        end_spec,
        w,
        h,
        virtual_landmarks)
    if start_pt is None or end_pt is None:
      continue

    start_has_arrow = _normalize_point_spec(start_spec) not in anchor_points
    end_has_arrow = _normalize_point_spec(end_spec) not in anchor_points

    draw_gradient_curved_double_arrow_line(
        bgr_image,
        start_pt,
        end_pt,
        curvature=curvature_val,
        direction=direction_val,
        start_color=GRADIENT_ARROW_START_COLOR,
        end_color=GRADIENT_ARROW_END_COLOR,
        thickness=line_thickness,
        extend_ratio=GRADIENT_ARROW_EXT_RATIO,
        tip_length=GRADIENT_ARROW_TIP_LENGTH,
        show_start_arrow=start_has_arrow,
        show_end_arrow=end_has_arrow)

  return bgr_image


def draw_nose_line_image(rgb_image,
                         detection_result,
                         upper_points=None,
                         middle_points=None,
                         lower_points=None,
                         colors=None,
                         alphas=None,
                         close_path=False,
                         base_bgr_image=None):
  """绘制鼻部三段线条图，分上/中/下三组关键点。"""
  if base_bgr_image is not None:
    bgr_image = base_bgr_image
  else:
    bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  h, w, _ = bgr_image.shape
  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)

  max_dim = max(h, w)
  line_scale = max(2, int(max_dim / 4000))
  line_thickness = line_scale
  dash_length = max(6, line_scale * 12)
  gap_length = max(4, line_scale * 8)

  default_color = NOSE_SECTION_COLOR
  section_colors = colors if colors is not None else {
      "upper": default_color,
      "middle": default_color,
      "lower": default_color,
  }
  section_alphas = alphas if alphas is not None else NOSE_SECTION_ALPHAS

  def _normalize_sets(raw_sets):
    """将传入的点集统一为列表的列表结构。"""
    if not raw_sets:
      return []
    if isinstance(raw_sets, (str, bytes)):
      return [[raw_sets]]
    if any(isinstance(item, (list, tuple)) for item in raw_sets):
      return [list(item) if isinstance(item, (list, tuple)) else [item] for item in raw_sets]
    return [list(raw_sets)]

  def _get_alpha(name):
    if isinstance(section_alphas, dict):
      val = section_alphas.get(name, 1.0)
    else:
      val = section_alphas
    try:
      return max(0.0, min(1.0, float(val)))
    except (TypeError, ValueError):
      return 1.0

  def _get_color(name):
    if isinstance(section_colors, dict):
      return section_colors.get(name, default_color)
    return section_colors

  def _build_path(point_specs, special_lookup):
    """根据点位与特殊规则生成折线/曲线路径。"""
    pts = []
    spec_keys = []
    for spec in point_specs or []:
      pt = resolve_pixel_point(face_landmarks, spec, w, h, virtual_landmarks)
      if pt is not None:
        pts.append(pt)
        spec_keys.append(_normalize_point_spec(spec))

    if len(pts) < 2:
      return []

    is_closed = close_path
    if pts[0] == pts[-1]:
      pts = pts[:-1]
      spec_keys = spec_keys[:-1]
      is_closed = True

    n = len(pts)
    if n < 2:
      return []

    seg_count = n if is_closed else n - 1
    path = []

    for i in range(seg_count):
      start = pts[i]
      end = pts[(i + 1) % n]
      key = (spec_keys[i], spec_keys[(i + 1) % n])
      special = special_lookup.get(key) if special_lookup else None
      invert = False
      if special is None and special_lookup:
        rev_key = (key[1], key[0])
        special = special_lookup.get(rev_key)
        invert = special is not None

      if special is not None:
        dir_sign = -special["direction"] if invert else special["direction"]
        seg_pts = sample_curved_segment(
            start,
            end,
            curvature=special["curvature"],
            direction=dir_sign)
      else:
        seg_pts = [start, end]

      seg_pts = [tuple(p) for p in seg_pts or []]
      if not seg_pts:
        continue
      if path and path[-1] == seg_pts[0]:
        path.extend(seg_pts[1:])
      else:
        path.extend(seg_pts)

    return path

  section_defs = [
      ("upper",
       upper_points if upper_points is not None else NOSE_UPPER_POINT_SETS,
       NOSE_UPPER_POINT_SETS_SPECIAL),
      ("middle",
       middle_points if middle_points is not None else NOSE_MIDDLE_POINT_SETS,
       NOSE_MIDDLE_POINT_SETS_SPECIAL),
      ("lower",
       lower_points if lower_points is not None else NOSE_LOWER_POINT_SETS,
       NOSE_LOWER_POINT_SETS_SPECIAL),
  ]

  for name, point_sets, special_rules in section_defs:
    color = _get_color(name)
    alpha = _get_alpha(name)
    if alpha <= 0:
      continue
    special_lookup = _build_special_lookup(special_rules or [])
    for path_specs in _normalize_sets(point_sets):
      path = _build_path(path_specs, special_lookup)
      if len(path) < 2:
        continue
      overlay = bgr_image.copy()
      draw_dashed_path(
          overlay,
          path,
          color=color,
          thickness=line_thickness,
          dash_length=dash_length,
          gap_length=gap_length)
      if alpha >= 1.0:
        bgr_image = overlay
      else:
        bgr_image = cv2.addWeighted(
            overlay,
            alpha,
            bgr_image,
            1.0 - alpha,
            0.0)

  return bgr_image

def draw_circle_line_extra_sides(rgb_image,
                                 detection_result,
                                 left_points=None,
                                 right_points=None,
                                 left_special=None,
                                 right_special=None,
                                 color=(136, 40, 110),
                                 base_bgr_image=None):
  """按左右各一条闭合虚线绘制环形图附加点，不区分内外圈。

  - 点位格式支持索引或“a-b-ratio”插值。
  - special 规则同其他区域，形如 [[start, end], curvature, direction]。
  - 默认读取文件顶部的 CIRCLE_LINE_EXTRA_* 配置。
  """
  if base_bgr_image is not None:
    bgr_image = base_bgr_image
  else:
    bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  h, w, _ = bgr_image.shape
  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)

  max_dim = max(h, w)
  line_scale = max(2, int(max_dim / 4000))
  line_thickness = line_scale
  dash_length = max(6, line_scale * 12)
  gap_length = max(4, line_scale * 8)

  def _draw_side(point_specs, special_rules):
    specs = point_specs or []
    pts = []
    spec_keys = []
    for spec in specs:
      pt = resolve_pixel_point(face_landmarks, spec, w, h, virtual_landmarks)
      if pt is not None:
        pts.append(pt)
        spec_keys.append(_normalize_point_spec(spec))

    if len(pts) < 2:
      return
    if pts[0] != pts[-1]:
      pts.append(pts[0])
      spec_keys.append(spec_keys[0])

    special_lookup = _build_special_lookup(special_rules or [])
    seg_count = len(pts) - 1
    for i in range(seg_count):
      start = pts[i]
      end = pts[i + 1]
      key = (spec_keys[i], spec_keys[i + 1])
      special = special_lookup.get(key)
      invert = False
      if special is None:
        rev_key = (key[1], key[0])
        special = special_lookup.get(rev_key)
        invert = special is not None

      if special is not None:
        dir_sign = special["direction"]
        if invert:
          dir_sign = -dir_sign
        curve_pts = sample_curved_segment(
            start,
            end,
            curvature=special["curvature"],
            direction=dir_sign)
        if curve_pts:
          draw_dashed_path(
              bgr_image,
              curve_pts,
              color=color,
              thickness=line_thickness,
              dash_length=dash_length,
              gap_length=gap_length)
          continue

      draw_dashed_path(
          bgr_image,
          [start, end],
          color=color,
          thickness=line_thickness,
          dash_length=dash_length,
          gap_length=gap_length)

  _draw_side(left_points if left_points is not None else CIRCLE_LINE_EXTRA_LEFT_POINTS,
             left_special if left_special is not None else CIRCLE_LINE_EXTRA_LEFT_POINTS_SPECIAL)
  _draw_side(right_points if right_points is not None else CIRCLE_LINE_EXTRA_RIGHT_POINTS,
             right_special if right_special is not None else CIRCLE_LINE_EXTRA_RIGHT_POINTS_SPECIAL)

  return bgr_image

def draw_combined_seven_circle_image(rgb_image, detection_result):
  """叠加七线与环形线条到同一张图。"""
  base_image = draw_seven_line_image(
      rgb_image,
      detection_result,
      rules=SEVEN_LINE_CURVED_DOUBLE_ARROWS,
      anchor_points=SEVEN_LINE_ANCHOR_POINTS)
  base_image = draw_seven_line_image(
      rgb_image,
      detection_result,
      rules=CIRCLE_LINE_CURVED_DOUBLE_ARROWS,
      anchor_points=CIRCLE_LINE_ANCHOR_POINTS,
      base_bgr_image=base_image)
  base_image = draw_circle_line_extra_sides(
      rgb_image,
      detection_result,
      base_bgr_image=base_image)
  return base_image

def draw_curve_43_image(rgb_image, detection_result):
  """绘制“四高三低”虚线曲线，仅线条，不做区域填充。"""
  bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
  if not detection_result or not detection_result.face_landmarks:
    return bgr_image

  h, w, _ = bgr_image.shape
  face_landmarks = detection_result.face_landmarks[0]
  virtual_landmarks = build_virtual_landmarks(face_landmarks)

  point_specs = CURVE_43_INDICES
  special_lookup = _build_special_lookup(CURVE_43_INDICES_SPECIAL)

  pts = []
  spec_keys = []
  for spec in point_specs:
    pt = resolve_pixel_point(face_landmarks, spec, w, h, virtual_landmarks)
    if pt is not None:
      pts.append(pt)
      spec_keys.append(_normalize_point_spec(spec))

  if len(pts) < 2:
    return bgr_image

  max_dim = max(h, w)
  line_scale = max(2, int(max_dim / 4000))
  line_thickness = line_scale
  dash_length = max(6, line_scale * 12)
  gap_length = max(4, line_scale * 8)
  line_color = (255, 255, 255)

  n = len(pts)
  if n < 2:
    return bgr_image

  seg_count = n - 1  # 不闭合首尾
  for i in range(seg_count):
    start = pts[i]
    end = pts[i + 1]
    key = (spec_keys[i], spec_keys[i + 1])
    special = special_lookup.get(key)
    invert = False
    if special is None:
      rev_key = (key[1], key[0])
      special = special_lookup.get(rev_key)
      invert = special is not None

    if special is not None:
      dir_sign = -special["direction"] if invert else special["direction"]
      seg_pts = sample_curved_segment(
          start,
          end,
          curvature=special["curvature"],
          direction=dir_sign)
    else:
      seg_pts = [start, end]

    seg_pts = [tuple(p) for p in seg_pts or []]
    if not seg_pts:
      continue

    if len(seg_pts) >= 2:
      cv2.polylines(
          bgr_image,
          [np.array(seg_pts, dtype=np.int32)],
          False,
          line_color,
          line_thickness,
          lineType=cv2.LINE_AA)

  return bgr_image


def build_points_variant_image(rgb_image,
                               detection_result,
                               variant,
                               face_landmarks=None,
                               virtual_landmarks=None):
  """基于 points 图拆分生成单张分图。"""
  regions = POINTS_VARIANT_REGIONS.get(variant)
  if not regions:
    raise ValueError(f"未知的分图编号: {variant}")

  bgr_image = draw_landmarks_on_image(
      rgb_image,
      detection_result,
      regions=regions)

  if variant == 1 and face_landmarks is not None:
    draw_gradient_double_arrow(
        bgr_image,
        face_landmarks,
        start_spec=500,
        end_spec=152,
        anchor_spec=197,
        virtual_landmarks=virtual_landmarks)
  return bgr_image


def save_points_variant_images(rgb_image,
                               detection_result,
                               face_landmarks,
                               virtual_landmarks,
                               variants):
  """保存指定序号的 points 拆分图。"""
  saved = []
  for vid in variants:
    if vid not in POINTS_VARIANT_IMAGE_PATHS:
      continue
    variant_image = build_points_variant_image(
        rgb_image,
        detection_result,
        vid,
        face_landmarks=face_landmarks,
        virtual_landmarks=virtual_landmarks)
    save_path = POINTS_VARIANT_IMAGE_PATHS[vid]
    if not cv2.imwrite(save_path, variant_image):
      raise RuntimeError(f"分图 {vid} 写入失败: {save_path}")
    print(f"分图 {vid} 已保存到: {save_path}")
    saved.append(save_path)
  return saved


def parse_args():
  parser = argparse.ArgumentParser(description="人脸点位绘制与拆分图导出脚本")
  parser.add_argument(
      "variant",
      nargs="?",
      type=int,
      choices=sorted(POINTS_VARIANT_REGIONS.keys()),
      help="选择要导出的拆分 points 图 (1/2/3)。留空则生成全部默认输出。")
  return parser.parse_args()

def main():
  """示例入口：检测人脸并输出角度比图与关键点连线图。 do_drop 是否剪裁人脸"""
  args = parse_args()
  variant = args.variant

  rgb_image, mp_image = load_image_rgb_upright(
      IMAGE_PATH,
      do_crop=False)

  detector = create_face_landmarker()
  detection_result = detector.detect(mp_image)

  if GENERATE_ONLY_SEVEN_REGIONS:
    save_seven_regions_image(
        rgb_image,
        detection_result,
        save_path=SEVEN_REGIONS_IMAGE_PATH)
    print(f"七区域效果图已保存到: {SEVEN_REGIONS_IMAGE_PATH}")
    return

  face_landmarks = (detection_result.face_landmarks[0]
                    if detection_result and detection_result.face_landmarks else None)
  # 自制 500-506 点位
  virtual_landmarks = build_virtual_landmarks(face_landmarks)
  # 打印出face_landmarks的点位
  # print(face_landmarks)
  # exit()

  variant_ids = [variant] if variant else sorted(POINTS_VARIANT_REGIONS.keys())
  save_points_variant_images(
      rgb_image,
      detection_result,
      face_landmarks,
      virtual_landmarks,
      variant_ids)
  if variant:
    return

  angle_image = draw_angle_compare_image(
      rgb_image,
      detection_result,
      angle_indices=(349, 346, 264))
  if not cv2.imwrite(ANGLE_IMAGE_PATH, angle_image):
    raise RuntimeError(f"角度比图写入失败: {ANGLE_IMAGE_PATH}")
  print(f"角度比图已保存到: {ANGLE_IMAGE_PATH}")

  save_seven_regions_image(
      rgb_image,
      detection_result,
      save_path=SEVEN_REGIONS_IMAGE_PATH)
  print(f"七区域效果图已保存到: {SEVEN_REGIONS_IMAGE_PATH}")


  seven_line_image = draw_seven_line_image(rgb_image, detection_result, rules=SEVEN_LINE_CURVED_DOUBLE_ARROWS, anchor_points=SEVEN_LINE_ANCHOR_POINTS)
  if face_landmarks is not None:
    draw_gradient_double_arrow(
        seven_line_image,
        face_landmarks,
        start_spec=500,
        end_spec=152,
        anchor_spec=197,
        virtual_landmarks=virtual_landmarks)
  if not cv2.imwrite(SEVEN_LINE_IMAGE_PATH, seven_line_image):
    raise RuntimeError(f"七线图写入失败: {SEVEN_LINE_IMAGE_PATH}")
  print(f"七线图已保存到: {SEVEN_LINE_IMAGE_PATH}")

  
  nose_line_image = draw_nose_line_image(
      rgb_image,
      detection_result,
      upper_points=NOSE_UPPER_POINT_SETS,
      middle_points=NOSE_MIDDLE_POINT_SETS,
      lower_points=NOSE_LOWER_POINT_SETS)
  if not cv2.imwrite(NOSE_IMAGE_PATH, nose_line_image):
    raise RuntimeError(f"鼻部线条图写入失败: {NOSE_IMAGE_PATH}")
  print(f"鼻部线条图已保存到: {NOSE_IMAGE_PATH}")


  circle_line_image = draw_seven_line_image(rgb_image, detection_result, rules=CIRCLE_LINE_CURVED_DOUBLE_ARROWS, anchor_points=CIRCLE_LINE_ANCHOR_POINTS)
  circle_line_image = draw_circle_line_extra_sides(
      rgb_image,
      detection_result,
      base_bgr_image=circle_line_image)
  if not cv2.imwrite(CIRCLE_IMAGE_PATH, circle_line_image):
    raise RuntimeError(f"环形图写入失败: {CIRCLE_IMAGE_PATH}")
  print(f"环形图已保存到: {CIRCLE_IMAGE_PATH}")

  seven_circle_line_image = draw_combined_seven_circle_image(
      rgb_image,
      detection_result)
  if face_landmarks is not None:
    draw_gradient_double_arrow(
        seven_circle_line_image,
        face_landmarks,
        start_spec=500,
        end_spec=152,
        anchor_spec=197,
        virtual_landmarks=virtual_landmarks)
  if not cv2.imwrite(SEVEN_CIRCLE_IMAGE_PATH, seven_circle_line_image):
    raise RuntimeError(f"七线+环形线条图写入失败: {SEVEN_CIRCLE_IMAGE_PATH}")
  print(f"七线+环形线条图已保存到: {SEVEN_CIRCLE_IMAGE_PATH}")


  annotated_image = draw_landmarks_on_image(rgb_image, detection_result)
  if face_landmarks is not None:
    draw_gradient_double_arrow(
        annotated_image,
        face_landmarks,
        start_spec=500,
        end_spec=152,
        anchor_spec=197,
        virtual_landmarks=virtual_landmarks)
  if not cv2.imwrite(ANNOTATED_IMAGE_PATH, annotated_image):
    raise RuntimeError(f"处理后的图片写入失败: {ANNOTATED_IMAGE_PATH}")
  print(f"关键点连接图已保存到: {ANNOTATED_IMAGE_PATH}")


  
  # curve_43_image = draw_curve_43_image(rgb_image, detection_result)
  # if not cv2.imwrite(CURVE_43_IMAGE_PATH, curve_43_image):
  #   raise RuntimeError(f"四高三低曲线图写入失败: {CURVE_43_IMAGE_PATH}")
  # print(f"四高三低曲线图已保存到: {CURVE_43_IMAGE_PATH}")
  return
  # 动图阶段：1) 外轮廓+最外阴影环 2) 内外轮廓环 3) 全部区域
  annotated_rgb = cv2.cvtColor(annotated_image, cv2.COLOR_BGR2RGB)
  outer_stage_rgb = cv2.cvtColor(
      draw_landmarks_on_image(
          rgb_image,
          detection_result,
          regions=["OUTER_CONTOUR", "OUTER_SHADOW"]),
      cv2.COLOR_BGR2RGB)
  inner_ring_stage_rgb = cv2.cvtColor(
      draw_landmarks_on_image(
          rgb_image,
          detection_result,
          regions=["OUTER_CONTOUR", "OUTER_SHADOW", "INNER_CONTOUR"]),
      cv2.COLOR_BGR2RGB)

  frames_rgb = []
  append_crossfade_sequence(
      frames_rgb,
      rgb_image,
      outer_stage_rgb,
      steps=ANIM_CROSSFADE_STEPS,
      hold_end=0)
  append_crossfade_sequence(
      frames_rgb,
      outer_stage_rgb,
      inner_ring_stage_rgb,
      steps=ANIM_CROSSFADE_STEPS,
      hold_end=0)
  append_crossfade_sequence(
      frames_rgb,
      inner_ring_stage_rgb,
      annotated_rgb,
      steps=ANIM_CROSSFADE_STEPS,
      hold_end=ANIM_HOLD_END_FRAMES)

  save_animated_webp(frames_rgb, ANNOTATED_ANIM_PATH, duration_ms=ANIM_FRAME_DURATION_MS)


if __name__ == "__main__":
  main()
