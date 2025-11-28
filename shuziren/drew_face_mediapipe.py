import os
import re
# 功能文档：https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker/python?hl=zh-cn


import mediapipe as mp
from mediapipe import solutions
from mediapipe.framework.formats import landmark_pb2
import numpy as np
import matplotlib.pyplot as plt
import cv2
import math
import time
try:
  from PIL import Image, ImageOps
except ImportError:
  Image = None
  ImageOps = None

IMAGE_PATH = "shuziren/用户4.jpg"
OUTPUT_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_annotated.jpg" # 全面部关键点图
EYE_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_eyes.jpg" # 眼部截图
CROSS_LINES_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_cross_lines.jpg" # 对称十字线
THREE_TING_FIVE_EYE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_three_ting_five_eye.jpg" # 三庭五眼
NOSE_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_nose.jpg" # 鼻部截图
LIPS_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_lips.jpg" # 唇部截图
LIGHT_SHADOW_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_" + time.strftime("%Y%m%d%H%M%S") +"_light_shadow.jpg" # 光影美学

# 通过症状判断要绘制的线条，以动图的形式，显示-隐藏切换

EYE_BOUNDARY_INDICES = [54, 234, 454, 284]
# 面部最外轮廓
# FACE_OVAL_INDICES = [
#   10, 338, 297, 332, 284, 251, 389, 356, 454, 323,
#   361, 288, 397, 365, 379, 378, 400, 377, 152, 148,
#   176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
#   162, 21, 54, 103, 67, 109, 10
# ]

CUSTOM_POINT_PATTERN = re.compile(r"^(\d+)\s*-\s*(\d+)\s*-\s*([0-9]*\.?[0-9]+)\s*$")


def resolve_landmark_point(face_landmarks, point_spec):
  """Support raw indices or custom specs like '31-111-0.3' (30% from 31 toward 111)."""
  if point_spec is None or face_landmarks is None:
    return None

  if isinstance(point_spec, (int, np.integer)):
    idx = int(point_spec)
    return face_landmarks[idx] if 0 <= idx < len(face_landmarks) else None

  if isinstance(point_spec, str):
    text = point_spec.strip()
    if not text:
      return None

    match = CUSTOM_POINT_PATTERN.match(text)
    if match:
      a_idx, b_idx, ratio_str = match.groups()
      a_idx, b_idx = int(a_idx), int(b_idx)
      if a_idx < 0 or b_idx < 0 or a_idx >= len(face_landmarks) or b_idx >= len(face_landmarks):
        return None
      ratio = max(0.0, min(1.0, float(ratio_str)))
      a, b = face_landmarks[a_idx], face_landmarks[b_idx]
      interp = landmark_pb2.NormalizedLandmark()
      interp.x = a.x + (b.x - a.x) * ratio
      interp.y = a.y + (b.y - a.y) * ratio
      interp.z = a.z + (b.z - a.z) * ratio
      return interp

    try:
      idx = int(text)
    except ValueError:
      return None
    return face_landmarks[idx] if 0 <= idx < len(face_landmarks) else None

  return None


def resolve_pixel_point(face_landmarks, point_spec, w, h):
  """Return pixel coords for point_spec; supports custom interpolation format."""
  lm = resolve_landmark_point(face_landmarks, point_spec)
  if lm is None:
    return None
  return (int(lm.x * w), int(lm.y * h))


def smooth_polyline(points, iterations=2, closed=False):
  """Chaikin 式平滑，支持开闭合折线，用于自定义点位的柔化。"""
  pts = np.asarray(points, dtype=np.float32)
  if len(pts) < 3 or iterations <= 0:
    return pts.astype(np.int32)

  for _ in range(iterations):
    new_pts = []
    n = len(pts)
    if not closed:
      new_pts.append(pts[0])
      for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        new_pts.append(0.75 * p0 + 0.25 * p1)
        new_pts.append(0.25 * p0 + 0.75 * p1)
      new_pts.append(pts[-1])
    else:
      for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        new_pts.append(0.75 * p0 + 0.25 * p1)
        new_pts.append(0.25 * p0 + 0.75 * p1)
    pts = np.array(new_pts, dtype=np.float32)

  return pts.astype(np.int32)


