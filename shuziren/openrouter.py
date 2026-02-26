from openai import OpenAI
from pathlib import Path
import base64
import time




def encode_image(filename: str) -> str:
    image_path = base_dir / filename
    with image_path.open("rb") as img:
        data = base64.b64encode(img.read()).decode("utf-8")
    return f"data:image/jpeg;base64,{data}"

# First API call with reasoning
start_time = time.time()

base_dir = Path(__file__).resolve().parent
# md_path = base_dir / "三庭五眼看脸_妆容着装建议.md"
# md_path = base_dir / "三庭五眼看脸_明星参考.md"
# md_path = base_dir / "三庭五眼看脸_光影美学.md"
md_path = base_dir / "三庭五眼看脸_症状列表.md"
with md_path.open("r", encoding="utf-8") as file:
   prompt_text = file.read()

if md_path == "/Users/lizhihua/Downloads/temp_code/shuziren/三庭五眼看脸_光影美学.md":
    client = OpenAI(
        base_url="https://zenmux.ai/api/v1",
        api_key="",
        # base_url="https://openrouter.ai/api/v1",
        # api_key="",
    )
    response = client.chat.completions.create(
        model="openai/gpt-5.1:openai",
        # model="openai/gpt-5.1",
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
                        "text": "请根据正面与侧面照片做美学分析。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image("用户6.jpg")
                        }
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image("用户6-2.jpg")
                        }
                    }
                ]
            }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )
else: 
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key="",
    )
    response = client.chat.completions.create(
        model="google/gemini-3-flash-preview",
        messages=[
            {
                "role": "system",
                "content": prompt_text
            },
            # {
            #     "role": "user",
            #     "content": [
            #         {
            #             "type": "image_url",
            #             "image_url": {
            #                 "url": encode_image("用户5.jpg")
            #             }
            #         }
            #     ]
            # }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )

elapsed = time.time() - start_time

# Extract and print the assistant message with reasoning details
print(response.choices[0].message.content)
# 打印出花费
print(response.usage)
print(f"本次调用耗时 {elapsed:.2f} 秒")  # 方便排查耗时/超时