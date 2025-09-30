import sys
from pathlib import Path
from openai import OpenAI
import http.client
import json
import random
import os
import time
import mimetypes
from codecs import encode
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB
from model_config import Config_model


config_model = Config_model["kimi"]["k2-turbo-public"]
# config_model = Config_model["aliyun"]["qwen3-max-public"]
client = OpenAI(
  base_url=config_model['url'],
  api_key=config_model['api_key'],
)

# 变量
part = "面部"
effect = "法令纹部分皮肤平整，不可见法令纹"
symptom = "面部较胖导致的脂肪堆积型法令纹"
baike_info_arr = ""
product_name = "超声V拉美+光纤溶脂"

female_roles = [
        "全职妈妈", "宝妈", "家庭主妇", "带孩子的妈妈", "单亲妈妈", "年轻妈妈", "产后恢复妈妈",
        "职场女性", "白领女性", "职场经理", "女性创业者", "银行职员", "公关经理", "医生", "律师", "护士", 
        "销售经理", "财务分析师", "市场分析师", "公关顾问", "女性高管", "UI设计师", 
        "私人教练", "瑜伽教练", "健身房女会员", "时尚博主", "美妆博主", "美容达人", "网红", "化妆师", "美发师", 
        "医护人", "美容院常客", "化妆品爱用者","健身女性",
        "明星粉丝", "夜店女孩", "舞蹈老师", "女程序员","出差女性",
        "插画师", "摄影师", "旅行达人", "外贸女老板","美甲师", "保险公司销售员", "公务员", "教师",
    ]
random_role = random.choice(female_roles)

# 3.生成人像画像描述
create_renwu_prompt = f"""
## 症状描述
- {symptom}
## 人物角色
- {random_role}
## 任务
- 我需要你根据医美产品功效和人物角色，生成做医美项目前，对应的中国女性的人像画像
- 描述的内容需要包含：年龄、脸型、五官、肤色、发型、穿着、拍摄背景等
    + 年龄：依据功效和角色，猜测年龄
    + 穿着：依据功效和角色，猜测穿着，首饰
    + 五官：结合「症状描述:{symptom}」着重描述，人物要有一些真实性的缺陷，例如大小眼，面部比例失衡，下巴大一些等等；
    + 拍摄背景：简单描述，不带形容词；根据角色猜测背景。
- 只输出人像内容，并且转为适合生图模型的描述
"""
renwu_completion = client.chat.completions.create(
    model=config_model['model_name'],
    messages=[
        {"role": "user", "content": create_renwu_prompt}
    ]
)
renwu = renwu_completion.choices[0].message.content
# print("人像：", renwu)


