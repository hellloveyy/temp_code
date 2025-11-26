import os
from typing import Optional, Tuple

import cv2
import numpy as np
import mediapipe as mp


def extract_face_high_accuracy(
    image_path: str,
    output_size: Tuple[int, int] = (1600, 1600),
    padding_percent: float = 0.2,
    top_extra_percent: float = 0.1,
    detection_confidence: float = 0.7,
) -> Optional[np.ndarray]:
    """
    使用 MediaPipe Face Detection 裁剪并放大人脸，避免依赖 pkg_resources。

    Args:
        image_path: 输入图片路径。
        output_size: 裁剪后放大的尺寸。
        padding_percent: 相对于检测到的人脸框（四周）增加的基础边距比例。
        top_extra_percent: 在基础边距之外，额外增加的上边距比例，保证额头/发际线被包含。
        detection_confidence: 人脸检测的置信度阈值。

    Returns:
        放大后的 BGR 图像，若检测失败则返回 None。
    """
    if not os.path.exists(image_path):
        print(f"图片不存在: {image_path}")
        return None

    image_bgr = cv2.imread(image_path)
    if image_bgr is None:
        print(f"无法读取图片: {image_path}")
        return None

    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    with mp.solutions.face_detection.FaceDetection(
        model_selection=1, min_detection_confidence=detection_confidence
    ) as detector:
        results = detector.process(image_rgb)

    if not results.detections:
        print("未检测到人脸")
        return None

    detection = results.detections[0]
    bbox = detection.location_data.relative_bounding_box

    img_h, img_w, _ = image_bgr.shape
    left = max(int(bbox.xmin * img_w), 0)
    top = max(int(bbox.ymin * img_h), 0)
    width = int(bbox.width * img_w)
    height = int(bbox.height * img_h)
    right = min(left + width, img_w)
    bottom = min(top + height, img_h)

    pad_h = int((bottom - top) * padding_percent)
    pad_w = int((right - left) * padding_percent)
    pad_top = int((bottom - top) * (padding_percent + top_extra_percent))

    new_top = max(top - pad_top, 0)
    new_bottom = min(bottom + pad_h, img_h)
    new_left = max(left - pad_w, 0)
    new_right = min(right + pad_w, img_w)

    face_image = image_bgr[new_top:new_bottom, new_left:new_right]
    if face_image.size == 0:
        print("裁剪结果为空")
        return None

    enlarged_face = cv2.resize(face_image, output_size, interpolation=cv2.INTER_CUBIC)
    return enlarged_face


if __name__ == "__main__":
    source_path = "shuziren/用户1.jpg"
    target_path = "shuziren/用户1_upscale.jpg"

    result = extract_face_high_accuracy(source_path)
    if result is not None:
        cv2.imwrite(target_path, result)
        print(f"已保存放大人脸: {target_path}")
