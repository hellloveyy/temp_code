import http.client
import json
import base64
import os
import time
import random

# # ========================================== 生成图片 ==========================================
# conn = http.client.HTTPSConnection("api.moonshot.cn")
# # # 1.初始化变量
# # ## 产品
# product = "超声V拉美"
# # ## 部位
# part = "面部"
# # ## 功效
# effect = "美白，水润，淡化细纹"
# # ##时间戳
# timestamp = time.strftime("%S%M%H%Y%m%d", time.localtime())
# # ## 随机数
# random_number = random.randint(25, 35)

# # 2.生成案例 人物描述 + 效果描述 （部位、功效、产品）
# create_person_prompt = f"""
# {timestamp}
# surnames_py = [
#     "王", "李", "张", "刘", "陈", "杨", "黄", "赵", "吴", "周",
#     "蔡", "曹", "常", "程", "崔", "戴", "邓", "丁", "董", "杜",
#     "段", "樊", "方", "冯", "傅", "高", "龚", "郭", "顾", "韩",
#     "郝", "何", "贺", "侯", "胡", "华", "贾", "江", "姜", "金",
#     "康", "孔", "赖", "雷", "梁", "廖", "林", "龙", "卢", "陆",
#     "罗", "吕", "马", "毛", "孟", "莫", "潘", "彭", "钱", "乔",
#     "秦", "邱", "屈", "任", "阮", "沈", "石", "史", "宋", "苏",
#     "孙", "谭", "汤", "唐", "田", "万", "汪", "魏", "温", "翁",
#     "夏", "向", "肖", "谢", "熊", "徐", "许", "严", "颜", "姚",
#     "叶", "尹", "于", "余", "袁", "曾", "詹", "郑", "钟", "朱",
#     "庄", "邹"
# ]

