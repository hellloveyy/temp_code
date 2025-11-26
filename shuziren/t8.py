import requests
import json
# API配置
url = "https://ai.t8star.cn/v1/chat/completions"
headers = {
'Accept': 'application/json',
'Authorization': '',
'Content-Type': 'application/json'
}
# 请求数据
payload = json.dumps({
"model": "gpt-4o-mini",
"messages": [{
"role": "system",
"content": "You are a helpful assistant."
}, {
"role": "user",
"content": "周树人和鲁迅是兄弟吗？"
}]
})
# 发送请求
response = requests.post(url, headers=headers, data=payload)
# 输出响应
print(response.text)