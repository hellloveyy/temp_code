import base64
import os
from pathlib import Path
import requests
import json
import httpx
from openai import OpenAI


def encode_image(image_path: Path) -> str:
    with image_path.open("rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


base_dir = Path(__file__).resolve().parent
base64_image1 = encode_image(base_dir / "用户7.jpg")
base64_image2 = encode_image(base_dir / "用户7-2.jpg")

md_path = base_dir / "三庭五眼看脸.md"
with md_path.open("r", encoding="utf-8") as file:
   prompt_text = file.read()


url = "https://api.tu-zi.com/v1/chat/completions"

payload = json.dumps({
   "temperature": 0.7,
   "messages": [
      {
         "content": prompt_text,
         "role": "user"
      },
      {
         "content": "https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B77.jpg",
         "role": "user"
      },
      {
         "content": "https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B77-2.jpg",
         "role": "user"
      }
   ],
   "model": "gpt-5.1-thinking",
   "stream": False
})
headers = {
   'Accept': 'application/json',
   'Authorization': '',
   'Content-Type': 'application/json'
}

response = requests.request("POST", url, headers=headers, data=payload)

print(response)
data = response.json()
print(data['choices'][0]['message']['content'])