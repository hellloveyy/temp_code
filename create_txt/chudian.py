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

# config_model = Config_model["gemini"]["gemini-2.5-pro"]
config_model = Config_model["volcengine"]["thinking-public"]

client = OpenAI(
  base_url=config_model['url'],
  api_key=config_model['api_key'],
)

core_db = PostgresDB(env_prefix="CORE")
content_db = PostgresDB(env_prefix="CONTENT")
webhook_url = "https://open.feishu.cn/open-apis/bot/v2/hook/899af6c3-caf8-437d-8710-ca4575057bc8"

# 变量填充
## 机构名称
org_name = '北京崇塑医疗美容诊所'
## 活动信息查询
activity_id = 19


activity_info = f"SELECT * FROM tb_activity WHERE id = {activity_id}"
activity_info = core_db.execute_query(activity_info)
activity_text = {}
activity_text['活动主题'] = activity_info[0]['title']
activity_text['活动描述'] = activity_info[0]['description']
activity_text['开始时间'] = str(activity_info[0]['purchase_start_time'])
activity_text['结束时间'] = str(activity_info[0]['purchase_end_time'])
activity_text['机构名称'] = org_name

## 活动天数（按活动跨度的全部自然日计算，含起止日）
try:
    start_raw = activity_info[0]['purchase_start_time']
    end_raw = activity_info[0]['purchase_end_time']

    def _to_dt(x):
        if isinstance(x, datetime.datetime):
            return x
        if isinstance(x, str):
            # 优先 ISO 格式，其次常见的 "YYYY-MM-DD HH:MM:SS" / "YYYY-MM-DD"
            try:
                return datetime.datetime.fromisoformat(x)
            except Exception:
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                    try:
                        return datetime.datetime.strptime(x[:len(fmt)], fmt)
                    except Exception:
                        pass
        return x  # 直接返回，若不是上述类型，后续可能抛错

    start_dt = _to_dt(start_raw)
    end_dt = _to_dt(end_raw)
    # 以自然日计算，包含开始与结束当天,如果超过 10 天默认只生成 10 天的内容
    days = max(1, (end_dt.date() - start_dt.date()).days + 1)
except Exception as e:
    print("计算活动天数失败，默认 days=1:", e)
    days = 1

# print(activity_text)
# exit()

activity = f"SELECT * FROM tb_activity_goods WHERE activity_id = {activity_id}"
activity = core_db.execute_query(activity)

product_paipin = []
baike_paipin = []
sku_baike_ids = []