# ## 任务要求
# - 我需要1个针对中国女性的，{part}描述的说明，以及针对当前女性使用某一款医美产品后的体验说明，以女性第一人称角度描述；
# - 这个女性使用了产品{product}，治疗了部位{part}、产生了功效{effect}
# - 姓名从surnames_py中随机；
# - 面部描述要求：一定要具有随机性和差异性，使用不同的种子，{random_number}岁，用于生成完全不一样的人像照片，人物要有一些真实性的缺陷，例如大小眼，面部比例失衡，下巴大一些等等；还需要包含穿着衣服的描述，这一部分要包含随机性；
# - 体验说明要求：以女性第一人称角度，描述使用该产品后的体验，例如效果、过程、注意事项等；
#     + 描述风格，按照女性性格随机进行描述
#     + 不要提及结节、硬块、硬结、淤青、抽动、肿包、感染、凹凸不平、过敏等
# - 术前针对产品症状的客观描述，以短句的形式，用于后续调用模型生成图片使用，不超过 20个字
# - 术后针对产品效果的客观描述，以短句的形式，描述内容使用轻微、稍、略显等词汇，用于后续调用模型生成图片使用，不超过 25个字
# - 根据对应的部位、功效，判断当前效果最好的照片展示方式为正面还是侧面
# ## 返回示例：仅作参考，person_description 按照描述风格生成
# {{
#     "person": "杨阳｜34 岁｜圆脸｜单眼皮细长眼、内眦饱满；鼻梁与鼻根偏低、鼻翼稍宽；厚唇、人中短、下巴圆钝；皮肤自然偏黄，法令纹极浅、右脸颊有一颗小痣、毛孔明显；空气刘海+齐肩微卷，松散发丝遮耳；素颜轻抿嘴；",
#     "person_age": "34岁",
#     "person_name":"杨阳",
#     "person_description": "34的我做完一个月后感觉脸小了一点。最大的感受就是皮贴骨了.脸变得紧致了。不能说有太大的变化.但每次照镜子自己看着舒服一些这就够了.本人要求没那么高.有一点效果就觉得没白做.照片是苹果原相机后置.无任何美颜。现在摸着下额缘的地方还是有点疼.不能用太大劲儿去洗脸.细纹这些还是有.毕竟只做了一次.多少有一点点改变就可以了.不能要求太多.总体来说这次还是比较成功的."
#     "symptom_description":"面部轻度松弛，下颌缘模糊，法令纹较明显",
#     "effect_description": "面部轻微上提，下颌缘轮廓稍清晰，法令纹略浅，木偶纹变浅",
#     "show_way": "正面"
# }}
# ## 返回结构
# - 以json格式返回；
# - 只输出 json 回答内容；
# {{
#     "person": "",
#     "person_age": "",
#     "person_name":"",
#     "person_description": "",
#     "symptom_description": "",
#     "effect_description": "",
#     "show_way": ""
# }}
# """
# headers = {
#    'Authorization': '',
#    'Content-Type': 'application/json'
# }
# create_person_payload = json.dumps({
#    "model": "kimi-k2-turbo-preview",
#    "messages": [
#       {
#          "role": "user",
#          "content": create_person_prompt
#       }
#    ],
#    "max_tokens": 4000,
#    "temperature": 0.9
# })
# conn.request("POST", "/v1/chat/completions", create_person_payload, headers)
# res = conn.getresponse()
# data = res.read()
# # print(data.decode("utf-8"))
# # exit()
# # 返回结果打印 {"id":"019864e97f5f8fbb6f82aec73d351d13","choices":[{"finish_reason":"stop","index":0,"logprobs":null,"message":{"content":"{\n    \"person\": \"28 岁｜长脸｜右眼略大于左眼、轻微高低眉；山根低、鼻尖略翘；薄唇、人中偏长、下巴宽大且微前突；肤色冷白、两颊红血丝明显、法令纹深、木偶纹清晰；中分直发及锁骨、发尾毛躁；淡妆、嘴角自然下垂；\",\n    \"person_description\": \"做完超声炮整整三周，最大的惊喜是木偶纹真的淡了不少，自拍不用再把嘴角P上去了。过程比我想象疼，尤其下颌缘像被橡皮筋弹，做完当天肿得像仓鼠，冰敷了两天才消。现在洗脸还是避开颧骨，轻揉就行。脸整体往上提了一点，闺蜜说侧面线条利落些，但法令纹只是变浅，没完全消失。医生说一次只能改善5%，我想年底再做第二次。\",\n    \"symptom_description\": \"面部中度松弛，下颌缘松垮，法令纹与木偶纹明显，苹果肌轻微下移\",\n    \"effect_description\": \"提升比例 5%，面部整体轻微上提，下颌缘线条略收紧，法令纹与木偶纹稍变浅\"\n}","refusal":null,"role":"assistant","annotations":null,"audio":null,"function_call":null,"tool_calls":null}}],"created":1754039681,"model":"moonshotai/Kimi-K2-Instruct","object":"chat.completion","service_tier":null,"system_fingerprint":"","usage":{"completion_tokens":244,"prompt_tokens":483,"total_tokens":727,"completion_tokens_details":null,"prompt_tokens_details":null}}
# person = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person"]
# person_age = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_age"]
# person_name = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_name"]
# person_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_description"]
# symptom_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["symptom_description"]
# effect_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["effect_description"]
# show_way = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["show_way"]
# print("人物描述:",person)
# print("人物年龄:",person_age)
# print("人物姓名:",person_name)
# print("体验说明:",person_description)
# print("症状描述:",symptom_description)
# print("效果描述:",effect_description)
# print("展示方式:",show_way)
# # exit()

# # # 3.组装最终创建案例的提示词
# create_case_prompt = f"""
# {timestamp}

# # 整体要求
# 生成做完医美项目{product}的中国女性用户，{show_way}治疗前后对比图，在一张图内左右分布，极其普通的中国女性自拍 iPhone，增加一些瑕疵保证真实性，不要露出手机，对比效果真实自然，不夸张。不生成任何文字。
# side-by-side comparison, before ← | → after, 

# # 人物描述
# identical face structure and features, same pose, different clothing and jewelry, different hairstyles, maintain consistency in the neck,
# 一定要严格遵循人物面部特性，避开常见面部种子：<{person}>,


# # 图像质量
# straight-on portrait, solid light grey background, high resolution 4k, ultra-detailed skin texture, film-like grain, pbr realistic,
# # 皮肤细节
# makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,
# # 对比要求
# LEFT side (Before): 不要有斑痕、痘印，<{symptom_description}>, subtle clinical lighting,

# RIGHT side (After): 对比Before图中人物，<{effect_description}>, identical lighting, no changes in neck or eyes, subtle improvement only, minimal changes in skin structure,
# """

# print(create_case_prompt)