def crop_face_region(rgb_image, padding_ratio=0.25, top_extra_ratio=0.2, min_crop_size=256):
  """Crop face area with soft padding (extra padding on top); fallback if fails."""
  if rgb_image.size == 0:
    return rgb_image

  h, w, _ = rgb_image.shape
  with mp.solutions.face_detection.FaceDetection(
      model_selection=1,
      min_detection_confidence=0.4) as detector:
    results = detector.process(rgb_image)

  if not results or not results.detections:
    return rgb_image

  bbox = results.detections[0].location_data.relative_bounding_box
  x_min = max(0.0, bbox.xmin)
  y_min = max(0.0, bbox.ymin)
  x_max = min(1.0, x_min + bbox.width)
  y_max = min(1.0, y_min + bbox.height)

  x_min_px = int(x_min * w)
  y_min_px = int(y_min * h)
  x_max_px = int(x_max * w)
  y_max_px = int(y_max * h)

  if x_max_px <= x_min_px or y_max_px <= y_min_px:
    return rgb_image

  pad_x = int((x_max_px - x_min_px) * padding_ratio)
  pad_y = int((y_max_px - y_min_px) * padding_ratio)
  x_min_px = max(0, x_min_px - pad_x)
  y_min_px = max(0, y_min_px - pad_y)
  x_max_px = min(w, x_max_px + pad_x)
  y_max_px = min(h, y_max_px + pad_y)

  if top_extra_ratio > 0:
    extra_top = int((y_max_px - y_min_px) * top_extra_ratio)
    if extra_top > 0:
      y_min_px = max(0, y_min_px - extra_top)

  # Ensure we don't end up with an extremely small crop.
  def _ensure_min(cur_min, cur_max, limit, max_bound):
    span = cur_max - cur_min
    if span >= limit:
      return cur_min, cur_max
    deficit = limit - span
    extend = deficit // 2 + (deficit % 2)
    cur_min = max(0, cur_min - extend)
    cur_max = min(max_bound, cur_max + extend)
    return cur_min, cur_max

  x_min_px, x_max_px = _ensure_min(x_min_px, x_max_px, min_crop_size, w)
  y_min_px, y_max_px = _ensure_min(y_min_px, y_max_px, min_crop_size, h)

  crop = rgb_image[y_min_px:y_max_px, x_min_px:x_max_px]
  return crop if crop.size else rgb_image

# 抓取面部处理
def load_image_rgb_upright(image_path: str,
                           do_crop: bool = False,
                           padding_ratio: float = 0.25,
                           top_extra_ratio: float = 0.2,
                           min_crop_size: int = 256):
  """Load RGB image, fix EXIF rotation; face crop is optional via do_crop flag."""
  if Image is not None and ImageOps is not None:
    with Image.open(image_path) as img:
      img = ImageOps.exif_transpose(img)
      rgb_image = np.array(img.convert("RGB"))
  else:
    print("⚠️ Pillow 未安装，使用原始朝向加载，若仍有旋转请先 `pip install Pillow`。")
    mp_image = mp.Image.create_from_file(image_path)
    rgb_image = mp_image.numpy_view().copy()

  if do_crop:
    rgb_image = crop_face_region(
        rgb_image,
        padding_ratio=padding_ratio,
        top_extra_ratio=top_extra_ratio,
        min_crop_size=min_crop_size)
  mp_image = mp.Image(
      image_format=mp.ImageFormat.SRGB,
      data=np.ascontiguousarray(rgb_image))
  return rgb_image, mp_image


def _spread_line_positions(lines, min_gap, min_val, max_val):
  """Ensure lines are ordered and spaced to avoid overlap."""
  if not lines:
    return []
  ordered = sorted(lines, key=lambda l: l["pos"])
  adjusted = []
  for line in ordered:
    pos = line["pos"]
    if adjusted and pos - adjusted[-1]["pos"] < min_gap:
      pos = adjusted[-1]["pos"] + min_gap
    pos = max(min_val, min(max_val, pos))
    adjusted.append({"pos": pos, "thickness": line["thickness"]})
  return adjusted


