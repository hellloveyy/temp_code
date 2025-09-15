import http.client
import json
import base64
import os
import time
import random
import pandas as pd
from datetime import datetime

# # ========================================== 生成图片 ==========================================
# # 1.初始化变量
# ## 部位
part = "面部"
# ## 功效
effect = "祛痘祛痘印"
# ##时间戳
timestamp = random.randint(10000, 99999).__str__()+'_'+time.strftime("%S%M%H%Y%m%d", time.localtime())
# ## 随机数
random_number = random.randint(28, 45)

# 2.生成案例 人物描述 + 效果描述 （部位、功效、产品）
create_person_prompt = f"""
{timestamp}

## 任务要求
- 我需要1个针对中国女性的，{part}部位的描述的说明，以及针对当前女性使用某一款医美产品后的体验说明，以女性第一人称角度描述；
- 这个女性使用了医美产品，治疗了部位{part}、产生了功效{effect}
- 眼部描述要求：一定要具有随机性和差异性，使用不同的种子，{random_number}岁，用于生成完全不一样的{part}部位照片，{part}部位要明显
- 体验说明要求：以女性第一人称角度，描述使用该产品后的体验，例如效果、过程、注意事项等；适当的副作用可以简单提一下，一带而过，但是一定要说到恢复，不要提到硬块硬结；
- 术前针对产品症状的客观描述，以短句的形式，用于后续调用模型生成图片使用，不超过 20个字
- 术后针对产品效果的客观描述，以短句的形式，用于后续调用模型生成图片使用，不超过 25个字
- 根据对应的部位、功效，判断当前效果最好的照片展示部位为正面、侧面
## 返回示例
{{
    "person": "杨阳｜34 岁｜圆脸｜单眼皮细长眼、内眦饱满；鼻梁与鼻根偏低、鼻翼稍宽；厚唇、人中短、下巴圆钝；皮肤自然偏黄，法令纹极浅、右脸颊有一颗小痣、毛孔明显；空气刘海+齐肩微卷，松散发丝遮耳；素颜轻抿嘴；",
    "person_age": "34 岁",
    "person_name":"杨阳",
    "person_description": "34的我做完一个月后感觉脸小了一点。最大的感受就是皮贴骨了.脸变得紧致了。不能说有太大的变化.但每次照镜子自己看着舒服一些这就够了.本人要求没那么高.有一点效果就觉得没白做.照片是苹果原相机后置.无任何美颜。现在摸着下额缘的地方还是有点疼.不能用太大劲儿去洗脸.细纹这些还是有.毕竟只做了一次.多少有一点点改变就可以了.不能要求太多.总体来说这次还是比较成功的."
    "symptom_description":"面部轻度松弛，下颌缘模糊，法令纹较明显",
    "effect_description": "面部轻微上提，下颌缘轮廓稍清晰，法令纹略浅，木偶纹变浅",
    "show_way": "正面"
}}
## 返回结构
- 以json格式返回；
- 只输出 json 回答内容；
{{
    "person": "",
    "person_age": "",
    "person_name":"",
    "person_description": "",
    "symptom_description": "",
    "effect_description": "",
    "person": "",
    "show_way": "",
}}
"""
headers = {
   'Authorization': '',
   'Content-Type': 'application/json'
}
create_person_payload = json.dumps({
   "model": "kimi-k2-turbo-preview",
   "messages": [
      {
         "role": "user",
         "content": create_person_prompt
      }
   ],
   "max_tokens": 4000,
   "temperature": 0.9
})
conn = http.client.HTTPSConnection("api.moonshot.cn")
conn.request("POST", "/v1/chat/completions", create_person_payload, headers)
res = conn.getresponse()
data = res.read()
# print(data.decode("utf-8"))
# exit()
# 返回结果打印 {"id":"019864e97f5f8fbb6f82aec73d351d13","choices":[{"finish_reason":"stop","index":0,"logprobs":null,"message":{"content":"{\n    \"person\": \"28 岁｜长脸｜右眼略大于左眼、轻微高低眉；山根低、鼻尖略翘；薄唇、人中偏长、下巴宽大且微前突；肤色冷白、两颊红血丝明显、法令纹深、木偶纹清晰；中分直发及锁骨、发尾毛躁；淡妆、嘴角自然下垂；\",\n    \"person_description\": \"做完超声炮整整三周，最大的惊喜是木偶纹真的淡了不少，自拍不用再把嘴角P上去了。过程比我想象疼，尤其下颌缘像被橡皮筋弹，做完当天肿得像仓鼠，冰敷了两天才消。现在洗脸还是避开颧骨，轻揉就行。脸整体往上提了一点，闺蜜说侧面线条利落些，但法令纹只是变浅，没完全消失。医生说一次只能改善5%，我想年底再做第二次。\",\n    \"symptom_description\": \"面部中度松弛，下颌缘松垮，法令纹与木偶纹明显，苹果肌轻微下移\",\n    \"effect_description\": \"提升比例 5%，面部整体轻微上提，下颌缘线条略收紧，法令纹与木偶纹稍变浅\"\n}","refusal":null,"role":"assistant","annotations":null,"audio":null,"function_call":null,"tool_calls":null}}],"created":1754039681,"model":"moonshotai/Kimi-K2-Instruct","object":"chat.completion","service_tier":null,"system_fingerprint":"","usage":{"completion_tokens":244,"prompt_tokens":483,"total_tokens":727,"completion_tokens_details":null,"prompt_tokens_details":null}}
person = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person"]
person_age = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_age"]
person_name = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_name"]
person_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["person_description"]
symptom_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["symptom_description"]
effect_description = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["effect_description"]
show_way = json.loads(json.loads(data.decode("utf-8"))["choices"][0]["message"]["content"])["show_way"]
print("人物描述:",person)
print("人物年龄:",person_age)
print("人物姓名:",person_name)
print("体验说明:",person_description)
print("症状描述:",symptom_description)
print("效果描述:",effect_description)
print("展示方式:",show_way)
# exit()

