#!/usr/bin/env python3
"""Run Gemini 3.5 Flash with the three-ting-five-eye aesthetic prompt.

Usage:
    export GEMINI_API_KEY="your-api-key"
    python shuziren/run_gemini35_flash_three_ting_five_eye.py --single
"""

from __future__ import annotations

import argparse
import mimetypes
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_美学_艾莉薇.md"
DEFAULT_OUTPUT_PATH = BASE_DIR / "gemini35_flash_three_ting_five_eye_result.md"
DEFAULT_BATCH_OUTPUT_DIR = BASE_DIR / "gemini35_flash_three_ting_five_eye_batch_results"

GEMINI_MODEL = "gemini-3.5-flash"
DEFAULT_THINKING_LEVEL = "medium"
USD_TO_CNY = 6.80

DEFAULT_FRONT_IMAGE_PATH = BASE_DIR / "20260508-115311.jpeg"
DEFAULT_SIDE_IMAGE_PATH = BASE_DIR / "20260508-115316.jpeg"


@dataclass(frozen=True)
class PersonCase:
    name: str
    front_image: Path
    side_image: Path


@dataclass(frozen=True)
class BatchCase:
    person_name: str
    style: str
    front_image: Path
    side_image: Path


@dataclass(frozen=True)
class BatchResult:
    index: int
    case: BatchCase
    output_path: Path
    usage: Any = None
    error: str | None = None
    elapsed_seconds: float = 0.0


STYLE_CASES = ["清晰利落型", "柔和圆润型", "无"]
PERSON_CASES = [
    PersonCase(
        name="文书",
        front_image=BASE_DIR / "正.jpg",
        side_image=BASE_DIR / "侧.jpg",
    ),
    PersonCase(
        name="卡西",
        front_image=BASE_DIR / "20260508-115311.jpeg",
        side_image=BASE_DIR / "20260508-115316.jpeg",
    ),
    PersonCase(
        name="千鹤",
        front_image=BASE_DIR / "20260508-115321.jpeg",
        side_image=BASE_DIR / "20260508-115326.jpeg",
    ),
]
BATCH_CASES = [
    BatchCase(
        person_name=person.name,
        style=style,
        front_image=person.front_image,
        side_image=person.side_image,
    )
    for style in STYLE_CASES
    for person in PERSON_CASES
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="读取三庭五眼美学提示词，并调用 Gemini 3.5 Flash 生成分析报告。"
    )
    parser.add_argument(
        "--prompt",
        type=Path,
        default=DEFAULT_PROMPT_PATH,
        help=f"提示词 Markdown 路径，默认：{DEFAULT_PROMPT_PATH}",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"报告保存路径，默认：{DEFAULT_OUTPUT_PATH}",
    )
    parser.add_argument(
        "--model",
        default=GEMINI_MODEL,
        help=f"Gemini 模型名称，默认：{GEMINI_MODEL}",
    )
    parser.add_argument(
        "--front-image",
        "--front-url",
        dest="front_image",
        type=Path,
        default=DEFAULT_FRONT_IMAGE_PATH,
        help=f"正面照片本地路径，默认：{DEFAULT_FRONT_IMAGE_PATH}。",
    )
    parser.add_argument(
        "--side-image",
        "--side-url",
        dest="side_image",
        type=Path,
        default=DEFAULT_SIDE_IMAGE_PATH,
        help=f"侧面照片本地路径，默认：{DEFAULT_SIDE_IMAGE_PATH}。",
    )
    parser.add_argument(
        "--max-output-tokens",
        type=int,
        default=8192,
        help="最大输出 token 数，默认：8192。",
    )
    parser.add_argument(
        "--thinking-level",
        choices=["low", "medium", "high"],
        default=DEFAULT_THINKING_LEVEL,
        help="Gemini 3.5 Flash 思考等级，默认：medium。",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--batch",
        action="store_true",
        help="并发运行内置 BATCH_CASES 的 9 个组合；这是默认行为。",
    )
    mode_group.add_argument(
        "--single",
        action="store_true",
        help="只运行一次，使用 --front-image/--side-image 指定的照片。",
    )
    parser.add_argument(
        "--batch-output-dir",
        type=Path,
        default=DEFAULT_BATCH_OUTPUT_DIR,
        help=f"批量结果输出目录，默认：{DEFAULT_BATCH_OUTPUT_DIR}",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=len(BATCH_CASES),
        help=f"批量并发数，默认：{len(BATCH_CASES)}。",
    )
    return parser.parse_args()


