import http.client
import json
import base64
import os
import time
import random
import requests
import urllib.request
from feishu_doc import upload_image, write_bitable_record

def download_image(image_url: str, filepath: str) -> None:
    response = requests.get(image_url, stream=True, timeout=30)
    response.raise_for_status()

    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "wb") as image_file:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                image_file.write(chunk)

# 跑脚本次数
run_count = 4
for i in range(run_count):
    timestamp = time.strftime("%Y%m%d%H%M%S")
    person = []

    error_human_tag_list = [
        {"type":"填充","中文": "下巴后缩", "英文": "receded chin"},
        {"type":"填充","中文": "面中凹陷", "英文": "sunken midface"},
        {"type":"填充","中文": "太阳穴凹陷", "英文": "hollow temples"},
        {"type":"填充","中文": "颧骨扁平", "英文": "flat cheekbones"},
        {"type":"填充","中文": "眉弓扁平", "英文": "flat eyebrow arch"},
        {"type":"填充","中文": "额头扁平", "英文": "flat forehead"},
        {"type":"填充","中文": "面颊凹陷", "英文": "sunken cheeks"},
        {"type":"填充","中文": "鼻部扁平凹陷", "英文": "flat and concave nose"},
        {"type":"填充","中文": "鼻部山根凹陷", "英文": "nose root depression"},
        {"type":"填充","中文": "鼻尖短小", "英文": "short nose tip"},
        {"type":"填充","中文": "鼻小柱短小", "英文": "short nasal columella"},
        {"type":"填充","中文": "鼻基底凹陷", "英文": "depressed nasal base"},
        {"type":"填充","中文": "嘴唇薄", "英文": "thin lips"},
        {"type":"填充","中文": "耳部薄", "英文": "thin ears"},
        {"type":"填充","中文": "泪沟凹陷", "英文": "hollow tear troughs"},
        {"type":"填充","中文": "眼窝凹陷", "英文": "hollow eye sockets"},

        {"type":"皱纹类","中文": "眼部鱼尾纹", "英文": "crows feet"},
        {"type":"皱纹类","中文": "川字纹", "英文": "frown lines"},
        {"type":"皱纹类","中文": "抬头纹", "英文": "forehead lines"},
        {"type":"皱纹类","中文": "法令纹", "英文": "nasolabial folds"},
        {"type":"皱纹类","中文": "木偶纹", "英文": "marionette lines"},
        {"type":"皱纹类","中文": "眼周细纹", "英文": "fine lines around eyes"},
        {"type":"皱纹类","中文": "口周细纹", "英文": "perioral wrinkles"},
        {"type":"皱纹类","中文": "颈部皱纹", "英文": "neck wrinkles"},

        {"type":"紧致提升","中文": "苹果肌下垂", "英文": "sagging apple zone"},
        {"type":"紧致提升","中文": "面颊下垂", "英文": "sagging cheeks"},
        {"type":"紧致提升","中文": "口角下垂", "英文": "downturned mouth corners"},
        {"type":"紧致提升","中文": "口角囊袋", "英文": "perioral mound"},
        {"type":"紧致提升","中文": "眼部下垂", "英文": "sagging eyes"},
        {"type":"紧致提升","中文": "颊脂肪外扩", "英文": "buccal fat prominence"},

        {"type":"溶脂吸脂","中文": "双下巴", "英文": "double chin"},
        {"type":"溶脂吸脂","中文": "面部脂肪堆积", "英文": "facial fat accumulation"},
        {"type":"溶脂吸脂","中文": "下颌缘边界不清晰", "英文": "unclear mandibular margin boundary"},

        {"type":"面部细节类","中文": "眼袋明显", "英文": "obvious eye bags"},
        {"type":"面部细节类","中文": "黑眼圈明显", "英文": "obvious dark circles"},
    ]

    special_tag_list = [
        {
            "眉毛":[
                "标准眉","平眉","柳叶眉","剑眉","一字眉","拱形眉","弧形眉","高挑眉","下垂眉",
                "浓眉","细眉","短眉","长眉","粗平眉","细长眉","自然眉","斜挑眉","八字眉",
                "雾状眉","野生眉","柔和弧眉","眉毛微卷","粗直眉","略带弧度的粗眉","细弯眉",
                "眉峰圆润眉","眉峰尖锐眉","眉尾微翘眉","眉尾略短眉","眉尾略长眉","眉间距适中",
                "眉间距略宽","眉间距略窄","眉色自然深棕","眉色浅棕偏灰","眉色偏黑","眉色偏浅黄棕",
                "眉毛线条柔和"
            ]
        },
        {
            "眼型":[
                "杏眼","丹凤眼","桃花眼","圆眼","细长眼","下垂眼型","上挑眼型","平直眼型","狭长眼",
                "宽大眼","微眯眼","内眦略窄眼型","外眦略宽眼型","眼尾外扩型","眼尾收束型",
                "上睑较厚型","上睑较薄型","卧蚕明显型","眼裂较长型","眼裂较短型","深眼窝型",
                "浅眼窝型","双眼皮明显型","内双眼型","单眼皮型","外双眼型",
                "隐形双眼型","宽眼距型","窄眼距型","标准眼距型","内眼角略圆型",
                "外眼角略尖型","外眼角平缓型","上睑线条柔和型","下睑微弧型","眼尾微翘型","眼尾略垂型",
                "眼形对称型","略不对称眼型","平衡比例眼型","神态自然眼型"
            ]
        },
        {
            "服装风格": [
                "白衬衫","灰色针织毛衣","黑色西装外套","蓝色牛仔衬衫","浅粉T恤",
                "米色风衣","白色高领毛衣","蓝色职业衬衫","灰白混色卫衣","棕色针织开衫",
                "白色高领毛衣",
                "蓝色职业衬衫","灰色运动服","浅卡其衬衫","格纹上衣","白色POLO衫",
                "无袖针织背心","简约衬衫裙","V领毛衣","黑色吊带","宽松毛衣",
                "浅绿色衬衫","蓝色针织短袖","棕色夹克","条纹衬衫","驼色毛呢外套",
                "条纹衬衫",
                "驼色毛呢外套","居家睡衣","无图案T恤","灰色开衫","工作制服",
                "黑色皮夹克","白色短款上衣","牛仔马甲","棉麻宽松衬衫","奶油色针织套头衫",
                "米色背心外搭","象牙白蕾丝上衣","珊瑚粉针织衫","咖色连帽卫衣",
                "淡蓝色衬衫裙","杏色打底衫","烟灰色西装马甲","雾紫高领针织衫",
                "深蓝牛仔外套","棕褐色皮衣","奶茶色毛衣","藕粉色雪纺衬衫",
                "香草白针织上衣","灰蓝色防晒外套","藏青色针织套头","白色薄款衬衫",
                "奶咖开衫","米灰针织背心","焦糖色卫衣","天蓝色运动外套",
                "烟粉色雪纺上衣",
                "石墨灰T恤","暖米白针织连帽衫","酒红色针织毛衣","豆绿短袖衬衫",
                "深灰西装外套","奶黄色针织套头衫","军绿色夹克","驼棕色风衣外套",
                "白色打底针织衫","云灰卫衣","砂粉短款上衣","亚麻质感浅灰衬衫",
                "烟玫瑰色真丝衬衫","白色泡泡袖上衣","奶油白针织罩衫","湖蓝色雪纺衬衫",
                "豆沙色针织背心","栗棕色长款开衫","米白双排扣西装","香槟色真丝吊带",
                "黑色高领针织衫","深卡其防风外套","浅灰羊毛衫","蓝白条纹POLO衫",
                "杏仁米针织短袖","象牙白泡泡袖衬衫","烟蓝牛仔短外套","咖啡色皮质短夹克",
                "奶灰针织连帽上衣","米粉雪纺衬衣","白色露肩短袖","沙色V领针织衫",
                "藕紫轻薄风衣","棕咖短款针织衫","海盐蓝防晒衣","棉质白色打底衫",
                "米驼长袖T恤","暖灰针织套头衫","珍珠白雪纺衬衣","浅蓝短袖衬衫",
                "奶金色短款上衣","沙棕色针织长袖"
            ]
        },
        {
            "发型特征": [
                "中分直发", "齐肩卷发", "高马尾", "低丸子头", "短发耳上", "微卷发尾",
                "发丝轻微毛躁", "刘海偏右", "刘海偏左", "空气刘海", "半扎发",
                "散发贴脸", "自然波浪卷", "厚重齐刘海", "头顶略塌", "发根蓬松",
                "染棕发色", "染酒红发色", "乌黑亮发", "头发略油", "发尾干枯",
                "中长发", "长发过肩", "短发齐下巴"
            ]
        },
        {
            "环境背景": [
                "白墙背景", "灰墙背景", "木门背景", "浅木色衣柜", "卧室环境",
                "浴室镜面", "书架背景", "淡黄色墙面", "窗边光线", "办公桌旁",
                "客厅沙发后", "厨房灯光", "床头背景", "植物旁边", "墙上挂画",
                "门框阴影", "窗帘半拉", "白色瓷砖墙", "镜前自拍", "储物柜旁",
                "电灯直射", "背光环境", "自然光透进", "天花板反光", "侧窗光照",
                "客厅落地灯旁","卧室床尾长凳","开放式书房电脑桌",
                "玄关换鞋凳","餐厅原木餐桌","厨房中岛操作台",
                "衣帽间穿衣镜前",
                "洗手台大理石台面","阁楼斜顶天窗下","地下室储物架旁",
                "客房床头壁灯","儿童房玩具架","家庭影院沙发",
                "钢琴室落地窗",
                "健身房自由重量区","美容院洁面床",
                "瑜伽房全身镜","舞蹈房把杆前","电竞房曲面屏","实验室通风橱",
                "手术室无影灯下","医院候诊区排椅","牙科诊室治疗椅","会议室长桌","董事长办公室书柜",
                "开放式工位区","共享办公茶水间",
                "图书馆阅览桌","自习室安静区","教室黑板前",
                "实验教室试验台","演讲厅讲台","音乐教室钢琴旁",
                "摄影教室灯架","画廊白盒展厅","博物馆展柜前","咖啡馆手冲吧台",
                "书店阅读沙发","面包店展示柜","花店冷柜前",
                "化妆品专柜镜面","鞋店试穿座","眼镜店试戴镜",
                "珠宝店灯箱柜","服装店试衣镜","商场电梯口",
                "餐厅卡座","星级酒店大堂沙发","酒店走廊壁灯","酒店客房落地窗",
                "自助早餐厅取餐台","机场贵宾休息室","高铁商务座舱",
                "飞机客舱过道","地铁换乘大厅","巴士内部靠窗座",
                "汽车展厅样车旁","赛车场维修车库","机车车库工具墙",
                "停车场地下层","室内泳池岸边","温泉泡池旁",
                "水族馆触摸池","植物温室花房长廊","玻璃花房长桌",
                "屋顶温室休息区","艺术培训教室画架","手工布艺坊裁布台",
                "陶瓷展厅旋转台","灯具展厅样品墙","家具展厅沙发区",
                "宠物店展示笼","宠物美容室洗护台","银行柜台前",
                "邮局窗口","市政服务中心取号机"
            ]
        }
    ]
    #-----------------------------------

    # 年龄
    person_age = random.randint(20, 30)
    print("年龄为："+person_age.__str__())

    # 程度
    severity_list = [
        # "slight", 
        # "moderately",
        # "severe"
    ]
    #-----------------------------------

    # error_human_tag_list 随机选择 3-6 个，只用到里面的英文，special_tag_list 每一个子选项随机选择一个，只用到里面的 value
    error_human_tag_count = random.randint(1, 3)
    selected_error_tags = random.sample(error_human_tag_list, k=error_human_tag_count)
    selected_error_tags_str = []
    for error_human_tag in selected_error_tags:
        severity = random.choice(severity_list) if severity_list else ""
        if severity:
            print(error_human_tag['type'] + ":" + error_human_tag['中文'] + " " + severity)
        else:
            print(error_human_tag['type'] + ":" + error_human_tag['中文'])
        selected_error_tags_str.append(error_human_tag['中文'])
        person.append(severity + " " + error_human_tag['英文'])

    special_tag_str_parts = []
    for special_tag_group in special_tag_list:
        tag_category, candidates = next(iter(special_tag_group.items()))
        special_tag = random.choice(candidates)
        print(tag_category, ":", special_tag)
        special_tag_str_parts.append(f"{tag_category}:{special_tag}")
        person.append(special_tag)

    special_tag_str = ", ".join(special_tag_str_parts)
    # 转为字符串
    person_str = ", ".join(person)

    ## 单角度漂亮小姐姐 seedream
    original_prompt = f"""
    一个中国美女正面全脸照，高颅顶，精致五官，中分，圆脸，下巴不明显
    """ 

    ## 多角度漂亮小姐姐 gpt
    # original_prompt = f"""
    # # 整体要求
    # 帮我创建{person_age}岁中国漂亮美女自拍 iPhone 照片,正面和侧面在一张图内左右分布，没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，不要露出手机。

    # # 皮肤细节
    # makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

    # # 人物描述
    # {person_str}
    # """ 

    ## 多角度普通人
    # original_prompt = f"""
    # # 整体要求
    # 帮我创建具有面部瑕疵的{person_age}岁中国女性自拍 iPhone 照片,正面和侧面在一张图内左右分布，没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，整体效果平庸得令人发指。不要露出手机。

    # # 皮肤细节
    # makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

    # # 人物描述
    # {person_str}
    # """ 
    ## 单角度普通人
    # original_prompt = f"""
    # # 整体要求
    # 帮我创建一张具有面部瑕疵的{person_age}岁中国女性自拍 iPhone 照片,没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，整体效果平庸得令人发指。不要露出手机。

    # # 皮肤细节
    # makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

    # # 人物描述
    # {person_str}
    # """ 

    print("original_prompt:----------------", original_prompt)

    ## evolink--------------------
    url = "https://api.evolink.ai/v1/images/generations"

    ## gpt
    # payload = {
    #     "model": "gpt-4o-image",
    #     "prompt": original_prompt,
    #     "n": 1,
    #     "size": "1536x1024",
    #     "quality": "hd", # 'standard' or 'hd'
    #     "response_format": "url"
    # }

    ## seedream
    payload = {
        "model": "doubao-seedream-4.0",
        "prompt": original_prompt,
        "n": 1,
        "size": "3328x4992",
    }
    headers = {
        "Authorization": "",
        "Content-Type": "application/json"
    }
    response = requests.post(url, json=payload, headers=headers)
    data = response.json()
    print(data)
    task_id = data['id']
    print("task_id:", task_id)

    poll_interval = 2
    max_wait_seconds = 300
    status_url = f"https://api.evolink.ai/v1/tasks/{task_id}"
    deadline = time.time() + max_wait_seconds
    image_saved = False

    while time.time() < deadline:
        time.sleep(poll_interval)

        try:
            poll_response = requests.get(status_url, headers=headers, timeout=30)
            poll_response.raise_for_status()
            data = poll_response.json()
        except Exception as poll_error:
            print(f"❌ 轮询任务状态失败: {poll_error}")
            continue

        status = data.get('status')
        if status == 'failed':
            print(f"❌ 任务执行失败: {data}")
            break

        if status != 'completed':
            continue

        results = data.get('results') or []
        if not results:
            print(f"❌ 任务完成但未返回图片: {data}")
            break

        for result in results:
            if isinstance(result, dict):
                image_url = result.get("url") or result.get("image_url")
            else:
                image_url = result

            if not image_url:
                print(f"❌ 下载图片失败: 无效的结果: {result}")
                continue

            filename = f"create_txt/business_case/huanzhe/{timestamp}.png"

            try:
                download_image(image_url, filename)
                print(f"✅ 图片已保存到: {filename}")
                image_saved = True
                break
            except Exception as download_error:
                print(f"❌ 下载图片失败: {download_error}")

        if image_saved:
            break

    # if not image_saved:
    #     print("⚠️ 未能在指定时间内保存图片")
    #     continue

    # try:
    #     image_token = upload_image(f"create_txt/business_case/huanzhe/{timestamp}.png")
    # except Exception as upload_error:
    #     print(f"❌ 图片上传失败，跳过当前记录: {upload_error}")
    #     continue

    # if not image_token:
    #     print("❌ 未获取到图片token，跳过当前记录")
    #     continue

    # # 生成看脸报告


    # # 最后写入记录
    # record_data = {
    #     "编号": timestamp,
    #     "年龄": person_age,
    #     "术前正面": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
    #     "出图症状": selected_error_tags_str,  # 多维表格多选字段
    #     "人物描述": special_tag_str,
    #     "模型": "seedream",
    # }
    # try:
    #     write_bitable_record(record_data)
    # except Exception as write_error:
    #     print(f"❌ 写入飞书失败，跳过当前记录: {write_error}")
    #     continue
