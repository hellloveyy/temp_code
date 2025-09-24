"""二维码覆盖工具: 依据检测到的方块坐标将二维码贴到原图指定区域。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Tuple, Union

import cv2
import numpy as np

ImageInput = Union[str, Path, np.ndarray]
Point = Tuple[int, int]


@dataclass(frozen=True)
class OverlayResult:
    """记录覆盖后的图像以及二维码在原图中的实际位置。"""

    image: np.ndarray
    top_left: Point
    width: int
    height: int


def _load_image(image: ImageInput) -> np.ndarray:
    if isinstance(image, np.ndarray):
        return image.copy()
    path = Path(image)
    data = cv2.imread(str(path))
    if data is None:
        raise FileNotFoundError(f"无法加载图片: {path}")
    return data


def _get_point(container: Union[Mapping[str, Point], object], name: str) -> Point:
    if isinstance(container, Mapping):
        value = container.get(name)
    else:
        value = getattr(container, name, None)
    if value is None:
        raise KeyError(f"坐标中缺少 {name} 点")
    x, y = value
    return int(x), int(y)


def _compute_target_size(
    qr_image: np.ndarray,
    top_left: Point,
    top_right: Point,
    *,
    min_width: int = 5,
    padding: int = 4,
) -> Tuple[int, int]:
    width_vector = np.array(top_right, dtype=float) - np.array(top_left, dtype=float)
    width = int(round(np.linalg.norm(width_vector)))
    width = max(width, min_width)
    target_width = width + padding
    scale = target_width / qr_image.shape[1]
    target_height = max(1, int(round(qr_image.shape[0] * scale)))
    return target_width, target_height


def cover_region_with_qr(
    *,
    qr_image: ImageInput,
    background_image: ImageInput,
    coordinates: Union[Mapping[str, Point], object],
    padding: int = 4,
    min_width: int = 5,
) -> OverlayResult:
    """将二维码按指定坐标覆盖到原图上。

    参数:
        qr_image: 二维码图片路径或 ndarray。
        background_image: 原图路径或 ndarray。
        coordinates: 包含 top_left、top_right 等键/属性的对象。
        padding: 在计算宽度时额外增加的像素, 避免白边。
        min_width: 若检测宽度过小, 使用该最小宽度保障贴图效果。

    返回:
        OverlayResult, 包含覆盖后的图像及实际覆盖区域信息。
    """

    base = _load_image(background_image)
    qr = _load_image(qr_image)

    top_left = _get_point(coordinates, "top_left")
    top_right = _get_point(coordinates, "top_right")

    target_width, target_height = _compute_target_size(
        qr, top_left, top_right, min_width=min_width, padding=padding
    )

    interpolation = cv2.INTER_AREA if target_width < qr.shape[1] else cv2.INTER_CUBIC
    resized_qr = cv2.resize(qr, (target_width, target_height), interpolation=interpolation)

    x_start, y_start = top_left
    x0 = max(0, int(x_start))
    y0 = max(0, int(y_start))
    x1 = min(base.shape[1], x_start + resized_qr.shape[1])
    y1 = min(base.shape[0], y_start + resized_qr.shape[0])

    if x0 >= x1 or y0 >= y1:
        raise ValueError("覆盖区域无效, 请检查坐标是否超出原图范围")

    qr_x0 = x0 - x_start
    qr_y0 = y0 - y_start
    qr_x1 = qr_x0 + (x1 - x0)
    qr_y1 = qr_y0 + (y1 - y0)

    base_copy = base.copy()
    base_copy[y0:y1, x0:x1] = resized_qr[qr_y0:qr_y1, qr_x0:qr_x1]

    return OverlayResult(
        image=base_copy,
        top_left=(x0, y0),
        width=x1 - x0,
        height=y1 - y0,
    )


__all__ = ["cover_region_with_qr", "OverlayResult"]