# ## 生成图像
# payload = json.dumps({
#    "prompt": create_case_prompt,
#    "n": 1,
#    "size": "1536x1024",
#    "model": "gpt-image-1",
#    "quality": "high",  # Options: "high", "medium", "low".Default: "auto".
#    "response_format": "url"  # Options: "url", "b64_json".Default: "url". gpt-image-1只支持 base64,url 为第三方自行保存，建议我方存储,后续修改为 b64_json
# })
# conn = http.client.HTTPSConnection("api.zoopcool.com")
# headers = {
#    'Authorization': '',
#    'Content-Type': 'application/json'
# }
# conn.request("POST", "/v1/images/generations", payload, headers)
# res = conn.getresponse()
# data = res.read()
# # url 返回结构
# # data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/8d4ab759-eab6-46db-9e2a-b05dc56e6666.png"}],"created":1754376288}
# # data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/6310dfc8-6e38-4062-aaa6-1cf6e1361d98.png"},{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/7bf82556-1a31-481a-a664-a06d60de828b.png"}],"created":1754379298}
# ## 下载图片到脚本同级目录，并修改名称为{timestamp}_{product}_{part}_{effect}.png
# try:
#     import urllib.request
    
#     # 确保目录存在
#     os.makedirs("create_txt/business_case", exist_ok=True)
    
#     # 先解码bytes为字符串，再解析为JSON
#     try:
#         response_text = data.decode("utf-8")
#         response_data = json.loads(response_text)
#         print(f"API返回数据: {response_data}")
#     except json.JSONDecodeError as e:
#         print(f"JSON解析错误: {e}")
#         raise
#     except UnicodeDecodeError as e:
#         print(f"字符串解码错误: {e}")
#         raise
    
#     # 从解析后的JSON中提取URL数组并批量下载
#     if 'data' in response_data and len(response_data['data']) > 0:
        
#         for index, image_data in enumerate(response_data['data'], 1):
#             if 'url' in image_data:
#                 image_url = image_data['url']
#                 # 为多张图片添加序号后缀
#                 if len(response_data['data']) > 1:
#                      # 只取第一张，第二张 break
#                      if index == 1:
#                         filename = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}.png"
#                      elif index > 1:
#                         break
#                 else:
#                     filename = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}.png"
                
#                 try:
#                     urllib.request.urlretrieve(image_url, filename)
#                     print(f"✅ 图片 {index} 已保存到: {filename}")
#                 except Exception as download_error:
#                     print(f"❌ 下载第 {index} 张图片失败: {download_error}")
#             else:
#                 print(f"❌ 第 {index} 个数据项缺少URL字段")
                
#     else:
#         print(f"❌ 数据格式错误，无法找到图片URL: {response_data}")
        
# except Exception as e:
#     print(f"图片下载错误: {e}")

# # base64返回结构
# # {
# #   "created": 1754032787,
# #   "background": "opaque",
# #   "data": [
# #     {
# #       "b64_json": "==" 这里是 base64
# #     }
# #   ],
# #   "output_format": "png",
# #   "quality": "high",
# #   "size": "1536x1024",
# #   "usage": {
# #     "input_tokens": 438,
# #     "input_tokens_details": {
# #       "image_tokens": 0,
# #       "text_tokens": 438
# #     },
# #     "output_tokens": 6208,
# #     "total_tokens": 6646
# #   }
# # }

# # ========================================== 添加文字 ==========================================

#4.添加解释文字块
# 图片像素尺寸为1536x1024，添加两处，分别为 0 像素处和768像素处
# 0 像素处文字块：模特、年龄、改善需求，字体为黑体，字号为16px，颜色为半透明白色，透明度为50%
# 768 像素处文字块：治疗效果，字体为黑体，字号为16px，颜色为半透明白色，透明度为50%
# 使用python的Pillow库，添加文字块，并保存为png格式，名称为{timestamp}_{product}_{part}_{effect}_with_text.png
timestamp = time.strftime("%S%M%H%Y%m%d", time.localtime())
product = "微滴10+黑金DPL超光子+半岛黄极光+氐殊1"
part = "面部"
effect = "美白,祛皱紧肤,补水,抗衰抗初老,面部抗衰"
person_name = "叶雯"
person_age = "28岁"
symptom_description = "菱形脸，咬肌鼓，痘印红，毛孔粗"
effect_description = "下颌略显收窄，痘印稍淡，毛孔轻微隐形"
person_description = "28岁把微滴10+黑金DPL+半岛黄极光+氐殊I整套做完第28天，来交作业。敷麻后用微滴的方式打面部点位，然后光子扫脸那几下热热的，像被皮筋轻弹，做完冰敷十分钟就退红。黄极光照完脸不烫，反而舒服得像晒了冬日太阳。氐殊I水光扎得稍密，三天后针眼才完全隐身。现在摸脸最明显是下巴两侧线条收进去，早起浮肿轻了；毛孔视觉上小一圈，粉底不再卡白芝麻；痘印红转粉，肉眼可见淡一个度；洗完脸不擦东西也不紧绷，像给脸加了一层锁水膜。效果没有换头那么夸张，但省钱修图步骤是真少了，值回票价。"

