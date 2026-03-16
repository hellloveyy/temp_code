from openai import OpenAI
import os
import datetime

#引入 model_config
from model_config import Config_model

def count_chinese_characters(text: str) -> int:
    """Count the number of Chinese Han characters in the given text.

    The ranges include CJK Unified Ideographs, Extension A, and most
    supplementary CJK ranges up to U+2EBEF.
    """
    if not text:
        return 0
    count = 0
    for character in text:
        codepoint = ord(character)
        if (
            0x3400 <= codepoint <= 0x4DBF or  # CJK Extension A
            0x4E00 <= codepoint <= 0x9FFF or  # CJK Unified Ideographs
            0x20000 <= codepoint <= 0x2EBEF   # CJK Extensions B..I (most)
        ):
            count += 1
    return count

# config_model = Config_model["qiniu"]["claude-4.0-sonnet"]
# config_model = Config_model["openrouter"]["文本"]
# config_model = Config_model["gemini"]["gemini-2.5-pro"]
config_model = Config_model["kimi"]["k2.5-public"]
# config_model = Config_model["volcengine"]["thinking"]

client = OpenAI(
  base_url=config_model['url'],
  api_key=config_model['api_key'],
)

# 读取同目录下的 Markdown 文件作为提示词
script_dir = os.path.dirname(os.path.abspath(__file__))
md_path = os.path.join(script_dir, "H5ToCanvas/H5单品页面.md")
with open(md_path, "r", encoding="utf-8") as f:
  prompt_text = f.read()

# 统计请求时长（保持请求体结构不变，仅替换 text 内容）
request_start_time = datetime.datetime.now()
completion = client.chat.completions.create(
  timeout=None,
  extra_body={"temperature": 1},
  model=config_model["model_name"],
  messages=[
    {
      "role": "user",
      "content": [
        {
          "type": "text",
          "text": prompt_text
        }
      ]
    }
  ]
)
request_end_time = datetime.datetime.now()
response_time = (request_end_time - request_start_time).total_seconds()
print(f"响应时长: {response_time:.2f} 秒")

# 输出内容
output_text = completion.choices[0].message.content
print(output_text)
# exit()

# 统计并输出最终汉字数
final_hanzi_count = count_chinese_characters(output_text)
print(f"最终输出汉字数: {final_hanzi_count}")

# 打印 token 使用（如果返回体包含 usage）
usage = getattr(completion, "usage", None)
if usage:
  prompt_tokens = getattr(usage, "prompt_tokens", 0)
  completion_tokens = getattr(usage, "completion_tokens", 0)
  total_tokens = getattr(usage, "total_tokens", 0)
  print(f"Token使用情况 - 输入: {prompt_tokens}, 输出: {completion_tokens}, 总计: {total_tokens}")