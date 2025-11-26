import os
# 功能文档：https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker/python?hl=zh-cn


import mediapipe as mp
from mediapipe import solutions
from mediapipe.framework.formats import landmark_pb2
import numpy as np
import matplotlib.pyplot as plt
import cv2
import math

try:
  from PIL import Image, ImageOps
except ImportError:
  Image = None
  ImageOps = None

IMAGE_PATH = "shuziren/用户7.jpg"
OUTPUT_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_annotated.jpg" # 全面部关键点图
EYE_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_eyes.jpg" # 眼部截图
CROSS_LINES_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_cross_lines.jpg" # 对称十字线
THREE_TING_FIVE_EYE_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_three_ting_five_eye.jpg" # 三庭五眼
NOSE_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_nose.jpg" # 鼻部截图
LIPS_CROP_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_lips.jpg" # 唇部截图
LIGHT_SHADOW_IMAGE_PATH = os.path.splitext(IMAGE_PATH)[0] + "_light_shadow.jpg" # 光影美学

# 通过症状判断要绘制的线条，以动图的形式，显示-隐藏切换

EYE_BOUNDARY_INDICES = [54, 234, 454, 284]


def load_image_rgb_upright(image_path: str):
  """Load image as RGB and apply EXIF orientation if Pillow is available."""
  if Image is not None and ImageOps is not None:
    with Image.open(image_path) as img:
      img = ImageOps.exif_transpose(img)
      return np.array(img.convert("RGB")), None

  # Fallback: rely on mediapipe loader (may keep original orientation metadata).
  print("⚠️ Pillow 未安装，使用原始朝向加载，若仍有旋转请先 `pip install Pillow`。")
  mp_image = mp.Image.create_from_file(image_path)
  return mp_image.numpy_view().copy(), mp_image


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
  for line_def in horizontal_lines:
    idx_left, idx_right = line_def["indices"]
    lm_left = face_landmarks[idx_left]
    lm_right = face_landmarks[idx_right]
    y_line = int(((lm_left.y + lm_right.y) / 2.0) * h)
    y_line = max(0, min(h - 1, y_line))

    line_def["pos"] = y_line

  horizontal_lines = _spread_line_positions(horizontal_lines, min_gap_px, min_face_y, max_face_y)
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

  for line_def in vertical_lines:
    idx_point = line_def["index"]
    lm_point = face_landmarks[idx_point]
    x_line = int(lm_point.x * w)
    x_line = max(min_face_x, min(max_face_x, x_line))
    line_def["pos"] = x_line

  vertical_lines = _spread_line_positions(vertical_lines, min_gap_px, min_face_x, max_face_x)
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
  # 网格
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
        #     "is_closed": False
        # },
        # {
        #     "name": "右侧法令纹",
        #     "indices": [331, 358, 423, 426, 436],
        #     "thickness": thick_line,
        #     "is_closed": False
        # },
        # {
        #     "name": "左侧眼袋",
        #     "indices": [31, 228, 229, 119, 120, 121, 128, 245, 244, 243, 112, 26, 22, 23, 24, 110, 25, 130, 226, 35, 31],
        #     "thickness": thin_line,
        #     "is_closed": True
        # },
        # {
        #     "name": "右侧眼袋",
        #     "indices": [464, 465, 357, 350, 349, 348, 449, 448, 261, 265, 446, 255, 339, 254, 253, 252, 256, 341, 463, 464],
        #     "thickness": thin_line,
        #     "is_closed": True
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
            lm = face_landmarks[index]
            x, y = int(lm.x * w), int(lm.y * h)
            points.append([x, y])
        
        if points:
            points_np = np.array(points, dtype=np.int32)
            # 使用红色 (0, 0, 255) 绘制自定义线条
            cv2.polylines(annotated_image, [points_np], feature["is_closed"], (0, 0, 255), feature["thickness"])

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
    solutions.drawing_utils.draw_landmarks(
      image=annotated_image,
      landmark_list=face_landmarks_proto,
      connections=mp.solutions.face_mesh.FACEMESH_CONTOURS,
      landmark_drawing_spec=None,
      connection_drawing_spec=mp.solutions.drawing_styles
      .get_default_face_mesh_contours_style())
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
    lm = face_landmarks[idx]
    xs.append(int(lm.x * w))
    ys.append(int(lm.y * h))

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

    lm_left = face_landmarks[h_idx_left]
    lm_right = face_landmarks[h_idx_right]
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

    lm_top = face_landmarks[v_idx_top]
    lm_bottom = face_landmarks[v_idx_bottom]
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
rgb_image, mp_image = load_image_rgb_upright(IMAGE_PATH)
image = mp_image or mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

# 步骤 4：执行关键点检测。
detection_result = detector.detect(image)

# 步骤 5：处理检测结果（此处为将其可视化）。
annotated_image = draw_landmarks_on_image(rgb_image, detection_result)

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

# if draw_light_shadow(rgb_image, detection_result, LIGHT_SHADOW_IMAGE_PATH):
#   print(f"光影美学图已保存到: {LIGHT_SHADOW_IMAGE_PATH}")
# else:
#   print("⚠️ 光影美学提取失败：未检测到可用的光影美学区域")