def draw_three_ting_five_eye_lines(rgb_image, detection_result, output_path):
  if not detection_result.face_landmarks:
    return False

  annotated_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR).copy()
  face_landmarks = detection_result.face_landmarks[0]
  h, w, _ = annotated_image.shape

  line_scale = max(1, int(max(h, w) / 4000))
  dash_length = max(6, line_scale * 25)
  gap_length = max(4, line_scale * 12)
  horizontal_lines = [
        {"indices": (105, 334), "thickness": max(2, line_scale * 3)},
        {"indices": (98, 327), "thickness": max(2, line_scale * 3)},
        {"indices": (148, 377), "thickness": max(2, line_scale * 3)},
  ]
  vertical_lines = [
        {"index": 33, "thickness": max(2, line_scale * 3)},
        {"index": 133, "thickness": max(2, line_scale * 3)},
        {"index": 362, "thickness": max(2, line_scale * 3)},
        {"index": 263, "thickness": max(2, line_scale * 3)},
  ]

  xs = [int(lm.x * w) for lm in face_landmarks]
  ys = [int(lm.y * h) for lm in face_landmarks]
  min_face_x = max(0, min(xs))
  max_face_x = min(w - 1, max(xs))
  min_face_y = max(0, min(ys))
  max_face_y = min(h - 1, max(ys))

  min_gap_px = max(4, line_scale * 8)
  valid_horizontal = []
  for line_def in horizontal_lines:
    idx_left, idx_right = line_def["indices"]
    lm_left = resolve_landmark_point(face_landmarks, idx_left)
    lm_right = resolve_landmark_point(face_landmarks, idx_right)
    if lm_left is None or lm_right is None:
      continue
    y_line = int(((lm_left.y + lm_right.y) / 2.0) * h)
    y_line = max(0, min(h - 1, y_line))

    line_def = line_def.copy()
    line_def["pos"] = y_line
    valid_horizontal.append(line_def)

  horizontal_lines = _spread_line_positions(valid_horizontal, min_gap_px, min_face_y, max_face_y)
  for line_def in horizontal_lines:
    draw_dashed_line(
        annotated_image,
        (min_face_x, line_def["pos"]),
        (max_face_x, line_def["pos"]),
        (255, 255, 255),
        line_def["thickness"],
        dash_length,
        gap_length
    )

  valid_vertical = []
  for line_def in vertical_lines:
    idx_point = line_def["index"]
    lm_point = resolve_landmark_point(face_landmarks, idx_point)
    if lm_point is None:
      continue
    x_line = int(lm_point.x * w)
    x_line = max(min_face_x, min(max_face_x, x_line))
    line_def = line_def.copy()
    line_def["pos"] = x_line
    valid_vertical.append(line_def)

  vertical_lines = _spread_line_positions(valid_vertical, min_gap_px, min_face_x, max_face_x)
  for line_def in vertical_lines:
    draw_dashed_line(
        annotated_image,
        (line_def["pos"], min_face_y),
        (line_def["pos"], max_face_y),
        (255, 255, 255),
        line_def["thickness"],
        dash_length,
        gap_length
    )

  return cv2.imwrite(output_path, annotated_image)


