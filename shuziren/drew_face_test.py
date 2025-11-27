import cv2
import mediapipe as mp
import numpy as np

# 初始化：FaceMesh 主检测 + SelfieSegmentation 抠人体，FaceDetection 兜底
mp_face_mesh = mp.solutions.face_mesh
mp_selfie_segmentation = mp.solutions.selfie_segmentation
mp_face_detection = mp.solutions.face_detection
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)
segmentation = mp_selfie_segmentation.SelfieSegmentation(model_selection=1)
face_detection = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.3)

FACE_OVAL_INDICES = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323,
    361, 288, 397, 365, 379, 378, 400, 377, 152, 148,
    176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
    162, 21, 54, 103, 67, 109, 10,
]

def draw_face_outline_fallback(image, landmarks, w, h, nose_pt, chin_pt, bbox=None):
    """当分割/点位失败时，至少给出可视化兜底（脸部轮廓或检测框）。"""
    vis = image.copy()
    if landmarks is not None:
        oval_pts = []
        for idx in FACE_OVAL_INDICES:
            lm = landmarks[idx]
            oval_pts.append([int(lm.x * w), int(lm.y * h)])
        oval_arr = np.array(oval_pts, dtype=np.int32).reshape(-1, 1, 2)
        cv2.polylines(vis, [oval_arr], True, (0, 0, 255), 3)
    elif bbox is not None:
        x1, y1, x2, y2 = bbox
        cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 0, 255), 3)
    cv2.circle(vis, nose_pt, 5, (255, 0, 0), -1)
    cv2.circle(vis, chin_pt, 5, (255, 0, 0), -1)
    return vis

