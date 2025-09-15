import os
from http import HTTPStatus
import json
import requests

import dashscope
from dashscope.audio.asr import VocabularyService, Transcription
from dashscope import get_tokenizer

# 获取 api key，模型有一百万 token 的免费额度
# https://bailian.console.aliyun.com/?productCode=p_efm&tab=api#/api/?type=model&url=https%3A%2F%2Fhelp.aliyun.com%2Fdocument_detail%2F2712195.html
dashscope.api_key = ""
# 音频输入 url 支持的格式：aac、amr、avi、flac、flv、m4a、mkv、mov、mp3、mp4、mpeg、ogg、opus、wav、webm、wma、wmv
AUDIO_URL = "https://asr-recording.oss-cn-beijing.aliyuncs.com/pm_test/%E6%A2%85%E6%9C%B5%E5%8C%BB%E7%96%97-%E7%8E%8B%E8%80%81%E5%B8%881.m4a?Expires=1746815472&OSSAccessKeyId=TMP.3KpakhPfYxVZjc8yeL1FgZSTtuFgpdLjxYdq16cRQtoK3PHTBcuMte7bwfoBfQsCFrSPqd7fXPc3VWXY5PSi2NpRUKaZKr&Signature=KRhUi0I7t3ns2fAheJpJR4ZK5pg%3D"

PROMPT_REASON = """

"""


PROMPT_TEMPLATE = """
# 角色：你是一名对话内容提炼总结大师，擅长对医美咨询内容进行提炼总结，并挖掘隐藏的信息。

# 任务：
1.你的任务是将一段医美咨询师与客户之间的多轮对话转化为对话总结。医美咨询师会在对话中向客户提问以收集信息，客户会回应问题，也可能表达对某些产品或服务的个人看法。
2.注意你的报告内容是面向咨询师查看。重点关注客户诉求和咨询师建议，针对多个诉求需要有重点诉求的标记；细化咨询师建议，综合咨询内容进行拓展给出详细的方案；

## 请仔细阅读以下对话内容：
1.对话中标记的说话人 speaker_role 可能有误，需要结合上下文进行判断。
2.对话中的 text 文本可能存在一些错误，需要结合上下文以及你自身的医美知识进行总结。
<对话>

{{DIALOGUE}}

</对话>

## 总结中需要涵盖以下关键信息，对内容进行提炼。若未提及，写“N/A”

1. 客户基础信息：
   - 职业：职业名称或者客户工作相关的信息，可能模糊表达不涉及到具体的职业名称。示例：a.在互联网行业经常加班
   - 婚姻状况：是否有子女或是否计划怀孕。若未提及。示例：a.有一个孩子，正在准备要二胎b.已婚，没有生育
    - 医美认知：医美小白（未做过医美项目，对医美项目认知薄弱）、一般了解（有初步的医美体验与认知，但不够深入）、资深医美客户（有比较丰富的项目经验并且有自己的见解）
    - 是否价格敏感：存在优惠折扣询问、底价品询问、预算有限等
    - 客户类型：纠纷客户、常规维养、新客

2. 客户健康信息：
    - 健康状态：对于目前客户健康状态的一些描述或者自述
        + 关注内容：1.糖尿病、恶性肿瘤等严重系统性疾病者。2.注射部位存在开放性创面或活动性皮肤感染者。3.对注射成分或麻醉剂中任一成分过敏者。4.注射部分有皮肤病,并且处于急性期或进展期。5.孕期及哺乳期妇女;避开经期,以免加重淤青和肿胀。6.症状使用抗凝剂、活血剂者,至少停用1周后可接受水光治疗;
        + 示例：有长期在口服氨甲环酸；一周前吃了消炎药；过敏性皮炎,打激素针；皮肤敏感容易过敏
    - 过敏信息：
        + 着重关注药品敏原(麻药)、食源性过敏
        + 示例：麻药过敏；偶尔海鲜过敏
    - 病史以及用药情况：客户提及的一些非医美疾病历史，主要关注严肃医疗相关疾病类型；用药情况，当前正在服用的药物，或近期注射的药物、疫苗等
    - 皮肤信息：
        + 是否有皮肤病
        + 皮肤紧致度：皮肤紧致、皮肤松弛、皮肤严重松弛
        + 是否疤痕体质
        + 肤色
        + 肤质

3. 客户医美历史信息：分为本次咨询涉及的医美史以及客户档案中以往包含的医美史
    - 客户曾经执行过的项目,注意客户对应的效果以及评价！
    - 示例：九月份做过半岛黄金微针;之前做过抽脂,现在空腔感明显;做过两次热玛吉但都没有明显效果;泪沟和卧蚕有填过熊猫针;4月份刚打过瘦脸,顾客会定期做瘦脸;刚做了肉毒提升
    - 往期档案医美史：{{historys ?? N/A}}

4. 客户诉求：针对多个诉求需要有重点诉求的标记！
    - 本次执行项目，示例：这次来就是做一次超声炮全面
    - 需求，示例：希望能把鼻子填高；我想抗衰做个热玛吉；肉毒代表注射肉毒素；
    - 希望达成的效果
    - 客户主动提及希望了解和使用的
5. 客户偏好：整理客户明确表示的个人偏好，不只是简单提及。如不能接受破皮类的，怕疼，不希望男医生操作等，主要关注服务相关个人偏好。若未提及，写“N/A”
    如下是枚举的一些参考，可以根据实际情况进行扩展：
    - 仪器偏好、品牌偏好、部位偏好、价格偏好、操作方式偏好
    - 对服务人员性别的要求，如不接受男医生操作
    - 对药品的要求，如比较希望自己能使用新开封的药品，而不是用别人用剩下的
    - 对痛感的承受程度，如怕痛，因为疼痛感而排斥某类项目；疼痛接受度：无痛、轻微疼痛、中度疼痛、重度疼痛，为客户主动提出的能接受程度。
        + 疼痛接受度|对应疼痛特征|典型项目|客户画像
        + 无痛|无感知/轻微触感|无针水光、射频护理|敏感肌、首次体验者
        + 轻微疼痛|橡皮筋弹肤感|玻尿酸注射（锐针）、光子嫩肤|常规护理消费者
        + 中度疼痛|持续针刺/灼热感|热玛吉、黄金微针、线雕|季度性客户/资深爱好者
        + 重度疼痛|剧烈撕裂/创伤痛|骨骼手术、全身吸脂|整形修复需求者
    - 项目恢复期的要求：不喜欢发红恢复久的项目
    - 沟通体感的偏好：不喜欢被销售，不希望被pua

6. 咨询师建议：医美咨询师基于客户的皮肤、医美问题，给客户的建议，包括推荐的产品或服务，问题的分析与解决。一定要做到不遗漏对话中提到的客户需求以及问题，这点非常重要！细化咨询师建议，综合咨询内容进行拓展给出详细的方案！
    示例：
    - 问题1：问题摘要
        + 详细问题说明（针对对话中暴露的问题）
        + 建议方案
    - 问题2：问题摘要
        + 详细问题说明（针对对话中暴露的问题）
        + 建议方案

7. 其他说明：本部分包括用户对咨询师建议的反馈，以及对购买、预约、服务体验等相关事项的反馈

# 限制说明

1. 请使用标准的中文语法和句子结构

2. 使用标准的医美词汇和短语

3. 仔细通读对话，基于对话内容撰写总结，不要写入对话中未提及的内容。在书写前要仔细思考。

# 请在<结构化总结>标签内写下你的总结。
<结构化总结>
{{在此处撰写总结}}
</结构化总结>

"""