def should_run_batch(args: argparse.Namespace) -> bool:
    return not args.single


def read_prompt(prompt_path: Path) -> str:
    if not prompt_path.exists():
        raise FileNotFoundError(f"提示词文件不存在：{prompt_path}")
    return prompt_path.read_text(encoding="utf-8").strip()


def resolve_image_path(image_path: Path) -> Path:
    if image_path.is_absolute():
        candidates = [image_path]
    else:
        candidates = [Path.cwd() / image_path, BASE_DIR / image_path]

    for candidate in candidates:
        if candidate.exists():
            return candidate

    attempted = "、".join(str(candidate) for candidate in candidates)
    raise FileNotFoundError(f"图片文件不存在：{image_path}；已尝试：{attempted}")


def image_mime_type(image_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if mime_type:
        return mime_type

    extension = image_path.suffix.lstrip(".").lower()
    if extension:
        return f"image/{extension}"

    raise ValueError(f"图片文件缺少扩展名：{image_path}")


def image_path_to_part(image_path: Path, types_module: Any) -> Any:
    resolved_path = resolve_image_path(image_path)
    return types_module.Part.from_bytes(
        data=resolved_path.read_bytes(),
        mime_type=image_mime_type(resolved_path),
    )


def prepare_prompt_for_request(prompt_text: str) -> str:
    lines = []
    for line in prompt_text.splitlines():
        stripped = line.strip()
        if stripped == "- 用户照片：":
            continue
        if "{front}" in line or "{side}" in line:
            continue
        lines.append(line)

    return "\n".join(lines).strip()


def apply_preferred_style(prompt_text: str, style: str) -> str:
    lines = prompt_text.splitlines()
    output: list[str] = []
    replaced = False
    index = 0

    while index < len(lines):
        line = lines[index]
        output.append(line)

        if line.strip() == "- 喜欢风格：":
            output.append(f"    + {style}")
            replaced = True
            index += 1
            while index < len(lines):
                next_line = lines[index]
                if next_line.strip().startswith("+ "):
                    index += 1
                    continue
                break
            continue

        index += 1

    if not replaced:
        output.extend(["- 喜欢风格：", f"    + {style}"])

    return "\n".join(output).strip()


def batch_output_path(output_dir: Path, case: BatchCase, index: int) -> Path:
    return output_dir / f"{index:02d}_{case.person_name}_{case.style}.md"


def build_contents(
    *,
    front_image_part: Any,
    side_image_part: Any,
    types_module: Any,
) -> list[Any]:
    return [
        types_module.Content(
            role="user",
            parts=[
                types_module.Part.from_text(
                    text=(
                        "请根据以下两张图片完成美学分析："
                        "第一张是正面照片，第二张是侧面照片。"
                    )
                ),
                front_image_part,
                side_image_part,
            ],
        )
    ]


def build_config(
    *,
    prompt_text: str,
    max_output_tokens: int,
    thinking_level: str,
    include_thoughts: bool,
    types_module: Any,
) -> Any:
    return types_module.GenerateContentConfig(
        max_output_tokens=max_output_tokens,
        system_instruction=types_module.Content(
            role="system",
            parts=[types_module.Part.from_text(text=prompt_text)],
        ),
        thinking_config=types_module.ThinkingConfig(
            thinking_level=thinking_level,
            include_thoughts=include_thoughts,
        ),
    )


def build_client() -> tuple[Any, Any]:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise EnvironmentError("未设置环境变量 GEMINI_API_KEY 或 GOOGLE_API_KEY")

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise ImportError("缺少 google-genai 依赖，请先运行：pip install google-genai") from exc

    return genai.Client(api_key=api_key), types


def iter_response_text_parts(response: Any) -> list[tuple[bool, str]]:
    items: list[tuple[bool, str]] = []
    candidates = getattr(response, "candidates", None) or []

    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            text = getattr(part, "text", None)
            if not text:
                continue
            items.append((bool(getattr(part, "thought", False)), str(text)))

    if not items:
        text = getattr(response, "text", None)
        if text:
            items.append((False, str(text)))

    return items


def collect_response_text(response: Any) -> tuple[str, str]:
    content_parts: list[str] = []
    thought_parts: list[str] = []

    for is_thought, text in iter_response_text_parts(response):
        if is_thought:
            thought_parts.append(text)
        else:
            content_parts.append(text)

    return "".join(content_parts), "".join(thought_parts)


def stream_gemini_response(
    client: Any,
    *,
    model: str,
    contents: list[Any],
    config: Any,
) -> tuple[str, str, Any]:
    stream = client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=config,
    )

    content_parts: list[str] = []
    thought_parts: list[str] = []
    usage = None

    for chunk in stream:
        chunk_usage = getattr(chunk, "usage_metadata", None)
        if chunk_usage is not None:
            usage = chunk_usage

        for is_thought, text in iter_response_text_parts(chunk):
            print(text, end="", flush=True)
            if is_thought:
                thought_parts.append(text)
            else:
                content_parts.append(text)

    print()
    return "".join(content_parts), "".join(thought_parts), usage


