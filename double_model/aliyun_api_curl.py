import subprocess
import shlex

import subprocess
import shlex
import json
# 阿里云DashScope文生图API封装

# 全局配置：只需在此处填写一次 api_key
API_KEY = ""

def aliyun_api_curl(
    # 必选参数
    title,
    generate_mode="generate",  # ['generate', 'sr', 'hrf']
    # 可选参数
    sub_title=None,
    body_text=None,
    prompt_text_zh=None,
    prompt_text_en=None,
    wh_ratios="竖版",  # 默认横版
    lora_name=None,
    lora_weight=0.8,
    ctrl_ratio=0.7,
    ctrl_step=0.7,
    generate_num=1,
    auxiliary_parameters=None,  # generate_mode为'sr'或'hrf'时必填
    creative_title_layout=False
):
    """
    通过 curl 调用阿里云 dashscope 文生图 API，input 字段参数均可自定义。
    :param title: 主标题（必填，最多30字符）
    :param generate_mode: 生成模式（必填）[generate, sr, hrf]
    :param auxiliary_parameters: generate_mode为'sr'或'hrf'时必填
    其他参数参见阿里云官方文档
    """
    """
    通过 curl 调用阿里云 dashscope 文生图 API，input 字段参数均可自定义。
    :param api_key: 阿里云 dashscope API KEY
    其他参数为 input 字段内容
    """
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
    headers = [
        "--header", "X-DashScope-Async: enable",
        "--header", "Content-Type: application/json",
        f"--header", f"Authorization: Bearer {API_KEY}"
    ]
    input_obj = {
        "title": title,
        "generate_mode": generate_mode
    }
    # 可选参数按需添加
    if sub_title is not None:
        input_obj["sub_title"] = sub_title
    if body_text is not None:
        input_obj["body_text"] = body_text
    if prompt_text_zh is not None:
        input_obj["prompt_text_zh"] = prompt_text_zh
    if prompt_text_en is not None:
        input_obj["prompt_text_en"] = prompt_text_en
    if wh_ratios is not None:
        input_obj["wh_ratios"] = wh_ratios
    if lora_name is not None:
        input_obj["lora_name"] = lora_name
    if lora_weight is not None:
        input_obj["lora_weight"] = lora_weight
    if ctrl_ratio is not None:
        input_obj["ctrl_ratio"] = ctrl_ratio
    if ctrl_step is not None:
        input_obj["ctrl_step"] = ctrl_step
    if generate_mode == "generate" and generate_num is not None:
        input_obj["generate_num"] = generate_num
    if generate_mode in ["sr", "hrf"] and auxiliary_parameters is not None:
        input_obj["auxiliary_parameters"] = auxiliary_parameters
    if creative_title_layout:
        input_obj["creative_title_layout"] = creative_title_layout
    data = {
        "model": "wanx-poster-generation-v1",
        "input": input_obj,
        "parameters": {}
    }

    data_raw = json.dumps(data, ensure_ascii=False)
    curl_cmd = [
        "curl", "--location", "--request", "POST", url,
        *headers,
        "--data-raw", data_raw
    ]
    print("执行命令:", " ".join(shlex.quote(str(x)) for x in curl_cmd))
    process = subprocess.Popen(curl_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = process.communicate()
    if process.returncode == 0:
        print("请求成功，返回结果：")
        resp = stdout.decode('utf-8')
        print(resp)
        # 提取 task_id 并返回
        try:
            resp_json = json.loads(resp)
            task_id = resp_json.get('output', {}).get('task_id')
            if task_id:
                print(f"检测到 task_id: {task_id}")
                return task_id
        except Exception as e:
            print(f"解析返回 JSON 失败: {e}")
        return None
    else:
        print("请求失败，错误信息：")
        print(stderr.decode('utf-8'))
        return None

def get_task_result(task_id):
    """
    通过 task_id 查询图像生成任务结果，获取图像链接
    """
    url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
    headers = [
        "--header", f"Authorization: Bearer {API_KEY}"
    ]
    curl_cmd = [
        "curl", "--location", "--request", "GET", url,
        *headers
    ]
    print("执行命令:", " ".join(shlex.quote(str(x)) for x in curl_cmd))
    process = subprocess.Popen(curl_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = process.communicate()
    if process.returncode == 0:
        print("查询成功，返回结果：")
        resp = stdout.decode('utf-8')
        print(resp)
        try:
            resp_json = json.loads(resp)
            output = resp_json.get('output', {})
            render_urls = output.get('render_urls')
            print(f"render_urls: {render_urls}")
            return render_urls
        except Exception as e:
            print(f"解析返回 JSON 失败: {e}")
            return None
    else:
        print("查询失败，错误信息：")
        print(stderr.decode('utf-8'))
        return None

if __name__ == "__main__":
    import sys
    if len(sys.argv) == 1:
        # 直接运行时自动提交一个测试用例
        task_id = aliyun_api_curl(
            title="奇迹热超 2025全新升级",
            sub_title="新氧新一代联合抗衰方案，专为中国女性定制",
            body_text="""限时48小时特惠：3/20-3/21
自然能量射频与超声强强联合，超声线雕+韩版热玛吉coolfase完美组合
医学定制全层紧致提升方案
三大套餐：面部2499元起，面眼5999元，面颈眼8999元
一次治疗，多重提升效果｜开售抽5位免单+人均50元好物券""",
            prompt_text_zh="绿色，春日，精致女性",
            lora_name="童话油画",
            generate_mode="generate",
            generate_num=3,
            creative_title_layout=True
        )
        if task_id:
            print(f"已提交任务，task_id: {task_id}")
            print("请稍后使用 get_result 模式查询任务结果。")
    elif len(sys.argv) == 3 and sys.argv[1] == "get_result":
        # 查询任务结果
        task_id = sys.argv[2]
        get_task_result(task_id)