# 4.调用gpt-image-1生成照片
create_shuqian_prompt = f"""
# 整体要求
帮我创建一张极其普通的中国女性自拍 iPhone 照片,没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，整体效果平庸得令人发指。不要露出手机。

# 皮肤细节
makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

# 人物描述
全职妈妈,32岁，圆脸偏短，下颌缘脂肪堆积，法令纹深呈括号状，鼻梁略塌，下巴比例稍长；鼻翼两侧泛红；齐肩黑茶色微卷；居家灰色纯棉T恤，无首饰，左手无名指有戒指；厨房逆光，瓷砖墙面，电饭煲指示灯亮
"""
print("--------------------------------")
print("图片描述：", create_shuqian_prompt)
# exit();
payload = json.dumps({
    "prompt": create_shuqian_prompt,
    "n": 1,
    "size": "1024x1536",
    "model": "gpt-image-1",
    "quality": "high",  # Options: "high", "medium", "low".Default: "auto".
    "response_format": "url"  # Options: "url", "b64_json".Default: "url". gpt-image-1只支持 base64,url 为第三方自行保存，建议我方存储,后续修改为 b64_json
})
conn = http.client.HTTPSConnection("api.zoopcool.com")
headers = {
    'Authorization': '',
    'Content-Type': 'application/json'
}
conn.request("POST", "/v1/images/generations", payload, headers)
res = conn.getresponse()
data = res.read()
# url 返回结构
# data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/8d4ab759-eab6-46db-9e2a-b05dc56e6666.png"}],"created":1754376288}
timestamp = time.strftime("%S%M%H%Y%m%d", time.localtime())
try:
    import urllib.request
    
    # 确保目录存在
    os.makedirs("create_txt/xiaohongshu", exist_ok=True)
    
    # 先解码bytes为字符串，再解析为JSON
    try:
        response_text = data.decode("utf-8")
        response_data = json.loads(response_text)
        print(f"API返回数据: {response_data}")
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}")
        raise
    except UnicodeDecodeError as e:
        print(f"字符串解码错误: {e}")
        raise
    
    # 从解析后的JSON中提取URL数组并批量下载
    if 'data' in response_data and len(response_data['data']) > 0:
        
        for index, image_data in enumerate(response_data['data'], 1):
            if 'url' in image_data:
                image_url = image_data['url']
                # 为多张图片添加序号后缀
                if len(response_data['data']) > 1:
                    # 只取第一张，第二张 break
                    if index == 1:
                        filename = f"create_txt/xiaohongshu/{timestamp}_{product_name}_术前.png"
                    elif index > 1:
                        break
                else:
                    filename = f"create_txt/xiaohongshu/{timestamp}_{product_name}_术前_.png"
                
                try:
                    urllib.request.urlretrieve(image_url, filename)
                    print("--------------------------------")
                    print(f"术前图片 {index} 已保存到: {filename}")
                    
                    # 5.调用nano生成照片
                    create_shuhou_prompt = f"""
                    # 修改要求
                    - 去掉法令纹，鼻唇沟部位平滑紧致，年轻化，下面部去掉凹陷以及阴影
                    - 将照片中的背景进行随机替换，保证背景真实自然
                    - 将照片中的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然
                    """
                    conn = http.client.HTTPSConnection("api.zoopcool.com")
                    payload = json.dumps({
                        "prompt": create_shuhou_prompt,
                        "model": "nano-banana",
                        "image_urls": [image_url]
                    })
                    # https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E6%B0%B4%E6%B3%A2%E7%BA%B9.png
                    # https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E5%A4%9C%E5%9C%BA%E5%A5%B3%E5%AD%A9.png
                    headers = {
                        'Authorization': '',
                        'Content-Type': 'application/json'
                    }
                    conn.request("POST", "/v1/images/generations", payload, headers)
                    res = conn.getresponse()
                    data = res.read()
                    shuhou_url = json.loads(data.decode("utf-8"))['data'][0]['url']
                    # {"created":1758803300,"data":[{"revised_prompt":"\n# 修改要求\n- 将照片中的人物面部参照收缩毛孔, 美白, 舒敏去红, 补水, 淡化细纹, 修复肌肤屏障进行细微调整，保持其余特征不变\n- 将照片中的背景进行随机替换，保证背景真实自然\n- 将照片中的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然\n- 将照片中的人物姿势进行调整，但是依旧为面向屏幕自拍的姿势,不要露出手机\n","url":"https://files.closeai.fans/filesystem/output/20250925/94bb66df-e0b0-46cf-a84a-65180226bcdf.png"}],"model":"nano-banana","usage":{"prompt_tokens":1531,"completion_tokens":1290,"total_tokens":2821}}
                
                    filename = f"create_txt/xiaohongshu/{timestamp}_{product_name}_术后.png"
                    try:
                        urllib.request.urlretrieve(shuhou_url, filename)
                        print("--------------------------------")
                        print(f"术后图片 {index} 已保存到: {filename}")
                    except Exception as download_error:
                        print(f"❌ 下载第 {index} 张图片失败: {download_error}")
                except Exception as download_error:
                    print(f"❌ 下载第 {index} 张图片失败: {download_error}")
            else:
                print(f"❌ 第 {index} 个数据项缺少URL字段")
                
    else:
        print(f"❌ 数据格式错误，无法找到图片URL: {response_data}")
        
