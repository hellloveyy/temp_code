#!/usr/bin/env python3
"""Run Kimi with the three-ting-five-eye aesthetic analysis prompt.

Usage:
    export MOONSHOT_API_KEY="your-api-key"
    python shuziren/run_kimi_three_ting_five_eye.py

+ 柔和圆润型（皮相线条更顺滑，整体更自然、亲和、减龄）
+ 清晰利落型（骨相轮廓更清楚，整体精致、有气场）
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_美学单独.md"
# DEFAULT_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_美学_艾莉薇.md"
# DEFAULT_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_美学_菲欧曼.md"
# DEFAULT_OUTPUT_PATH = BASE_DIR / "kimi_three_ting_five_eye_result.md"
DEFAULT_BATCH_OUTPUT_DIR = BASE_DIR / "kimi_three_ting_five_eye_batch_results"

# 价格按 Kimi K2.6 官方文档口径：美元 / 1M tokens。后续价格变化时改这里。
KIMI_K26_INPUT_USD_PER_1M = 0.95
KIMI_K26_CACHED_INPUT_USD_PER_1M = 0.16

KIMI_K26_OUTPUT_USD_PER_1M = 4.00

# 汇率只用于终端估算人民币费用，按当天近似汇率手动维护即可。
USD_TO_CNY = 6.80

# 在这里修改本地照片路径即可。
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
        description="读取三庭五眼美学提示词，并调用 Moonshot Kimi 生成分析报告。"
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
        default="kimi-k2.6",
        help="Kimi 模型名称，默认：kimi-k2.6",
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
        "--temperature",
        type=float,
        default=1.0,
        help="采样温度，默认：1.0",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=32768,
        help="最大输出 token 数，默认：32768",
    )
    parser.add_argument(
        "--show-reasoning",
        action="store_true",
        help="保留参数兼容；单次流式模式默认会先输出 reasoning_content，再输出最终内容。",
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


def image_path_to_data_url(image_path: Path) -> str:
    resolved_path = resolve_image_path(image_path)
    image_data = resolved_path.read_bytes()
    extension = resolved_path.suffix.lstrip(".").lower()
    if not extension:
        raise ValueError(f"图片文件缺少扩展名：{resolved_path}")

    return (
        f"data:image/{extension};base64,"
        f"{base64.b64encode(image_data).decode('utf-8')}"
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
                stripped = next_line.strip()
                if stripped.startswith("+ "):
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


def build_messages(
    prompt_text: str,
    *,
    front_image_url: str,
    side_image_url: str,
) -> list[dict[str, Any]]:
    return [
        {
            "role": "system",
            "content": prompt_text,
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "请根据以下两张图片完成美学分析："
                        "第一张是正面照片，第二张是侧面照片。"
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": front_image_url,
                    },
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": side_image_url,
                    },
                },
            ],
        },
    ]


def get_usage_value(usage: Any, key: str, default: int = 0) -> int:
    if usage is None:
        return default

    if isinstance(usage, dict):
        value = usage.get(key, default)
    else:
        value = getattr(usage, key, default)

    return int(value or default)


def get_dynamic_text_field(obj: Any, key: str) -> str:
    if obj is None:
        return ""

    if isinstance(obj, dict):
        value = obj.get(key)
    elif hasattr(obj, key):
        value = getattr(obj, key)
    else:
        value = None

    return str(value or "")


def format_output_with_reasoning(content: str, reasoning_content: str) -> str:
    content = content.strip()
    reasoning_content = reasoning_content.strip()

    if not reasoning_content:
        return content
    if not content:
        return f"# 思考过程\n\n{reasoning_content}"

    return f"# 思考过程\n\n{reasoning_content}\n\n# 最终回答\n\n{content}"


def get_cached_tokens(usage: Any) -> int:
    cached_tokens = get_usage_value(usage, "cached_tokens", 0)
    if cached_tokens:
        return cached_tokens

    prompt_tokens_details = None
    if isinstance(usage, dict):
        prompt_tokens_details = usage.get("prompt_tokens_details")
    elif usage is not None:
        prompt_tokens_details = getattr(usage, "prompt_tokens_details", None)

    return get_usage_value(prompt_tokens_details, "cached_tokens", 0)


def calculate_cost(usage: Any) -> dict[str, float | int]:
    prompt_tokens = get_usage_value(usage, "prompt_tokens", 0)
    completion_tokens = get_usage_value(usage, "completion_tokens", 0)
    total_tokens = get_usage_value(
        usage,
        "total_tokens",
        prompt_tokens + completion_tokens,
    )
    cached_tokens = get_cached_tokens(usage)
    uncached_input_tokens = max(prompt_tokens - cached_tokens, 0)

    input_usd = uncached_input_tokens / 1_000_000 * KIMI_K26_INPUT_USD_PER_1M
    cached_input_usd = cached_tokens / 1_000_000 * KIMI_K26_CACHED_INPUT_USD_PER_1M
    output_usd = completion_tokens / 1_000_000 * KIMI_K26_OUTPUT_USD_PER_1M
    total_usd = input_usd + cached_input_usd + output_usd

    return {
        "prompt_tokens": prompt_tokens,
        "cached_tokens": cached_tokens,
        "uncached_input_tokens": uncached_input_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "input_usd": input_usd,
        "cached_input_usd": cached_input_usd,
        "output_usd": output_usd,
        "total_usd": total_usd,
        "total_cny": total_usd * USD_TO_CNY,
    }


def format_elapsed_seconds(elapsed_seconds: float) -> str:
    if elapsed_seconds < 60:
        return f"{elapsed_seconds:.2f}s"

    minutes, seconds = divmod(elapsed_seconds, 60)
    if minutes < 60:
        return f"{int(minutes)}m {seconds:05.2f}s"

    hours, minutes = divmod(int(minutes), 60)
    return f"{hours}h {minutes:02d}m {seconds:05.2f}s"


def print_usage_and_cost(usage: Any, *, model: str) -> None:
    if usage is None:
        print("未拿到 token usage，无法计算费用。", file=sys.stderr)
        return

    cost = calculate_cost(usage)
    print("\nToken 用量与费用估算", file=sys.stderr)
    print(f"- 模型：{model}", file=sys.stderr)
    print(f"- 输入 tokens：{cost['prompt_tokens']}", file=sys.stderr)
    print(f"- 其中缓存命中 tokens：{cost['cached_tokens']}", file=sys.stderr)
    print(f"- 输出 tokens：{cost['completion_tokens']}", file=sys.stderr)
    print(f"- 总 tokens：{cost['total_tokens']}", file=sys.stderr)
    print(
        "- 估算费用："
        f"${cost['total_usd']:.6f} ≈ ¥{cost['total_cny']:.4f} "
        f"(按 1 USD = {USD_TO_CNY} CNY)",
        file=sys.stderr,
    )


def build_client() -> Any:
    api_key = os.environ.get("MOONSHOT_API_KEY")
    if not api_key:
        raise EnvironmentError("未设置环境变量 MOONSHOT_API_KEY")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("缺少 openai 依赖，请先运行：pip install openai") from exc

    return OpenAI(
        api_key=api_key,
        base_url="https://api.moonshot.cn/v1",
    )


def stream_kimi_response(
    client: Any,
    *,
    model: str,
    prompt_text: str,
    front_image_url: str,
    side_image_url: str,
    temperature: float,
    max_tokens: int,
    show_reasoning: bool,
) -> tuple[str, str, Any]:
    response = client.chat.completions.create(
        model=model,
        messages=build_messages(
            prompt_text,
            front_image_url=front_image_url,
            side_image_url=side_image_url,
        ),
        temperature=temperature,
        max_tokens=max_tokens,
        top_p=0.95,
        extra_body={"thinking": {"type": "enabled"}},
        stream_options={"include_usage": True},
        stream=True,
    )

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    usage = None

    for chunk in response:
        chunk_usage = getattr(chunk, "usage", None)
        if chunk_usage is not None:
            usage = chunk_usage

        if not chunk.choices:
            continue

        choice = chunk.choices[0]
        choice_usage = getattr(choice, "usage", None)
        if choice_usage is not None:
            usage = choice_usage

        delta = getattr(choice, "delta", None)
        reasoning_content = get_dynamic_text_field(delta, "reasoning_content")
        if reasoning_content:
            reasoning_parts.append(reasoning_content)
            print(reasoning_content, end="", flush=True)

        delta_content = get_dynamic_text_field(delta, "content")
        if delta_content:
            print(delta_content, end="", flush=True)
            content_parts.append(delta_content)

    print()
    return "".join(content_parts), "".join(reasoning_parts), usage


def request_kimi_response(
    client: Any,
    *,
    model: str,
    prompt_text: str,
    front_image_url: str,
    side_image_url: str,
    temperature: float,
    max_tokens: int,
) -> tuple[str, str, Any]:
    response = client.chat.completions.create(
        model=model,
        messages=build_messages(
            prompt_text,
            front_image_url=front_image_url,
            side_image_url=side_image_url,
        ),
        temperature=temperature,
        max_tokens=max_tokens,
        top_p=0.95,
        extra_body={"thinking": {"type": "enabled"}},
    )

    content = ""
    reasoning_content = ""
    if response.choices:
        message = response.choices[0].message
        content = get_dynamic_text_field(message, "content")
        reasoning_content = get_dynamic_text_field(message, "reasoning_content")

    return content, reasoning_content, getattr(response, "usage", None)


def run_batch_case(
    *,
    index: int,
    case: BatchCase,
    prompt_template: str,
    output_dir: Path,
    model: str,
    temperature: float,
    max_tokens: int,
) -> BatchResult:
    output_path = batch_output_path(output_dir, case, index)
    started_at = time.perf_counter()

    try:
        prompt_text = apply_preferred_style(prompt_template, case.style)
        prompt_text = prepare_prompt_for_request(prompt_text)
        front_image_url = image_path_to_data_url(case.front_image)
        side_image_url = image_path_to_data_url(case.side_image)
        client = build_client()
        output_text, reasoning_content, usage = request_kimi_response(
            client,
            model=model,
            prompt_text=prompt_text,
            front_image_url=front_image_url,
            side_image_url=side_image_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        output_path.write_text(
            format_output_with_reasoning(output_text, reasoning_content),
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
        "# Kimi 三庭五眼批量测试结果",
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

    lines.extend(
        [
            "",
            "## 明细",
            "",
        ]
    )
    lines.extend(
        [
            "| 序号 | 人 | 风格 | 状态 | 输入 tokens | 输出 tokens | 估算费用 USD | 执行时间 | 结果文件 |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )

    total_usd = 0.0
    for result in sorted_results:
        cost = calculate_cost(result.usage)
        total_usd += float(cost["total_usd"])
        status = "失败" if result.error else "成功"
        rel_path = result.output_path.name
        lines.append(
            "| "
            f"{result.index} | "
            f"{result.case.person_name} | "
            f"{result.case.style} | "
            f"{status} | "
            f"{cost['prompt_tokens']} | "
            f"{cost['completion_tokens']} | "
            f"{cost['total_usd']:.6f} | "
            f"{format_elapsed_seconds(result.elapsed_seconds)} | "
            f"[{rel_path}]({rel_path}) |"
        )

    lines.extend(["", f"- 总估算费用：${total_usd:.6f} ≈ ¥{total_usd * USD_TO_CNY:.4f}"])
    if elapsed_seconds is not None:
        lines.append(f"- 总执行时间：{format_elapsed_seconds(elapsed_seconds)}")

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
                temperature=args.temperature,
                max_tokens=args.max_tokens,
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

        front_image_url = image_path_to_data_url(args.front_image)
        side_image_url = image_path_to_data_url(args.side_image)
        prompt_text = prepare_prompt_for_request(prompt_text)
        client = build_client()
        output_text, reasoning_content, usage = stream_kimi_response(
            client,
            model=args.model,
            prompt_text=prompt_text,
            front_image_url=front_image_url,
            side_image_url=side_image_url,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            show_reasoning=args.show_reasoning,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            format_output_with_reasoning(output_text, reasoning_content),
            encoding="utf-8",
        )
        print_usage_and_cost(usage, model=args.model)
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
