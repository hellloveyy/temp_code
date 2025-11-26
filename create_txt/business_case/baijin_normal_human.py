import http.client
import json
import base64
import os
import time
import random
import requests
import urllib.request
from feishu_doc import upload_image, write_bitable_record

# 下载图片
def download_image(image_url: str, filepath: str) -> None:
    response = requests.get(image_url, stream=True, timeout=30)
    response.raise_for_status()

    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "wb") as image_file:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                image_file.write(chunk)

# 跑脚本次数
run_count = 10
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

        {"type":"皮肤类","中文": "毛孔粗大", "英文": "enlarged pores"},
        {"type":"皮肤类","中文": "痘印", "英文": "acne scars"},
        {"type":"皮肤类","中文": "粉刺", "英文": "pimples"},
        {"type":"皮肤类","中文": "色斑", "英文": "pigmentation spots"},
        {"type":"皮肤类","中文": "肤色不均", "英文": "uneven skin tone"},
        {"type":"皮肤类","中文": "粗糙", "英文": "rough skin texture"},
        {"type":"皮肤类","中文": "暗沉", "英文": "dull complexion"},
        {"type":"皮肤类","中文": "蜡黄", "英文": "sallow tone"},
        {"type":"皮肤类","中文": "泛红", "英文": "redness"},
        {"type":"皮肤类","中文": "灰白", "英文": "pale grayish tone"},
        {"type":"皮肤类","中文": "油光", "英文": "oily shine"},
        {"type":"皮肤类","中文": "干燥", "英文": "dryness"},
        {"type":"皮肤类","中文": "气色差", "英文": "tired complexion"},
        {"type":"皮肤类","中文": "黑头", "英文": "nose blackheads"},
        {"type":"皮肤类","中文": "红血丝", "英文": "redness"},
    ]

    special_tag_list = [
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
            "面部缺陷":[
                "眉毛高低不一","鼻梁偏斜","下巴偏左","嘴角高低差","左右法令纹不对称","眼型不对称",
            ]
        },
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
            "发型特征": [
                "中分直发", "齐肩卷发", "高马尾", "低丸子头", "短发耳上", "微卷发尾",
                "发丝轻微毛躁", "刘海偏右", "刘海偏左", "空气刘海", "半扎发",
                "散发贴脸", "自然波浪卷", "厚重齐刘海", "头顶略塌", "发根蓬松",
                "染棕发色", "染酒红发色", "乌黑亮发", "头发略油", "发尾干枯",
                "中长发", "长发过肩", "短发齐下巴"
            ]
        },
        {
            "细节特征": [
                "面部无痣无斑","左脸有痣", "右脸有痣", "下巴有痣", "右眼下浅痣", "鼻梁有淡雀斑",
                "脸颊轻微雀斑", "眉间小痣", "嘴角小痣", "额头细小痣", "耳后小痣",
                "左颧骨浅雀斑", "右颧骨雀斑", "鼻尖有痣", "下唇边痣", "发际线处小痣",
                "皮肤轻微疤痕", "鼻梁细小痣", "面颊一颗痣", "眼下泪痣", "下巴右侧浅痣"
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
    isBeauti = True

    # 如果是beauti 去掉服装风格
    if isBeauti:
        special_tag_list = [group for group in special_tag_list if "环境背景" not in group]
        special_tag_list = [group for group in special_tag_list if "服装风格" not in group]
    #-----------------------------------

    # 年龄
    if isBeauti:
        person_age = random.randint(20, 30)
    else:
        person_age = random.randint(20, 40)
    print("年龄为："+person_age.__str__())

    # 程度
    severity_list = [
        # "slight",
        # "moderately",
        # "severe"
    ]
    #-----------------------------------

    # error_human_tag_list 随机选择 3-6 个，只用到里面的英文，special_tag_list 每一个子选项随机选择一个，只用到里面的 value
    error_human_tag_count = random.randint(2, 3)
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

    # print(selected_error_tags_str)
    # exit()
    # 拼接所有tag字符串
    special_tag_str_parts = []
    for special_tag_group in special_tag_list:
        tag_category, candidates = next(iter(special_tag_group.items()))
        special_tag = random.choice(candidates)
        print(tag_category, ":", special_tag)
        special_tag_str_parts.append(f"{special_tag}")
        person.append(special_tag)

    special_tag_str = ", ".join(special_tag_str_parts)
    # print(special_tag_str)
    # exit()
    # 转为字符串
    person_str = ", ".join(person)

    # jiaodu = ["自拍","半臂距离自拍","上半身自拍"]
    # sex = ["男性","漂亮美女"]

    if isBeauti:
        original_prompt = f"""
        {timestamp}
        # 整体要求
        生成做完医美项目的{person_age}岁,mainland Chinese beautiful women::1.5,自拍 iPhone 照片，正面治疗前后对比图，在一张图内左右分布，增加一些瑕疵保证真实性，不要露出手机，对比效果真实自然，不夸张。不生成任何文字。

        # 人物描述
        facial volume loss in the mid-face,{special_tag_str},solid light grey background,identical face structure and features, same pose,slightly different hairstyles hairstyles, different clothing and jewelry, maintain consistency in the neck,

        # 图像质量
        straight-on portrait,high resolution 4k, film-like grain, pbr realistic,

        # 皮肤细节
        makeup-free::1.5, authentic bare-faced skin, visible pores,ultra-detailed skin texture, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

        not Korean, not Japanese, not Western, not mixed-race
        """
    else:
        ## 多角度漂亮小姐姐 gpt
        original_prompt = f"""
        # 整体要求
        帮我创建{person_age}岁中国漂亮美女自拍 iPhone 照片,正面和侧面在一张图内左右分布，没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，不要露出手机。

        # 皮肤细节
        makeup-free::1.5, authentic bare-faced skin, visible pores, ultra-detailed skin texture,no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

        # 人物描述以及面部特征
        {person_str}
        """ 
        
    print("original_prompt:----------------", original_prompt)

    # zoopcool
    payload = json.dumps({
        "prompt": original_prompt,
        "n": 1,
        "size": "1536x1024",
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
    # data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/6310dfc8-6e38-4062-aaa6-1cf6e1361d98.png"},{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/7bf82556-1a31-481a-a664-a06d60de828b.png"}],"created":1754379298}
    ## 下载图片到脚本同级目录，并修改名称为huanzhe/{person_age}.png
    try:
        import urllib.request
        
        # 确保目录存在
        os.makedirs("create_txt/business_case/huanzhe", exist_ok=True)
        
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
                            filename = f"create_txt/business_case/huanzhe/{timestamp}.png"
                        elif index > 1:
                            break
                    else:
                        filename = f"create_txt/business_case/huanzhe/{timestamp}.png"
                    
                    try:
                        urllib.request.urlretrieve(image_url, filename)
                        print(f"✅ 图片 {index} 已保存到: {filename}")
                    except Exception as download_error:
                        print(f"❌ 下载第 {index} 张图片失败: {download_error}")
                else:
                    print(f"❌ 第 {index} 个数据项缺少URL字段")
                    
        else:
            print(f"❌ 数据格式错误，无法找到图片URL: {response_data}")
            
    except Exception as e:
        print(f"图片下载错误: {e}")
        continue

    # 最终的图片需要中间剪切，拆分成两张图
    # 中间剪切，拆分成两张图
    import cv2
    import numpy as np

    # 读取图片
    image = cv2.imread(f"create_txt/business_case/huanzhe/{timestamp}.png")

    # 中间剪切，拆分成两张图
    cv2.imwrite(f"create_txt/business_case/huanzhe/{timestamp}_front.png", image[:, :image.shape[1]//2])
    cv2.imwrite(f"create_txt/business_case/huanzhe/{timestamp}_side.png", image[:, image.shape[1]//2:])

    image_token = upload_image(f"create_txt/business_case/huanzhe/{timestamp}.png")
    image_token_front = upload_image(f"create_txt/business_case/huanzhe/{timestamp}_front.png")
    image_token_side = upload_image(f"create_txt/business_case/huanzhe/{timestamp}_side.png")

    # 生成看脸报告


    # 最后写入记录
    if isBeauti:
        record_data = {
            "编号": timestamp,
            "年龄": person_age,
            "前后对比": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
            "术前对比": [{"file_token": image_token_front}],  # 图片字段需传 file_token 列表
            "术后对比": [{"file_token": image_token_side}],  # 图片字段需传 file_token 列表
            "模型": "gpt",
        }
    else:
        record_data = {
            "编号": timestamp,
            "年龄": person_age,
            "术前多角度": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
            "术前正面": [{"file_token": image_token_front}],  # 图片字段需传 file_token 列表
            "术前侧面": [{"file_token": image_token_side}],  # 图片字段需传 file_token 列表
            "出图症状": selected_error_tags_str,  # 多维表格多选字段
            "人物描述": special_tag_str,
            "模型": "gpt",
        }
    write_bitable_record(record_data)
    # exit()

    


## evolink--------------------
# url = "https://api.evolink.ai/v1/images/generations"

# # gpt
# payload = {
#     "model": "gpt-4o-image",
#     "prompt": original_prompt,
#     "n": 1,
#     "size": "1536x1024",
#     "quality": "hd", # 'standard' or 'hd'
#     "response_format": "url"
# }

# headers = {
#     "Authorization": "",
#     "Content-Type": "application/json"
# }
# response = requests.post(url, json=payload, headers=headers)
# data = response.json()
# print(data)
# task_id = data['id']
# print("task_id:", task_id)

# poll_interval = 5
# max_wait_seconds = 300
# status_url = f"https://api.evolink.ai/v1/tasks/{task_id}"
# deadline = time.time() + max_wait_seconds
# image_saved = False

# while time.time() < deadline:
#     time.sleep(poll_interval)

#     try:
#         poll_response = requests.get(status_url, headers=headers, timeout=30)
#         poll_response.raise_for_status()
#         data = poll_response.json()
#     except Exception as poll_error:
#         print(f"❌ 轮询任务状态失败: {poll_error}")
#         continue

#     status = data.get('status')
#     if status == 'failed':
#         print(f"❌ 任务执行失败: {data}")
#         break

#     if status != 'completed':
#         continue

#     results = data.get('results') or []
#     if not results:
#         print(f"❌ 任务完成但未返回图片: {data}")
#         break

#     for result in results:
#         if isinstance(result, dict):
#             image_url = result.get("url") or result.get("image_url")
#         else:
#             image_url = result

#         if not image_url:
#             print(f"❌ 下载图片失败: 无效的结果: {result}")
#             continue

#         filename = f"create_txt/business_case/huanzhe/{timestamp}.png"

#         try:
#             download_image(image_url, filename)
#             print(f"✅ 图片已保存到: {filename}")
#             image_saved = True
#             break
#         except Exception as download_error:
#             print(f"❌ 下载图片失败: {download_error}")

#     if image_saved:
#         break

# if not image_saved:
#     print("⚠️ 未能在指定时间内保存图片")