# 3.组装最终创建案例的提示词
create_case_prompt = f"""
{timestamp}
# 人物描述
<{person}>,一定要严格遵循人物面部特性,避开常见面部种子,
identical face structure and features, same pose, different clothing and jewelry, different hairstyles, maintain consistency in the neck,

# 整体要求
生成做完医美项目的中国女性用户，{show_way}治疗前后对比图,在一张图内左右分布,极其普通的中国女性自拍 iPhone,增加一些瑕疵保证真实性,不要露出手机,对比效果真实自然,不夸张.图片上不生成任何文字.
side-by-side comparison, before ← | → after, 

# 图像质量
straight-on portrait, solid light grey background, high resolution 4k, ultra-detailed skin texture, film-like grain, pbr realistic,
# 皮肤细节
makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,
# 对比要求
LEFT side (Before): <{symptom_description}>, subtle clinical lighting,

RIGHT side (After): same people,<{effect_description}>, identical lighting,no changes in neck or eyes, no changes in skin structure,
"""

print(create_case_prompt)

## 生成图像
payload = json.dumps({
   "prompt": create_case_prompt,
   "n": 1,
   "size": "1536x1024",
   "model": "gpt-image-1",
   "quality": "high",  # Options: "high", "medium", "low".Default: "auto".
   "response_format": "b64_json"  # Options: "url", "b64_json".Default: "url". gpt-image-1只支持 base64,url 为第三方自行保存，建议我方存储,后续修改为 b64_json
})
headers = {
   'Authorization': '',
   'Content-Type': 'application/json'
}
conn = http.client.HTTPSConnection("api.zoopcool.com")
conn.request("POST", "/v1/images/generations", payload, headers)
res = conn.getresponse()
data = res.read()
# url 返回结构
# data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/8d4ab759-eab6-46db-9e2a-b05dc56e6666.png"}],"created":1754376288}
# data = {"data":[{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/6310dfc8-6e38-4062-aaa6-1cf6e1361d98.png"},{"url":"https://midjourney-plus.oss-us-west-1.aliyuncs.com/sora/7bf82556-1a31-481a-a664-a06d60de828b.png"}],"created":1754379298}
## 下载图片到脚本同级目录，并修改名称为{timestamp}_{part}_{effect}.png
try:
    import urllib.request
    
    # 确保目录存在
    os.makedirs("create_txt/business_case", exist_ok=True)
    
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
    
    # 检查返回格式并相应处理
    if 'data' in response_data and len(response_data['data']) > 0:
        
        for index, image_data in enumerate(response_data['data'], 1):
            # 处理URL格式返回
            if 'url' in image_data:
                image_url = image_data['url']
                # 为多张图片添加序号后缀
                if len(response_data['data']) > 1:
                     # 只取第一张，第二张 break
                     if index == 1:
                        filename = f"create_txt/business_case/{timestamp}_{part}_{effect}.png"
                     elif index > 1:
                        break
                else:
                    filename = f"create_txt/business_case/{timestamp}_{part}_{effect}.png"
                
                try:
                    urllib.request.urlretrieve(image_url, filename)
                    print(f"✅ 图片 {index} 已保存到: {filename}")
                except Exception as download_error:
                    print(f"❌ 下载第 {index} 张图片失败: {download_error}")
            
            # 处理base64格式返回  
            elif 'b64_json' in image_data:
                base64_string = image_data['b64_json']
                print(f"🔍 Base64数据长度: {len(base64_string)}")
                print(f"🔍 Base64数据前50字符: {base64_string[:50]}")
                
                # 为多张图片添加序号后缀
                if len(response_data['data']) > 1:
                     # 只取第一张，第二张 break
                     if index == 1:
                        filename = f"create_txt/business_case/{timestamp}_{part}_{effect}.png"
                     elif index > 1:
                        break
                else:
                    filename = f"create_txt/business_case/{timestamp}_{part}_{effect}.png"
                
                try:
                    # 清理base64字符串（去除可能的换行符和空格）
                    base64_string = base64_string.strip().replace('\n', '').replace('\r', '').replace(' ', '')
                    
                    # 检查base64字符串是否有效
                    if len(base64_string) % 4 != 0:
                        # 补齐padding
                        base64_string += '=' * (4 - len(base64_string) % 4)
                        print(f"🔧 已补齐Base64 padding，新长度: {len(base64_string)}")
                    
                    # 解码base64并保存图片
                    image_binary = base64.b64decode(base64_string)
                    print(f"🔍 解码后图片二进制数据长度: {len(image_binary)}")
                    dir_name = os.path.dirname(filename)
                    os.makedirs(dir_name, exist_ok=True)
                    with open(filename, 'wb') as f:
                        f.write(image_binary)
                    print(f"✅ Base64图片 {index} 已保存到: {filename}")
                    
                except Exception as decode_error:
                    print(f"❌ Base64解码第 {index} 张图片失败: {decode_error}")
                    print(f"🔍 Base64字符串样例: {base64_string[:100]}...")
                    import traceback
                    print(f"🔍 详细错误信息: {traceback.format_exc()}")
            else:
                print(f"❌ 第 {index} 个数据项缺少URL或b64_json字段")
                
    else:
        print(f"❌ 数据格式错误，无法找到图片数据: {response_data}")
        
