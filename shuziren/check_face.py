# 检查人脸是否为正面
# 逻辑步骤：
# 首先获取面部区域
# 使用mediapipe解析468 个关键点
# 根据外轮廓关键点得出面部区域  [10,109,67,103,54,21,162,127,234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,366,356,389,251,284,332,297,338,10]
# 检查 468 个关键点有多少在这个外轮廓面部区域外部，设置一个常量比如 10 个点位，超过 10 个点位就判断为非正面
"""Check whether a detected face is frontal by counting landmarks outside the face outline.

Inputs:
  - Local image path (default: shuziren/侧面1.jpg).
  - Configurable threshold for how many landmarks may fall outside the outline (default 10).

Outputs:
  1) Bool: is_frontal (True means within threshold)
  2) List of landmark indices that fall outside the outline polygon
  3) (可选) 说明字符串，用于调试未检测到人脸等情况
"""

import os
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

try:
  from PIL import Image, ImageOps
except ImportError:
  Image = None
  ImageOps = None

# Face outline polygon indices (MediaPipe FaceLandmarker 468 points).
FACE_OUTLINE_INDICES = [
    10, 109, 67, 103, 54, 21, 162, 127, 34, 234,227,93, 137, 177, 132,215, 58,138,172,136,150,149,176,148,152,377,400,378,379,365,397,288,435,361,401,366,323,447,454,356,389,251,284,332,297,338,10
]

DEFAULT_THRESHOLD = 10
DEFAULT_IMAGE_PATH = os.path.join(os.path.dirname(__file__), "用户1-2.jpg")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")


def load_image_rgb_upright(image_path: str):
  """Load image as RGB ndarray; fix EXIF rotation when Pillow is available."""
  if Image is not None and ImageOps is not None:
    with Image.open(image_path) as img:
      img = ImageOps.exif_transpose(img)
      rgb = np.array(img.convert("RGB"))
  else:
    bgr = cv2.imread(image_path)
    if bgr is None:
      raise FileNotFoundError(f"Failed to read image: {image_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
  mp_image = mp.Image(image_format=mp.ImageFormat.SRGB,
                      data=np.ascontiguousarray(rgb))
  return rgb, mp_image


def create_detector(model_path: str = MODEL_PATH):
  if not os.path.exists(model_path):
    raise FileNotFoundError(f"Model file not found: {model_path}")
  base_options = python.BaseOptions(model_asset_path=model_path)
  options = vision.FaceLandmarkerOptions(
      base_options=base_options,
      num_faces=1,
      output_face_blendshapes=False,
      output_facial_transformation_matrixes=False)
  return vision.FaceLandmarker.create_from_options(options)


def landmarks_to_outline(face_landmarks, width: int, height: int):
  pts = []
  for idx in FACE_OUTLINE_INDICES:
    if idx < 0 or idx >= len(face_landmarks):
      continue
    lm = face_landmarks[idx]
    pts.append((float(lm.x * width), float(lm.y * height)))
  if len(pts) < 3:
    return None
  return np.array(pts, dtype=np.float32)


def compute_outside_indices(face_landmarks, outline_poly, width: int, height: int):
  """Return landmark indices that lie outside the given polygon."""
  outline_set = set(FACE_OUTLINE_INDICES)
  eps = 1e-6
  outside = []
  for i, lm in enumerate(face_landmarks):
    pos = cv2.pointPolygonTest(outline_poly, (lm.x * width, lm.y * height), False)
    if pos < -eps and i not in outline_set:
      outside.append(i)
  return outside


def check_frontal_face(image_path: str,
                       threshold: int = DEFAULT_THRESHOLD,
                       detector=None,
                       return_reason: bool = False):
  """Main entry: returns (is_frontal, outside_indices[, reason])."""
  rgb, mp_image = load_image_rgb_upright(image_path)
  detector = detector or create_detector()

  result = detector.detect(mp_image)
  if not result.face_landmarks:
    return (False, [], "未检测到人脸" if return_reason else False)

  face_landmarks = result.face_landmarks[0]
  h, w, _ = rgb.shape
  outline = landmarks_to_outline(face_landmarks, w, h)
  if outline is None:
    return (False, [], "外轮廓构建失败" if return_reason else False)

  outside_indices = compute_outside_indices(face_landmarks, outline, w, h)
  is_frontal = len(outside_indices) <= threshold
  if return_reason:
    return is_frontal, outside_indices, "正常"
  return is_frontal, outside_indices


if __name__ == "__main__":
  image_path = DEFAULT_IMAGE_PATH
  threshold = DEFAULT_THRESHOLD
  frontal, outside, reason = check_frontal_face(
      image_path, threshold, return_reason=True)
  print(f"是否为正面: {frontal}")
  print(f"轮廓外点位 ({len(outside)}): {outside}")
  if reason != "正常":
    print(f"提示: {reason}")