def request_gemini_response(
    client: Any,
    *,
    model: str,
    contents: list[Any],
    config: Any,
) -> tuple[str, str, Any]:
    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )
    content, thought_text = collect_response_text(response)
    return content, thought_text, getattr(response, "usage_metadata", None)


def format_output_with_thoughts(content: str, thought_text: str) -> str:
    content = content.strip()
    thought_text = thought_text.strip()

    if not thought_text:
        return content
    if not content:
        return f"# 思考过程\n\n{thought_text}"

    return f"# 思考过程\n\n{thought_text}\n\n# 最终回答\n\n{content}"


def get_usage_value(usage: Any, key: str, default: int = 0) -> int:
    if usage is None:
        return default

    if isinstance(usage, dict):
        value = usage.get(key, default)
    else:
        value = getattr(usage, key, default)

    return int(value or default)


def format_elapsed_seconds(elapsed_seconds: float) -> str:
    if elapsed_seconds < 60:
        return f"{elapsed_seconds:.2f}s"

    minutes, seconds = divmod(elapsed_seconds, 60)
    if minutes < 60:
        return f"{int(minutes)}m {seconds:05.2f}s"

    hours, minutes = divmod(int(minutes), 60)
    return f"{hours}h {minutes:02d}m {seconds:05.2f}s"


def print_usage(usage: Any, *, model: str) -> None:
    if usage is None:
        print("未拿到 token usage。", file=sys.stderr)
        return

    prompt_tokens = get_usage_value(usage, "prompt_token_count")
    candidates_tokens = get_usage_value(usage, "candidates_token_count")
    thoughts_tokens = get_usage_value(usage, "thoughts_token_count")
    total_tokens = get_usage_value(
        usage,
        "total_token_count",
        prompt_tokens + candidates_tokens + thoughts_tokens,
    )

    print("\nToken 用量", file=sys.stderr)
    print(f"- 模型：{model}", file=sys.stderr)
    print(f"- 输入 tokens：{prompt_tokens}", file=sys.stderr)
    print(f"- 输出 tokens：{candidates_tokens}", file=sys.stderr)
    print(f"- 思考 tokens：{thoughts_tokens}", file=sys.stderr)
    print(f"- 总 tokens：{total_tokens}", file=sys.stderr)


