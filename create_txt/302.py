import http.client
import json

prompt = """
# 整体要求
生成做完医美项目<热玛吉5代面部>的用户，正面治疗前后对比图，用于宣传/讲解/科普，对比效果真实自然，不夸张。生成图片整体比例为 3:2。图片上除了"before","after"，不生成任何文字。
side-by-side comparison, before ← | → after, 

# 人物描述
same Chinese woman, identical face structure and features, different neutral facial expression::1.5, same pose, different clothing and jewelry, maintain consistency in the neck,
32 岁｜椭圆鹅蛋脸｜双眼皮但眼裂不大、眼距略宽、眉峰较高；鼻梁细直、鼻尖略尖；中等厚度唇形清晰；下颌缘柔和；皮肤小麦色，颧部有稀疏日晒斑、下颌有细小痘印；偏分低马尾、露出耳垂与颧骨；


# 图像质量
straight-on portrait, solid light grey background, high resolution 4k, ultra-detailed skin texture, film-like grain, pbr realistic, --ar 3:2
# 皮肤细节
makeup-free::1.5, authentic bare-faced skin, visible pores, no exaggerated glow, no airbrush effect, no heavy makeup, no skin smoothing::1.5,
# 对比要求
LEFT side (Before): <面部轻度松弛，下颌缘模糊，法令纹较明显，肤色略显暗沉，肌肤纹理粗糙>, subtle clinical lighting,

RIGHT side (After): <提升比例 5%，面部轻微上提，下颌缘轮廓稍清晰，法令纹略浅，肤色稍提亮，肤质稍显细腻>, identical lighting, no changes in neck or eyes, subtle improvement only, minimal changes in skin structure,
"""
headers = {
   'Authorization': '',
   'Content-Type': 'application/json'
}

# 调用openai生成案例图像
conn = http.client.HTTPSConnection("api.302.ai")
payload = json.dumps({
   "prompt": prompt,
   "model": "gpt-image-1",
   "size": "1536x1024"
})
conn.request("POST", "/v1/images/generations?response_format=url&async=false", payload, headers)
res = conn.getresponse()
data = res.read()
print(data.decode("utf-8"))


# 调用google图像生成接口 效果不好
# conn = http.client.HTTPSConnection("api.302.ai")
# payload = json.dumps({
#    "prompt": prompt,
#    "aspect_ratio": "16:9"
# })
# conn.request("POST", "/302/submit/imagen-4-preview", payload, headers)
# res = conn.getresponse()
# data = res.read()
# print(data.decode("utf-8"))