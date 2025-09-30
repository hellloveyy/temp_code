import http.client
import json
import base64
import os
import time
import random
import pandas as pd
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

# ========================================== 配置参数 ==========================================
# 批量生成配置
MAX_WORKERS = BATCH_SIZE = 5  # 您可以修改此数量控制生成数量 # 并发线程数

# # ========================================== 生成图片 ==========================================
# # 1.初始化变量
# ## 产品
product = "超声V拉美+光纤溶脂"
# ## 部位
part = "面部法令纹"
# ## 功效
effect = "针对脂肪型法令纹，去除效果明显"

# 线程锁，用于Excel写入
excel_lock = Lock()

def generate_single_case(case_id):
    """
    生成单个案例的函数
    """
    try:
        print(f"开始生成案例 {case_id}...")
        
        # ##时间戳
        timestamp = random.randint(10000, 99999).__str__()+'_'+time.strftime("%S%M%H%Y%m%d", time.localtime()) + f"_{case_id}"
        # ## 随机数
        random_number = random.randint(28, 40)
        
        # 2.生成案例 人物描述 + 效果描述 （部位、功效、产品）
        create_person_prompt = f"""
{timestamp}

## 任务要求
- 我需要1个针对中国女性的，{part}部位的描述的说明，以及针对当前女性使用「{product}」医美产品后的体验说明，以女性第一人称角度描述；
- 这个女性使用了医美产品，治疗了部位{part}、产生了功效{effect},人物不带表情为静态状态下
- 面部描述要求：面部较为有特点，肥胖脂肪堆积导致的法令纹明显，{random_number}岁，用于生成完全不一样的{part}部位照片，{part}部位要明显,人物要有一些真实性的缺陷，例如大小眼，面部比例失衡，下巴大一些等等；还需要包含穿着衣服的描述，这一部分要包含随机性；
- 体验说明要求：以女性第一人称角度，描述使用该产品后的体验，例如效果、过程、注意事项等；不要提及结节、硬块、硬结、淤青、抽动、肿包、感染、凹凸不平、过敏等
- 术前针对产品症状的客观描述，以短句的形式，用于后续调用模型生成图片使用，不超过 20个字
- 术后针对产品效果的客观描述，以短句的形式，用于后续调用模型生成图片使用，不超过 25个字
- 根据对应的部位、功效，判断当前效果最好的照片展示部位为正面、侧面
## 返回示例
{{
    "person": "杨阳｜34 岁｜圆脸｜单眼皮细长眼、内眦饱满；鼻梁与鼻根偏低、鼻翼稍宽；厚唇、人中短、下巴圆钝；皮肤自然偏黄，法令纹极浅、右脸颊有一颗小痣、毛孔明显；空气刘海+齐肩微卷，松散发丝遮耳；",
    "person_age": "34岁",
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
        
        # 解析人物信息
        response_data = json.loads(data.decode("utf-8"))
        person_content = json.loads(response_data["choices"][0]["message"]["content"])
        
        person = person_content["person"]
        person_age = person_content.get("person_age", "")
        person_name = person_content.get("person_name", "")
        person_description = person_content["person_description"]
        symptom_description = person_content["symptom_description"]
        effect_description = person_content["effect_description"]
        show_way = person_content["show_way"]
        
        print(f"🚀案例 {case_id} - 人物信息生成完成: {person_name}")
        if BATCH_SIZE == 1 and MAX_WORKERS == 1:
            print(f"用户信息: {person_content}")

        # 3.组装最终创建案例的提示词
        create_case_prompt = f"""
{timestamp}
# 整体要求
生成做完医美项目的{person_age}中国女性{part}治疗前后对比图，在一张图内左右分布比较,极其普通的中国女性自拍 iPhone,增加一些瑕疵保证真实性,对比效果真实自然,不夸张.图片上不生成任何文字.

# 人物描述
<{person}>,脂肪堆积导致的法令纹明显，identical face structure and features, same pose, different clothing and jewelry, different hairstyles, maintain consistency in the neck,

# 图像质量
straight-on portrait,solid light grey background, high resolution 4k, ultra-detailed skin texture, film-like grain, pbr realistic,
# 皮肤细节
makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,
# 对比要求
LEFT side (Before): <{symptom_description}>, subtle clinical lighting,

