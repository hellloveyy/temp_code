import http.client
import json
import base64
import os
import time
import random

error_human_tag_list = [
  {
    "类别": "结构类 (Structural)",
    "标签": [
      {"中文": "下巴后缩", "英文": "receded chin"},
      {"中文": "面中凹陷", "英文": "sunken midface"},
      {"中文": "太阳穴凹陷", "英文": "hollow temples"},
      {"中文": "颧骨平", "英文": "flat cheekbones"},
      {"中文": "下颌角宽", "英文": "wide jaw angle"},
      {"中文": "面部不对称", "英文": "facial asymmetry"},
      {"中文": "苹果肌下垂", "英文": "sagging apple zone"},
      {"中文": "下颌缘模糊", "英文": "weak jawline definition"}
    ]
  },
  {
    "类别": "软组织类 (Soft tissue)",
    "标签": [
      {"中文": "法令纹", "英文": "nasolabial folds"},
      {"中文": "泪沟", "英文": "tear troughs"},
      {"中文": "木偶纹", "英文": "marionette lines"},
      {"中文": "眼袋", "英文": "eye bags"},
      {"中文": "双下巴", "英文": "double chin"},
      {"中文": "面颊下垂", "英文": "sagging cheeks"},
      {"中文": "口角下垂", "英文": "downturned mouth corners"},
      {"中文": "颊脂肪外扩", "英文": "buccal fat prominence"}
    ]
  },
  {
    "类别": "表皮类 (Epidermal)",
    "标签": [
      {"中文": "毛孔粗大", "英文": "enlarged pores"},
      {"中文": "痘印", "英文": "acne scars"},
      {"中文": "粉刺", "英文": "pimples"},
      {"中文": "色斑", "英文": "pigmentation spots"},
      {"中文": "肤色不均", "英文": "uneven skin tone"},
      {"中文": "粗糙", "英文": "rough skin texture"},
      {"中文": "鼻翼泛红", "英文": "redness around nose"},
      {"中文": "脱皮", "英文": "flaking skin"}
    ]
  },
  {
    "类别": "皱纹类 (Wrinkles)",
    "标签": [
      {"中文": "眼周细纹", "英文": "fine lines around eyes"},
      {"中文": "法令纹深", "英文": "deep nasolabial folds"},
      {"中文": "木偶纹明显", "英文": "visible marionette lines"},
      {"中文": "抬头纹", "英文": "forehead lines"},
      {"中文": "川字纹", "英文": "frown lines"},
      {"中文": "口周细纹", "英文": "perioral wrinkles"}
    ]
  },
  {
    "类别": "色调类 (Tone)",
    "标签": [
      {"中文": "暗沉", "英文": "dull complexion"},
      {"中文": "蜡黄", "英文": "sallow tone"},
      {"中文": "泛红", "英文": "redness"},
      {"中文": "灰白", "英文": "pale grayish tone"},
      {"中文": "油光", "英文": "oily shine"},
      {"中文": "干燥", "英文": "dryness"},
      {"中文": "气色差", "英文": "tired complexion"}
    ]
  },
  {
    "类别": "对称类 (Asymmetry)",
    "标签": [
      {"中文": "眉毛高低不一", "英文": "uneven eyebrows"},
      {"中文": "鼻梁偏斜", "英文": "crooked nose bridge"},
      {"中文": "下巴偏左", "英文": "chin shifted left"},
      {"中文": "嘴角高低差", "英文": "uneven mouth corners"},
      {"中文": "左右法令纹不对称", "英文": "asymmetric folds"},
      {"中文": "眼型不对称", "英文": "uneven eye shape"}
    ]
  }
]

# 引入中国女性_医美缺陷标签库_V2.json
with open("create_txt/business_case/中国女性_医美缺陷标签库_V2.json", "r") as f:
    human_tag_list = json.load(f)

# print(human_tag_list)

# 原始提示词



# 遍历human_tag_list，生成business_case
for human_tag in human_tag_list:
    human_prompt = human_tag["prompt"]
    original_prompt = f"""
# 整体要求
帮我创建一张具有面部瑕疵的中国女性自拍 iPhone 照片,没有明确的主体或构图。只是一张随意的快照。因光线不均而轻微过曝。角度别扭，构图全无，整体效果平庸得令人发指。不要露出手机。

# 皮肤细节
makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,

# 人物描述
<{human_prompt}>
""" 
    payload = json.dumps({
        "prompt": original_prompt,
        "n": 1,
        "size": "1536x1024",
        "model": "gpt-image-1",
        "quality": "high",  # Options: "high", "medium", "low".Default: "auto".
        "response_format": "url"  # Options: "url", "b64_json".Default: "url". gpt-image-1只支持 base64,url 为第三方自行保存，建议我方存储,后续修改为 b64_json
    })
    print(original_prompt)
    exit()



