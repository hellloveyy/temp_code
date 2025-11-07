import json
from pathlib import Path
from typing import Dict, Generator, Iterable, List

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

# PowerPoint stores coordinates and lengths in English Metric Units (EMU).
EMU_PER_INCH = 914400

# 固定要解析的 PPTX 路径和输出位置
BASE_DIR = Path(__file__).resolve().parent
PPTX_PATH = BASE_DIR / "上瘾红0818-2.pptx"
OUTPUT_DIR = BASE_DIR.parent / "output" / "ppt_images"
JSON_PATH = OUTPUT_DIR / "metadata.json"


def emu_to_inches(emu_value: int) -> float:
    """Convert EMU values to inches rounded to three decimals."""
    return round(emu_value / EMU_PER_INCH, 3)


def iter_picture_shapes(pptx_path: Path) -> Generator[Dict, None, None]:
    """Yield metadata for every picture shape found in a PPTX deck."""
    presentation = Presentation(str(pptx_path))

    for slide_idx, slide in enumerate(presentation.slides, start=1):
        for shape_idx, shape in enumerate(slide.shapes, start=1):
            if getattr(shape, "shape_type", None) != MSO_SHAPE_TYPE.PICTURE:
                continue

            image = shape.image
            yield {
                "slide": slide_idx,
                "shape_index": shape_idx,
                "filename": image.filename,
                "content_type": image.content_type,
                "width_in": emu_to_inches(shape.width),
                "height_in": emu_to_inches(shape.height),
                "left_in": emu_to_inches(shape.left),
                "top_in": emu_to_inches(shape.top),
                "blob": image.blob,
            }


def export_images(
    entries: Iterable[Dict], output_dir: Path
) -> Iterable[Dict]:
    """Persist image blobs to disk and return updated metadata without blobs."""
    output_dir.mkdir(parents=True, exist_ok=True)

    for counter, entry in enumerate(entries, start=1):
        blob = entry.get("blob")
        original_name = entry.get("filename") or f"image_{counter}"
        suffix = Path(original_name).suffix or ".bin"

        target_name = f"slide{entry['slide']:02d}_img{counter:03d}{suffix}"
        target_path = output_dir / target_name

        with target_path.open("wb") as handle:
            handle.write(blob)

        sanitized = {k: v for k, v in entry.items() if k != "blob"}
        sanitized["saved_path"] = str(target_path)
        yield sanitized


def strip_blob(entries: Iterable[Dict]) -> Iterable[Dict]:
    """Remove raw image blobs from metadata before printing."""
    for entry in entries:
        sanitized = {k: v for k, v in entry.items() if k != "blob"}
        yield sanitized


def extract_images() -> List[Dict]:
    if not PPTX_PATH.exists():
        raise FileNotFoundError(f"PPTX 文件不存在：{PPTX_PATH}")

    image_entries = list(iter_picture_shapes(PPTX_PATH))
    metadata = list(export_images(image_entries, OUTPUT_DIR))

    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with JSON_PATH.open("w", encoding="utf-8") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2)

    return metadata


if __name__ == "__main__":
    results = extract_images()
    for item in results:
        print(json.dumps(item, ensure_ascii=False))
