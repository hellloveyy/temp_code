#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
简化版OpenRouter Claude-Sonnet-4 API测试脚本

这个脚本使用OpenRouter API调用Claude-Sonnet-4模型，
发送一个简单的问题并获取回复，用于快速测试API效果。
"""

import requests
import json
import datetime
import os

#引入 model_config
from model_config import Config_model

# 对话参数设置
model_params = {
    "temperature": 0.2,  # 控制回答的创造性，值越低越保守
    "max_tokens": 1000,  # 最大生成的 token 数量
    "url": Config_model["openrouter"]["文本"]["url"],
    "api_key": Config_model["openrouter"]["文本"]["api_key"],
    "model_name": Config_model["openrouter"]["文本"]["model_name"],
    # "url": Config_model["Grop"]["gpt-oss-120b"]["url"],
    # "api_key": Config_model["Grop"]["gpt-oss-120b"]["api_key"],
    # "model_name": Config_model["Grop"]["gpt-oss-120b"]["model_name"],
    # "url": Config_model["aliyun"]["qwen3plus"]["url"],
    # "api_key": Config_model["aliyun"]["qwen3plus"]["api_key"],
    # "model_name": Config_model["aliyun"]["qwen3plus"]["model_name"],
}

# 加载文件
script_dir = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(script_dir, '抽奖.md')
with open(file_path, 'r', encoding='utf-8') as file:
    prompt = file.read()

# 初始化消息历史
message_history = [
    {
        "role": "system",
        "content": prompt
    }
]

# 记录请求开始时间
request_start_time = datetime.datetime.now()

# 调用 OpenRouter API
response = requests.post(
  url=model_params["url"],
  headers={
    "Authorization": f"Bearer {model_params['api_key']}",
    "Content-Type": "application/json"
  },
  data=json.dumps({
    "model": model_params["model_name"],
    "messages": message_history,
    "temperature": model_params["temperature"],
    "max_tokens": model_params["max_tokens"],
  })
)

# 计算响应时长
request_end_time = datetime.datetime.now()
response_time = (request_end_time - request_start_time).total_seconds()
print(f"响应时长: {response_time:.2f} 秒")

# 处理响应结果
if response.status_code == 200:
    result = response.json()
    if "choices" in result and len(result["choices"]) > 0:
        content = result["choices"][0]["message"]["content"]
        print("\n响应内容:")
        print(content)
        
        # 记录token使用情况和成本
        if "usage" in result:
            usage = result["usage"]
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)
            
            # Claude Sonnet 4 定价 (参考价格，单位：美元每1K tokens)
            input_price = 0.003  # 每1K tokens
            output_price = 0.015  # 每1K tokens
            
            cost_usd = (prompt_tokens / 1000) * input_price + (completion_tokens / 1000) * output_price
            cost_rmb = cost_usd * 7.2  # 假设汇率
            
            print(f"\nToken使用情况 - 输入: {prompt_tokens}, 输出: {completion_tokens}, 总计: {total_tokens}")
            print(f"估计成本 - ${cost_usd:.4f} USD (约 ¥{cost_rmb:.4f} RMB)")
    else:
        print("\n未找到有效响应内容")
        print(result)
else:
    print(f"\n请求失败，状态码: {response.status_code}")
    print(response.text)