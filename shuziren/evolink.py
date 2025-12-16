import requests
from pathlib import Path
import base64
import time

url = "https://direct.evolink.ai/v1/chat/completions"

base_dir = Path(__file__).resolve().parent
md_path = base_dir / "三庭五眼看脸.md"
with md_path.open("r", encoding="utf-8") as file:
   prompt_text = file.read()


def encode_image(filename: str) -> str:
    image_path = base_dir / filename
    with image_path.open("rb") as img:
        data = base64.b64encode(img.read()).decode("utf-8")
    return f"data:image/jpeg;base64,{data}"

payload = {
    "model": "gpt-5.1",
    "messages": [
        {
            "role": "system",
            "content": prompt_text
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "请根据正面与侧面90°照片做美学分析。" # 最好加一句明确的触发词
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": encode_image("用户11.jpg")
                    }
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": encode_image("用户11-2.jpg")
                    }
                }
            ]
        }
    ],
    "temperature": 1,
    "stream": True,
    "frequency_penalty": 0,
    "presence_penalty": 0,
    "reasoning_effort": "high",
    "max_completion_tokens": 40960
}
headers = {
    "Authorization": "",
    "Content-Type": "application/json"
}
start_time = time.time()
response = requests.post(url, json=payload, headers=headers)
elapsed = time.time() - start_time
print(response.text)
# 打印出花费
print(f"本次调用耗时 {elapsed:.2f} 秒")  # 方便排查耗时/超时