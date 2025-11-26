from google import genai
from google.genai import types
import os
from pathlib import Path


def generate():
    base_dir = Path(__file__).resolve().parent
    client = genai.Client(
        vertexai=True,
        api_key="",
    )

    # 引用文件
    script_dir = os.path.dirname(os.path.abspath(__file__))
    md_path = os.path.join(script_dir, "三庭五眼看脸.md")
    with open(md_path, "r", encoding="utf-8") as f:
        si_text1 = f.read()

    model = "gemini-3-pro-preview"
    image1 = (base_dir / "用户7.jpg").read_bytes()
    image2 = (base_dir / "用户7-2.jpg").read_bytes()

    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text="请根据正面与侧面90°照片做美学分析。"),
                types.Part.from_bytes(data=image1, mime_type="image/jpeg"),
                types.Part.from_bytes(data=image2, mime_type="image/jpeg"),
            ],
        )
    ]

    generate_content_config = types.GenerateContentConfig(
        temperature=1,
        top_p=0.95,
        # Gemini 模型不接受超大的输出上限，使用安全值避免 INVALID_ARGUMENT
        max_output_tokens=8192,
        safety_settings=[
            types.SafetySetting(
                category="HARM_CATEGORY_HATE_SPEECH",
                threshold="OFF",
            ),
            types.SafetySetting(
                category="HARM_CATEGORY_DANGEROUS_CONTENT",
                threshold="OFF",
            ),
            types.SafetySetting(
                category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                threshold="OFF",
            ),
            types.SafetySetting(
                category="HARM_CATEGORY_HARASSMENT",
                threshold="OFF",
            ),
        ],
        system_instruction=types.Content(
            role="system",
            parts=[types.Part.from_text(text=si_text1)],
        ),
        thinking_config=types.ThinkingConfig(
            thinking_level="HIGH",
        ),
    )

    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=generate_content_config,
    ):
        print(chunk.text, end="")


generate()