##4.1 获取下载的图片
image_path = f"create_txt/business_case/梅朵-衡力.png"
# image_path = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}.png"

## 4.2 配置参数 - 可根据需求自定义
font_size = 28  # 字体大小 (推荐: 14-24)
line_height = 34  # 行高 (推荐: font_size + 6-10)
padding = 12  # 文字块内边距 (推荐: 8-16)
bg_alpha = 120  # 背景透明度 (0-255, 0=完全透明, 255=完全不透明)
text_alpha = 255  # 文字透明度 (0-255, 推荐: 180-255)
corner_radius = 8  # 圆角半径 (0=直角, >0=圆角)
letter_spacing = 1  # 字符间距 (px, 0=正常间距, >0=增加间距, <0=减少间距)

# 颜色配置
bg_color = (0, 0, 0, bg_alpha)  # 背景颜色 (R, G, B, Alpha) - 黑色半透明
text_color = (255, 255, 255)  # 文字颜色 - 纯白色 (不带透明度)
stroke_color = (0, 0, 0)  # 文字描边颜色 - 黑色
stroke_width = 0  # 描边宽度 (0=关闭描边)
shadow_offset = (2, 2)  # 阴影偏移 (x, y)
shadow_color = (0, 0, 0)  # 阴影颜色
use_shadow = False  # 是否使用阴影效果（可选）

## 4.3 使用Pillow库，添加半透明文字块
from PIL import Image, ImageDraw, ImageFont
image = Image.open(image_path)

# 创建半透明覆盖层
overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
draw_overlay = ImageDraw.Draw(overlay)
draw_main = ImageDraw.Draw(image)

# 加载字体
font = ImageFont.truetype("create_txt/SourceHanSansSC-Bold-2.otf", font_size)

# 左侧文字内容和位置
left_texts = [
    "模特: "+person_name,
    "年龄: "+person_age, 
    "改善需求: "+symptom_description
]

# 右侧文字内容和位置  
right_texts = [
    "使用产品: "+product,
    "治疗效果: ",
    effect_description
]

def get_text_width_with_spacing(text, font, letter_spacing=0):
    """计算带字符间距的文字宽度"""
    if letter_spacing == 0:
        # 正常间距，使用标准方法
        bbox = font.getbbox(text)
        return bbox[2] - bbox[0]
    else:
        # 自定义间距，逐字符计算
        total_width = 0
        for i, char in enumerate(text):
            char_bbox = font.getbbox(char)
            char_width = char_bbox[2] - char_bbox[0]
            total_width += char_width
            if i < len(text) - 1:  # 不在最后一个字符后添加间距
                total_width += letter_spacing
        return total_width

def draw_text_with_spacing(draw_obj, pos, text, font, fill, letter_spacing=0):
    """绘制带字符间距的文字"""
    x, y = pos
    if letter_spacing == 0:
        # 正常间距，使用标准绘制
        draw_obj.text((x, y), text, font=font, fill=fill)
    else:
        # 自定义间距，逐字符绘制
        current_x = x
        for char in text:
            draw_obj.text((current_x, y), char, font=font, fill=fill)
            char_bbox = font.getbbox(char)
            char_width = char_bbox[2] - char_bbox[0]
            current_x += char_width + letter_spacing

