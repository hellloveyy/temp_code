#https://picaso-static.oss-cn-beijing.aliyuncs.com/shuziren/cd6f5ebf-6ba8-4df9-8b71-6b4b41114c82.png
import requests
import time
import os

url = "https://api.evolink.ai/v1/images/generations"


def download_image(image_url: str, filepath: str) -> None:
    response = requests.get(image_url, stream=True, timeout=30)
    response.raise_for_status()

    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "wb") as image_file:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                image_file.write(chunk)
payload = {
    "model": "gemini-3-pro-image-preview",
    # "model": "nano-banana-2-lite",
    # "prompt": "Analyze this image. Use red pen and simple line delineation to denote symptom in face.Do not generate Chinese characters.Lines only appear on the face.Do not change the original image. The following are the symptoms that users have: 泪沟凹陷｜黑眼圈｜上眼皮松弛｜法令纹｜面部轻微松垂|面颊凹陷",
    # "prompt": "Analyze this image.Use slim red pen,simple line delineation to denote in face.Special symptoms targeting relaxation and sagging,use slim red pen and arrows pointing in the direction of relaxation.Do not generate Chinese characters.Lines only appear on the face.Do not change the original image. The following are the symptoms that users have: 泪沟凹陷｜黑眼圈｜上眼皮松弛｜法令纹｜面部轻微松垂|面颊凹陷",
    # "prompt": "Analyze this image.Draw an aesthetic E-line in red, a slender straight line from the nose tip to the chin;The straight line must form a tangent with the nose tip and chin.Do not change the original image",
    # "prompt":"在原图上用白色线条画出从额头沿鼻梁、嘴唇，最后到下巴的侧面剪影线条 (facial profile silhouette)，紧贴着皮肤，像描边一样，不要画到发际线", # 四高三低曲线
    "prompt":"在原图上用红色直线画出E-line直线，连接鼻尖 point (Tip of nose) 和 颏前点 (Pogonion/Tip of chin) 的直线。", # E-line曲线
    # "prompt": "拍摄角度改为侧面45°；写实风格，人物轮廓与原图一致，光线柔和无畸变，背景为纯色白墙室内光。",
    "size": "auto",
    # "size": "2:3",
    # "quality": "4K",
    "safety_filter_level": "block_only_high",
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20251118-120116.jpg"] # 用户 3 侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20251118-114523.jpg"] # 用户 2 侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20251118-111936.jpg"] # 用户 1 侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B76-2.jpg"] # 用户 6 侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B77-2.jpg"] # 用户 7 侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B74-2.jpg"] # 用户 4 侧
    "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/%E7%94%A8%E6%88%B712-2.jpg"] # 8侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20251113-193839.jpg"] # 卡西侧
    # "image_urls": ["https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20251113-193829.jpg"] # 卡西正
}
headers = {
    "Authorization": "",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)

data = response.json()
print(data)
task_id = data['id']
print("task_id:", task_id)

poll_interval = 2
max_wait_seconds = 300
status_url = f"https://api.evolink.ai/v1/tasks/{task_id}"
deadline = time.time() + max_wait_seconds
image_saved = False
timestamp = time.strftime("%Y%m%d%H%M%S")
while time.time() < deadline:
    time.sleep(poll_interval)
    try:
        poll_response = requests.get(status_url, headers=headers, timeout=30)
        poll_response.raise_for_status()
        data = poll_response.json()
    except Exception as poll_error:
        print(f"❌ 轮询任务状态失败: {poll_error}")
        continue

    status = data.get('status')
    if status == 'failed':
        print(f"❌ 任务执行失败: {data}")
        break

    if status != 'completed':
        continue

    results = data.get('results') or []
    if not results:
        print(f"❌ 任务完成但未返回图片: {data}")
        break

    for result in results:
        if isinstance(result, dict):
            image_url = result.get("url") or result.get("image_url")
        else:
            image_url = result

        if not image_url:
            print(f"❌ 下载图片失败: 无效的结果: {result}")
            continue

        filename = f"shuziren/{timestamp}.png"

        try:
            download_image(image_url, filename)
            print(f"✅ 图片已保存到: {filename}")
            image_saved = True
            break
        except Exception as download_error:
            print(f"❌ 下载图片失败: {download_error}")

    if image_saved:
        break

    if not image_saved:
        print("⚠️ 未能在指定时间内保存图片")
        continue