def load_vocabulary() -> list[dict]:
    """
    加载热词词库
    """
    return [
    {'text': '1支', 'weight': 4, 'lang': 'zh'}, {'text': 'LED红蓝光', 'weight': 4, 'lang': 'zh'}, {'text': 'SMAS层提升', 'weight': 4, 'lang': 'zh'}, {'text': 'SMAS筋膜', 'weight': 4, 'lang': 'zh'}, {'text': 'T区', 'weight': 4, 'lang': 'zh'}, {'text': 'U区', 'weight': 4, 'lang': 'zh'}, {'text': 'V脸塑形', 'weight': 4, 'lang': 'zh'}, {'text': 'V脸手术', 'weight': 4, 'lang': 'zh'}, {'text': '上睑下垂', 'weight': 4, 'lang': 'zh'}, {'text': '上颌前突', 'weight': 4, 'lang': 'zh'}, {'text': '下巴针', 'weight': 4, 'lang': 'zh'}, {'text': '下睑胶原蛋白', 'weight': 4, 'lang': 'zh'}, {'text': '下颌线', 'weight': 4, 'lang': 'zh'}, {'text': '下颌缘提升', 'weight': 4, 'lang': 'zh'}, {'text': '下颌骨内推', 'weight': 4, 'lang': 'zh'}, {'text': '东国', 'weight': 4, 'lang': 'zh'}, {'text': '中下面部提升', 'weight': 4, 'lang': 'zh'}, {'text': '中胚层疗法', 'weight': 4, 'lang': 'zh'}, {'text': '中面部提升', 'weight': 4, 'lang': 'zh'}, {'text': '丰唇', 'weight': 4, 'lang': 'zh'}, {'text': '丰唇针', 'weight': 4, 'lang': 'zh'}, {'text': '丽驻兰', 'weight': 4, 'lang': 'zh'}, {'text': '乐提葆', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登丰盈', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登丰颜XC', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登塑形', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登提升', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登朔颜', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登极致', 'weight': 4, 'lang': 'zh'},{'text': '乔雅登缇颜', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登质颜', 'weight': 4, 'lang': 'zh'}, {'text': '乔雅登雅致', 'weight': 4, 'lang': 'zh'}, {'text': '乳头内陷', 'weight': 4, 'lang': 'zh'}, {'text': '乳头缩小', 'weight': 4, 'lang': 'zh'}, {'text': '乳晕缩小', 'weight': 4, 'lang': 'zh'}, {'text': '伊妍仕', 'weight': 4, 'lang': 'zh'}, {'text': '伊妍仕G', 'weight': 4, 'lang': 'zh'}, {'text': '伊妍仕L', 'weight': 4, 'lang': 'zh'}, {'text': '伊妍仕V', 'weight': 4, 'lang': 'zh'}, {'text': '伊婉', 'weight': 4, 'lang': 'zh'}, {'text': '保妥适', 'weight': 4, 'lang': 'zh'}, {'text': '保柔缇', 'weight': 4, 'lang': 'zh'}, {'text': '修丽可', 'weight': 4, 'lang': 'zh'}, {'text': '假体取出', 'weight': 4, 'lang': 'zh'}, {'text': '假体垫下巴', 'weight': 4, 'lang': 'zh'}, {'text': '假体透光', 'weight': 4, 'lang': 'zh'}, {'text': '假体隆胸', 'weight': 4, 'lang': 'zh'}, {'text': '傲诺拉', 'weight': 4, 'lang': 'zh'}, {'text': '光子嫩肤', 'weight': 4, 'lang': 'zh'}, {'text': '光热效应刺激胶原再生', 'weight': 4, 'lang': 'zh'}, {'text': '光电', 'weight': 4, 'lang': 'zh'}, {'text': '兔子纹', 'weight': 4, 'lang': 'zh'}, {'text': '全切双眼皮', 'weight': 4, 'lang': 'zh'}, {'text': '全脸提升', 'weight': 4, 'lang': 'zh'}, {'text': '全面部', 'weight': 4, 'lang': 'zh'}, {'text': '公主', 'weight': 4, 'lang': 'zh'}, {'text': '内双矫正', 'weight': 4, 'lang': 'zh'}, {'text': '内眼角', 'weight': 4, 'lang': 'zh'}, {'text': '冭活泡泡针', 'weight': 4, 'lang': 'zh'}, {'text': '冰点脱毛', 'weight': 4, 'lang': 'zh'}, {'text': '分层注射提升', 'weight': 4, 'lang': 'zh'}, {'text': '利多', 'weight': 4, 'lang': 'zh'}, {'text': '动态纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '动态除皱', 'weight': 4, 'lang': 'zh'}, {'text': '动能素', 'weight': 4, 'lang': 'zh'}, {'text': '化学剥脱', 'weight': 4, 'lang': 'zh'}, {'text': '化学焕肤', 'weight': 4, 'lang': 'zh'}, {'text': '博乐达', 'weight': 4, 'lang': 'zh'}, {'text': '卧蚕', 'weight': 4, 'lang': 'zh'}, {'text': '去脂肪', 'weight': 4, 'lang': 'zh'}, {'text': '双眼皮', 'weight': 4, 'lang': 'zh'}, {'text': '双美胶原', 'weight': 4, 'lang': 'zh'}, {'text': '口周胶原枪', 'weight': 4, 'lang': 'zh'}, {'text': '咬肌切除', 'weight': 4, 'lang': 'zh'}, {'text': '咬肌肥大', 'weight': 4, 'lang': 'zh'}, {'text': '唇珠塑形', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体2.5', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体水光', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体熊猫针', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体眼周', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体眼针', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体青春动能素', 'weight': 4, 'lang': 'zh'}, {'text': '嗨体颈纹', 'weight': 4, 'lang': 'zh'}, {'text': '嘴角提升', 'weight': 4, 'lang': 'zh'}, {'text': '地包天矫正', 'weight': 4, 'lang': 'zh'}, {'text': '埋线双眼皮', 'weight': 4, 'lang': 'zh'}, {'text': '埋线提升', 'weight': 4, 'lang': 'zh'}, {'text': '填充和肉毒', 'weight': 4, 'lang': 'zh'}, {'text': '外眼角', 'weight': 4, 'lang': 'zh'}, {'text': '太阳穴填充', 'weight': 4, 'lang': 'zh'}, {'text': '如生天使', 'weight': 4, 'lang': 'zh'}, {'text': '妈生鼻', 'weight': 4, 'lang': 'zh'}, {'text': '妙桃', 'weight': 4, 'lang': 'zh'}, {'text': '娜高', 'weight': 4, 'lang': 'zh'}, {'text': '婕尔', 'weight': 4, 'lang': 'zh'}, {'text': '射频刺激胶原再生', 'weight': 4, 'lang': 'zh'}, {'text': '射频治疗', 'weight': 4, 'lang': 'zh'}, {'text': '小V脸', 'weight': 4, 'lang': 'zh'}, {'text': '小气泡', 'weight': 4, 'lang': 'zh'}, {'text': '小翘鼻', 'weight': 4, 'lang': 'zh'}, {'text': '少女针', 'weight': 4, 'lang': 'zh'}, {'text': '局部抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '局部脂肪堆积', 'weight': 4, 'lang': 'zh'}, {'text': '山根低', 'weight': 4, 'lang': 'zh'}, {'text': '川字纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '开眼角', 'weight': 4, 'lang': 'zh'}, {'text': '弗缦', 'weight': 4, 'lang': 'zh'}, {'text': '微针治疗', 'weight': 4, 'lang': 'zh'}, {'text': '思伊美至瑅', 'weight': 4, 'lang': 'zh'}, {'text': '悬吊提升', 'weight': 4, 'lang': 'zh'}, {'text': '手具', 'weight': 4, 'lang': 'zh'}, {'text': '打版', 'weight': 4, 'lang': 'zh'}, {'text': '打眼周', 'weight': 4, 'lang': 'zh'}, {'text': '抑制皮脂分泌', 'weight': 4, 'lang': 'zh'}, {'text': '抗炎水光', 'weight': 4, 'lang': 'zh'}, {'text': '抗衰老', 'weight': 4, 'lang': 'zh'}, {'text': '抗衰老针', 'weight': 4, 'lang': 'zh'}, {'text': '抬头纹', 'weight': 4, 'lang': 'zh'}, {'text': '抬头纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '拉皮', 'weight': 4, 'lang': 'zh'}, {'text': '提拉线', 'weight': 4, 'lang': 'zh'}, {'text': '提眉', 'weight': 4, 'lang': 'zh'}, {'text': '提肌紧肤', 'weight': 4, 'lang': 'zh'}, {'text': '敏感肌', 'weight': 4, 'lang': 'zh'}, {'text': '新肤源', 'weight': 4, 'lang': 'zh'}, {'text': '无创抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '无创注射', 'weight': 4, 'lang': 'zh'}, {'text': '无针水光', 'weight': 4, 'lang': 'zh'}, {'text': '日式双眼皮', 'weight': 4, 'lang': 'zh'}, {'text': '晒斑', 'weight': 4, 'lang': 'zh'}, {'text': '曼托', 'weight': 4, 'lang': 'zh'}, {'text': '木偶纹', 'weight': 4, 'lang': 'zh'}, {'text': '木偶纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '末次月经', 'weight': 4, 'lang': 'zh'}, {'text': '杏枝山', 'weight': 4, 'lang': 'zh'}, {'text': '杜莎之谜', 'weight': 4, 'lang': 'zh'}, {'text': '果酸焕肤', 'weight': 4, 'lang': 'zh'}, {'text': '欧洲之星', 'weight': 4, 'lang': 'zh'}, {'text': '毛孔', 'weight': 4, 'lang': 'zh'}, {'text': '毛孔粗大', 'weight': 4, 'lang': 'zh'}, {'text': '毫升', 'weight': 4, 'lang': 'zh'}, {'text': '氐殊三文鱼', 'weight': 4, 'lang': 'zh'}, {'text': '氐殊精华', 'weight': 4, 'lang': 'zh'}, {'text': '氨基酸焕肤', 'weight': 4, 'lang': 'zh'}, {'text': '水光针', 'weight': 4, 'lang': 'zh'}, {'text': '水杨酸焕肤', 'weight': 4, 'lang': 'zh'}, {'text': '油脂分泌', 'weight': 4, 'lang': 'zh'}, {'text': '法令纹凹陷', 'weight': 4, 'lang': 'zh'}, {'text': '法令纹填充', 'weight': 4, 'lang': 'zh'}, {'text': '法令纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '注射丰面颊', 'weight': 4, 'lang': 'zh'}, {'text': '注射垫下巴', 'weight': 4, 'lang': 'zh'}, {'text': '注射填充', 'weight': 4, 'lang': 'zh'}, {'text': '注射太阳穴', 'weight': 4, 'lang': 'zh'}, {'text': '注射抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '注射提升', 'weight': 4, 'lang': 'zh'}, {'text': '注射法令纹', 'weight': 4, 'lang': 'zh'}, {'text': '注射瘦脸', 'weight': 4, 'lang': 'zh'}, {'text': '注射隆鼻', 'weight': 4, 'lang': 'zh'}, {'text': '活氧泡泡', 'weight': 4, 'lang': 'zh'}, {'text': '海月兰', 'weight': 4, 'lang': 'zh'}, {'text': '海菲秀', 'weight': 4, 'lang': 'zh'}, {'text': '海薇', 'weight': 4, 'lang': 'zh'}, {'text': '润月雅', 'weight': 4, 'lang': 'zh'}, {'text': '润月雅极塑', 'weight': 4, 'lang': 'zh'}, {'text': '润月雅维润', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜小分子', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜新氧', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜极润', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜润致', 'weight': 4, 'lang': 'zh'}, {'text': '润百颜玻尿酸', 'weight': 4, 'lang': 'zh'}, {'text': '润致娃娃针', 'weight': 4, 'lang': 'zh'}, {'text': '深层提拉', 'weight': 4, 'lang': 'zh'}, {'text': '溶脂针', 'weight': 4, 'lang': 'zh'}, {'text': '溶解角质', 'weight': 4, 'lang': 'zh'}, {'text': '溶解酶', 'weight': 4, 'lang': 'zh'}, {'text': '激光祛斑', 'weight': 4, 'lang': 'zh'}, {'text': '激光美白', 'weight': 4, 'lang': 'zh'}, {'text': '激光脱毛', 'weight': 4, 'lang': 'zh'}, {'text': '激素脸', 'weight': 4, 'lang': 'zh'}, {'text': '濡白天使', 'weight': 4, 'lang': 'zh'}, {'text': '点阵激光', 'weight': 4, 'lang': 'zh'}, {'text': '烟酰胺', 'weight': 4, 'lang': 'zh'}, {'text': '热拉提', 'weight': 4, 'lang': 'zh'}, {'text': '热玛吉', 'weight': 4, 'lang': 'zh'}, {'text': '热玛吉抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '热能抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '焕肤', 'weight': 4, 'lang': 'zh'}, {'text': '熊猫针', 'weight': 4, 'lang': 'zh'}, {'text': '牛奶酸', 'weight': 4, 'lang': 'zh'}, {'text': '玻尿酸', 'weight': 4, 'lang': 'zh'}, {'text': '玻尿酸塑型', 'weight': 4, 'lang': 'zh'}, {'text': '玻尿酸水光', 'weight': 4, 'lang': 'zh'}, {'text': '玻尿酸精雕', 'weight': 4, 'lang': 'zh'}, {'text': '瑞兰2号', 'weight': 4, 'lang': 'zh'}, {'text': '瑞兰3号', 'weight': 4, 'lang': 'zh'}, {'text': '瑞兰4号', 'weight': 4, 'lang': 'zh'}, {'text': '瑞蓝', 'weight': 4, 'lang': 'zh'}, {'text': '瑞蓝丽瑅', 'weight': 4, 'lang': 'zh'}, {'text': '瑞蓝唯瑅', 'weight': 4, 'lang': 'zh'}, {'text': '瑞蓝定采', 'weight': 4, 'lang': 'zh'}, {'text': '瑞蓝瑞瑅', 'weight': 4, 'lang': 'zh'}, {'text': '痘疤', 'weight': 4, 'lang': 'zh'}, {'text': '痤疮', 'weight': 4, 'lang': 'zh'}, {'text': '瘦肩针', 'weight': 4, 'lang': 'zh'}, {'text': '瘦脸针', 'weight': 4, 'lang': 'zh'}, {'text': '瘦腿针', 'weight': 4, 'lang': 'zh'}, {'text': '白瓷娃娃', 'weight': 4, 'lang': 'zh'}, {'text': '皮秒', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤暗沉', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤松弛下垂', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤检测', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤管理', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤粗糙', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤紧致针', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤补水', 'weight': 4, 'lang': 'zh'}, {'text': '皮肤过敏', 'weight': 4, 'lang': 'zh'}, {'text': '皮脂腺分泌旺盛', 'weight': 4, 'lang': 'zh'}, {'text': '直鼻', 'weight': 4, 'lang': 'zh'}, {'text': '眉眼距离', 'weight': 4, 'lang': 'zh'}, {'text': '眉间纹', 'weight': 4, 'lang': 'zh'}, {'text': '真皮层厚度', 'weight': 4, 'lang': 'zh'}, {'text': '真皮层抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '眼修复', 'weight': 4, 'lang': 'zh'}, {'text': '眼周提升', 'weight': 4, 'lang': 'zh'}, {'text': '眼周胶原枪', 'weight': 4, 'lang': 'zh'}, {'text': '眼尾提升', 'weight': 4, 'lang': 'zh'}, {'text': '眼底细纹', 'weight': 4, 'lang': 'zh'}, {'text': '眼底脂肪', 'weight': 4, 'lang': 'zh'}, {'text': '眼睑下垂', 'weight': 4, 'lang': 'zh'}, {'text': '眼纹针', 'weight': 4, 'lang': 'zh'}, {'text': '眼综合', 'weight': 4, 'lang': 'zh'}, {'text': '眼袋', 'weight': 4, 'lang': 'zh'}, {'text': '眼袋提升', 'weight': 4, 'lang': 'zh'}, {'text': '眼轮匝肌', 'weight': 4, 'lang': 'zh'}, {'text': '眼部', 'weight': 4, 'lang': 'zh'}, {'text': '眼部修复', 'weight': 4, 'lang': 'zh'}, {'text': '眼部抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '祛痘', 'weight': 4, 'lang': 'zh'}, {'text': '祛痘印', 'weight': 4, 'lang': 'zh'}, {'text': '祛痘坑', 'weight': 4, 'lang': 'zh'}, {'text': '祛眼袋', 'weight': 4, 'lang': 'zh'}, {'text': '童颜水光', 'weight': 4, 'lang': 'zh'}, {'text': '童颜针', 'weight': 4, 'lang': 'zh'}, {'text': '童颜针抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '筋膜层提升', 'weight': 4, 'lang': 'zh'}, {'text': '筋膜层注射', 'weight': 4, 'lang': 'zh'}, {'text': '筋膜提升', 'weight': 4, 'lang': 'zh'}, {'text': '筋膜提拉', 'weight': 4, 'lang': 'zh'}, {'text': '筋膜针', 'weight': 4, 'lang': 'zh'}, {'text': '粉毒', 'weight': 4, 'lang': 'zh'}, {'text': '精致针', 'weight': 4, 'lang': 'zh'}, {'text': '紧肤塑形', 'weight': 4, 'lang': 'zh'}, {'text': '紧致皮肤', 'weight': 4, 'lang': 'zh'}, {'text': '红蓝光治疗', 'weight': 4, 'lang': 'zh'}, {'text': '红血丝', 'weight': 4, 'lang': 'zh'}, {'text': '纳米微晶', 'weight': 4, 'lang': 'zh'}, {'text': '线雕', 'weight': 4, 'lang': 'zh'}, {'text': '线雕溶脂针', 'weight': 4, 'lang': 'zh'}, {'text': '细胞修复', 'weight': 4, 'lang': 'zh'}, {'text': '缩鼻翼', 'weight': 4, 'lang': 'zh'}, {'text': '美格', 'weight': 4, 'lang': 'zh'}, {'text': '美白针', 'weight': 4, 'lang': 'zh'}, {'text': '美迪迈', 'weight': 4, 'lang': 'zh'}, {'text': '聚左旋乳酸', 'weight': 4, 'lang': 'zh'}, {'text': '聚谷氨酸涂抹', 'weight': 4, 'lang': 'zh'}, {'text': '肉毒', 'weight': 4, 'lang': 'zh'}, {'text': '肉毒素', 'weight': 4, 'lang': 'zh'}, {'text': '肉毒素微滴', 'weight': 4, 'lang': 'zh'}, {'text': '肉毒素注射放松肌肉', 'weight': 4, 'lang': 'zh'}, {'text': '肤色不均', 'weight': 4, 'lang': 'zh'}, {'text': '肤莱美', 'weight': 4, 'lang': 'zh'}, {'text': '肤质改善', 'weight': 4, 'lang': 'zh'}, {'text': '肤质重建', 'weight': 4, 'lang': 'zh'}, {'text': '肽类抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '肿泡眼', 'weight': 4, 'lang': 'zh'}, {'text': '肿眼泡', 'weight': 4, 'lang': 'zh'}, {'text': '胶原再生针', 'weight': 4, 'lang': 'zh'}, {'text': '胶原刺激剂', 'weight': 4, 'lang': 'zh'}, {'text': '胶原激活', 'weight': 4, 'lang': 'zh'}, {'text': '胶原细胞激活', 'weight': 4, 'lang': 'zh'}, {'text': '胶原蛋白', 'weight': 4, 'lang': 'zh'}, {'text': '胶原蛋白再生针', 'weight': 4, 'lang': 'zh'}, {'text': '胶原蛋白针', 'weight': 4, 'lang': 'zh'}, {'text': '脂肪堆积', 'weight': 4, 'lang': 'zh'}, {'text': '自体脂肪垫下巴', 'weight': 4, 'lang': 'zh'}, {'text': '自体脂肪填充', 'weight': 4, 'lang': 'zh'}, {'text': '自体脂肪隆胸', 'weight': 4, 'lang': 'zh'}, {'text': '自体脂肪颗粒', 'weight': 4, 'lang': 'zh'}, {'text': '舒敏之星', 'weight': 4, 'lang': 'zh'}, {'text': '舒颜', 'weight': 4, 'lang': 'zh'}, {'text': '色斑', 'weight': 4, 'lang': 'zh'}, {'text': '色素沉着', 'weight': 4, 'lang': 'zh'}, {'text': '艾塑菲', 'weight': 4, 'lang': 'zh'}, {'text': '艾维岚', 'weight': 4, 'lang': 'zh'}, {'text': '艾莉薇', 'weight': 4, 'lang': 'zh'}, {'text': '艾莉薇风尚', 'weight': 4, 'lang': 'zh'}, {'text': '英诺祛斑', 'weight': 4, 'lang': 'zh'}, {'text': '英诺美白', 'weight': 4, 'lang': 'zh'}, {'text': '苹果肌填充', 'weight': 4, 'lang': 'zh'}, {'text': '苹果肌提升', 'weight': 4, 'lang': 'zh'}, {'text': '苹果肌移位', 'weight': 4, 'lang': 'zh'}, {'text': '菲欧曼', 'weight': 4, 'lang': 'zh'}, {'text': '薇旖美', 'weight': 4, 'lang': 'zh'}, {'text': '蛋白线', 'weight': 4, 'lang': 'zh'}, {'text': '衡力', 'weight': 4, 'lang': 'zh'}, {'text': '表皮层改善', 'weight': 4, 'lang': 'zh'}, {'text': '角质层薄', 'weight': 4, 'lang': 'zh'}, {'text': '角质检测', 'weight': 4, 'lang': 'zh'}, {'text': '超声刀', 'weight': 4, 'lang': 'zh'}, {'text': '超声刀抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '超声刺激胶原再生', 'weight': 4, 'lang': 'zh'}, {'text': '超声导入', 'weight': 4, 'lang': 'zh'}, {'text': '超声提拉', 'weight': 4, 'lang': 'zh'}, {'text': '超声炮', 'weight': 4, 'lang': 'zh'}, {'text': '超声线雕', 'weight': 4, 'lang': 'zh'}, {'text': '超皮秒', 'weight': 4, 'lang': 'zh'}, {'text': '轮廓针', 'weight': 4, 'lang': 'zh'}, {'text': '过敏', 'weight': 4, 'lang': 'zh'}, {'text': '迪玛丝缇牛奶酸', 'weight': 4, 'lang': 'zh'}, {'text': '逆龄', 'weight': 4, 'lang': 'zh'}, {'text': '透明质酸钠', 'weight': 4, 'lang': 'zh'}, {'text': '重组胶原蛋白', 'weight': 4, 'lang': 'zh'}, {'text': '钻石超塑', 'weight': 4, 'lang': 'zh'}, {'text': '长效玻尿酸', 'weight': 4, 'lang': 'zh'}, {'text': '闭口粉刺', 'weight': 4, 'lang': 'zh'}, {'text': '除皱针', 'weight': 4, 'lang': 'zh'}, {'text': '隆胸修复', 'weight': 4, 'lang': 'zh'}, {'text': '雀斑', 'weight': 4, 'lang': 'zh'}, {'text': '青春动能素', 'weight': 4, 'lang': 'zh'}, {'text': '静态纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '静态纹路填充', 'weight': 4, 'lang': 'zh'}, {'text': '静态除皱', 'weight': 4, 'lang': 'zh'}, {'text': '面中部提拉', 'weight': 4, 'lang': 'zh'}, {'text': '面眼', 'weight': 4, 'lang': 'zh'}, {'text': '面部', 'weight': 4, 'lang': 'zh'}, {'text': '面部凹陷', 'weight': 4, 'lang': 'zh'}, {'text': '面部吸脂', 'weight': 4, 'lang': 'zh'}, {'text': '面部填充', 'weight': 4, 'lang': 'zh'}, {'text': '面部拉皮', 'weight': 4, 'lang': 'zh'}, {'text': '面部提升', 'weight': 4, 'lang': 'zh'}, {'text': '面部松弛', 'weight': 4, 'lang': 'zh'}, {'text': '面部浅层提拉', 'weight': 4, 'lang': 'zh'}, {'text': '面部深层提拉', 'weight': 4, 'lang': 'zh'}, {'text': '面部溶脂', 'weight': 4, 'lang': 'zh'}, {'text': '面部筋膜层提升', 'weight': 4, 'lang': 'zh'}, {'text': '面部精雕', 'weight': 4, 'lang': 'zh'}, {'text': '面部线雕', 'weight': 4, 'lang': 'zh'}, {'text': '面部脱毛', 'weight': 4, 'lang': 'zh'}, {'text': '面部骨骼重塑', 'weight': 4, 'lang': 'zh'}, {'text': '面颈', 'weight': 4, 'lang': 'zh'}, {'text': '面颈眼', 'weight': 4, 'lang': 'zh'}, {'text': '面颊填充', 'weight': 4, 'lang': 'zh'}, {'text': '韩式双眼皮', 'weight': 4, 'lang': 'zh'}, {'text': '韩版超塑', 'weight': 4, 'lang': 'zh'}, {'text': '颈纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '颈纹治疗', 'weight': 4, 'lang': 'zh'}, {'text': '颈部', 'weight': 4, 'lang': 'zh'}, {'text': '颈部抗衰', 'weight': 4, 'lang': 'zh'}, {'text': '颈部提升', 'weight': 4, 'lang': 'zh'}, {'text': '颧弓内推', 'weight': 4, 'lang': 'zh'}, {'text': '颧骨缩小', 'weight': 4, 'lang': 'zh'}, {'text': '魔滴', 'weight': 4, 'lang': 'zh'}, {'text': '鱼尾纹', 'weight': 4, 'lang': 'zh'}, {'text': '鱼尾纹去除', 'weight': 4, 'lang': 'zh'}, {'text': '鱼尾纹改善', 'weight': 4, 'lang': 'zh'}, {'text': '黄褐斑', 'weight': 4, 'lang': 'zh'}, {'text': '黄金定位提升', 'weight': 4, 'lang': 'zh'}, {'text': '黄金微针', 'weight': 4, 'lang': 'zh'},{'text': '相控微针', 'weight': 4, 'lang': 'zh'}, {'text': '黑头', 'weight': 4, 'lang': 'zh'}, {'text': '黑脸娃娃', 'weight': 4, 'lang': 'zh'}, {'text': '鼻中隔偏曲', 'weight': 4, 'lang': 'zh'}, {'text': '鼻唇沟', 'weight': 4, 'lang': 'zh'}, {'text': '鼻头抬高', 'weight': 4, 'lang': 'zh'}, {'text': '鼻头缩小', 'weight': 4, 'lang': 'zh'}, {'text': '鼻孔对称', 'weight': 4, 'lang': 'zh'}, {'text': '鼻小柱延长', 'weight': 4, 'lang': 'zh'}, {'text': '鼻尖塑形', 'weight': 4, 'lang': 'zh'}, {'text': '鼻延长', 'weight': 4, 'lang': 'zh'}, {'text': '鼻根填充', 'weight': 4, 'lang': 'zh'}, {'text': '鼻根纹', 'weight': 4, 'lang': 'zh'}, {'text': '鼻梁针', 'weight': 4, 'lang': 'zh'}, {'text': '鼻背增高', 'weight': 4, 'lang': 'zh'}, {'text': '鼻骨缩窄', 'weight': 4, 'lang': 'zh'},{'text': 'Fotona 4D', 'weight': 4, 'lang': 'en'},{'text': 'M22', 'weight': 4, 'lang': 'en'},{'text': 'LDM', 'weight': 4, 'lang': 'en'},{'text': 'OPT', 'weight': 4, 'lang': 'en'},{'text': '斑点', 'weight': 4, 'lang': 'zh'},{'text': '结痂', 'weight': 4, 'lang': 'zh'},{'text': '爆破', 'weight': 4, 'lang': 'zh'},{'text': '炎色质衰', 'weight': 4, 'lang': 'zh'},{'text': '炎敏', 'weight': 4, 'lang': 'zh'},{'text': '肤色', 'weight': 4, 'lang': 'zh'},{'text': '肤质', 'weight': 4, 'lang': 'zh'},{'text': '肤龄', 'weight': 4, 'lang': 'zh'},{'text': '纹儿', 'weight': 4, 'lang': 'zh'},{'text': '压眉', 'weight': 4, 'lang': 'zh'},{'text': '松弛', 'weight': 4, 'lang': 'zh'},{'text': '光波', 'weight': 4, 'lang': 'zh'},{'text': '眉间', 'weight': 4, 'lang': 'zh'},{'text': '小肤', 'weight': 4, 'lang': 'zh'},{'text': 'visia', 'weight': 4, 'lang': 'en'},{'text': '左旋聚乳酸', 'weight': 4, 'lang': 'zh'},{'text': '增容', 'weight': 4, 'lang': 'zh'},{'text': '吉适', 'weight': 4, 'lang': 'zh'},{'text': '爱芙莱', 'weight': 4, 'lang': 'zh'},{'text': '瑞蓝铂金', 'weight': 4, 'lang': 'zh'},{'text': '非交联', 'weight': 4, 'lang': 'zh'},{'text': '单相交联', 'weight': 4, 'lang': 'zh'},{'text': '双相交联', 'weight': 4, 'lang': 'zh'},{'text': '纯水光', 'weight': 4, 'lang': 'zh'},{'text': '复合水光', 'weight': 4, 'lang': 'zh'},{'text': '滚轮', 'weight': 4, 'lang': 'zh'},{'text': '机打', 'weight': 4, 'lang': 'zh'},{'text': '手打', 'weight': 4, 'lang': 'zh'},{'text': '馒化', 'weight': 4, 'lang': 'zh'},{'text': '普丽妍', 'weight': 4, 'lang': 'zh'},{'text': '海月兰', 'weight': 4, 'lang': 'zh'},
    ]

def create_vocabulary(model='paraformer-v2') -> str:
    """
    创建热词词库

    在测试环境中，返回一个模拟的 ID
    """
    # 如果是测试环境，返回一个模拟的 ID
    # if os.environ.get('TESTING') == '1' or ('DJANGO_SETTINGS_MODULE' in os.environ and 'test' in os.environ.get('DJANGO_SETTINGS_MODULE', '')):
    return 'vocab-prefix-d427fdb86b044430b8046613a7622e08'

    vocabulary = load_vocabulary()
    # create a vocabulary
    service = VocabularyService()
    return service.create_vocabulary(
        prefix='prefix',
        target_model=model,
        vocabulary=vocabulary)


def parse_transcription_result(url_list) -> list[list]:
    """
    解析 json 结果，提取对话
    """
    url_content = []
    for url in url_list:
        response = requests.get(url)
        if response.status_code == 200:
            t = response.json()
            url_content.append(t)
    qa_list = []
    for item in url_content:
        qa_iteractions = item['transcripts'][0]['sentences']
        qa_list.append([{
            'text': s['text'],
            'speaker_id': s['speaker_id']
        } for s in qa_iteractions])
    return qa_list

def identify_speaker_role(texts: list[list]) -> str:
    """
    判断说话人角色
    Args:
        texts: ASR解析出的文本列表,格式为[{'text': '你好', 'speaker_id': 0}, {'text': '请问你需要什么帮助？', 'speaker_id': 1}],[{'text': '我想咨询一下医美项目', 'speaker_id': 0}]
    Returns:
        [{'speaker_id': 0, 'role': 'consultant'}, {'speaker_id': 1, 'role': 'customer'},...]
    """
    # 调用模型判断角色
    messages = [
        {
            'role': 'system',
            'content': '''你是一个医美对话分析助手。下面的对话主体为医美客户和医美咨询师之间的语音转文本对话，文本中包含多个角色，一名咨询师和至少一名客户，请判断下面这段文本中的不同 speaker_id 对应的角色是什么。
规则:
1. 如果是专业性较强的介绍、解释、建议等内容,通常是咨询师
2. 如果是询问、描述个人情况等内容,通常是客户
3. 如果实在无法判断,默认为咨询师
4. 每个 speaker_id 只对应一个角色

返回格式为 json数组，代表不同的speaker_id声纹对应的角色是谁[{'speaker_id': 0, 'role': '咨询师'}, {'speaker_id': 1, 'role': '客户'},...]'''
        },
        {
            'role': 'user', 
            'content': json.dumps(texts, ensure_ascii=False)
        }
    ]
    
    response = dashscope.Generation.call(
        model="qwen-plus",
        messages=messages,
        response_format = {"type": "json_object"},
        result_format='message'
    )

    response = json.loads(response.output.choices[0].message.content)

    add_text = add_speaker_role(texts,response) 
    return add_text

def add_speaker_role(texts: list[list], role_mapping: list[dict]) -> list[list]:
    """
    根据role_mapping为texts添加speaker_role字段
    Args:
        texts: 语音转文本的原始结果列表
        role_mapping: 角色映射列表
    Returns:
        处理后的文本列表,每项包含:
        - text: 文本
        - speaker_id: 说话人ID
        - speaker_role: 说话人角色
    """

    # 构建角色映射字典
    role_dict = {item['speaker_id']: item['role'] for item in role_mapping}
    # print(role_dict)
    # 遍历每个对话列表根据字典增加speaker_role字段
    for dialogue in texts:
        for item in dialogue:
            speaker_id = item.get('speaker_id')
            if speaker_id is not None:
                item['speaker_role'] = role_dict.get(speaker_id, 'consultant')

    return texts


def correct_and_identify_speakers(texts: list[list]) -> list[list]:
    """
    对语音转文本的结果进行纠错
    Args:
        texts: 语音转文本的原始结果列表
    Returns:
        处理后的文本列表,每项包含:
        - text: 纠错后的文本
        - speaker_id: 说话人ID
    """
    # 简单的文本纠错规则
    # 实际应用场景，可以将该函数扩展为调用专业的语言模型、拼写检查库或规则库来对文本进行纠正
    correction_rules = {
        '那个': '那',
        '这个': '这',
        '然后': '',
        '就是': '',
        '嗯': '',
        '啊': '',
    }
    
    # 初始化结果列表
    corrected_texts = []
    
    # 遍历每个对话列表
    for dialogue in texts:
        dialogue_texts = []
        # 处理每条对话
        for item in dialogue:
            text = item.get('text', '')
            speaker_id = item.get('speaker_id', '')
            
            # 应用纠错规则
            for wrong, right in correction_rules.items():
                text = text.replace(wrong, right)
            
            # 去除多余空格
            text = ' '.join(text.split())
            
            # 如果文本不为空则添加到结果中
            if text.strip():
                dialogue_texts.append({
                    'text': text,
                    'speaker_id': speaker_id
                })
                
        corrected_texts.append(dialogue_texts)
            
    return corrected_texts


def speech_2_texts(audio_file_list: list, vocabulary_id: str) -> list[list]:
    transcribe_response = Transcription.async_call(
        model='paraformer-v2',
        file_urls=audio_file_list,
        vocabulary_id=vocabulary_id,
        diarization_enabled=True,  # 启用声纹分离
        language_hints=['zh'],  # “language_hints”只支持paraformer-v2模型
        timestamp_alignment_enabled=True,  # 启用时间戳对齐
    )
    while True:
        if (transcribe_response.output.task_status == 'SUCCEEDED' or
                transcribe_response.output.task_status == 'FAILED'):
            break
        transcribe_response = Transcription.fetch(
            task=transcribe_response.output.task_id
        )

    if transcribe_response.status_code == HTTPStatus.OK:
        content = json.dumps(
            transcribe_response.output, indent=4, ensure_ascii=False
        )
    else:
        content = '{}'
    content = json.loads(content)
    if not content:
        return []
    result = [item['transcription_url'] for item in content['results']]

    return parse_transcription_result(result)

# 增加一个方法计算 token 用量
# 请确保已经安装了DashScope Python SDK
def count_tokens(text):
    """
    计算文本的token数量
    Args:
        text: 输入文本
    Returns:
        token数量
    """
    # 获取tokenizer对象，目前只支持通义千问系列模型
    tokenizer = get_tokenizer('qwen3-235b-a22b')
    
    # 将字符串切分成token并转换为token id
    # 将text 转为文本现在是一个 list dict
    tokens = tokenizer.encode(str(text))
    
    # 打印token相关信息
    # print(f"经过切分后的token id为：{tokens}")
    print(f"经过切分后共有{len(tokens)}个token")
    
    # 将token id转化为字符串并打印
    # for i in range(len(tokens)):
        # print(f"token id为{tokens[i]}对应的字符串为：{tokenizer.decode(tokens[i])}")

#  /usr/local/bin/python3.10 /Users/lizhihua/Downloads/temp_code/demo.py
if __name__ == '__main__':
    #功能切换变量
    hot = 0
    asr = 1
    isReason = 1
    if hot:
        service = VocabularyService()
        # 查看热词词库列表
        # response = service.list_vocabularies()
        # print(response)
        # 更新指定热词词库
        response = service.update_vocabulary(
            vocabulary_id='vocab-prefix-d427fdb86b044430b8046613a7622e08',
            vocabulary=load_vocabulary())
        print(response)
        # 查询指定热词词库
        print(service.query_vocabulary('vocab-prefix-d427fdb86b044430b8046613a7622e08'))
        # 热词词库当前数量  list  [{'text': '1支', 'weight': 4, 'lang': 'zh'},]
        allwords = load_vocabulary()
        print(len(allwords))
        # 删除指定热词词库
        # response = service.delete_vocabulary('vocab-prefix-ef910bebfbd3401aa0a95393aaac3743')
        # print(response)
        # 创建热词词库
        # service.create_vocabulary(        
        #     prefix='prefix',
        #     target_model='paraformer-v2',
        #     vocabulary=load_vocabulary())
        # print(response)
        

    if asr:
        # 1.调用热词词库
        print("# 1.调用热词词库")
        vocabulary_id = create_vocabulary()
        # print(vocabulary_id)
        # 2.调用语音转文本
        print("# 2.调用语音转文本")
        # texts = speech_2_texts([AUDIO_URL], vocabulary_id)
        # print(texts)

        # 3.判断说话人角色并添加 speaker_id 映射咨询师和客服
        print("# 3.判断说话人角色并添加 speaker_id 映射咨询师和客户")
        # texts = identify_speaker_role(texts)
        # 模拟 texts 数据
        # 打印增加步骤信息
        # print(texts)

        # 4.文本纠错
        print("# 4.文本纠错")
        # texts = correct_and_identify_speakers(texts)
        # print(texts)
        
        # 6.调用模型生成摘要
        if isReason:
            # 5.拼接提示词
            print("# 5.拼接提示词")
            dialogue_json = json.dumps(texts,ensure_ascii=False)
            final_prompt = PROMPT_TEMPLATE.replace("{{DIALOGUE}}", dialogue_json)
            # print(final_prompt)
            messages = [
                {'role': 'user', 'content': final_prompt}
            ]
            # 统计输入token数量
            token_count = count_tokens(messages)
            print("# 6.调用模型生成摘要")
            completion = dashscope.Generation.call(
                model="qwen3-235b-a22b",
                messages=messages,
                stream=True,
                # response_format = {"type": "text"},
                # result_format='message',
                incremental_output=True,
                # enable_thinking=True,
                extra_body={"enable_thinking": True},
            )
            reasoning_content = ""  # 完整思考过程
            answer_content = ""  # 完整回复
            is_answering = False  # 是否进入回复阶段
            print("\n" + "=" * 20 + "思考中ing" + "=" * 20 + "\n")
            for chunk in completion:
                # 如果思考过程与回复皆为空，则忽略
                if (
                    chunk.output.choices[0].message.content == ""
                    and chunk.output.choices[0].message.reasoning_content == ""
                ):
                    pass
                else:
                    # 如果当前为思考过程
                    if (
                        chunk.output.choices[0].message.reasoning_content != ""
                        and chunk.output.choices[0].message.content == ""
                    ):
                        # print(chunk.output.choices[0].message.reasoning_content, end="", flush=True)
                        reasoning_content += chunk.output.choices[0].message.reasoning_content
                    # 如果当前为回复
                    elif chunk.output.choices[0].message.content != "":
                        if not is_answering:
                            # print("\n" + "=" * 20 + "完整回复" + "=" * 20)
                            is_answering = True
                        # print(chunk.output.choices[0].message.content, end="", flush=True)
                        answer_content += chunk.output.choices[0].message.content

            # 如果您需要打印完整思考过程与完整回复，请将以下代码解除注释后运行
            print("=" * 20 + "完整思考过程" + "=" * 20 + "\n")
            print(f"{reasoning_content}")
            print("=" * 20 + "完整回复" + "=" * 20 + "\n")
            print(f"{answer_content}")
            # 统计输出token数量
            token_count = count_tokens(reasoning_content + answer_content)
        else:
            # 5.拼接提示词
            print("# 5.拼接提示词")
            dialogue_json = json.dumps(texts,ensure_ascii=False)
            final_prompt = PROMPT_TEMPLATE.replace("{{DIALOGUE}}", dialogue_json)
            # print(final_prompt)
            messages = [
                {'role': 'system', 'content': final_prompt}
            ]
            # model = "qwen-max"
            # model="qwen-plus",  # 以qwen-plus为例，可按需更换模型名称。模型列表：https://help.aliyun.com/zh/model-studio/getting-started/models  输出结果为 {"status_code": 200, "request_id": "3c73e5fb-bd68-91db-a31b-1f9198cfbb27", "code": "", "message": "", "output": {"text": "<结构化总结>\n1. 客户基础信息：\n   - 职业：N/A\n   - 婚姻状况：N/A\n   - 疼痛接受度：N/A\n   - 医美认知：N/A\n   - 是否价格敏感：N/A\n   - 客户类型：N/A\n\n2. 客户健康信息：\n   - 健康状态：N/A\n   - 过敏信息：N/A\n   - 病史以及用药情况：N/A\n   - 皮肤信息：N/A\n\n3. 客户医美历史信息：\n   - 客户曾经执行过的项目及效果评价：N/A\n   - 往期档案医美史：N/A\n\n4. 客户诉求：\n   - 本次执行项目：N/A\n   - 需求：N/A\n   - 希望达成的效果：N/A\n   - 主动提及希望了解和使用的：N/A\n\n5. 客户偏好：\n   - 仪器偏好、品牌偏好、部位偏好、价格偏好、操作方式偏好：N/A\n   - 对服务人员性别的要求：N/A\n   - 对药品的要求：N/A\n   - 对痛感的承受程度：N/A\n   - 项目恢复期的要求：N/A\n   - 沟通体感的偏好：N/A\n\n6. 咨询师建议：N/A\n\n7. 其他说明：对话内容仅包含开场问候，无其他具体信息。\n</结构化总结>", "finish_reason": "stop", "choices": null}, "usage": {"input_tokens": 1400, "output_tokens": 340, "total_tokens": 1740, "prompt_tokens_details": {"cached_tokens": 0}}}
            print("# 6.调用模型生成摘要")
            response = dashscope.Generation.call(
                model="qwen-max",
                messages=messages,
                result_format='message',
            )
            print(response.output.text)
