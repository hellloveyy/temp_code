from openai import OpenAI
import os
import re
import io
import math
import datetime
import json
import time
import html as htmlesc
from pathlib import Path
# 引入数据库连接文件 db_connect.py
# from db_connect import PostgresDB
import sys
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB

client = OpenAI(
  base_url='https://openrouter.ai/api/v1',
  api_key='',
)

# 读取同目录下的 Markdown 文件作为提示词
script_dir = os.path.dirname(os.path.abspath(__file__))
md_path = os.path.join(script_dir, "H5套餐多选.md")
with open(md_path, "r", encoding="utf-8") as f:
  prompt_text = f.read()

# 替换prompt中的变量
db = PostgresDB(env_prefix="CORE")
goods_id = "317"
product_id = "2111,10,1422"
rows = db.execute_query(f"SELECT * FROM tb_goods WHERE id IN ({goods_id})")
goods_text = []
## 遍历rows添加到product_data
title_text = rows[0]['name']
subtitle_text = rows[0]['sell_point']
prompt_text = prompt_text.replace("{title_text}", title_text)
prompt_text = prompt_text.replace("{subtitle_text}", subtitle_text)

product_info = """
6项全享
1:王牌核心权益 【高奢蛋白光光子嫩肤三年畅享】
2:殿堂级清洁维养权益【超气泡全面部清洁三年畅享】
3:皮肤维稳抗衰避风港【半岛黄极光三年畅享】
4:专家级精准诊断权益【副主任医师三年随诊】
5:皮肤多层次精准检测【可视化b超三年畅享】
6:沙龙首批邀约权益【崇塑三年内沙龙优先邀约】
"""
# 将product_info dict 转为 JSON 字符串填充到模板
product_info_text = json.dumps(product_info, ensure_ascii=False, indent=2)
prompt_text = prompt_text.replace("{product_info}", product_info_text) # 商品信息

# 将产品百科
db = PostgresDB(env_prefix="CONTENT")
rows = db.execute_query(f"SELECT * FROM content_library_baike WHERE product_id IN ({product_id})")
product_baike_text = []
## 遍历rows添加到product_data
for row in rows:
  product_baike_text.append({
    "id": row['id'],
    "产品名称": row['product_name'],
    "生产厂家": row['manufacturer'],
    "产地": row['origin'],
    "品牌商|代理商": row['brand'],
    "上市时间": row['available_time'],
    "认证情况": row['certification'],
    "认证编号": row['cert_no'],
    "价格区间": row['price_range'],
    "产品成分": row['ingredients'],
    "产品特点": row['features'],
    "市场定位": row['market'],
    "产品功效": row['effects'],
    "使用部位": row['body_parts'],
    "治疗方法": row['method'],
    "技术要点": row['tech_points'],
    "使用人群": row['group'],
    "操作前注意事项": row['before_op'],
    "操作后注意事项": row['after_op'],
  })
prompt_text = prompt_text.replace("{product_baike}", json.dumps(product_baike_text, ensure_ascii=False, indent=2)) # 产品百科

background = {
  "背景图":"https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao/%E9%93%B6%E7%99%BD%E8%89%B2%E7%BA%AF%E7%A3%A8%E7%A0%82%E7%8E%BB%E7%92%83.jpg",
  "背景图整体颜色":"银白色纯磨砂玻璃"
}
# 使用占位符引导模型，后置统一替换
temp_background = background.get('背景图')
background['背景图'] = 'https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao'
prompt_text = prompt_text.replace("{background}", json.dumps(background, ensure_ascii=False, indent=2)) # 背景图片

print(prompt_text)
# exit()

