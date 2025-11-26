import cv2
import mediapipe as mp
import numpy as np
from scipy.interpolate import splprep, splev
from PIL import Image

def generate_optimized_face_gif(image_path, output_gif_path, target_width=640):
    """
    target_width: 目标图片宽度，默认为640px，适合手机浏览且体积小。
    """
    # 1. 初始化 MediaPipe
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5
    )

    # 2. 读取并调整图片大小 (核心优化点)
    image = cv2.imread(image_path)
    if image is None:
        print(f"错误: 无法找到图片 {image_path}")
        return

    h_orig, w_orig, _ = image.shape

    # 计算缩放比例
    scale_factor = target_width / float(w_orig)
    new_h = int(h_orig * scale_factor)

    # 缩放图片
    image = cv2.resize(image, (target_width, new_h), interpolation=cv2.INTER_AREA)
    h, w, _ = image.shape # 更新为新尺寸

    print(f"图片已缩放为: {w}x{h} (缩放比例: {scale_factor:.2f})")

    # 3. 获取关键点
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb_image)

    if not results.multi_face_landmarks:
        print("未检测到人脸")
        return

    landmarks = results.multi_face_landmarks[0].landmark

    # 4. 定义特征点与线条粗细 (根据缩放比例动态调整粗细)
    # 原始要求：法令纹30px，眼袋15px。这里乘以 scale_factor 保持视觉比例一致。
    # 设定最小粗细为 2px，防止线条消失。
    thick_line = max(2, int(30 * scale_factor))
    thin_line = max(2, int(15 * scale_factor))

    features = [
        {
            "name": "左侧法令纹",
            "indices": [49, 129, 203, 206, 216],
            "thickness": thick_line, 
            "is_closed": False
        },
        {
            "name": "右侧法令纹",
            "indices": [331, 358, 423, 426, 436],
            "thickness": thick_line,
            "is_closed": False
        },
        {
            "name": "左侧眼袋",
            "indices": [31, 228, 229, 119, 120, 121, 128, 245, 244, 243, 112, 26, 22, 23, 24, 110, 25, 130, 226, 35, 31],
            "thickness": thin_line,
            "is_closed": True
        },
        {
            "name": "右侧眼袋",
            "indices": [464, 465, 357, 350, 349, 348, 449, 448, 261, 265, 446, 255, 339, 254, 253, 252, 256, 341, 463, 464],
            "thickness": thin_line,
            "is_closed": True
        }
    ]

    # 5. 预计算平滑路径
    draw_tasks = []
    for feature in features:
        points = []
        for idx in feature["indices"]:
            lm = landmarks[idx]
            px, py = int(lm.x * w), int(lm.y * h)
            points.append((px, py))
        points = np.array(points)

        # 样条插值
        if len(points) >= 3:
            # 去重
            valid_points = [points[0]]
            for i in range(1, len(points)):
                if not np.array_equal(points[i], points[i-1]):
                    valid_points.append(points[i])
            valid_points = np.array(valid_points)

            x, y = valid_points[:, 0], valid_points[:, 1]
            try:
                # 调整平滑参数
                tck, u = splprep([x, y], s=0, k=3, per=feature["is_closed"])
                # 减少插值点的数量以减小计算量，同时保证视觉顺滑
                # 之前是80，现在根据图片大小适当调整，图片小点少也没关系
                num_points = 60 if feature["is_closed"] else 40
                u_new = np.linspace(u.min(), u.max(), num_points)
                x_new, y_new = splev(u_new, tck, der=0)
                smooth_path = np.column_stack((x_new, y_new)).astype(np.int32)

                draw_tasks.append({"path": smooth_path, "thickness": feature["thickness"]})
            except Exception:
                draw_tasks.append({"path": points, "thickness": feature["thickness"]})
        else:
            draw_tasks.append({"path": points, "thickness": feature["thickness"]})

    # 6. 生成动画帧 (优化帧数)
    frames = []
    current_canvas = image.copy()
    # 初始帧
    frames.append(Image.fromarray(cv2.cvtColor(current_canvas, cv2.COLOR_BGR2RGB)))

    color = (0, 0, 255) # Red (BGR)

    for task in draw_tasks:
        path = task["path"]
        thickness = task["thickness"]

        # 核心优化：一次画多段，减少保存帧的频率
        # 步长设为 4，意味着循环4次画线的计算才保存一张图片
        # 这样动画速度会变快，文件体积会大幅减小
        draw_speed = 4 

        for i in range(0, len(path) - 1, draw_speed):
            # 计算这一帧要画到哪里
            end_idx = min(i + draw_speed, len(path) - 1)

            # 绘制这一段所有的微小线段
            # 这里必须用一个小循环把 draw_speed 里的点都连上，否则线条会断或者变成折线
            for j in range(i, end_idx):
                pt1 = tuple(path[j])
                pt2 = tuple(path[j+1])
                cv2.line(current_canvas, pt1, pt2, color, thickness, cv2.LINE_AA)

            # 仅保存绘制完成后的这一帧
            frames.append(Image.fromarray(cv2.cvtColor(current_canvas, cv2.COLOR_BGR2RGB)))

        # 补全最后一点（防止循环未覆盖）
        if len(path) > 1:
            cv2.line(current_canvas, tuple(path[-2]), tuple(path[-1]), color, thickness, cv2.LINE_AA)

    # 结尾定格帧（减少数量，通过 duration 控制时长）
    last_frame = frames[-1]
    # 只加1帧作为结尾，但在保存时设置这一帧的持续时间很长
    frames.append(last_frame) 

    # 7. 保存 GIF (压缩优化)
    print(f"正在生成 GIF，共 {len(frames)} 帧...")

    # 设置每帧的持续时间
    # 普通帧 40ms (约25fps)，让画线过程流畅
    # 最后一帧 2000ms (2秒)，让观众看清结果
    durations = [40] * (len(frames) - 1) + [2000]

    frames[0].save(
        output_gif_path,
        save_all=True,
        append_images=frames[1:],
        optimize=True,  # 开启压缩优化
        duration=durations, 
        loop=0
    )

    import os
    size_mb = os.path.getsize(output_gif_path) / (1024 * 1024)
    print(f"优化完成！GIF 已保存至: {output_gif_path}")
    print(f"文件大小: {size_mb:.2f} MB")

# --- 执行 ---
if __name__ == "__main__":
    input_image = "face_image.jpg"  # 请确保此文件存在
    output_gif = "face_analysis_opt.gif"

    try:
        # target_width=640 是微信/手机浏览的最佳平衡点
        generate_optimized_face_gif(input_image, output_gif, target_width=640)
    except Exception as e:
        print(f"运行出错: {e}")