for item in activity:
  skuid = item['goods_id']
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

  # 打印商品信息
  if item['limit_quantity'] and item['limit_quantity'] > 0 :
    limit_quantity = f"每人限购{item['limit_quantity']}单"
  else:
    limit_quantity = "不限购"

  if item['stock'] and item['stock'] > 0:
    stock = f"库存{item['stock']}单"
  else:
    stock = "不限库存"

  if item['is_main'] == 1:
    is_main = "是主推品"
  else:
    is_main = "非主推品"
  # 拼接商品信息
  product_paipin.append({
    "skuid":result[0]['id'],
    "商品名": result[0]['name'],
    "卖点": result[0]['sell_point'],
    "描述": result[0]['description'],
    "原价": result[0]['price']/100,
    "商品类型": goods_type,
    "活动价": item['price']/100,
    "是否限购": limit_quantity,
    "库存": stock,
    "下单后核验有效期": item['valid_days'],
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
      if result[0]['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])
  elif result[0]['goods_type'] == 3:
    itemsubid = []
    
    for itemsub in result[0]['sub_sku_ids'][0]['goods_list']:
      # print(itemsub)
      # exit()
      # 会有id不存在的情况,如果不存在则不append
      if 'id' in itemsub['data'] and itemsub['data']['id']:
        itemsubid.append(itemsub['data']['id'])
    itemsubid = ",".join(map(str, itemsubid))
    query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
    result_sub = core_db.execute_query(query)
    for result_sub_sub in result_sub:
      if result[0]['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])
  elif result[0]['goods_type'] == 4:
    itemsubid = []
    for itemsub in result[0]['sub_sku_ids']:
      itemsubid.append(itemsub['sku_id'])
    itemsubid = ",".join(map(str, itemsubid))
    query = f"SELECT * FROM tb_goods WHERE id in ({itemsubid})"
    result_sub = core_db.execute_query(query)
    for result_sub_sub in result_sub:
      if result[0]['product_id'] not in sku_baike_ids:
        sku_baike_ids.append(result_sub_sub['product_id'])

# 去重并查询百科（按单个商品维度）
sku_baike_ids = ",".join(map(str, sku_baike_ids))
query = f"SELECT * FROM content_library_baike WHERE product_id in ({sku_baike_ids})"
result_baike = content_db.execute_query(query)
for result_baike_sub in result_baike:
  baike_paipin.append({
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
md_path = os.path.join(script_dir, "触点排品.md")
with open(md_path, "r", encoding="utf-8") as f:
  prompt_text = f.read()


prompt_text = prompt_text.replace("{days}", str(days))
prompt_text = prompt_text.replace("{product_paipin}", json.dumps(product_paipin, ensure_ascii=False, indent=2))
prompt_text = prompt_text.replace("{baike_paipin}", json.dumps(baike_paipin, ensure_ascii=False, indent=2))
# print(prompt_text)
# 统计请求时长（保持请求体结构不变，仅替换 text 内容）
completion = client.chat.completions.create(
  timeout=None,
  extra_body={"temperature": 0.8},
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

def _extract_json_array(text: str):
  """从大模型返回文本中尽力提取 JSON 数组结构。
  支持直接 JSON、```json 代码块、或文本中包含的首个完整数组。
  """
  # 1) 直接尝试解析
  try:
    parsed = json.loads(text)
    if isinstance(parsed, list):
      return parsed
  except Exception:
    pass

  # 2) 尝试从 ```json 代码块中提取
  fence = "```"
  if fence in text:
    parts = text.split(fence)
    for i in range(1, len(parts), 2):  # 代码块内容通常在奇数索引
      block = parts[i]
      # 去掉可能的语言标记，如 json、JSON 等
      first_newline = block.find("\n")
      if first_newline != -1:
        lang = block[:first_newline].strip().lower()
        body = block[first_newline+1:]
      else:
        lang = ""
        body = block
      try:
        parsed = json.loads(body)
        if isinstance(parsed, list):
          return parsed
      except Exception:
        continue

  # 3) 从全文中寻找第一个平衡的 JSON 数组
  start = text.find('[')
  if start != -1:
    depth = 0
    for idx in range(start, len(text)):
      ch = text[idx]
      if ch == '[':
        depth += 1
      elif ch == ']':
        depth -= 1
        if depth == 0:
          candidate = text[start:idx+1]
          try:
            parsed = json.loads(candidate)
            if isinstance(parsed, list):
              return parsed
          except Exception:
            break
  return None

# 原始文本
raw_output_text = completion.choices[0].message.content

# 尝试解析为结构化数组
output_text = _extract_json_array(raw_output_text)
if output_text is None:
  # 打印原始文本方便排查，并中止运行
  print("模型返回的文本无法解析为 JSON 数组，原文如下：\n")
  print(raw_output_text)
  raise RuntimeError("无法解析模型返回结果为结构化 JSON。请检查提示词或返回内容格式。")

# 发送飞书（如需）
# status, resp_text = send_feishu_text(webhook_url, f"{org_name}_排品思路:\n" + json.dumps(output_text, ensure_ascii=False, indent=2))

print(output_text)
# exit()
# output_text = [{'天数': '1', '当天推荐商品': [{'skuid': 294, '商品名': '蛋白光光子嫩肤', '类型': '低价引流品'}, {'skuid': 295, '商品名': '崇塑水光+蛋白光光子嫩肤+润百颜玻玻针', '类型': '低价引流品'}, {'skuid': 310, '商品名': '半岛舒敏专家+黄极光', '类型': '主推品'}], '当天为什么推荐的理由': '开门红聚焦「低门槛+高频需求」，128元蛋白光（基础提亮）、780元水光+光子+玻玻（基础补水提亮）作为低价引流品快速拉新，搭配敏感肌修复主推品（半岛舒敏+黄极光）承接「敏感肌急救」核心人群，用超低价打开流量入口，主推品实现精准转化'}, {'天数': '2', '当天推荐商品': [{'skuid': 306, '商品名': '童颜超声全面部提升', '类型': '主推品'}, {'skuid': 299, '商品名': '崇塑水光+润百颜玻玻（水微联合）', '类型': '低价引流品'}, {'skuid': 313, '商品名': '科优妍玻尿酸B5补水导入年卡', '类型': '普通品'}], '当天为什么推荐的理由': '延续开门红流量，推面部提升主推品（童颜超声）覆盖「抗衰入门」需求，搭配680元基础补水低价套餐（崇塑水光+润百颜玻玻）降低决策门槛，1980元年卡（全年补水）提升客单价，用主推品带动抗衰转化，年卡锁定长期复购'}, {'天数': '3', '当天推荐商品': [{'skuid': 317, '商品名': '崇塑光影钻石卡', '类型': '主推品'}, {'skuid': 300, '商品名': '润致娃娃针+嗨体2.5', '类型': '低价引流品'}, {'skuid': 302, '商品名': '半岛黄金超声炮全面部提升', '类型': '普通品'}], '当天为什么推荐的理由': '进入稳定期，推「三年光子自由」主推卡（崇塑光影钻石卡）锁定长期复购，搭配780元中高端补水套餐（娃娃针+嗨体）吸引「中高端补水」用户，2999元黄金超声炮承接「深度抗衰」高客单价转化，用长期卡+抗衰套餐覆盖全价带需求'}, {'天数': '4', '当天推荐商品': [{'skuid': 310, '商品名': '半岛舒敏专家+黄极光', '类型': '主推品'}, {'skuid': 301, '商品名': '嗨体1.5+嗨体2.5', '类型': '低价引流品'}, {'skuid': 312, '商品名': '修丽可植萃修复+半岛黄极光', '类型': '低价引流品'}], '当天为什么推荐的理由': '稳定期聚焦「多场景覆盖」，复推敏感肌主推品承接核心人群，搭配980元颈纹+面部补水套餐（嗨体1.5+2.5）覆盖「颈纹抗衰」需求，399元术后修复套餐（修丽可+黄极光）吸引「医美术后」用户，用低价套餐降低决策门槛，主推品稳定转化'}, {'天数': '5', '当天推荐商品': [{'skuid': 306, '商品名': '童颜超声全面部提升', '类型': '主推品'}, {'skuid': 307, '商品名': '可丽金星光胶原蛋白', '类型': '低价引流品'}, {'skuid': 305, '商品名': '聚臻美黄金微针+崇塑PIUS胶原瓶（足量8mg胶原蛋白）', '类型': '普通品'}], '当天为什么推荐的理由': '稳定期深化「抗衰场景」，复推面部提升主推品（童颜超声）带动抗衰转化，搭配980元胶原补充针剂（可丽金星光）吸引「胶原流失」用户，3680元黄金微针+胶原瓶套餐（细纹修复）承接「深度抗衰」需求，覆盖「提升+胶原+细纹」全链路抗衰'}, {'天数': '6', '当天推荐商品': [{'skuid': 317, '商品名': '崇塑光影钻石卡', '类型': '主推品'}, {'skuid': 294, '商品名': '蛋白光光子嫩肤', '类型': '低价引流品'}, {'skuid': 313, '商品名': '科优妍玻尿酸B5补水导入年卡', '类型': '普通品'}], '当天为什么推荐的理由': '稳定期强化「长期需求」，复推「三年光子自由」主推卡锁定长期用户，搭配128元蛋白光（入门尝试）吸引新用户，1980元年卡（全年补水）提升客单价，用「入门低价+长期卡+年卡」组合覆盖「尝试→复购→长期」用户生命周期'}, {'天数': '7', '当天推荐商品': [{'skuid': 310, '商品名': '半岛舒敏专家+黄极光', '类型': '主推品'}, {'skuid': 300, '商品名': '润致娃娃针+嗨体2.5', '类型': '低价引流品'}, {'skuid': 302, '商品名': '半岛黄金超声炮全面部提升', '类型': '普通品'}], '当天为什么推荐的理由': '稳定期覆盖「敏感+抗衰」组合，复推敏感肌主推品承接核心人群，搭配780元中高端补水套餐（娃娃针+嗨体）降低敏感肌用户的抗衰门槛，2999元黄金超声炮承接「深度抗衰」需求，解决「敏感肌也想抗衰」的痛点'}, {'天数': '8', '当天推荐商品': [{'skuid': 306, '商品名': '童颜超声全面部提升', '类型': '主推品'}, {'skuid': 301, '商品名': '嗨体1.5+嗨体2.5', '类型': '低价引流品'}, {'skuid': 305, '商品名': '聚臻美黄金微针+崇塑PIUS胶原瓶（足量8mg胶原蛋白）', '类型': '普通品'}], '当天为什么推荐的理由': '冲刺前预热「抗衰核心」，复推面部提升主推品（童颜超声）聚焦抗衰转化，搭配980元颈纹套餐（嗨体1.5+2.5）吸引「颈纹抗衰」入门用户，3680元黄金微针+胶原瓶套餐（细纹修复）承接「深度抗衰」需求，为冲刺期蓄客'}, {'天数': '9', '当天推荐商品': [{'skuid': 317, '商品名': '崇塑光影钻石卡', '类型': '主推品'}, {'skuid': 312, '商品名': '修丽可植萃修复+半岛黄极光', '类型': '低价引流品'}, {'skuid': 313, '商品名': '科优妍玻尿酸B5补水导入年卡', '类型': '普通品'}], '当天为什么推荐的理由': '冲刺期强化「长期+修复」，复推「三年光子自由」主推卡锁定长期复购，搭配399元术后修复套餐（修丽可+黄极光）吸引「医美术后」用户，1980元年卡（全年补水）提升客单价，用「修复+长期+补水」组合覆盖冲刺期高转化场景'}, {'天数': '10', '当天推荐商品': [{'skuid': 310, '商品名': '半岛舒敏专家+黄极光', '类型': '主推品'}, {'skuid': 306, '商品名': '童颜超声全面部提升', '类型': '主推品'}, {'skuid': 317, '商品名': '崇塑光影钻石卡', '类型': '主推品'}], '当天为什么推荐的理由': '冲刺日集中「核心主推」，齐推敏感肌修复（半岛舒敏+黄极光）、面部提升（童颜超声）、三年光子自由（崇塑光影钻石卡）三大主推品，覆盖「敏感肌急救」「面部抗衰」「长期光子需求」三大核心场景，最大化集中流量转化，冲刺活动目标'}]


temps = {
  1: """
🙋‍♀️hello亲爱的，欧慈【9月礼遇师恩】活动限时开始🎉，超多破价，全年最划算，千万不要错过❗️❗️

1️⃣【百元冰点价】库存已经不多👇
◈【丝丽516+润百颜玻玻】¥399
把水“灌”进基底，补水+养肤
◈【润致娃娃+丰丽雅】¥599
天花板长效水光CP，内补水，外抚纹
👉<skuid:xx>
--------------
2️⃣然后给姐妹来点1+1+1>3【光电&水光组合拳】震撼！一次包含👉「星耀超光子+润致缇透动能素+丰丽雅」

💰原价2980，活动价999/次，每人限购2次，优先锁定

▪️星耀超光子（全模式*1）
⚡️光电界“全能战士”，改善皮肤色素问题，皮肤干净有光泽
▪️润致缇透动能素（3ml*1）+丰丽雅（3ml*1）
💦“补水双子星”，将水分和养分“喂”到皮肤深层，从此告别暗沉粗糙肌👍
👉<skuid:xx>
--------------
✨更有十几款热卖套餐 冰点价等你来抢
👉<activity>
-------北京崇塑医疗美容诊所-------
""",
  2: """
👍比敷100片面膜都管用的欧慈美白方案→【赛诺龙超皮秒+丝缇珂透明质酸保湿精华露】，谁不入谁是小傻宝！

🔒昨天就已经有超多姐妹机智地锁定了名额，我看了一下库存余额仅剩47单，夏天晒黑的姐妹速冲🏃‍♀️

💰原价¥2680，限时活动价¥899（价格超香，一定要拍）

➠【超皮秒】嫩肤紧致，get干净透亮牛奶肌
➠【丝缇珂】术后黄金修复搭档，好皮肤持久在线
✅一个主攻，一个主攻，效果好的同时缩短修复期👍
👉<skuid:xx>
--------------
所有产品均支持扫码验真，速戳链接预约，售罄不再补库存
👉<activity>
-------北京崇塑医疗美容诊所-------
""",
  3: """
🔥活动已到第3天，给姐妹特殊申请了【艾维岚上瘾红*3】🔴
💥💥💥惊爆价9999！每人限购1次（这么给力的羊毛我看谁不薅？！）

库存超级有限，收到本条消息抓紧入手

👍从源头唤醒肌肤自身年轻力的“胶原蛋白加工厂”，从内而外透出紧致饱满通透的少女脸💖

这个3️⃣次套餐正好一个疗程，让你的皮肤巅峰状态轻松维持一年以上，“教会”皮肤实现自我年轻！
👉<skuid:xx>
--------------
⏳活动结束立马恢复原价，更多爆品优惠姐妹可以进
👉<activity>
-------北京崇塑医疗美容诊所-------
""",
  4: """
💖今天是姐妹坦白局🙋‍♀️不管是大热明星，还是医美内部医生护士，全都爱做的动作【补胶原】，到底有什么魅力？
✨那就是实现面部“轻薄式支撑饱满”！

我们给姐妹准备了2个套餐，你们可以根据自己的皮肤需求选择适合自己的套餐👇

1️⃣【科丽真101胶原*1+润百颜玻玻*1】¥1199
➾重组III型人源化胶原蛋白深层修复+高浓度HA补水，内外兼修“逆龄水光肌”！
💡25+左右皮肤出现初老情况的姐妹冲
👉<skuid:xx>
--------------
2️⃣【妮凯丽525胶原水光+润百颜玻玻】¥3980
➾直补皮肤最重要的胶原类型I型活性牛跟腱胶原+细胞级深层补水，直接补到真皮层，实现面部紧致、饱满、水润、Q弹！
💡30+面部出现明显松弛、衰老、干瘪的姐妹冲
👉<skuid:xx>

🚀更多抗衰爆品项目，一键直达
👉<activity>
-------北京崇塑医疗美容诊所-------
""",
  5: """
😫不知不觉活动已经进入倒计时，赶紧再给姐妹们分享一下「性价比套餐」，锁定最优惠的价格❗️

看了一眼后台，已经有超多姐妹下单了，姐妹们是真的知道什么是好东西哇😂

1️⃣【思伊美清若*1+润百颜玻玻*1】¥1099
➾一个“外补”，一个“内养”，真正实现从基底到表皮的水润、强韧、有光泽
💡皮肤干燥、上妆总卡粉、泛红敏感、的姐妹冲
👉<skuid:xx>
--------------
2️⃣【润百颜玻玻*3+星耀超光子全模式*3】¥1699
➾补水+嫩肤的超绝搭配，细胞级深层补水，光子告别皮肤瑕疵，实现从内而外的通透亮白！
💡大干皮、斑点、肤色不均暗沉的节目冲
👉<skuid:xx>

⏳活动结束立马恢复原价，更多爆品优惠等待姐妹解锁
<activity>
-------北京崇塑医疗美容诊所-------
""",
  6: """
宝贝🙋‍♀️欧慈【9月礼遇师恩】今天就要结束了，明天会全线涨价📈
这波不容错过的专享好价，现在买就是最省钱的时候💥

🕐【黄金微针4.0+易可美新肌瓶】这对黄金CP想重点跟你们分享👇

⏳活动时间已进入倒计时，看到这条消息的姐妹快下手，实现从破坏重建到快速治愈的完美闭环

💰原价2680，限时活动价1680👍
✅做一次=毛孔细腻反光、肌肤透亮有质感✨
👉<skuid:xx>
--------------
🚀还有超多爆品项目，一键直达
👉<activity>
-------北京崇塑医疗美容诊所-------
"""
}

# 最终模型输出的文案数组，写入到 Excel中
final_output_text = []

### --- 整个活动遍历
for idx, item in enumerate(output_text):
  # print(item['天数'])
  # exit()
  day = item["天数"]
  product_info = item["当天推荐商品"]
  product_info_text = []
  
  # 获取temp变量: 首日=1, 末日=6, 中间随机2-5
  total_days = len(output_text)
  if idx == 0:
    temp_num = 1
  elif idx == total_days - 1:
    temp_num = 6
  else:
    temp_num = random.choice([2, 3, 4, 5])
  temp = temps[temp_num]
  # print(f"对应的temp: {temp}")

  # 当前天的商品百科信息（汇总）
  product_baike_info = []

  ### --- 天维度
  sku_baike_ids = []

  for vardsku in product_info:
    skuid = vardsku['skuid']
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
  md_path = os.path.join(script_dir, "触点1V1文案.md")
  with open(md_path, "r", encoding="utf-8") as f:
    prompt_text = f.read()

  # 替换提示词中的占位符
  prompt_text = prompt_text.replace("{temp}", temp)
  prompt_text = prompt_text.replace("{product_info}", json.dumps(product_info_text, ensure_ascii=False, indent=2))
  prompt_text = prompt_text.replace("{activity_info}", json.dumps(activity_text, ensure_ascii=False, indent=2))
  prompt_text = prompt_text.replace("{day}", day)
  prompt_text = prompt_text.replace("{days}", str(days))
  prompt_text = prompt_text.replace("{product_baike_info}", json.dumps(product_baike_info, ensure_ascii=False, indent=2)) 

  # print(prompt_text)
  # exit()

  # 请求模型
  config_model_1 = Config_model["kimi"]["k2-turbo-public"]
  client = OpenAI(
    base_url=config_model_1['url'],
    api_key=config_model_1['api_key'],
  )
  completion1v1 = client.chat.completions.create(
    timeout=None,
    extra_body={"temperature": 0.8},
    model=config_model_1['model_name'],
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

  # 读取同目录下的 Markdown 文件作为提示词
  script_dir = os.path.dirname(os.path.abspath(__file__))
  md_path = os.path.join(script_dir, "触点朋友圈文案.md")
  with open(md_path, "r", encoding="utf-8") as f:
    prompt_text_p = f.read()

  prompt_text_p = prompt_text_p.replace("{origin_text}", completion1v1.choices[0].message.content)
  completion_p = client.chat.completions.create(
    timeout=None,
    extra_body={"temperature": 0.8},
    model=config_model_1['model_name'],
    messages=[
      {
        "role": "user",
        "content": [
          {
            "type": "text",
            "text": prompt_text_p
          }
        ]
      }
    ]
  )


  # 发送飞书
  # status, resp_text = send_feishu_text(webhook_url, f"第{day}天1V1==========\n" + completion1v1.choices[0].message.content)
  # status, resp_text = send_feishu_text(webhook_url, f"第{day}天朋友圈==========\n" + completion_p.choices[0].message.content)

  print(completion1v1.choices[0].message.content + '\n=====================')
  print(completion_p.choices[0].message.content + '\n=====================')
  final_output_text.append({
    "天数": day,
    "1V1文案": completion1v1.choices[0].message.content,
    "朋友圈文案":completion_p.choices[0].message.content
  })

# 写入 Excel 文件
df = pd.DataFrame(final_output_text)
file_name = f"activity_id_{activity_id}_{org_name}.xlsx"
df.to_excel(file_name, index=False)

# 上传文件到飞书，并生成 file_key 调用 upload_feishu.py
from upload_feishu import upload_and_send, upload, extract_file_key, send_file_message
chat_id = "oc_c356df28aedeb2654671edf9dc24c003"
res = upload_and_send(file_name, receive_id=chat_id, receive_id_type="chat_id")