# 统计请求时长（保持请求体结构不变，仅替换 text 内容）
request_start_time = datetime.datetime.now()
print('正在调用模型...')
completion = client.chat.completions.create(
  extra_body={"temperature": 0.7},
  model="google/gemini-2.5-pro",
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

# 将 LLM 输出清洗为纯 HTML 文本
def minimal_html_wrapper(content: str, title: str = "") -> str:
  t = (title or "H5 Poster").strip()
  return (
    "<!doctype html>\n"
    "<html lang=\"zh-CN\">\n"
    "<head>\n"
    "  <meta charset=\"utf-8\">\n"
    "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
    f"  <title>{t}</title>\n"
    "</head>\n"
    "<body>\n"
    f"{content}\n"
    "</body>\n"
    "</html>\n"
  )

def to_pure_html(text: str, title: str = "") -> str:
  s = (text or "").strip()

  # 1) 优先提取 ```html 代码块
  m = re.search(r"```\s*(?:html|HTML|htm)\s*\n([\s\S]*?)\n```", s)
  if m:
    return m.group(1).strip()

  # 2) 其次提取首个通用 ``` 代码块
  m = re.search(r"```\s*\n([\s\S]*?)\n```", s)
  if m:
    block = m.group(1).strip()
    if re.search(r"<html[\s\S]*</html>", block, re.IGNORECASE):
      return block
    return minimal_html_wrapper(block, title)

  # 3) 直接查找完整 HTML 结构
  for pattern in [
    r"<!DOCTYPE\s+html[\s\S]*?</html>",
    r"<html[\s\S]*?</html>",
  ]:
    m = re.search(pattern, s, re.IGNORECASE)
    if m:
      return m.group(0).strip()

  # 4) 没有明确结构时，作为片段包裹生成完整 HTML
  return minimal_html_wrapper(s, title)

def inject_background_images(html_text, url):
  """
  找到 HTML/CSS 中的特殊背景标记：凡是 url(...) 指向
  https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao 下的链接，
  一律替换为传入的 temp_background（url）。

  - 适配 style 属性与 <style> 块；
  - 同时覆盖 background 与 background-image 两种写法（本质都是 url(...)）。
  """
  if not url:
    return html_text

  esc_url = htmlesc.escape(url, quote=True)

  # 兼容任意以 haibao 基路径开头的链接（含引号或无引号）
  HAIBAO_BASES = [
    'https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao',
    '/haibao',
  ]

  def repl(m):
    prefix, old, suffix = m.group(1), m.group(2), m.group(3)
    old_stripped = old.strip()
    for base in HAIBAO_BASES:
      if old_stripped.startswith(base):
        return f"{prefix}{esc_url}{suffix}"
    return m.group(0)

  pattern = re.compile(r"(url\(\s*['\"]?)([^)\'\"]+)(['\"]?\s*\))", re.IGNORECASE)
  return pattern.sub(repl, html_text)

# 输出内容（清洗为纯 HTML）
output_text = completion.choices[0].message.content
pure_html = to_pure_html(output_text, title_text)

# 先替换背景占位
final_html = inject_background_images(pure_html, temp_background)

# 写入 HTML 文件
title_safe = "".join(c for c in title_text if c not in "\\/:*?\"<>|\n\r\t").strip() or "poster"
html_file = os.path.join(script_dir, f"{title_safe}.html")
with open(html_file, "w", encoding="utf-8") as f:
  f.write(final_html)


"""
工具：将 HTML 渲染为图片
- 依赖：selenium (已在 requirements 中添加)
- 需要：本机安装浏览器（推荐 Chrome）。Selenium 4 会自动管理驱动。
"""
# 引用独立模块，便于在任何地方复用
from html_to_image import render_html_to_image

def run_render():
  out_path = os.path.splitext(html_file)[0] + ".png"

  print(f"渲染HTML为图片: {html_file} -> {out_path}")
  render_html_to_image(
    html_file,
    out_path,
    css_width=550,
    dpr=2.0,
    wait_sec=0.8,
    max_bitmap=16384,
    one_shot=True,
  )
  print(f"已保存图片: {out_path}")


if __name__ == "__main__":
  run_render()
