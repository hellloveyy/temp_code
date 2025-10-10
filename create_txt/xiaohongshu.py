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
product_id = 2141
# part = "法令纹和口角囊袋"
# effect = "去口角囊袋"
# baike_info_arr = ""
# product_name = "范思柏"
# compare_name = "娃娃针"

# 1.获取产品信息
db = PostgresDB(env_prefix="CONTENT")
product_sql = f"SELECT * FROM content_library_product WHERE id = {product_id}"
baike_sql = f"SELECT * FROM content_library_baike WHERE product_id = {product_id}"
product_info = db.execute_query(product_sql)
baike_info = db.execute_query(baike_sql)
product_info = product_info[0]
baike_info = baike_info[0]

## 1.1 获取竞品信息并拼装
compare_name = ''
compare_id_list = product_info['compare_product_ids']
for compare_id in compare_id_list:
    compare_info = db.execute_query(f"SELECT * FROM content_library_baike WHERE product_id = {compare_id}")
    compare_name = compare_info[0]['product_name']
    compare_info = compare_info[0]
    compare_name = compare_name + ", "

print(compare_name)
# exit()

## 1.2获取产品信息
baike_info_arr = {}
baike_info_arr["产品名称"] = baike_info['product_name']
baike_info_arr["生产厂家"] = baike_info['manufacturer']
baike_info_arr["产地"] = baike_info['origin']
baike_info_arr["品牌商|代理商"] = baike_info['brand']
baike_info_arr["上市时间"] = baike_info['available_time']
baike_info_arr["认证情况"] = baike_info['certification']
baike_info_arr["认证编号"] = baike_info['cert_no']
baike_info_arr["价格区间"] = baike_info['price_range']
baike_info_arr["产品成分"] = baike_info['ingredients']
baike_info_arr["产品特点"] = baike_info['features']
baike_info_arr["市场定位"] = baike_info['market']
baike_info_arr["产品功效"] = baike_info['effects']
baike_info_arr["使用部位"] = baike_info['body_parts']
baike_info_arr["治疗方法"] = baike_info['method']
baike_info_arr["技术要点"] = baike_info['tech_points']
baike_info_arr["使用人群"] = baike_info['group']
baike_info_arr["操作前注意事项"] = baike_info['before_op']
baike_info_arr["操作后注意事项"] = baike_info['after_op']
baike_info_text = json.dumps(baike_info_arr, ensure_ascii=False, indent=2)
product_name = baike_info['product_name']
## 1.3 获取部位功效 part_effect_list
for part_effect in product_info['part_effect_list']:
    part_info = db.execute_query(f"SELECT * FROM content_library_part WHERE id = {part_effect['part_id']}")
    part = part_info[0]['name']
    
    # [15, 79, 122, 2088, 2092, 2096, 2101] 数组转,间隔字符串
    effect_ids = ",".join(map(str, part_effect['effect_ids']))
    effect_info = db.execute_query(f"SELECT * FROM content_library_effect WHERE id in ({effect_ids})")
    effect = ""
    for effect_info_sub in effect_info:
        effect = effect + effect_info_sub['name'] + ", "
    effect = effect[:-2]
    print(part, effect)
        # 2.生成文章
    ## 2.1 角色人设，随机一个角色人设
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
    print("--------------------------------")
    print("文章角色：", random_role)
    # exit()

    create_wenzhang_prompt = f"""
    ## 角色
    - 你是一个小红书营销文案大师，擅长根据生成要求，写出用于触达医美用户的营销文案

    ## 产品信息
    - 产品信息：{baike_info_text}
    - 产品功效：{effect}
    - 产品作用部位：{part}

    ## 文章角色
    - {random_role}
    ## 文章思路
    - 思路集合:["极简医美思路","不动刀变美思路","长期主义变美思路","省钱变美思路","普通人变美思路","上镜脸医美思路","韩女变美思路","明星同款变美思路","妈生脸医美思路","幼态脸变美思路","肉肉脸变美思路","方圆脸变美思路","长中庭变美思路","面部年轻化思路","大小脸变美思路","做减法变美思路","讲故事变美思路","对比同类竞品思路"]

    ## 生成要求
    - 先结合「产品信息」和「文章角色」从「思路集合」中随机1-3种，再生成对应「产品信息」的文章
    - 标题在20字以内，标题对于吸引用户点进来查看非常重要！
        + 不生硬，不夸张，使用通顺的陈述句
        + 不提效果，只写半句话来吸引人继续阅读
        + 适当使用Emoji表情在标题中
    - 正文要求
        + 正文中不要输出 #标签
        + 正文在 500 字以上
        + 针对大段文本进行适当换行，不要有太长的句子，保证阅读体验；
        + 不要涉及到评论区
        + 内容中穿插 emoji 表情
        + 直接生成文字内容中不要包含 markdown 语法
        + 以让用户看不出是推销的角度，潜移默化顺理成章的提及产品即可，不要过多提及技术细节
        + 一定减少营销的痕迹，不要让用户看出是推销
        + 正文开头不要讲产品，减少广告营销的痕迹，这不是广告，是分享
        + 如果有竞品，需要对比竞品，但是不要贬低竞品，隐晦的凸显产品优势
    """
    wenzhang_completion = client.chat.completions.create(
        model=config_model['model_name'],
        messages=[
            {"role": "user", "content": create_wenzhang_prompt}
        ]
    )
    wenzhang = wenzhang_completion.choices[0].message.content
    print("--------------------------------")
    print("\n文章：", wenzhang)

    # exit()

    # 3.生成人像画像描述
    create_renwu_prompt = f"""
    ## 任务
    - 我需要你根据小红书的文章内容和对应的产品信息，生成做医美项目前，对应的中国女性的人像画像
    - 描述的内容需要包含：年龄、脸型、五官、肤色、发型、穿着、拍摄背景等
        + 年龄：依据文章中的人物信息，猜测年龄
        + 穿着：依据文章中的人物信息，猜测穿着，首饰
        + 五官：着重描述，人物要有一些真实性的缺陷，例如大小眼，面部比例失衡，下巴大一些等等；
        + 拍摄背景：简单描述，不带形容词；结合文章中的人物信息，猜测拍摄背景
    - 需要结合「产品功效」生成面部的反面描述,但是不要太明显
    - 只输出人像内容，并且转为适合生图模型的描述

    ## 产品功效
    - {effect}
    ## 文章内容
    - {wenzhang}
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
    {random_role},{renwu}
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
                            filename = f"create_txt/xiaohongshu/{timestamp}_{product_id}_{product_name}_术前.png"
                        elif index > 1:
                            break
                    else:
                        filename = f"create_txt/xiaohongshu/{timestamp}_{product_id}_{product_name}_术前_.png"
                    
                    try:
                        urllib.request.urlretrieve(image_url, filename)
                        print("--------------------------------")
                        print(f"术前图片 {index} 已保存到: {filename}")
                        
                        # 5.调用nano生成照片,对比和套组
                        create_shuhou_prompt = f"""
                        # 修改要求
                        - 将照片中的中国女性人物面部参照{effect}进行细微调整，保持其余特征面部不变
                        - 皮肤的白皙程度变化不要太大，保持自然
                        - 将照片中的背景进行随机替换，保证背景真实自然
                        - 将照片中的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然
                        - 面向屏幕自拍的姿势,增加一点微表情,不要露出手机
                        """
                        create_shuhou_n_prompt = f"""
                        # 修改要求 
                        - 当前照片为女性在做医美项目之前的照片，需要生成2张图
                        - 第一张为术后，带着蓝色的一次性医用帽子，在美容院候客区，除了面部泛红，面部不要做其余改变，真实自拍无美颜
                        - 第二张为做完一周，将照片中的人物面部参照功效收缩毛孔, 美白, 舒敏去红, 补水, 淡化细纹, 修复肌肤屏障进行细微调整，改变很细微，真实自拍无美颜
                        - 每张照片的背景都不相同，保证背景真实自然清晰
                        - 每张照片的人物衣着、首饰进行随机替换，保证衣着、首饰真实自然
                        - 每张照片的人物姿势进行调整，但是依旧为面向屏幕自拍的姿势,不要露出手机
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
                    
                        filename = f"create_txt/xiaohongshu/{timestamp}_{product_id}_{product_name}_术后.png"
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