def draw_rounded_rectangle(draw, coords, corner_radius, fill):
    """绘制圆角矩形"""
    x1, y1, x2, y2 = coords
    
    if corner_radius <= 0:
        # 直角矩形
        draw.rectangle(coords, fill=fill)
    else:
        # 圆角矩形
        # 绘制中间的矩形部分
        draw.rectangle([x1 + corner_radius, y1, x2 - corner_radius, y2], fill=fill)
        draw.rectangle([x1, y1 + corner_radius, x2, y2 - corner_radius], fill=fill)
        
        # 绘制四个圆角
        draw.pieslice([x1, y1, x1 + 2*corner_radius, y1 + 2*corner_radius], 180, 270, fill=fill)
        draw.pieslice([x2 - 2*corner_radius, y1, x2, y1 + 2*corner_radius], 270, 360, fill=fill)
        draw.pieslice([x1, y2 - 2*corner_radius, x1 + 2*corner_radius, y2], 90, 180, fill=fill)
        draw.pieslice([x2 - 2*corner_radius, y2 - 2*corner_radius, x2, y2], 0, 90, fill=fill)

def draw_background_only(draw_obj, texts, start_x, start_y, custom_bg_color=None):
    """只绘制半透明背景块，返回文字位置信息"""
    # 使用自定义颜色或默认配置
    current_bg_color = custom_bg_color if custom_bg_color else bg_color
    
    # 计算文字块的整体尺寸（考虑字符间距）
    max_width = 0
    total_height = len(texts) * line_height + padding * 2
    
    for text in texts:
        text_width = get_text_width_with_spacing(text, font, letter_spacing)
        if text_width > max_width:
            max_width = text_width
    
    # 绘制半透明背景块（支持圆角）
    bg_width = max_width + padding * 2
    coords = [start_x, start_y, start_x + bg_width, start_y + total_height]
    draw_rounded_rectangle(draw_overlay, coords, corner_radius, current_bg_color)
    
    # 返回文字位置信息，供后续绘制使用
    text_positions = []
    for i, text in enumerate(texts):
        text_y = start_y + padding + i * line_height
        text_x = start_x + padding
        text_positions.append((text_x, text_y, text))
    
    return text_positions

def draw_text_on_final_image(draw_obj, text_positions):
    """在最终图像上绘制纯白色文字（支持字符间距）"""
    for text_x, text_y, text in text_positions:
        # 可选：绘制阴影效果
        if use_shadow:
            shadow_x = text_x + shadow_offset[0]
            shadow_y = text_y + shadow_offset[1]
            draw_text_with_spacing(
                draw_obj, 
                (shadow_x, shadow_y), 
                text, 
                font, 
                shadow_color, 
                letter_spacing
            )
        
        # 绘制文字描边（多方向描边确保清晰度）
        if stroke_width > 0:
            for dx in [-stroke_width, 0, stroke_width]:
                for dy in [-stroke_width, 0, stroke_width]:
                    if dx != 0 or dy != 0:  # 跳过中心点
                        draw_text_with_spacing(
                            draw_obj, 
                            (text_x + dx, text_y + dy), 
                            text, 
                            font, 
                            stroke_color, 
                            letter_spacing
                        )
        
        # 绘制主文字（纯白色，支持字符间距）
        draw_text_with_spacing(
            draw_obj, 
            (text_x, text_y), 
            text, 
            font, 
            text_color, 
            letter_spacing
        )

# 第一步：只绘制背景，收集文字位置信息
# 左侧 (Before) - 添加半透明背景
# before_bg_color = (0, 0, 139, bg_alpha)  # 深蓝色背景（可选）
left_text_positions = draw_background_only(draw_overlay, left_texts, 10, 10)

# 右侧 (After) - 768像素处，添加半透明背景
# after_bg_color = (0, 100, 0, bg_alpha)  # 深绿色背景（可选）
right_text_positions = draw_background_only(draw_overlay, right_texts, 778, 10)

# 第二步：合并背景覆盖层到主图像
image = Image.alpha_composite(image.convert('RGBA'), overlay)

# 第三步：在最终图像上绘制纯白色文字
final_draw = ImageDraw.Draw(image)
draw_text_on_final_image(final_draw, left_text_positions)
draw_text_on_final_image(final_draw, right_text_positions)

# 转换回RGB并保存
final_image = image.convert('RGB')
output_path = f"create_txt/business_case/{timestamp}_{product}_{part}_{effect}_with_text.png"
final_image.save(output_path)

