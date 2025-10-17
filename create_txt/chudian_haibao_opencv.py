"""海报方块检测工具；支持二维码或纯色标记的定位并提供命令行验证。"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple, Union

import cv2
import numpy as np

DEFAULT_IMAGE = "create_txt/海报外宣/xc_3633_0_1760588418.jpeg"
ImageInput = Union[str, Path, np.ndarray]


@dataclass
class Square:
    """存储检测到的单个方块的关键顶点信息。"""

    top_left: Tuple[int, int]
    top_right: Tuple[int, int]
    bottom_right: Tuple[int, int]
    bottom_left: Tuple[int, int]
    contour_area: float

    @property
    def width(self) -> int:
        return self.top_right[0] - self.top_left[0]

    @property
    def height(self) -> int:
        return self.bottom_left[1] - self.top_left[1]

    @property
    def center(self) -> Tuple[int, int]:
        return (
            self.top_left[0] + self.width // 2,
            self.top_left[1] + self.height // 2,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="检测海报中的正方形标记 (支持二维码或纯色块) 并输出最靠左下方块坐标"
    )
    parser.add_argument(
        "--image",
        type=Path,
        default=Path(DEFAULT_IMAGE),
        help="海报图片路径",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=200,
        help="灰度二值化阈值 (0-255)",
    )
    parser.add_argument(
        "--invert",
        action="store_true",
        help="翻转二值图 (标记为深色时使用)",
    )
    parser.add_argument(
        "--blur-kernel",
        type=int,
        default=3,
        help="高斯模糊核大小 (奇数)",
    )
    parser.add_argument(
        "--min-area",
        type=float,
        default=200.0,
        help="忽略面积小于该值的轮廓",
    )
    parser.add_argument(
        "--square-tolerance",
        type=float,
        default=0.1,
        help="宽高差的最大相对值, 超过则视为非方形",
    )
    parser.add_argument(
        "--save-overlay",
        type=Path,
        help="保存带标注的图片以人工校验",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="在窗口中展示标注结果",
    )
    parser.add_argument(
        "--window-scale",
        type=float,
        default=1.0,
        help="展示窗口的缩放系数 (大图建议 <1)",
    )
    return parser.parse_args()


def load_image(image: ImageInput) -> np.ndarray:
    if isinstance(image, np.ndarray):
        return image
    path = Path(image)
    data = cv2.imread(str(path))
    if data is None:
        raise FileNotFoundError(f"无法加载图片: {path}")
    return data


def preprocess(image: np.ndarray, threshold: int, invert: bool, blur_kernel: int) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    if blur_kernel % 2 == 0:
        blur_kernel += 1
    if blur_kernel > 1:
        gray = cv2.GaussianBlur(gray, (blur_kernel, blur_kernel), 0)

    _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    if invert:
        binary = 255 - binary
    return binary


def find_square_contours(
    binary: np.ndarray,
    min_area: float,
    square_tolerance: float,
) -> List[Square]:
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    squares: List[Square] = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue

        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) != 4:
            continue

        x, y, w, h = cv2.boundingRect(approx)
        max_side = max(w, h)
        if max_side == 0:
            continue
        squareness = abs(w - h) / max_side
        if squareness > square_tolerance:
            continue

        square = Square(
            top_left=(x, y),
            top_right=(x + w, y),
            bottom_right=(x + w, y + h),
            bottom_left=(x, y + h),
            contour_area=area,
        )
        squares.append(square)

    squares.sort(key=lambda s: s.center)
    return squares


def _order_points(points: np.ndarray) -> np.ndarray:
    """按 top-left, top-right, bottom-right, bottom-left 的顺序返回四个顶点。"""

    pts = np.asarray(points, dtype=float).reshape(-1, 2)
    if pts.shape[0] < 4:
        raise ValueError("检测点数量不足以组成方形")

    summed = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).ravel()

    ordered = np.empty((4, 2), dtype=int)
    ordered[0] = np.round(pts[np.argmin(summed)]).astype(int)  # top-left
    ordered[2] = np.round(pts[np.argmax(summed)]).astype(int)  # bottom-right
    ordered[1] = np.round(pts[np.argmin(diff)]).astype(int)  # top-right
    ordered[3] = np.round(pts[np.argmax(diff)]).astype(int)  # bottom-left
    return ordered


def detect_qr_squares(image: np.ndarray) -> List[Square]:
    """尝试通过 OpenCV 的二维码检测器定位正方形二维码。"""

    detector = cv2.QRCodeDetector()
    squares: List[Square] = []

    # detectMulti 可在较新版本中一次性获取多个二维码
    detect_multi = getattr(detector, "detectMulti", None)
    if callable(detect_multi):
        try:
            has_qr, points = detect_multi(image)
        except TypeError:
            # 部分 OpenCV 版本 detectMulti 签名不同，忽略异常并退回单个检测
            has_qr = False
            points = None
        if has_qr and points is not None:
            for quad in np.asarray(points):
                ordered = _order_points(quad)
                area = float(abs(cv2.contourArea(ordered.astype(np.float32))))
                squares.append(
                    Square(
                        top_left=tuple(ordered[0]),
                        top_right=tuple(ordered[1]),
                        bottom_right=tuple(ordered[2]),
                        bottom_left=tuple(ordered[3]),
                        contour_area=area,
                    )
                )

    if squares:
        return squares

    has_qr, points = detector.detect(image)
    if not has_qr or points is None:
        return []

    ordered = _order_points(points)
    area = float(abs(cv2.contourArea(ordered.astype(np.float32))))
    square = Square(
        top_left=tuple(ordered[0]),
        top_right=tuple(ordered[1]),
        bottom_right=tuple(ordered[2]),
        bottom_left=tuple(ordered[3]),
        contour_area=area,
    )
    return [square]


def select_bottom_left_square(squares: Iterable[Square]) -> Square:
    return max(
        squares,
        key=lambda s: (s.bottom_left[1], -s.bottom_left[0], s.contour_area),
    )


def annotate(image: np.ndarray, squares: Iterable[Square]) -> np.ndarray:
    annotated = image.copy()
    for idx, square in enumerate(squares, start=1):
        color = (0, 0, 255)
        cv2.rectangle(annotated, square.top_left, square.bottom_right, color, 2)
        cv2.circle(annotated, square.top_left, 6, (0, 255, 0), -1)

        label = f"#{idx} {square.top_left}"
        cv2.putText(
            annotated,
            label,
            (square.top_left[0] + 5, square.top_left[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
            cv2.LINE_AA,
        )
    return annotated


def maybe_show(image: np.ndarray, scale: float) -> None:
    if scale != 1.0:
        image = cv2.resize(
            image,
            (int(image.shape[1] * scale), int(image.shape[0] * scale)),
            interpolation=cv2.INTER_AREA,
        )
    cv2.imshow("Detected Squares", image)
    print("关闭窗口前请按任意键...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def detect_bottom_left_square(
    image: ImageInput,
    *,
    threshold: int = 200,
    invert: bool = False,
    blur_kernel: int = 3,
    min_area: float = 200.0,
    square_tolerance: float = 0.1,
) -> Optional[Square]:
    """对外公开的方法: 输入图片或路径, 返回最靠左下方块坐标。

    优先尝试二维码检测, 未命中时退回轮廓法。
    """

    source = load_image(image)
    qr_squares = detect_qr_squares(source)
    if qr_squares:
        return select_bottom_left_square(qr_squares)

    binary = preprocess(source, threshold, invert, blur_kernel)
    squares = find_square_contours(binary, min_area, square_tolerance)
    if not squares:
        return None
    return select_bottom_left_square(squares)


def cli_main() -> None:
    args = parse_args()

    try:
        source = load_image(args.image)
    except FileNotFoundError as error:
        print(error)
        return

    print(f"已加载图片: {args.image}")
    print(f"图片尺寸: {source.shape[1]}x{source.shape[0]}")

    qr_squares = detect_qr_squares(source)

    if qr_squares:
        squares = qr_squares
    else:
        binary = preprocess(source, args.threshold, args.invert, args.blur_kernel)
        squares = find_square_contours(binary, args.min_area, args.square_tolerance)
    if not squares:
        print("未检测到正方形标记, 请确认二维码是否清晰或调整阈值/容差.")
        return

    target = select_bottom_left_square(squares)
    print(
        "左下角目标方块: "
        f"top_left={target.top_left}, top_right={target.top_right}, "
        f"bottom_right={target.bottom_right}, bottom_left={target.bottom_left}, "
        f"area={target.contour_area:.1f}"
    )

    annotated = annotate(source, [target])

    if args.save_overlay:
        args.save_overlay.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(args.save_overlay), annotated)
        print(f"已保存标注图片: {args.save_overlay}")

    # if args.show:
    maybe_show(annotated, args.window_scale)


if __name__ == "__main__":
    cli_main()