RIGHT side (After): 对比Before图中人物，<{effect_description}>,identical lighting,no changes in neck or eyes, no changes in skin structure,
"""
        
        print(f"案例 {case_id} - 开始生成图片...")
        if BATCH_SIZE == 1 and MAX_WORKERS == 1:
            print(f"🚀案例提示词: {create_case_prompt}")
        ## 生成图像
        payload = json.dumps({
           "prompt": create_case_prompt,
           "n": 1,
           "size": "1536x1024",
           "model": "gpt-image-1",
           "quality": "medium",  # Options: "high", "medium", "low".Default: "auto".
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
        
        ## 下载图片到脚本同级目录，并修改名称为{timestamp}_{part}_{effect}.png
        filename = None
        try:
            import urllib.request
            
            # 确保目录存在
            os.makedirs("create_txt/business_case", exist_ok=True)
            
            # 先解码bytes为字符串，再解析为JSON
            try:
                response_text = data.decode("utf-8")
                response_data = json.loads(response_text)
                print(f"案例 {case_id} - API返回数据获取成功")
            except json.JSONDecodeError as e:
                print(f"案例 {case_id} - JSON解析错误: {e}")
                raise
            except UnicodeDecodeError as e:
                print(f"案例 {case_id} - 字符串解码错误: {e}")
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
                                filename = f"create_txt/business_case/{timestamp}_{person_age}_{part}_{effect}.png"
                             elif index > 1:
                                break
                        else:
                            filename = f"create_txt/business_case/{timestamp}_{person_age}_{part}_{effect}.png"
                        
                        try:
                            urllib.request.urlretrieve(image_url, filename)
                            print(f"✅ 案例 {case_id} - 图片已保存到: {filename}")
                        except Exception as download_error:
                            print(f"❌ 案例 {case_id} - 下载图片失败: {download_error}")
                    elif 'b64_json' in image_data:
                        base64_string = image_data['b64_json']
                        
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
                        print(f"❌ 案例 {case_id} - 数据项缺少URL字段")
                        
            else:
                print(f"❌ 案例 {case_id} - 数据格式错误，无法找到图片URL: {response_data}")
                
        except Exception as e:
            print(f"案例 {case_id} - 图片下载错误: {e}")
        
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
        if filename:
            # 如果图片下载成功，使用实际的文件名
            actual_filename = filename.split('/')[-1]  # 只保留文件名部分
            record_to_excel(person_info, actual_filename, timestamp)
        else:
            # 如果图片下载失败，仍然记录预期的文件名
            record_to_excel(person_info, case_filename, timestamp)
            
        print(f"✅ 案例 {case_id} 生成完成！")
        return {
            "case_id": case_id,
            "success": True,
            "filename": filename or case_filename,
            "person_info": person_info
        }
        
    except Exception as e:
        print(f"❌ 案例 {case_id} 生成失败: {e}")
        return {
            "case_id": case_id,
            "success": False,
            "error": str(e)
        }


# ========================================== 记录到Excel ==========================================
def record_to_excel(person_info, filename, timestamp):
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
        # 使用线程锁确保Excel写入的线程安全
        with excel_lock:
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
        
    except Exception as e:
        print(f"❌ 保存Excel记录失败: {e}")


def batch_generate_cases():
    """
    批量并发生成案例的主函数
    """
    print(f"开始批量生成 {BATCH_SIZE} 个案例（部位：{part}，功效：{effect}）")
    print(f"并发线程数：{MAX_WORKERS}")
    print("="*50)
    
    # 创建线程池并执行并发任务
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # 提交所有任务
        future_to_case = {executor.submit(generate_single_case, i+1): i+1 for i in range(BATCH_SIZE)}
        
        # 收集结果
        results = []
        completed = 0
        
        for future in as_completed(future_to_case):
            case_id = future_to_case[future]
            try:
                result = future.result()
                results.append(result)
                completed += 1
                
                if result['success']:
                    print(f"进度：{completed}/{BATCH_SIZE} - 案例 {case_id} ✅")
                else:
                    print(f"进度：{completed}/{BATCH_SIZE} - 案例 {case_id} ❌ ({result.get('error', '未知错误')})")
                    
            except Exception as exc:
                print(f"进度：{completed+1}/{BATCH_SIZE} - 案例 {case_id} ❌ (异常: {exc})")
                completed += 1
    
    # 统计结果
    successful = sum(1 for r in results if r['success'])
    failed = len(results) - successful
    
    print("="*50)
    print(f"批量生成完成！")
    print(f"成功：{successful} 个")
    print(f"失败：{failed} 个")
    print(f"总计：{len(results)} 个")
    
    return results

# ========================================== 主程序入口 ==========================================
if __name__ == "__main__":
    # 运行批量生成
    batch_generate_cases()