# 4.4 绘制图像底部半透明背景，并添加 Before 和 After 文字
# 4.4.1 配置底部标签参数
bottom_label_height = 60  # 底部标签区域高度
bottom_font_size = 42  # 底部标签字体大小（比解释文字大）
bottom_padding = 20  # 底部标签内边距
bottom_bg_alpha = 140  # 底部背景透明度（稍微比解释文字块深一些）
vertical_offset = -15  # 垂直微调偏移量（负值向上，正值向下）可根据字体调整

# 4.4.2 加载底部标签字体
try:
    bottom_font = ImageFont.truetype("create_txt/SourceHanSansSC-Medium-2.otf", bottom_font_size)
except Exception as e:
    bottom_font = font  # 如果加载失败，使用默认字体

# 4.4.3 在最终图像上绘制底部标签区域
image_width, image_height = final_image.size

# 创建底部标签覆盖层
bottom_overlay = Image.new('RGBA', (image_width, bottom_label_height), (0, 0, 0, 0))
bottom_draw = ImageDraw.Draw(bottom_overlay)

# 绘制底部半透明背景（整个宽度）
bottom_bg_coords = [0, 0, image_width, bottom_label_height]
bottom_draw.rectangle(bottom_bg_coords, fill=(0, 0, 0, bottom_bg_alpha))

# 4.4.4 计算 Before 和 After 文字位置
before_text = "Before"
after_text = "After"

# 计算文字尺寸
before_bbox = bottom_font.getbbox(before_text)
after_bbox = bottom_font.getbbox(after_text)
before_width = before_bbox[2] - before_bbox[0]
after_width = after_bbox[2] - after_bbox[0]

# 使用更精确的垂直居中计算
# 获取文字的实际边界框高度
actual_text_height = before_bbox[3] - before_bbox[1]
# 计算垂直居中位置：容器中心 - 文字高度的一半
text_y = (bottom_label_height - actual_text_height) // 2
# 应用可配置的垂直微调偏移量
text_y = text_y + vertical_offset

# 计算水平位置（左右两侧的中央）
before_x = (image_width // 2 - before_width) // 2  # 左半部分的中央
after_x = image_width // 2 + (image_width // 2 - after_width) // 2  # 右半部分的中央

# 4.4.5 将底部标签覆盖层粘贴到主图像底部
# 计算粘贴位置（图像底部）
paste_y = image_height - bottom_label_height

# 转换主图像为RGBA以支持透明度合成
final_image_rgba = final_image.convert('RGBA')

# 创建一个与主图像相同大小的透明层
full_overlay = Image.new('RGBA', final_image_rgba.size, (0, 0, 0, 0))

# 将底部标签粘贴到完整覆盖层的底部
full_overlay.paste(bottom_overlay, (0, paste_y))

# 合成图像
final_image_with_overlay = Image.alpha_composite(final_image_rgba, full_overlay)

# 4.4.6 在合成后的图像上绘制纯白色文字
final_draw_with_labels = ImageDraw.Draw(final_image_with_overlay)

# 绘制 Before 文字（纯白色）
final_draw_with_labels.text(
    (before_x, paste_y + text_y), 
    before_text, 
    font=bottom_font, 
    fill=(255, 255, 255)  # 纯白色
)

# 绘制 After 文字（纯白色）
final_draw_with_labels.text(
    (after_x, paste_y + text_y), 
    after_text, 
    font=bottom_font, 
    fill=(255, 255, 255)  # 纯白色
)

# 4.4.7 更新最终图像
final_image = final_image_with_overlay.convert('RGB')

# 4.4.8 保存带底部标签的图像  48191620250806_黑金超光子+范思柏_面部_嫩肤，美白，皮肤清洁，补水，抗衰抗初老，瘦脸.png
output_path_with_labels = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}_with_labels.png"
final_image.save(output_path_with_labels)



# ========================================== 扩展图片并添加体验说明 ==========================================

# 2. 体验说明图片配置
desc_width = 1536  # 图片宽度
desc_font_size = 42  # 字体大小
desc_line_height = 50  # 行高
desc_padding = 40  # 内边距
desc_letter_spacing = 2.5  # 字符间距
desc_bg_color = "#e2deda"  # 灰色背景
desc_text_color = "#606266"
desc_corner_radius = 8  # 圆角半径
max_line_width = desc_width - desc_padding * 1  # 最大行宽


# 3. 导入必要的库和颜色转换函数
from PIL import Image, ImageDraw, ImageFont
import textwrap

def hex_to_rgb(hex_color):
    """将十六进制颜色转换为RGB元组"""
    if hex_color.startswith('#'):
        hex_color = hex_color[1:]
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

