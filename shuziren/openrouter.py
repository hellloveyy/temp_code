from openai import OpenAI
from pathlib import Path
import base64
import time

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key="",
)


def encode_image(filename: str) -> str:
    image_path = base_dir / filename
    with image_path.open("rb") as img:
        data = base64.b64encode(img.read()).decode("utf-8")
    return f"data:image/jpeg;base64,{data}"

# First API call with reasoning
start_time = time.time()

base_dir = Path(__file__).resolve().parent
md_path = base_dir / "三庭五眼看脸1.md"
with md_path.open("r", encoding="utf-8") as file:
   prompt_text = file.read()

if md_path == "/Users/lizhihua/Downloads/temp_code/shuziren/三庭五眼看脸1.md":
    response = client.chat.completions.create(
        model="openai/gpt-5.1",
        messages=[
            {
                "role": "system",
                "content": prompt_text
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请根据正面与侧面90°照片做美学分析。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image("用户5.jpg")
                        }
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image("用户5-2.jpg")
                        }
                    }
                ]
            }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )
else: 
    response = client.chat.completions.create(
        model="google/gemini-3-flash-preview",
        messages=[
            {
                "role": "system",
                "content": prompt_text
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请根据正面与侧面90°照片做美学分析。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "https://picaso-public.oss-cn-beijing.aliyuncs.com/prod/avatar/2819/17953a743afc4e50a25e0e6be3b6cd3a.jpg"
                        }
                    },
                ]
            }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )

elapsed = time.time() - start_time

# Extract and print the assistant message with reasoning details
print(response.choices[0].message.content)
# 打印出花费
print(response.usage)
print(f"本次调用耗时 {elapsed:.2f} 秒")  # 方便排查耗时/超时