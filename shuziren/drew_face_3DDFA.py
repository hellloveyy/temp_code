#!/usr/bin/env python3
"""薄包装脚本：调用 3DDFA-V3 对用户1的正面/侧面照片做重建，并在侧脸点位异常时自动换检测器重跑.

前置准备（必须）：
- 准备好 3DDFA-V3 仓库及权重（https://github.com/wang-zidu/3DDFA-V3，权重见 assets/README）。
- 使用已安装 torch 的 Python（建议 3.10/3.11 + CPU 版 torch>=1.12）。

运行示例：
/Users/lizhihua/.venvs/py312/bin/python \"shuziren/drew_face_3DDFA.py\" \\                                
 --repo /Users/lizhihua/Downloads/temp_code/3DDFA-V3 \
  --python-bin /Users/lizhihua/.venvs/py312/bin/python \
  --device cpu
脚本会：
1) 将 shuziren/用户1.jpg 与 shuziren/用户1-2.jpg 复制到 3DDFA 输入目录；
2) 调用 3DDFA-V3 的 demo.py 生成可视化及 .obj；
3) 将关键结果整理到 shuziren/output/3ddfa_v3 下：
   - 用户1_3ddfa_landmarks.png        （正面点位可视化）
   - 用户1-2_3ddfa_landmarks.png      （侧面点位可视化）
   - 用户1_3d_face.obj                （提取纹理的 3D 面部模型）
   - 用户1.npy / 用户1-2.npy          （原始点位/分割等 numpy 数据）
4) 如果检测到侧脸点位分布异常，会自动用备用检测器（默认 mtcnn）重跑一次，仅替换侧脸结果。
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
from PIL import Image


def parse_args() -> argparse.Namespace:
  repo_default = Path(__file__).resolve().parent / "3DDFA-V3"
  workdir = Path(__file__).resolve().parent
  parser = argparse.ArgumentParser(description="Run 3DDFA-V3 on 用户1正面/侧面照片")
  parser.add_argument("--repo", type=Path, default=repo_default, help="3DDFA-V3 仓库路径（包含 demo.py 与 assets/）")
  parser.add_argument("--python-bin", default=sys.executable, help="已安装 torch 和 3DDFA-V3 依赖的 Python 解释器")
  parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="传给 3DDFA 的 device 参数")
  parser.add_argument("--backbone", default="resnet50", choices=["resnet50", "mbnetv3"], help="重建 backbone")
  parser.add_argument("--detector", default="retinaface", choices=["retinaface", "mtcnn"], help="正向运行使用的检测器（推荐 retinaface）")
  parser.add_argument("--profile-fallback-detector", default="mtcnn", choices=["retinaface", "mtcnn"], help="侧脸质量差时的备用检测器")
  parser.add_argument("--profile-quality-threshold", type=float, default=0.35, help="侧脸点位质量分低于该值时触发备用检测")
  parser.add_argument("--disable-profile-retry", action="store_true", help="禁用侧脸重跑逻辑")
  parser.add_argument("--front-image", type=Path, default=workdir / "用户1.jpg", help="正面照片路径")
  parser.add_argument("--profile-image", type=Path, default=workdir / "用户1-2.jpg", help="侧脸照片路径")
  parser.add_argument("--output-dir", type=Path, default=workdir / "output" / "3ddfa_v3", help="结果输出根目录")
  return parser.parse_args()


def assert_repo_ready(repo_dir: Path) -> None:
  needed = [
      "demo.py",
      "assets/face_model.npy",
      "assets/net_recon.pth",
      "assets/large_base_net.pth",
      "assets/retinaface_resnet50_2020-07-20_old_torch.pth",
      "assets/similarity_Lm3D_all.mat",
  ]
  missing: List[str] = [item for item in needed if not (repo_dir / item).exists()]
  if missing:
    msg = [
        f"3DDFA-V3 依赖缺失：{', '.join(missing)}",
        "请先按官方 README 下载模型（https://huggingface.co/datasets/Zidu-Wang/3DDFA-V3/tree/main/assets）",
        f"当前 repo 路径：{repo_dir}",
    ]
    raise SystemExit("\n".join(msg))


def copy_inputs(front: Path, profile: Path, dest_dir: Path) -> Dict[str, Path]:
  dest_dir.mkdir(parents=True, exist_ok=True)
  mapping: Dict[str, Path] = {}
  for src in (front, profile):
    if not src.exists():
      raise SystemExit(f"找不到输入图片：{src}")
    target = dest_dir / src.name
    shutil.copy2(src, target)
    mapping[src.stem] = target
  return mapping


def run_3ddfa(
    repo_dir: Path,
    python_bin: str,
    input_dir: Path,
    save_dir: Path,
    device: str,
    backbone: str,
    detector: str,
) -> None:
  save_dir.mkdir(parents=True, exist_ok=True)
  cmd = [
      python_bin,
      "demo.py",
      "--inputpath",
      str(input_dir),
      "--savepath",
      str(save_dir),
      "--device",
      device,
      "--iscrop",
      "1",
      "--detector",
      detector,
      "--ldm68",
      "1",
      "--ldm106",
      "1",
      "--ldm106_2d",
      "1",
      "--ldm134",
      "1",
      "--seg_visible",
      "1",
      "--seg",
      "1",
      "--useTex",
      "1",
      "--extractTex",
      "1",
      "--backbone",
      backbone,
  ]
  print("运行命令：", " ".join(cmd))
  subprocess.run(cmd, cwd=repo_dir, check=True)


def load_landmarks(npy_path: Path) -> Optional[np.ndarray]:
  if not npy_path.exists():
    return None
  data = np.load(npy_path, allow_pickle=True).item()
  for key in ("ldm106_2d", "ldm106", "ldm134", "ldm68"):
    if key in data:
      return np.asarray(data[key])
  return None


def landmark_quality(npy_path: Path, image_path: Path) -> float:
  """返回 0~1 之间的粗略质量分，越高越好."""
  lm = load_landmarks(npy_path)
  if lm is None:
    return 0.0

  with Image.open(image_path) as img:
    width, height = img.size
  xs, ys = lm[:, 0], lm[:, 1]
  inside_ratio = ((xs >= 0) & (xs <= width - 1) & (ys >= 0) & (ys <= height - 1)).mean()

  span_x = float(xs.max() - xs.min())
  span_y = float(ys.max() - ys.min())
  if span_x <= 1 or span_y <= 1:
    return 0.0

  area_ratio = (span_x * span_y) / float(width * height)
  coverage_score = max(0.0, min(1.0, (area_ratio - 0.02) / 0.35))
  if area_ratio > 0.65:
    coverage_score *= 0.3

  aspect_ratio = span_x / span_y
  aspect_penalty = 1.0 if 0.45 <= aspect_ratio <= 2.5 else 0.5

  return round(float(inside_ratio * coverage_score * aspect_penalty), 3)


def maybe_retry_profile(
    args: argparse.Namespace,
    staging_dir: Path,
    raw_output: Path,
    profile_stem: str,
) -> Path:
  """当侧脸点位明显异常时，用备用检测器重跑一次，返回应该采纳的结果目录."""
  profile_npy = raw_output / profile_stem / f"{profile_stem}.npy"
  base_score = landmark_quality(profile_npy, args.profile_image)
  print(f"侧脸初次质量分：{base_score:.3f}")

  if args.disable_profile_retry or base_score >= args.profile_quality_threshold:
    return raw_output

  retry_root = raw_output.parent / "raw_results_profile_retry"
  print(
      f"⚠️ 侧脸质量低于阈值 {args.profile_quality_threshold:.2f}，"
      f"使用 {args.profile_fallback_detector} 重跑…"
  )
  try:
    run_3ddfa(
        repo_dir=args.repo,
        python_bin=args.python_bin,
        input_dir=staging_dir,
        save_dir=retry_root,
        device=args.device,
        backbone=args.backbone,
        detector=args.profile_fallback_detector,
    )
  except subprocess.CalledProcessError as exc:
    print(f"⚠️ 备用检测运行失败，保留初次结果：{exc}")
    return raw_output

  retry_npy = retry_root / profile_stem / f"{profile_stem}.npy"
  retry_score = landmark_quality(retry_npy, args.profile_image)
  print(f"备用检测质量分：{retry_score:.3f}")
  if retry_score > base_score:
    print("✔ 备用检测更好，采用重跑结果")
    return retry_root

  print("⚠️ 备用检测未提升质量，继续使用初次结果")
  return raw_output


def harvest_results(raw_root: Path, final_root: Path, front_stem: str, profile_stem: str, profile_root: Optional[Path] = None) -> None:
  final_root.mkdir(parents=True, exist_ok=True)
  tasks = [
      (front_stem, f"{front_stem}_3ddfa_landmarks.png", raw_root),
      (profile_stem, f"{profile_stem}_3ddfa_landmarks.png", profile_root or raw_root),
  ]

  for stem, renamed, root in tasks:
    png_src = root / stem / f"{stem}.png"
    npy_src = root / stem / f"{stem}.npy"
    if png_src.exists():
      shutil.copy2(png_src, final_root / renamed)
      print(f"✔ 已生成点位图：{final_root / renamed}")
    else:
      print(f"⚠ 未找到可视化 PNG：{png_src}")
    if npy_src.exists():
      shutil.copy2(npy_src, final_root / f"{stem}.npy")
      print(f"✔ 已复制 numpy 结果：{final_root / (stem + '.npy')}")
    else:
      print(f"⚠ 未找到 numpy 结果：{npy_src}")

  obj_src = raw_root / front_stem / f"{front_stem}_extractTex.obj"
  if obj_src.exists():
    target_obj = final_root / f"{front_stem}_3d_face.obj"
    shutil.copy2(obj_src, target_obj)
    print(f"✔ 已生成 3D 模型：{target_obj}")
  else:
    print(f"⚠ 未找到 3D 模型文件：{obj_src}")


def main() -> None:
  args = parse_args()
  assert_repo_ready(args.repo)

  staging_dir = args.output_dir / "inputs"
  raw_output = args.output_dir / "raw_results"
  copy_inputs(args.front_image, args.profile_image, staging_dir)

  run_3ddfa(
      repo_dir=args.repo,
      python_bin=args.python_bin,
      input_dir=staging_dir,
      save_dir=raw_output,
      device=args.device,
      backbone=args.backbone,
      detector=args.detector,
  )

  profile_root = maybe_retry_profile(args, staging_dir, raw_output, Path(args.profile_image).stem)

  harvest_results(
      raw_root=raw_output,
      final_root=args.output_dir,
      front_stem=Path(args.front_image).stem,
      profile_stem=Path(args.profile_image).stem,
      profile_root=profile_root,
  )
  print("处理完成，结果位于：", args.output_dir)


if __name__ == "__main__":
  main()
