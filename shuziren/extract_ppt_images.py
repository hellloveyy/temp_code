import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


EMU_PER_INCH = 914400


def emu_to_inches(value: int) -> float:
    """Convert English Metric Units (EMU) used by PowerPoint to inches."""
    return round(value / EMU_PER_INCH, 3)


def collect_images(pptx_path: Path):
    """Yield a dictionary describing each picture shape in the deck."""
    presentation = Presentation(pptx_path)

    for slide_index, slide in enumerate(presentation.slides, start=1):
        for shape_index, shape in enumerate(slide.shapes, start=1):
            if getattr(shape, "shape_type", None) != MSO_SHAPE_TYPE.PICTURE:
                continue

            image = shape.image
            yield {
                "slide": slide_index,
                "shape_index": shape_index,
                "filename": image.filename,
                "content_type": image.content_type,
                "width_in": emu_to_inches(shape.width),
                "height_in": emu_to_inches(shape.height),
                "left_in": emu_to_inches(shape.left),
                "top_in": emu_to_inches(shape.top),
                "blob": image.blob,
            }


def save_images(image_entries, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)

    saved_entries = []
    for counter, entry in enumerate(image_entries, start=1):
        blob = entry.pop("blob")
        original_name = entry["filename"] or f"image_{counter}"
        suffix = Path(original_name).suffix or ".bin"
        candidate_name = f"slide{entry['slide']:02d}_img{counter:03d}{suffix}"
        target_path = output_dir / candidate_name
        with target_path.open("wb") as handle:
            handle.write(blob)
        saved_entries.append({**entry, "saved_path": str(target_path)})
    return saved_entries


def main():
    parser = argparse.ArgumentParser(
        description="Extract picture elements from a PPTX deck."
    )
    parser.add_argument("pptx", type=Path, help="Path to the .pptx file.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Directory to save extracted images. If omitted only prints metadata.",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        help="Optional path to dump metadata as JSON.",
    )
    args = parser.parse_args()

    images = list(collect_images(args.pptx))

    if args.output:
        images = save_images(images, args.output)
    else:
        for entry in images:
            entry.pop("blob", None)

    if args.json:
        with args.json.open("w", encoding="utf-8") as fp:
            json.dump(images, fp, ensure_ascii=False, indent=2)

    for entry in images:
        print(json.dumps(entry, ensure_ascii=False))


if __name__ == "__main__":
    main()