def build_request_parts(
    *,
    front_image: Path,
    side_image: Path,
    prompt_text: str,
    max_output_tokens: int,
    thinking_level: str,
    types_module: Any,
) -> tuple[list[Any], Any]:
    contents = build_contents(
        front_image_part=image_path_to_part(front_image, types_module),
        side_image_part=image_path_to_part(side_image, types_module),
        types_module=types_module,
    )
    config = build_config(
        prompt_text=prompt_text,
        max_output_tokens=max_output_tokens,
        thinking_level=thinking_level,
        include_thoughts=True,
        types_module=types_module,
    )
    return contents, config


def run_batch_case(
    *,
    index: int,
    case: BatchCase,
    prompt_template: str,
    output_dir: Path,
    model: str,
    max_output_tokens: int,
    thinking_level: str,
) -> BatchResult:
    output_path = batch_output_path(output_dir, case, index)
    started_at = time.perf_counter()

    try:
        prompt_text = apply_preferred_style(prompt_template, case.style)
        prompt_text = prepare_prompt_for_request(prompt_text)
        client, types_module = build_client()
        contents, config = build_request_parts(
            front_image=case.front_image,
            side_image=case.side_image,
            prompt_text=prompt_text,
            max_output_tokens=max_output_tokens,
            thinking_level=thinking_level,
            types_module=types_module,
        )
        output_text, thought_text, usage = request_gemini_response(
            client,
            model=model,
            contents=contents,
            config=config,
        )
        output_path.write_text(
            format_output_with_thoughts(output_text, thought_text),
            encoding="utf-8",
        )
        return BatchResult(
            index=index,
            case=case,
            output_path=output_path,
            elapsed_seconds=time.perf_counter() - started_at,
            usage=usage,
        )
    except Exception as exc:
        error_text = format_error_message(exc)
        output_path.write_text(f"请求失败：{error_text}\n", encoding="utf-8")
        return BatchResult(
            index=index,
            case=case,
            output_path=output_path,
            elapsed_seconds=time.perf_counter() - started_at,
            error=error_text,
        )