# 4. 加载字体
try:
    desc_font = ImageFont.truetype("create_txt/SourceHanSansSC-Normal-2.otf", desc_font_size)
except Exception as e:
    desc_font = ImageFont.load_default()

# 5. 文字处理函数
def get_char_width(char, font):
    """获取单个字符宽度"""
    bbox = font.getbbox(char)
    return bbox[2] - bbox[0]

def wrap_text_with_spacing(text, font, max_width, letter_spacing=0):
    """支持字符间距的智能换行"""
    if not text:
        return []
    
    lines = []
    current_line = ""
    current_width = 0
    
    for char in text:
        char_width = get_char_width(char, font)
        char_total_width = char_width + (letter_spacing if current_line else 0)
        
        if current_width + char_total_width <= max_width:
            current_line += char
            current_width += char_total_width
        else:
            if current_line:
                lines.append(current_line)
                current_line = char
                current_width = char_width
            else:
                # 单个字符就超宽，强制添加
                lines.append(char)
                current_line = ""
                current_width = 0
    
    if current_line:
        lines.append(current_line)
    
    return lines

def draw_text_with_char_spacing(draw, pos, text, font, fill, spacing=0):
    """绘制带字符间距的文字"""
    x, y = pos
    current_x = x
    
    for char in text:
        draw.text((current_x, y), char, font=font, fill=fill)
        char_width = get_char_width(char, font)
        current_x += char_width + spacing

# 6. 处理体验说明文字
person_description = "用户自述：" + person_description
experience_lines = wrap_text_with_spacing(person_description, desc_font, max_line_width, desc_letter_spacing)
total_lines = len(experience_lines)
desc_height = total_lines * desc_line_height + desc_padding * 2

# 7. 创建体验说明图片  
desc_bg_rgb = hex_to_rgb(desc_bg_color)  # 转换十六进制颜色为RGB
desc_text_rgb = hex_to_rgb(desc_text_color)  # 转换十六进制颜色为RGB
desc_image = Image.new('RGB', (desc_width, desc_height), desc_bg_rgb)
desc_draw = ImageDraw.Draw(desc_image)

# 8. 绘制体验说明文字
for i, line in enumerate(experience_lines):
    y_pos = desc_padding + i * desc_line_height
    draw_text_with_char_spacing(
        desc_draw, 
        (desc_padding, y_pos), 
        line, 
        desc_font, 
        desc_text_rgb,  # 使用转换后的RGB颜色
        desc_letter_spacing
    )

# 9. 保存体验说明图片
desc_image_path = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}_experience.png"
desc_image.save(desc_image_path)

# 10. 加载带底部标签的案例图片
try:
    case_image_path = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}_with_labels.png"
    case_image = Image.open(case_image_path)
    case_width, case_height = case_image.size
except Exception as e:
    print(f"❌ 无法加载带标签案例图片: {e}")
    # 尝试加载原始with_text图片
    try:
        case_image_path = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}_with_text.png"
        case_image = Image.open(case_image_path)
        case_width, case_height = case_image.size
        print(f"📷 使用原始案例图片: {case_width} × {case_height} px")
    except Exception as e2:
        # 创建一个示例图片
        case_width, case_height = 1536, 1024
        case_image = Image.new('RGB', (case_width, case_height), (200, 200, 200))
        case_draw = ImageDraw.Draw(case_image)
        case_draw.text((case_width//2 - 100, case_height//2), "案例图片占位", font=desc_font, fill=(0, 0, 0))
        print(f"📷 创建示例案例图片: {case_width} × {case_height} px")

# 11. 拼接图片
complete_width = max(case_width, desc_width)
complete_height = case_height + desc_height
complete_image = Image.new('RGB', (complete_width, complete_height), (255, 255, 255))

# 12. 粘贴案例图片（顶部）
case_x = (complete_width - case_width) // 2
complete_image.paste(case_image, (case_x, 0))

# 13. 粘贴体验说明图片（底部）
desc_x = (complete_width - desc_width) // 2
complete_image.paste(desc_image, (desc_x, case_height))

# 14. 保存最终图片
complete_image_path = f"create_txt/business_case/{timestamp}_{person_age}_{product}_{part}_{effect}_complete.png"
complete_image.save(complete_image_path)

print(f"📁 完整图片路径: {complete_image_path}")