from openai import OpenAI
import os
#引入 model_config
from model_config import Config_model
from openai import OpenAI
import datetime
import json
from pathlib import Path
import random
# 引入数据库连接文件 db_connect.py
# from db_connect import PostgresDB
import sys
import pandas as pd
from utils.feishu_bot import send_feishu_text
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB

config_model = Config_model["kimi"]["k2-turbo-public"]

client = OpenAI(
  base_url=config_model['url'],
  api_key=config_model['api_key'],
)

core_db = PostgresDB(env_prefix="CORE")
content_db = PostgresDB(env_prefix="CONTENT")
webhook_url = "https://open.feishu.cn/open-apis/bot/v2/hook/899af6c3-caf8-437d-8710-ca4575057bc8"

# 变量填充
## 活动信息查询
activity_id = 21


activity_info = f"SELECT * FROM tb_activity WHERE id = {activity_id}"
activity_info = core_db.execute_query(activity_info)
activity_text = {}
activity_text['活动主题'] = activity_info[0]['title']

activity = f"SELECT * FROM tb_activity_goods WHERE activity_id = {activity_id}"
activity = core_db.execute_query(activity)

sku_baike_ids = []

# 最终模型输出的文案数组，写入到 Excel中
final_output_text = []

### --- 单品遍历
for item in activity:
  # print(item['天数'])
  # exit()
  product_info_text = []


  # 当前天的商品百科信息（汇总）
  product_baike_info = []

  ### --- 单品维度
  sku_baike_ids = []

  skuid = item['goods_id']
  if skuid == None:
    print(f"商品id为空: {item}")
    continue
  # 构建SQL查询（核心库）
  query = f"SELECT * FROM tb_goods WHERE id = {skuid}"
  # 执行查询
  result = core_db.execute_query(query)
  if not result:
    raise RuntimeError(f"未在核心库找到商品: id={skuid}")
  #根据 goods_type 判断商品类型，如果为 1 是单品，2 为联合治疗，3 为任选卡，4 为套餐卡
  # print(result[0]['goods_type'])
  # exit()
  if result[0]['goods_type'] == 1:
    goods_type = "单品"
  elif result[0]['goods_type'] == 2:
    goods_type = "联合治疗"
  elif result[0]['goods_type'] == 3:
    goods_type = "任选卡"
  elif result[0]['goods_type'] == 4:
    goods_type = "套餐卡"


  avtivity_query = f"SELECT * FROM tb_activity_goods WHERE goods_id = {skuid}"
  activity_result = core_db.execute_query(avtivity_query)
  # print(vardsku)
  # exit()
  if not activity_result:
    raise RuntimeError(f"未在活动中找到该商品配置: goods_id={skuid}")
  # 打印商品信息
  if activity_result[0]['limit_quantity'] and activity_result[0]['limit_quantity'] > 0 :
    limit_quantity = f"每人限购{activity_result[0]['limit_quantity']}单"
  else:
    limit_quantity = "不限购"

  if activity_result[0]['stock'] and activity_result[0]['stock'] > 0:
    stock = f"库存{activity_result[0]['stock']}单"
  else:
    stock = "不限库存"

  if activity_result[0]['is_main'] == 1:
    is_main = "是主推品"
  else:
    is_main = "非主推品"
  # 拼接商品信息
  product_info_text.append({
    "skuid":result[0]['id'],
    "商品名": result[0]['name'],
    "卖点": result[0]['sell_point'],
    "描述": result[0]['description'],
    "原价": result[0]['price']/100,
    "商品类型": goods_type,
    "活动价": activity_result[0]['price']/100,
    "是否限购": limit_quantity,
    "库存": stock,
    "下单后核验有效期": activity_result[0]['valid_days'],
    "是否主推": is_main,
  })

  # 拼接商品百科信息
  if result[0]['goods_type'] == 1:
    if result[0]['product_id'] not in sku_baike_ids:
      sku_baike_ids.append(result[0]['product_id'])
  elif result[0]['goods_type'] == 2:
    itemsubid = []
    for itemsub in result[0]['sub_sku_ids']:
      itemsubid.append(itemsub['sku_id'])
    # 数组转为 ',' 间隔的字符串
    itemsubid = ",".join(map(str, itemsubid))
    query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
    result_sub = core_db.execute_query(query)
    for result_sub_sub in result_sub:
      if result_sub_sub['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])
  elif result[0]['goods_type'] == 3:
    itemsubid = []
    for itemsub in result[0]['sub_sku_ids'][0]['goods_list']:
      if 'id' in itemsub['data'] and itemsub['data']['id']:
        itemsubid.append(itemsub['data']['id'])
    itemsubid = ",".join(map(str, itemsubid))
    query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
    result_sub = core_db.execute_query(query)
    for result_sub_sub in result_sub:
      if result_sub_sub['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])
  elif result[0]['goods_type'] == 4:
    itemsubid = []
    for itemsub in result[0]['sub_sku_ids']:
      itemsubid.append(itemsub['sku_id'])
    itemsubid = ",".join(map(str, itemsubid))
    query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
    result_sub = core_db.execute_query(query)
    for result_sub_sub in result_sub:
      if result_sub_sub['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])
  # 去重并查询百科（按单个商品维度）
  # print(sku_baike_ids)
  sku_baike_ids = list(set(sku_baike_ids))
  sku_baike_ids_csv = ",".join(map(str, sku_baike_ids))
  if sku_baike_ids_csv:
    query = f"SELECT * FROM content_library_baike WHERE product_id in ({sku_baike_ids_csv})"
    # print(query)
    result_baike = content_db.execute_query(query)
  else:
    result_baike = []
  for result_baike_sub in result_baike:
    product_baike_info.append({
      "id": result_baike_sub['id'],
      "产品名称": result_baike_sub['product_name'],
      "生产厂家": result_baike_sub['manufacturer'],
      "产地": result_baike_sub['origin'],
      "品牌商|代理商": result_baike_sub['brand'],
      "上市时间": result_baike_sub['available_time'],
      "认证情况": result_baike_sub['certification'],
      "认证编号": result_baike_sub['cert_no'],
      "价格区间": result_baike_sub['price_range'],
      "产品成分": result_baike_sub['ingredients'],
      "产品特点": result_baike_sub['features'],
      "市场定位": result_baike_sub['market'],
      "产品功效": result_baike_sub['effects'],
      "使用部位": result_baike_sub['body_parts'],
      "治疗方法": result_baike_sub['method'],
      "技术要点": result_baike_sub['tech_points'],
      "使用人群": result_baike_sub['group'],
      "操作前注意事项": result_baike_sub['before_op'],
      "操作后注意事项": result_baike_sub['after_op'],
    })

  # 读取同目录下的 Markdown 文件作为提示词
  script_dir = os.path.dirname(os.path.abspath(__file__))
  md_path = os.path.join(script_dir, "触点1V1单品文案.md")
  with open(md_path, "r", encoding="utf-8") as f:
    prompt_text = f.read()

  # 替换提示词中的占位符
  prompt_text = prompt_text.replace("{product_info}", json.dumps(product_info_text, ensure_ascii=False, indent=2))
  prompt_text = prompt_text.replace("{activity_info}", json.dumps(activity_text, ensure_ascii=False, indent=2))
  prompt_text = prompt_text.replace("{product_baike_info}", json.dumps(product_baike_info, ensure_ascii=False, indent=2)) 


  # 请求模型
  completion1v1 = client.chat.completions.create(
    timeout=None,
    extra_body={"temperature": 0.8},
    model=config_model['model_name'],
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
  wenan = completion1v1.choices[0].message.content
  # exit()
  
  # 替换模型输出中的链接占位为真正的链接  <sku_url> <activity_url>
  activity_url = activity_info[0]['link']
  goods_link_sql = f"SELECT * FROM tb_goods_link WHERE goods_id = {skuid} and link_type = 'buy' and activity_id = {activity_id}"
  goods_link_info = core_db.execute_query(goods_link_sql)
  sku_url = goods_link_info[0]['link']
  # print(sku_url,skuid)
  # exit()
  wenan = wenan.replace("<sku_url>", sku_url)
  wenan = wenan.replace("<activity_url>", activity_url)

  # 发送飞书
  # status, resp_text = send_feishu_text(webhook_url, f"第{day}天1V1==========\n" + completion1v1.choices[0].message.content)
  # status, resp_text = send_feishu_text(webhook_url, f"第{day}天朋友圈==========\n" + completion_p.choices[0].message.content)

  print(wenan + '\n=====================')
  final_output_text.append({
    "sku_id": product_info_text[0]['skuid'],
    "商品名称": product_info_text[0]['商品名'],
    "文案": wenan,
  })

# 写入 Excel 文件
df = pd.DataFrame(final_output_text)
file_name = f"activity_id_1V1单产品触点_{activity_id}.xlsx"
df.to_excel(file_name, index=False)

# 上传文件到飞书，并生成 file_key 调用 upload_feishu.py
from upload_feishu import upload_and_send, upload, extract_file_key, send_file_message
chat_id = "oc_c356df28aedeb2654671edf9dc24c003"
res = upload_and_send(file_name, receive_id=chat_id, receive_id_type="chat_id")