except Exception as e:
    print(f"图片下载错误: {e}")
# print(baike_info_text)
# exit()







# create_shuhou_prompt = f"""
# # 修改要求
# - 将照片中的人物面部参照收缩毛孔, 美白, 舒敏去红, 补水, 淡化细纹, 修复肌肤屏障进行细微调整，保持其余特征不变
# - 将照片中的背景进行随机替换，保证背景真实自然
# - 将照片中的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然
# - 将照片中的人物姿势进行调整，但是依旧为面向屏幕自拍的姿势,不要露出手机
# """
# conn = http.client.HTTPSConnection("api.zoopcool.com")
# payload = json.dumps({
#     "prompt": create_shuhou_prompt,
#     "model": "nano-banana",
#     "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E5%A4%9C%E5%9C%BA%E5%A5%B3%E5%AD%A9.png"]
# })
# # https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E6%B0%B4%E6%B3%A2%E7%BA%B9.png
# headers = {
#     'Authorization': '',
#     'Content-Type': 'application/json'
# }
# conn.request("POST", "/v1/images/generations", payload, headers)
# res = conn.getresponse()
# data = res.read()
# # {"created":1758803300,"data":[{"revised_prompt":"\n# 修改要求\n- 将照片中的人物面部参照收缩毛孔, 美白, 舒敏去红, 补水, 淡化细纹, 修复肌肤屏障进行细微调整，保持其余特征不变\n- 将照片中的背景进行随机替换，保证背景真实自然\n- 将照片中的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然\n- 将照片中的人物姿势进行调整，但是依旧为面向屏幕自拍的姿势,不要露出手机\n","url":"https://files.closeai.fans/filesystem/output/20250925/94bb66df-e0b0-46cf-a84a-65180226bcdf.png"}],"model":"nano-banana","usage":{"prompt_tokens":1531,"completion_tokens":1290,"total_tokens":2821}}
# print("--------------------------------")
# print("术后：", json.loads(data.decode("utf-8"))['data'][0]['url'])











## 照片略带动态模糊，

# 室内
# 室外

# "皮贴骨思路",

# ## 背景：
# - 优秀的爆款文案是我冷启动非常重要的环节，如果再写不出爆款我就要被领导裁员了，我希望你能引起重视。
# - 我希望能够在小红书上发布一些文章，能够吸引大家的关注，拥有更多流量。但是我自己并不擅长小红书内容创作，你需要根据我给定的产品信息结合文章思路、生成要求，设计出爆款文案。


# + 写标题时，需要使用到爆款关键词 :
#       绝绝子,停止摆烂,压箱底,建议收藏,好用到哭,大数据,教科书般,小白必看,宝藏, 绝绝子, 神器, 都给我冲, 划重点, 笑不活了,YYDS,秘方, 我不允许, 压箱底, 建议收藏, 停止摆烂, 上天在提醒你, 挑战全网, 手把手, 揭秘, 普通女生, 沉浸式, 有手就能做, 吹爆, 好用哭了, 搞钱必看, 狠狠搞钱, 打工人, 吐血整理, 家人们, 隐藏, 高级感, 治愈, 破防了, 万万没想到, 爆款, 永远可以相信, 被夸爆, 手残党必备, 正确姿势, 疯狂点赞, 超有料, 到我碗里来, 小确幸, 老板娘哭了, 懂得都懂, 欲罢不能, 老司机 剁手清单, 无敌, 指南, 拯救,  闺蜜推荐,  一百分, 亲测, 良心推荐,独家,尝鲜,小窍门,人人必备


## 返回 json 格式,标题放入 title,正文放入 content
# {{
#     "title": "",
#     "content": ""
# }}