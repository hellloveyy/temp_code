import os
import re
import io
import math
import datetime
import json
import time
import html as htmlesc
from pathlib import Path
from openai import OpenAI
import random
import sys
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB
# 查询数据库获取信息
# case_image = "https://picaso-static.oss-cn-beijing.aliyuncs.com/cases/images/faa30e35-63a3-4090-8a42-de2860a9f1c9.png"
db = PostgresDB(env_prefix="CONTENT")

# 必填字段
product_id = "2138"



title_text = ''
rows = db.execute_query(f"SELECT * FROM content_library_baike WHERE product_id IN ({product_id})")
# 构造一个百科数据json
product_data = []
## 遍历rows添加到product_data
for row in rows:
  title_text = row['product_name']
  product_data.append({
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
# print(json.dumps(product_data, ensure_ascii=False, indent=2))
# exit()

# 读取同目录下的 Markdown 文件作为提示词
script_dir = os.path.dirname(os.path.abspath(__file__))
md_path = os.path.join(script_dir, "H5单品海报.md")
with open(md_path, "r", encoding="utf-8") as f:
  prompt_text = f.read()

# 替换prompt中的变量
competitor_baike = ""
# 后续对接数据库查询逻辑
## 随机加载 background.py 中的背景图片
from background import Background_list
background = random.choice(Background_list)
# 使用占位符引导模型，后置统一替换
temp_background = background.get('背景图')
background['背景图'] = 'https://picaso-static.oss-cn-beijing.aliyuncs.com/haibao'
print(background, '-> temp_background:', temp_background)
# exit()
prompt_text = prompt_text.replace("{title_text}", title_text) # 海报标题
# 将产品百科 dict 转为 JSON 字符串填充到模板
product_baike_text = json.dumps(product_data, ensure_ascii=False, indent=2)
prompt_text = prompt_text.replace("{product_baike}", product_baike_text) # 产品百科
prompt_text = prompt_text.replace("{competitor_baike}", competitor_baike) # 竞品百科
prompt_text = prompt_text.replace("{background}", json.dumps(background, ensure_ascii=False, indent=2)) # 背景图片
# print(prompt_text)
# exit()
# 更稳方案：不把图片 URL 暴露给模型，后置注入
product_ids = list(map(int, product_id.split(",")))
# print(product_ids)
# exit()
sql = """
SELECT *
FROM public.content_library_case
WHERE audit_status = 'approved'
  AND relation @> jsonb_build_object('product_ids', to_jsonb(%s::int[]))
  AND jsonb_array_length(relation->'product_ids') = cardinality(%s::int[])
ORDER BY ID DESC
LIMIT 1;
"""
rows = db.execute_query(sql, (product_ids, product_ids))
print(rows)
if len(rows) > 0:
  # 如果source != ai 则取 url 字段
  if rows[0]['source'] != 'ai':
    case_images = [rows[0]['url']]
  else:
    case_images = [rows[0]['compare_img_url']]
else:
  case_images = []
print(prompt_text)
# exit()

# 统计请求时长（保持请求体结构不变，仅替换 text 内容）
request_start_time = datetime.datetime.now()
print('正在调用模型...')
client = OpenAI(
  base_url='https://openrouter.ai/api/v1',
  api_key='',
  max_retries=3,
  timeout=120,
)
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

def inject_case_images(html_text, urls):
  if not urls:
    return html_text
  # 生成图片标签
  imgs = []
  for u in urls:
    if not u:
      continue
    esc = htmlesc.escape(u, quote=True)
    imgs.append(f'<img src="{esc}" alt="" style="width:100%;display:block;margin-top: 1rem;margin-bottom: 1rem;" />')
  img_block = "\n".join(imgs)

  # 1) 优先占位符
  placeholder = "<!-- CASE_IMAGES -->"
  if placeholder in html_text:
    return html_text.replace(placeholder, img_block)

  # 2) 次选：插在“产品简要营销总结”标题之后
  m = re.search(r"(<h[1-6][^>]*>[^<]*产品简要营销总结[^<]*</h[1-6]>)", html_text)
  if m:
    idx = m.end(1)
    return html_text[:idx] + "\n" + img_block + html_text[idx:]

  # 3) 再次：紧跟 <body> 后
  m = re.search(r"<body[^>]*>", html_text, re.IGNORECASE)
  if m:
    idx = m.end(0)
    return html_text[:idx] + "\n" + img_block + html_text[idx:]

  # 4) 兜底：追加到末尾
  return html_text + "\n" + img_block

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

# 再注入案例图片
final_html = inject_case_images(final_html, case_images)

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
from html_to_image import render_html_to_image, render_html_to_image_and_upload

def run_render():
  out_path = os.path.splitext(html_file)[0] + ".png"

  print(f"渲染HTML为图片: {html_file} -> {out_path}")
  haibao_url = render_html_to_image(
    html_file,
    out_path,
    css_width=550,
    dpr=2.0,
    wait_sec=0.8,
    max_bitmap=16384,
    one_shot=True,
  )
  print(f"已保存图片: {out_path}")
  print(f"图片地址: {haibao_url}")


if __name__ == "__main__":
  run_render()