def draw_landmarks_on_image(rgb_image, detection_result, has_number=False):
  face_landmarks_list = detection_result.face_landmarks
  annotated_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

  if not face_landmarks_list:
    return annotated_image

  # 关键点
  line_scale = max(1, int(max(annotated_image.shape[:2]) / 4000))
  print("line_scale: ", line_scale)
  point_spec = solutions.drawing_utils.DrawingSpec(color=(0, 255, 0), thickness=line_scale, circle_radius=line_scale)
  # 网格 RGB =》 BGR
  tessellation_spec = solutions.drawing_utils.DrawingSpec(color=(255, 255, 0), thickness=line_scale, circle_radius=line_scale)
  # 轮廓
  # contour_spec = solutions.drawing_utils.DrawingSpec(color=(255, 0, 255), thickness=line_scale, circle_radius=line_scale)

  thick_line = 10
  thin_line = 10
  
  custom_features = [
        # {
        #     "name": "左侧法令纹",
        #     "indices": [49, 129, 203, 206, 216],
        #     "thickness": thick_line, 
        #     "is_closed": False,
        #     "smooth": True,      # 开启平滑
        #     "smooth_iter": 2     # 平滑迭代次数，可选
        # },
        # {
        #     "name": "右侧法令纹",
        #     "indices": [331, 358, 423, 426, 436],
        #     "thickness": thick_line,
        #     "is_closed": False,
        #     "smooth": True
        # },
        # {
        #     "name": "左侧眼袋",
        #     "indices": [31, 228, 229, 119, 120, 121, 128, 245, 244, 243, 112, 26, 22, 23, 24, 110, 25, 130, 226, 35, 31],
        #     "thickness": thin_line,
        #     "is_closed": True,
        #     "smooth": True
        # },
        # {
        #     "name": "右侧眼袋",
        #     "indices": [464, 465, 357, 350, 349, 348, 449, 448, 261, 265, 446, 255, 339, 254, 253, 252, 256, 341, 463, 464],
        #     "thickness": thin_line,
        #     "is_closed": True,
        #     "smooth": True
        # }
  ]

  dash_length = max(6, line_scale * 25)
  gap_length = max(4, line_scale * 12)

  # 遍历每一张检测到的人脸并进行可视化。
  for idx in range(len(face_landmarks_list)):
    face_landmarks = face_landmarks_list[idx]
    h, w, _ = annotated_image.shape
    long_side = max(h, w)
    font_scale = long_side / 10000.0
    print("font_scale: ", font_scale)
    label_thickness = max(1, int(long_side / 10000.0))
    print("label_thickness: ", label_thickness)
    xs = [int(lm.x * w) for lm in face_landmarks]
    ys = [int(lm.y * h) for lm in face_landmarks]
    min_face_x = max(0, min(xs))
    max_face_x = min(w - 1, max(xs))
    min_face_y = max(0, min(ys))
    max_face_y = min(h - 1, max(ys))

    # 绘制自定义特征
    for feature in custom_features:
        points = []
        for index in feature["indices"]:
          pt = resolve_pixel_point(face_landmarks, index, w, h)
          if pt is None:
            continue
          points.append([pt[0], pt[1]])

        if len(points) >= 2:
          # 去掉重复点，避免平滑时产生零长度片段。
          compact_points = [points[0]]
          for p in points[1:]:
            if p != compact_points[-1]:
              compact_points.append(p)

          points_np = np.array(compact_points, dtype=np.int32)
          if feature.get("smooth", False):
            points_np = smooth_polyline(
              points_np,
              iterations=feature.get("smooth_iter", 2),
              closed=feature.get("is_closed", False)
            )

          # 使用红色 (0, 0, 255) 绘制自定义线条
          cv2.polylines(
            annotated_image,
            [points_np],
            feature.get("is_closed", False),
            (0, 0, 255),
            feature["thickness"]
          )

    # 绘制当前人脸的关键点。
    face_landmarks_proto = landmark_pb2.NormalizedLandmarkList()
    face_landmarks_proto.landmark.extend([
      landmark_pb2.NormalizedLandmark(x=landmark.x, y=landmark.y, z=landmark.z) for landmark in face_landmarks
    ])

    # 完整 468 点的三角网格
    solutions.drawing_utils.draw_landmarks(
        image=annotated_image,
        landmark_list=face_landmarks_proto,
        connections=mp.solutions.face_mesh.FACEMESH_TESSELATION,
        landmark_drawing_spec=point_spec,
        connection_drawing_spec=tessellation_spec)
    # 眉、眼、唇、脸轮廓等主要外轮廓线，通常配合 drawing_styles.get_default_face_mesh_contours_style()
    # solutions.drawing_utils.draw_landmarks(
    #   image=annotated_image,
    #   landmark_list=face_landmarks_proto,
    #   connections=mp.solutions.face_mesh.FACEMESH_CONTOURS,
    #   landmark_drawing_spec=None,
    #   connection_drawing_spec=mp.solutions.drawing_styles
    #   .get_default_face_mesh_contours_style())
    # 虹膜和瞳孔的小环，用 drawing_styles.get_default_face_mesh_iris_connections_style()
    # solutions.drawing_utils.draw_landmarks(
    #     image=annotated_image,
    #     landmark_list=face_landmarks_proto,
    #     connections=mp.solutions.face_mesh.FACEMESH_IRISES,
    #       landmark_drawing_spec=None,
    #       connection_drawing_spec=mp.solutions.drawing_styles
    #       .get_default_face_mesh_iris_connections_style())

    # 在每个关键点旁标注索引编号，方便定位。
    if has_number:
      for landmark_index, landmark in enumerate(face_landmarks):
        x, y = int(landmark.x * w), int(landmark.y * h)
        cv2.putText(
            annotated_image,
            str(landmark_index),
            (x + 2, y - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (0, 0, 255),
            label_thickness,
            lineType=cv2.LINE_AA
        )

  return annotated_image


def draw_dashed_line(image, start_point, end_point, color, thickness, dash_length, gap_length):
  x1, y1 = start_point
  x2, y2 = end_point
  total_length = math.hypot(x2 - x1, y2 - y1)
  if total_length == 0:
    return

  dx = (x2 - x1) / total_length
  dy = (y2 - y1) / total_length
  dist = 0.0

  while dist < total_length:
    start = (
        int(x1 + dx * dist),
        int(y1 + dy * dist)
    )
    end_dist = min(dist + dash_length, total_length)
    end = (
        int(x1 + dx * end_dist),
        int(y1 + dy * end_dist)
    )
    cv2.line(image, start, end, color, thickness)
    dist += dash_length + gap_length


def extract_eye_region(rgb_image, detection_result, output_path, padding_ratio=0.15):
  if not detection_result.face_landmarks:
    return False

  face_landmarks = detection_result.face_landmarks[0]
  h, w, _ = rgb_image.shape

  xs = []
  ys = []
  for idx in EYE_BOUNDARY_INDICES:
    pt = resolve_pixel_point(face_landmarks, idx, w, h)
    if pt is None:
      continue
    x, y = pt
    xs.append(x)
    ys.append(y)

  if not xs or not ys:
    return False

  min_x = max(0, min(xs))
  max_x = min(w - 1, max(xs))
  min_y = max(0, min(ys))
  max_y = min(h - 1, max(ys))

  width = max_x - min_x
  height = max_y - min_y
  if width <= 0 or height <= 0:
    return False

  pad_x = int(width * padding_ratio)
  pad_y = int(height * padding_ratio)

  min_x = max(0, min_x - pad_x)
  max_x = min(w, max_x + pad_x)
  min_y = max(0, min_y - pad_y)
  max_y = min(h, max_y + pad_y)

  if max_y <= min_y or max_x <= min_x:
    return False

  crop = rgb_image[min_y:max_y, min_x:max_x]
  if crop.size == 0:
    return False

  crop_bgr = cv2.cvtColor(crop, cv2.COLOR_RGB2BGR)
  return cv2.imwrite(output_path, crop_bgr)

def extract_light_shadow(rgb_image, detection_result, output_path):
  # 以下区域绘制线条需要柔和一些，不要过于生硬，闭合区域内部填充淡白色，边缘为虚线
  # 光区-T区闭合关键点 [105,66,55,193,122,196,3,51,45,1,275,281,248,419,351,417,285,296,334,299,10,69,105]
  # 光区-双颊闭合关键点1 [117,50,205,36,47,128,233,232,231,230,229,117]
  # 光区-双颊闭合关键点2 [346,280,425,266,277,357,453,452,451,450,449,346]
  # 光区-上唇闭合关键点 [0,37,11,267,0]
  # 光区-下唇闭合关键点 [179,180,85,16,315,404,403,316,15,86,179]
  # 光区-颏部闭合关键点 [32,201,200,421,262,175,32]
  # 灰区-转折闭合轮廓 []
  # 影区-闭合轮廓就是所有外部轮廓 
  if not detection_result.face_landmarks:
    return False

  face_landmarks = detection_result.face_landmarks[0]
  annotated_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR).copy()
  h, w, _ = annotated_image.shape
  line_scale = max(1, int(max(h, w) / 4000))
  border_thickness = max(1, line_scale * 2)
  dash_length = max(6, line_scale * 20)
  gap_length = max(3, line_scale * 8)

  def to_points(indices):
    pts = []
    for idx in indices:
      pt = resolve_pixel_point(face_landmarks, idx, w, h)
      if pt is None:
        continue
      pts.append([pt[0], pt[1]])
    if len(pts) < 3:
      return None
    return np.array(pts, dtype=np.int32).reshape(-1, 1, 2)

  def smooth_contour(pts, radius, sigma):
    """Round sharp corners by blurring a binary mask and re-extracting the contour."""
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [pts], 255)
    k = max(1, radius * 2 + 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    mask = cv2.dilate(mask, kernel)
    mask = cv2.erode(mask, kernel)
    if sigma > 0:
      mask = cv2.GaussianBlur(mask, (0, 0), sigma)
    _, mask = cv2.threshold(mask, 32, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
      return None
    cnt = max(contours, key=cv2.contourArea)
    return cnt.reshape(-1, 1, 2)

  def draw_region(indices, fill_color, edge_color, alpha):
    pts = to_points(indices)
    if pts is None:
      return
    smoothed = smooth_contour(pts, radius=line_scale * 1, sigma=line_scale * 1)
    if smoothed is not None:
      pts = smoothed
    overlay = annotated_image.copy()
    cv2.fillPoly(overlay, [pts], fill_color)
    cv2.addWeighted(overlay, alpha, annotated_image, 1 - alpha, 0, annotated_image)
    cv2.polylines(
      annotated_image,
      [pts],
      True,
      edge_color,
      1,
      lineType=cv2.LINE_AA
    )
    flat = pts.reshape(-1, 2)
    for i in range(len(flat)):
      start = tuple(flat[i])
      end = tuple(flat[(i + 1) % len(flat)])
      draw_dashed_line(
        annotated_image,
        start,
        end,
        edge_color,
        border_thickness,
        dash_length,
        gap_length
      )

  soft_light = {
    "fill": (255, 250, 240),
    "edge": (255, 255, 255),
    "alpha": 0.25
  }
  lip_light = {
    "fill": (245, 230, 230),
    "edge": (255, 240, 240),
    "alpha": 0.3
  }
  chin_light = {
    "fill": (240, 245, 255),
    "edge": (255, 255, 255),
    "alpha": 0.2
  }
  shadow_conf = {
    "fill": (40, 40, 60),
    "edge": (80, 80, 110),
    "alpha": 0.12
  }

  t_zone_indices = ["105-66-0.5",66,107,193,122,196,3,51,45,1,275,281,248,419,351,417,336,296,334,299,"10-151-0.3","109-108-0.5",69,"69-105-0.5"]
  cheek_left = [117,50,205,36,47,128,233,232,231,230,229,117]
  cheek_right = [346,280,425,266,277,357,453,452,451,450,449,346]
  upper_lip = [0,37,11,267,0]
  lower_lip = [179,180,85,16,315,404,403,316,15,86,179]
  chin_region = [32,201,200,421,262,175,32]

  for indices in (t_zone_indices, cheek_left, cheek_right):
    draw_region(indices, soft_light["fill"], soft_light["edge"], soft_light["alpha"])

  draw_region(upper_lip, lip_light["fill"], lip_light["edge"], lip_light["alpha"])
  draw_region(lower_lip, lip_light["fill"], lip_light["edge"], lip_light["alpha"])
  draw_region(chin_region, chin_light["fill"], chin_light["edge"], chin_light["alpha"])

  # face_shadow = to_points(FACE_OVAL_INDICES)
  # if face_shadow is not None:
  #   overlay = annotated_image.copy()
  #   cv2.fillPoly(overlay, [face_shadow], shadow_conf["fill"])
  #   cv2.addWeighted(overlay, shadow_conf["alpha"], annotated_image, 1 - shadow_conf["alpha"], 0, annotated_image)
  #   cv2.polylines(
  #     annotated_image,
  #     [face_shadow],
  #     True,
  #     shadow_conf["edge"],
  #     border_thickness,
  #     lineType=cv2.LINE_AA
  #   )

  return cv2.imwrite(output_path, annotated_image)

def extract_cross_lines(rgb_image, detection_result, output_path):
  if not detection_result.face_landmarks:
    return False

  face_landmarks = detection_result.face_landmarks[0]
  annotated_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR).copy()
  h, w, _ = annotated_image.shape

  line_scale = max(1, int(max(annotated_image.shape[:2]) / 4000))
  dash_length = max(6, line_scale * 25)
  gap_length = max(4, line_scale * 12)

  xs = [int(lm.x * w) for lm in face_landmarks]
  ys = [int(lm.y * h) for lm in face_landmarks]
  min_face_x = max(0, min(xs))
  max_face_x = min(w - 1, max(xs))
  min_face_y = max(0, min(ys))
  max_face_y = min(h - 1, max(ys))

  cross_lines = [
        {
            "horizontal_indices": (105, 334),
            "vertical_indices": (151, 8),
            "color": (255, 255, 255),
            "thickness": max(2, line_scale * 3)
        }
  ]

  for cross in cross_lines:
    h_idx_left, h_idx_right = cross["horizontal_indices"]
    v_idx_top, v_idx_bottom = cross["vertical_indices"]

    lm_left = resolve_landmark_point(face_landmarks, h_idx_left)
    lm_right = resolve_landmark_point(face_landmarks, h_idx_right)
    if lm_left is None or lm_right is None:
      continue
    y_cross = int(((lm_left.y + lm_right.y) / 2.0) * h)
    y_cross = max(0, min(h - 1, y_cross))

    draw_dashed_line(
        annotated_image,
        (min_face_x, y_cross),
        (max_face_x, y_cross),
        cross["color"],
        cross["thickness"],
        dash_length,
        gap_length
    )

    lm_top = resolve_landmark_point(face_landmarks, v_idx_top)
    lm_bottom = resolve_landmark_point(face_landmarks, v_idx_bottom)
    if lm_top is None or lm_bottom is None:
      continue
    x_cross = int(((lm_top.x + lm_bottom.x) / 2.0) * w)
    x_cross = max(min_face_x, min(max_face_x, x_cross))

    draw_dashed_line(
        annotated_image,
        (x_cross, min_face_y),
        (x_cross, max_face_y),
        cross["color"],
        cross["thickness"],
        dash_length,
        gap_length
    )

  return cv2.imwrite(output_path, annotated_image)
    

# 步骤 1：导入所需模块。
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 步骤 2：创建 FaceLandmarker 对象。
base_options = python.BaseOptions(model_asset_path='shuziren/face_landmarker.task')
options = vision.FaceLandmarkerOptions(base_options=base_options,
                                       output_face_blendshapes=True,
                                       output_facial_transformation_matrixes=True,
                                       num_faces=1)
detector = vision.FaceLandmarker.create_from_options(options)

# 步骤 3：加载输入图片。
# 如果需要先截取面部区域，可将 do_crop 设置为 True 并调整其它裁剪参数。
rgb_image, mp_image = load_image_rgb_upright(
    IMAGE_PATH,
    do_crop=False)
image = mp_image or mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

# 步骤 4：执行关键点检测。
detection_result = detector.detect(image)

# 步骤 5：处理检测结果（此处为将其可视化）。
annotated_image = draw_landmarks_on_image(rgb_image, detection_result, False)

if cv2.imwrite(OUTPUT_IMAGE_PATH, annotated_image):
  print(f"处理后的图片已保存到: {OUTPUT_IMAGE_PATH}")
else:
  raise RuntimeError(f"处理后的图片写入失败: {OUTPUT_IMAGE_PATH}")

if extract_eye_region(rgb_image, detection_result, EYE_CROP_IMAGE_PATH):
  print(f"眼部裁剪图已保存到: {EYE_CROP_IMAGE_PATH}")
else:
  print("⚠️ 眼部裁剪失败：未检测到可用的眼部区域")

if extract_cross_lines(rgb_image, detection_result, CROSS_LINES_IMAGE_PATH):
  print(f"对称十字线图已保存到: {CROSS_LINES_IMAGE_PATH}")
else:
  print("⚠️ 对称十字线提取失败：未检测到可用的对称十字线区域")

if draw_three_ting_five_eye_lines(rgb_image, detection_result, THREE_TING_FIVE_EYE_IMAGE_PATH):
  print(f"三庭五眼图已保存到: {THREE_TING_FIVE_EYE_IMAGE_PATH}")
else:
  print("⚠️ 三庭五眼提取失败：未检测到可用的三庭五眼区域")

# if extract_light_shadow(rgb_image, detection_result, LIGHT_SHADOW_IMAGE_PATH):
  # print(f"光影美学图已保存到: {LIGHT_SHADOW_IMAGE_PATH}")
# else:
  # print("⚠️ 光影美学提取失败：未检测到可用的光影美学区域")