except Exception as e:
    print(f"图片处理错误: {e}")

# base64返回结构
# {
#   "created": 1754032787,
#   "background": "opaque",
#   "data": [
#     {
#       "b64_json": "==" 这里是 base64
#     }
#   ],
#   "output_format": "png",
#   "quality": "high",
#   "size": "1536x1024",
#   "usage": {
#     "input_tokens": 438,
#     "input_tokens_details": {
#       "image_tokens": 0,
#       "text_tokens": 438
#     },
#     "output_tokens": 6208,
#     "total_tokens": 6646
#   }
# }

# ========================================== 记录到Excel ==========================================
def record_to_excel(person_info, filename):
    """
    将人物信息和案例文件名记录到Excel文件中
    """
    excel_file = "create_txt/business_case/案例记录.xlsx"
    
    # 准备要记录的数据
    record_data = {
        "记录时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "时间戳": timestamp,
        "人物姓名": person_info.get("person_name", ""),
        "人物年龄": person_info.get("person_age", ""),
        "人物描述": person_info.get("person", ""),
        "体验说明": person_info.get("person_description", ""),
        "症状描述": person_info.get("symptom_description", ""),
        "效果描述": person_info.get("effect_description", ""),
        "展示方式": person_info.get("show_way", ""),
        "治疗部位": part,
        "治疗功效": effect,
        "案例文件名": filename
    }
    
    try:
        # 尝试读取现有Excel文件
        if os.path.exists(excel_file):
            existing_df = pd.read_excel(excel_file)
            # 将新记录添加到现有数据
            new_df = pd.concat([existing_df, pd.DataFrame([record_data])], ignore_index=True)
        else:
            # 创建新的DataFrame
            new_df = pd.DataFrame([record_data])
        
        # 保存到Excel文件
        new_df.to_excel(excel_file, index=False, engine='openpyxl')
        print(f"✅ 记录已保存到Excel文件: {excel_file}")
        
    except Exception as e:
        print(f"❌ 保存Excel记录失败: {e}")

# 收集人物信息
person_info = {
    "person_name": person_name,
    "person_age": person_age,  
    "person": person,
    "person_description": person_description,
    "symptom_description": symptom_description,
    "effect_description": effect_description,
    "show_way": show_way
}

# 生成案例文件名
case_filename = f"{timestamp}_{part}_{effect}.png"

# 记录到Excel
if 'filename' in locals():
    # 如果图片下载成功，使用实际的文件名
    actual_filename = filename.split('/')[-1]  # 只保留文件名部分
    record_to_excel(person_info, actual_filename)
else:
    # 如果图片下载失败，仍然记录预期的文件名
    record_to_excel(person_info, case_filename)