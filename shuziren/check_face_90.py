"""基于 MediaPipe FaceLandmarker 的人脸偏航角（yaw）估计，用于判断是否接近 90° 侧面。

输出：
  1) Bool: is_profile_90（绝对偏航角 >= 阈值则认为是侧面）
  2) float: yaw_deg（度数，右脸朝向为正，左脸为负）
  3) str: reason（调试信息，含兜底检测路径）
"""

import os
import math
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

try:
  from PIL import Image, ImageOps
except ImportError:
  Image = None
  ImageOps = None


DEFAULT_IMAGE_PATH = os.path.join(os.path.dirname(__file__), "用户3-2.jpg")
DEFAULT_YAW_THRESHOLD = 60.0  # 绝对偏航角超过此阈值视为 90° 侧面
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")


def load_image_rgb_upright(image_path: str):
  """读取 RGB 图并修正 EXIF 方向。"""
  if Image is not None and ImageOps is not None:
    with Image.open(image_path) as img:
      img = ImageOps.exif_transpose(img)
      rgb = np.array(img.convert("RGB"))
  else:
    mp_image = mp.Image.create_from_file(image_path)
    rgb = mp_image.numpy_view().copy()
  mp_image = mp.Image(
      image_format=mp.ImageFormat.SRGB,
      data=np.ascontiguousarray(rgb))
  return rgb, mp_image


def create_detector(model_path: str = MODEL_PATH):
  if not os.path.exists(model_path):
    raise FileNotFoundError(f"模型文件不存在: {model_path}")
  base_options = python.BaseOptions(model_asset_path=model_path)
  options = vision.FaceLandmarkerOptions(
      base_options=base_options,
      num_faces=1,
      output_face_blendshapes=False,
      output_facial_transformation_matrixes=True)
  return vision.FaceLandmarker.create_from_options(options)


def compute_yaw_deg(matrix_4x4):
  """从 4x4 变换矩阵提取 yaw（度）。右转为正，左转为负。"""
  # Mediapipe 返回 row-major，旋转在左上 3x3
  r00, r01, r02 = matrix_4x4[0][0], matrix_4x4[0][1], matrix_4x4[0][2]
  r10, r11, r12 = matrix_4x4[1][0], matrix_4x4[1][1], matrix_4x4[1][2]
  r20, r21, r22 = matrix_4x4[2][0], matrix_4x4[2][1], matrix_4x4[2][2]
  yaw_rad = math.atan2(-r20, math.sqrt(r00 * r00 + r10 * r10))
  return math.degrees(yaw_rad)


def _expand_bbox(rel_box, w, h, pad_ratio=0.4):
  """相对框转像素框并扩展，返回 (x0, y0, x1, y1)。"""
  x_min = max(0.0, rel_box.xmin)
  y_min = max(0.0, rel_box.ymin)
  x_max = min(1.0, x_min + rel_box.width)
  y_max = min(1.0, y_min + rel_box.height)
  if x_max <= x_min or y_max <= y_min:
    return None
  x_min = max(0.0, x_min - pad_ratio * rel_box.width)
  y_min = max(0.0, y_min - pad_ratio * rel_box.height)
  x_max = min(1.0, x_max + pad_ratio * rel_box.width)
  y_max = min(1.0, y_max + pad_ratio * rel_box.height)
  x0 = int(x_min * w)
  y0 = int(y_min * h)
  x1 = int(x_max * w)
  y1 = int(y_max * h)
  if x1 - x0 < 10 or y1 - y0 < 10:
    return None
  return x0, y0, x1, y1


def detect_with_fallback(rgb_image, detector):
  """优先直接检测；失败后尝试裁剪+翻转。返回 (result, sign, reason)。sign=-1 表示翻转过。"""
  def _to_mp(img):
    return mp.Image(image_format=mp.ImageFormat.SRGB,
                    data=np.ascontiguousarray(img))

  # 直接检测
  res = detector.detect(_to_mp(rgb_image))
  if res.face_landmarks:
    return res, 1, "直接检测"

  # 裁剪兜底
  with mp.solutions.face_detection.FaceDetection(
      model_selection=1, min_detection_confidence=0.3) as fd:
    det = fd.process(rgb_image)
  if det and det.detections:
    bbox = det.detections[0].location_data.relative_bounding_box
    h, w, _ = rgb_image.shape
    box = _expand_bbox(bbox, w, h, pad_ratio=0.4)
    if box:
      x0, y0, x1, y1 = box
      crop = rgb_image[y0:y1, x0:x1]
      res_crop = detector.detect(_to_mp(crop))
      if res_crop.face_landmarks:
        return res_crop, 1, "裁剪兜底"

  # 翻转兜底
  flip = np.ascontiguousarray(np.flip(rgb_image, axis=1))
  res_flip = detector.detect(_to_mp(flip))
  if res_flip.face_landmarks:
    return res_flip, -1, "翻转兜底"

  return None, 0, "未检测到人脸（含兜底）"


def check_profile_90(image_path: str = DEFAULT_IMAGE_PATH,
                     yaw_threshold: float = DEFAULT_YAW_THRESHOLD,
                     detector=None):
  """返回 (is_profile_90, yaw_deg, reason)。"""
  rgb, _ = load_image_rgb_upright(image_path)
  detector = detector or create_detector()

  result, sign, path_reason = detect_with_fallback(rgb, detector)
  if result is None or not result.face_landmarks:
    return False, 0.0, path_reason

  if not result.facial_transformation_matrixes:
    return False, 0.0, "未返回姿态矩阵"

  matrix = result.facial_transformation_matrixes[0]
  yaw_deg = compute_yaw_deg(matrix)
  if sign == -1:
    yaw_deg = -yaw_deg  # 翻转后还原方向
  is_profile = abs(yaw_deg) >= yaw_threshold
  return is_profile, yaw_deg, path_reason


if __name__ == "__main__":
  is_profile, yaw_deg, reason = check_profile_90()
  print(f"是否为 90° 侧面: {is_profile}")
  print(f"yaw (度): {yaw_deg:.2f}")
  if reason != "正常":
    print(f"提示: {reason}")
