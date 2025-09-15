import http.client
import json
import base64

conn = http.client.HTTPSConnection("api.zoopcool.com")
# 3.组装最终创建案例的提示词
create_case_prompt = f"""
# 整体要求
帮我创建一张极其普通的中国女性自拍 iPhone 照片对比图,照片比例 3:4，
没有明确的主体或构图。只是一张随意的快照。照片略带动态模糊，因光线不均而轻微过曝。角度别扭，构图全无，整体效果平庸得令人发指。

# 人物描述
29 岁｜菱形脸｜左眼比右眼略大 1-2 mm，双眼皮褶痕不对称；鼻梁中段微驼峰、鼻尖圆钝；上唇薄、下唇厚且略歪；下巴偏长且稍前突；肤色黯黄、T 区油光、两颊干到起皮，毛孔粗大有少量痘印；穿一件淡雾霾蓝 V 领针织短袖，锁骨若隐若现，颈前有几颗细小痣；空气感八字刘海半扎低马尾，碎发贴额；
"""
headers = {
   'Authorization': '',
   'Content-Type': 'application/json'
}

## 生成图像
payload = json.dumps({
   "prompt": create_case_prompt,
   "n": 1,
   "size": "1024x1536",
   "model": "gpt-image-1",
   "quality": "high", 
   "response_format": "url" 
})

conn.request("POST", "/v1/images/generations", payload, headers)
res = conn.getresponse()
data = res.read()

print(data.decode("utf-8"))




