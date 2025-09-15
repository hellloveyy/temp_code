import requests
import json
# curl -XPOST -H "Content-Type:application/json" \
# "http://****-shanghai.opensearch.aliyuncs.com/v3/openapi/workspaces/default/text-generation/ops-qwen-turbo/tokenizer" \
# -H "Authorization: Bearer 您的API-KEY" \
# -d "{
#     \"messages\":[
#         {
#             \"role\":\"user\",
#             \"content\":\"测试token计算接口\"
#         }
#     ]}"
def calculate_tokens(text, api_key):
    """计算文本的token数量"""
    
    # API endpoint
    url = "http://****-shanghai.opensearch.aliyuncs.com/v3/openapi/workspaces/default/text-generation/ops-qwen-turbo/tokenizer"
    
    # 请求头
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    # 请求体
    payload = {
        "messages": [
            {
                "role": "user",
                "content": text
            }
        ]
    }
    
    try:
        # 发送POST请求
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()  # 检查请求是否成功
        
        # 解析响应
        result = response.json()
        return result.get('token_count', 0)  # 假设返回的JSON中包含token_count字段
        
    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")
        return None

if __name__ == "__main__":
    # 使用示例
    api_key = "您的API-KEY"  # 替换为实际的API KEY
    test_text = "测试token计算接口"
    
    token_count = calculate_tokens(test_text, api_key)
    if token_count is not None:
        print(f"文本 '{test_text}' 的token数量为: {token_count}")