def write_batch_index(
    output_dir: Path,
    results: list[BatchResult],
    *,
    model: str,
    elapsed_seconds: float | None = None,
) -> Path:
    index_path = output_dir / "index.md"
    sorted_results = sorted(results, key=lambda item: item.index)
    result_by_case = {
        (result.case.style, result.case.person_name): result
        for result in sorted_results
    }
    lines = [
        "# Gemini 3.5 Flash 三庭五眼批量测试结果",
        "",
        f"- 模型：{model}",
        f"- 组合数：{len(results)}",
        "",
        "## 对比矩阵",
        "",
        "| 风格 | 文书 | 卡西 | 千鹤 |",
        "| --- | --- | --- | --- |",
    ]

    for style in STYLE_CASES:
        cells = [style]
        for person in PERSON_CASES:
            result = result_by_case.get((style, person.name))
            if result is None:
                cells.append("")
                continue
            status = "失败" if result.error else "结果"
            rel_path = result.output_path.name
            cells.append(f"[{status}]({rel_path})")
        lines.append("| " + " | ".join(cells) + " |")

    lines.extend(["", "## 明细", ""])
    lines.extend(
        [
            "| 序号 | 人 | 风格 | 状态 | 输入 tokens | 输出 tokens | 思考 tokens | 总 tokens | 执行时间 | 结果文件 |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )

    for result in sorted_results:
        status = "失败" if result.error else "成功"
        rel_path = result.output_path.name
        lines.append(
            "| "
            f"{result.index} | "
            f"{result.case.person_name} | "
            f"{result.case.style} | "
            f"{status} | "
            f"{get_usage_value(result.usage, 'prompt_token_count')} | "
            f"{get_usage_value(result.usage, 'candidates_token_count')} | "
            f"{get_usage_value(result.usage, 'thoughts_token_count')} | "
            f"{get_usage_value(result.usage, 'total_token_count')} | "
            f"{format_elapsed_seconds(result.elapsed_seconds)} | "
            f"[{rel_path}]({rel_path}) |"
        )

    if elapsed_seconds is not None:
        lines.extend(["", f"- 总执行时间：{format_elapsed_seconds(elapsed_seconds)}"])

    index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return index_path


def run_batch(args: argparse.Namespace, prompt_template: str) -> int:
    started_at = time.perf_counter()
    output_dir = args.batch_output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    workers = max(1, min(args.workers, len(BATCH_CASES)))
    print(
        f"开始并发请求：{len(BATCH_CASES)} 个组合，并发数 {workers}",
        file=sys.stderr,
    )

    results: list[BatchResult] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(
                run_batch_case,
                index=index,
                case=case,
                prompt_template=prompt_template,
                output_dir=output_dir,
                model=args.model,
                max_output_tokens=args.max_output_tokens,
                thinking_level=args.thinking_level,
            ): (index, case)
            for index, case in enumerate(BATCH_CASES, 1)
        }

        for future in as_completed(futures):
            index, case = futures[future]
            result = future.result()
            results.append(result)
            status = "失败" if result.error else "成功"
            print(
                f"[{index:02d}/{len(BATCH_CASES)}] {status}："
                f"{case.person_name} / {case.style} "
                f"（耗时 {format_elapsed_seconds(result.elapsed_seconds)}）"
                f" -> {result.output_path}",
                file=sys.stderr,
            )

    elapsed_seconds = time.perf_counter() - started_at
    index_path = write_batch_index(
        output_dir,
        results,
        model=args.model,
        elapsed_seconds=elapsed_seconds,
    )
    failed_count = sum(1 for result in results if result.error)
    print(f"批量汇总已保存：{index_path}", file=sys.stderr)
    print(f"批量执行时间：{format_elapsed_seconds(elapsed_seconds)}", file=sys.stderr)
    if failed_count:
        print(f"失败数量：{failed_count}", file=sys.stderr)
        return 1
    return 0


def format_error_message(exc: Exception) -> str:
    message = str(exc)
    if "socksio" in message or "httpx[socks]" in message:
        install_command = f"{sys.executable} -m pip install \"httpx[socks]\""
        return (
            f"{message}\n"
            "当前环境使用了 SOCKS 代理，请把依赖安装到正在运行脚本的 Python 环境：\n"
            f"{install_command}"
        )
    return message


def main() -> int:
    started_at = time.perf_counter()
    args = parse_args()

    try:
        prompt_text = read_prompt(args.prompt)
        if should_run_batch(args):
            return run_batch(args, prompt_text)

        prompt_text = prepare_prompt_for_request(prompt_text)
        client, types_module = build_client()
        contents, config = build_request_parts(
            front_image=args.front_image,
            side_image=args.side_image,
            prompt_text=prompt_text,
            max_output_tokens=args.max_output_tokens,
            thinking_level=args.thinking_level,
            types_module=types_module,
        )
        output_text, thought_text, usage = stream_gemini_response(
            client,
            model=args.model,
            contents=contents,
            config=config,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            format_output_with_thoughts(output_text, thought_text),
            encoding="utf-8",
        )
        print_usage(usage, model=args.model)
        print(f"报告已保存：{args.output}", file=sys.stderr)
        print(
            f"脚本执行时间：{format_elapsed_seconds(time.perf_counter() - started_at)}",
            file=sys.stderr,
        )
        return 0
    except Exception as exc:
        print(f"请求失败：{format_error_message(exc)}", file=sys.stderr)
        print(
            f"脚本执行时间：{format_elapsed_seconds(time.perf_counter() - started_at)}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