def get_profile_line(image):
    h, w, _ = image.shape
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # 1) 获取关键点 (为了定上下界限)，优先 FaceMesh，其次 FaceDetection
    mesh_results = face_mesh.process(rgb_image)
    landmarks = None
    nose_pt = chin_pt = None
    bbox_px = None
    if not mesh_results.multi_face_landmarks:
        det_results = face_detection.process(rgb_image)
        if det_results.detections:
            print("FaceMesh 未检测到，使用 FaceDetection 兜底")
            det = det_results.detections[0]
            bbox = det.location_data.relative_bounding_box
            bbox_px = (
                int(bbox.xmin * w),
                int(bbox.ymin * h),
                int((bbox.xmin + bbox.width) * w),
                int((bbox.ymin + bbox.height) * h),
            )
            # keypoints: 0右眼 1左眼 2鼻尖 3嘴中心 4右耳 5左耳
            nose_kp = det.location_data.relative_keypoints[2]
            nose_pt = (int(nose_kp.x * w), int(nose_kp.y * h))
            # 用框底部近似下巴
            chin_y = min(h - 1, int((bbox.ymin + bbox.height * 0.98) * h))
            chin_x = int((bbox.xmin + bbox.width / 2) * w)
            chin_pt = (chin_x, chin_y)
        else:
            print("FaceMesh 和 FaceDetection 均未检测到人脸，返回原图")
            return image
    else:
        landmarks = mesh_results.multi_face_landmarks[0].landmark
        # 获取鼻尖(1) 和 下巴(152) 的坐标
        nose_tip = landmarks[1]
        chin = landmarks[152]
        nose_pt = (int(nose_tip.x * w), int(nose_tip.y * h))
        chin_pt = (int(chin.x * w), int(chin.y * h))
    y_min = min(nose_pt[1], chin_pt[1])
    y_max = max(nose_pt[1], chin_pt[1])
    
    # 2) 获取分割 Mask：阈值+形态学去噪，保留主体轮廓
    seg_results = segmentation.process(rgb_image)
    mask = seg_results.segmentation_mask
    binary_mask = ((mask > 0.2) * 255).astype(np.uint8)
    kernel = np.ones((5, 5), np.uint8)
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel)
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel)

    # 边缘图：帮助找到“皮肤-背景”的左侧交界（Canny 边缘比分割轮廓更贴实际）
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 40, 120)

    # 3) 提取最大轮廓（假设为人体）
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    
    if not contours:
        print("未检测到人体轮廓，使用脸部轮廓兜底")
        return draw_face_outline_fallback(image, landmarks, w, h, nose_pt, chin_pt, bbox_px)
        
    cnt = max(contours, key=cv2.contourArea)
    
    # 4) 筛选轮廓点：仅保留鼻尖-下巴高度区间
    profile_points = []
    for point in cnt:
        px, py = point[0]
        if y_min <= py <= y_max:
            profile_points.append([px, py])

    if not profile_points:
        print("轮廓未覆盖鼻尖-下巴区间，使用脸部轮廓兜底")
        return draw_face_outline_fallback(image, landmarks, w, h, nose_pt, chin_pt, bbox_px)

    profile_points = np.array(profile_points, dtype=np.int32)
    # 朝向判定：鼻尖在下巴左侧则视为朝左，否则朝右
    face_side = "left" if nose_pt[0] < chin_pt[0] else "right"

    # 5) 将同一高度(Y)下的点归组，取靠近鼻尖一侧的极值点
    line_pts = []
    for y in range(y_min, y_max + 1):
        row = profile_points[profile_points[:, 1] == y][:, 0]
        if row.size == 0:
            continue
        x_val = row.max() if face_side == "right" else row.min()
        line_pts.append([int(x_val), int(y)])

    if len(line_pts) < 10:
        print("提取到的侧轮廓点太少，使用脸部轮廓兜底")
        return draw_face_outline_fallback(image, landmarks, w, h, nose_pt, chin_pt, bbox_px)

    line_arr = np.array(line_pts, dtype=np.int32)

    # 6) 端点选择：
    #    先在鼻尖/下巴附近行内找同侧极值；若行存在，调 delta 无效（因为 delta 仅在找不到行时才生效）。
    #    为了“更贴脸”，额外在 y 近邻中寻找距离鼻尖/下巴最近的轮廓点进行吸附。
    def extreme_on_closest_row(target_y, direction, max_delta):
        """在最靠近 target_y 的可用行上，取该行的极值点。"""
        for delta in range(0, max_delta + 1):
            for y in (target_y - delta, target_y + delta):
                if y < y_min or y > y_max:
                    continue
                row = line_arr[line_arr[:, 1] == y][:, 0]
                if row.size == 0:
                    continue
                x_val = row.max() if direction == "right" else row.min()
                return (int(x_val), int(y))
        return None

    def snap_to_nearest(point, max_delta):
        """在 y 近邻内，找距离 point 最近的轮廓点（比极值更贴实际轮廓）。"""
        target = np.array(point)
        candidates = []
        for delta in range(0, max_delta + 1):
            for y in (point[1] - delta, point[1] + delta):
                if y < y_min or y > y_max:
                    continue
                row_pts = line_arr[line_arr[:, 1] == y]
                if row_pts.size == 0:
                    continue
                candidates.append(row_pts)
        if not candidates:
            return None
        all_pts = np.vstack(candidates)
        d2 = np.sum((all_pts - target) ** 2, axis=1)
        return tuple(all_pts[int(np.argmin(d2))])

    # 可调窗口：统一控制鼻尖/下巴上下搜索高度，只取“最左”的皮肤交界处
    nose_delta_y = 8    # 鼻尖上下扫描高度
    chin_delta_y = 40   # 下巴上下扫描高度

    def edge_anchor_by_canny(target_pt, max_delta, search_pad=60):
        """在 Canny 边缘图上找靠近 target_pt 高度且偏左的边缘点。search_pad 越小越靠左。"""
        tx, ty = target_pt
        for d in range(0, max_delta + 1):
            for y in (ty - d, ty + d):
                if y < 0 or y >= h:
                    continue
                xs = np.flatnonzero(edges[y] > 0)
                if xs.size == 0:
                    continue
                # 只取目标点左侧一定范围内的最小 x，避免拿到右脸边缘
                mask_x = xs[xs <= tx + search_pad]
                if mask_x.size == 0:
                    continue
                return (int(mask_x.min()), int(y))
        return None

    def extreme_at_y(target_y, delta, side):
        """在 target_y 附近找到该行的最外侧点（left 取最小 x，right 取最大 x）。"""
        for d in range(0, delta + 1):
            for y in (target_y - d, target_y + d):
                if y < y_min or y > y_max:
                    continue
                row = profile_points[profile_points[:, 1] == y][:, 0]
                if row.size == 0:
                    continue
                x_val = row.min() if side == "left" else row.max()
                return (int(x_val), int(y))
        return None

    # 优先用 Canny 边缘贴皮肤最左侧，其次用分割轮廓，最后最近点兜底
    nose_anchor = edge_anchor_by_canny(nose_pt, nose_delta_y)
    chin_anchor = edge_anchor_by_canny(chin_pt, chin_delta_y)

    if nose_anchor is None:
        nose_anchor = extreme_at_y(nose_pt[1], nose_delta_y, face_side)
    if chin_anchor is None:
        chin_anchor = extreme_at_y(chin_pt[1], chin_delta_y, face_side)

    if nose_anchor is None:
        d2 = np.sum((line_arr - np.array(nose_pt)) ** 2, axis=1)
        nose_anchor = tuple(line_arr[int(np.argmin(d2))])
    if chin_anchor is None:
        d2 = np.sum((line_arr - np.array(chin_pt)) ** 2, axis=1)
        chin_anchor = tuple(line_arr[int(np.argmin(d2))])

    # 额外左移若干像素，强制贴到交界处（仅左脸时生效）
    left_shift_px = 6
    if face_side == "left":
        nose_anchor = (max(0, nose_anchor[0] - left_shift_px), nose_anchor[1])
        chin_anchor = (max(0, chin_anchor[0] - left_shift_px), chin_anchor[1])

    vis = image.copy()
    cv2.line(vis, nose_anchor, chin_anchor, (0, 0, 255), 3)
    cv2.circle(vis, nose_pt, 5, (255, 0, 0), -1)
    cv2.circle(vis, chin_pt, 5, (255, 0, 0), -1)

    return vis

# 读取并运行
img = cv2.imread('shuziren/用户4-2.jpg')
res = get_profile_line(img)
cv2.imwrite('shuziren/用户4-2_profile_line.jpg', res)
