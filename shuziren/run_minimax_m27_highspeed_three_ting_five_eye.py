#!/usr/bin/env python3
"""Run MiniMax M2.7 highspeed with the three-ting-five-eye prompt.

Usage:
    export MINIMAX_API_KEY="your-api-key"
    python shuziren/run_minimax_m27_highspeed_three_ting_five_eye.py

## 1.风格定位
- 输出当下用户照片的整体气质评估
- 从气质、脸型、骨相轮廓、皮相、五官整体、五官细节、给人印象感觉，找到用户的夸赞点
- 适当的分段保证阅读体验
- 文字中适当穿插Emoji表情
- 不要提及缺点和改善方式
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_美学单独.md"
DEFAULT_OUTPUT_PATH = BASE_DIR / "minimax_m27_highspeed_three_ting_five_eye_result.md"

# 国际区：https://api.minimax.io/v1
# 中国区：https://api.minimaxi.com/v1
MINIMAX_BASE_URL = "https://api.minimaxi.com/v1"
MINIMAX_MODEL = "MiniMax-M2.7-highspeed"

# 在这里修改照片地址即可。提示词里使用 {front} / {side} 作为占位符。
FRONT_PHOTO_URL = "https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20260508-115311.jpeg"
SIDE_PHOTO_URL = "https://picaso-static.oss-cn-beijing.aliyuncs.com/digital_human/images/20260508-115316.jpeg"

# MiniMax-M2.7-highspeed 是文本模型，不会自动打开图片 URL。
# 如果你已经用视觉模型或 MiniMax MCP understand_image 得到图片描述，填到这里。
FRONT_PHOTO_DESCRIPTION = ""
SIDE_PHOTO_DESCRIPTION = ""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="读取三庭五眼美学提示词，并调用 MiniMax-M2.7-highspeed 生成分析报告。"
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
        "--base-url",
        default=MINIMAX_BASE_URL,
        help=f"MiniMax OpenAI 兼容接口地址，默认：{MINIMAX_BASE_URL}",
    )
    parser.add_argument(
        "--front-url",
        default=FRONT_PHOTO_URL,
        help="正面照片 URL；默认使用脚本顶部 FRONT_PHOTO_URL。",
    )
    parser.add_argument(
        "--side-url",
        default=SIDE_PHOTO_URL,
        help="侧面照片 URL；默认使用脚本顶部 SIDE_PHOTO_URL。",
    )
    parser.add_argument(
        "--front-description",
        default=FRONT_PHOTO_DESCRIPTION,
        help="正面照片的视觉识别文字；默认使用脚本顶部 FRONT_PHOTO_DESCRIPTION。",
    )
    parser.add_argument(
        "--side-description",
        default=SIDE_PHOTO_DESCRIPTION,
        help="侧面照片的视觉识别文字；默认使用脚本顶部 SIDE_PHOTO_DESCRIPTION。",
    )
    parser.add_argument(
        "--front-description-file",
        type=Path,
        help="从文件读取正面照片视觉识别文字。",
    )
    parser.add_argument(
        "--side-description-file",
        type=Path,
        help="从文件读取侧面照片视觉识别文字。",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=1.0,
        help="采样温度，MiniMax 要求范围为 (0, 1]，默认：1.0。",
    )
    parser.add_argument(
        "--max-completion-tokens",
        type=int,
        default=2048,
        help="最大输出 token 数，默认：2048。",
    )
    parser.add_argument(
        "--show-reasoning",
        action="store_true",
        help="保留参数兼容；MiniMax OpenAI 兼容接口通常会把 reasoning 放在正文中。",
    )
    return parser.parse_args()


def read_prompt(prompt_path: Path) -> str:
    if not prompt_path.exists():
        raise FileNotFoundError(f"提示词文件不存在：{prompt_path}")
    return prompt_path.read_text(encoding="utf-8").strip()


def read_optional_text(path: Path | None) -> str:
    if path is None:
        return ""
    if not path.exists():
        raise FileNotFoundError(f"视觉描述文件不存在：{path}")
    return path.read_text(encoding="utf-8").strip()


def replace_photo_urls(prompt_text: str, *, front_url: str, side_url: str) -> str:
    return prompt_text.replace("{front}", front_url).replace("{side}", side_url)


def append_photo_descriptions(
    prompt_text: str,
    *,
    front_description: str,
    side_description: str,
) -> str:
    if not front_description and not side_description:
        return prompt_text

    return (
        f"{prompt_text}\n\n"
        "# 图片视觉识别结果\n"
        "请基于以下视觉识别结果进行面部美学与医美分析；图片 URL 仅作为来源标识，不要声称无法查看图片。\n\n"
        f"## 正面照片视觉识别\n{front_description or '未提供'}\n\n"
        f"## 侧面照片视觉识别\n{side_description or '未提供'}"
    )


def build_client(*, base_url: str) -> Any:
    api_key = ""
    if not api_key:
        raise EnvironmentError("未设置环境变量 MINIMAX_API_KEY")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("缺少 openai 依赖，请先运行：pip install openai") from exc

    return OpenAI(
        api_key=api_key,
        base_url=base_url,
    )


def get_usage_value(usage: Any, key: str, default: int = 0) -> int:
    if usage is None:
        return default

    if isinstance(usage, dict):
        value = usage.get(key, default)
    else:
        value = getattr(usage, key, default)

    return int(value or default)


def get_reasoning_tokens(usage: Any) -> int:
    completion_tokens_details = None
    if isinstance(usage, dict):
        completion_tokens_details = usage.get("completion_tokens_details")
    elif usage is not None:
        completion_tokens_details = getattr(usage, "completion_tokens_details", None)

    return get_usage_value(completion_tokens_details, "reasoning_tokens", 0)


def print_usage(usage: Any, *, model: str) -> None:
    if usage is None:
        print("未拿到 token usage。", file=sys.stderr)
        return

    prompt_tokens = get_usage_value(usage, "prompt_tokens")
    completion_tokens = get_usage_value(usage, "completion_tokens")
    total_tokens = get_usage_value(usage, "total_tokens", prompt_tokens + completion_tokens)
    reasoning_tokens = get_reasoning_tokens(usage)

    print("\nToken 用量", file=sys.stderr)
    print(f"- 模型：{model}", file=sys.stderr)
    print(f"- 输入 tokens：{prompt_tokens}", file=sys.stderr)
    print(f"- 输出 tokens：{completion_tokens}", file=sys.stderr)
    print(f"- 其中 reasoning tokens：{reasoning_tokens}", file=sys.stderr)
    print(f"- 总 tokens：{total_tokens}", file=sys.stderr)


def stream_minimax_response(
    client: Any,
    *,
    prompt_text: str,
    temperature: float,
    max_completion_tokens: int,
    show_reasoning: bool,
) -> tuple[str, Any]:
    stream = client.chat.completions.create(
        model=MINIMAX_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt_text,
            }
        ],
        temperature=temperature,
        top_p=0.95,
        max_completion_tokens=max_completion_tokens,
        stream=True,
    )

    content_parts: list[str] = []
    usage = None

    for chunk in stream:
        chunk_usage = getattr(chunk, "usage", None)
        if chunk_usage is not None:
            usage = chunk_usage

        if not chunk.choices:
            continue

        choice = chunk.choices[0]
        choice_usage = getattr(choice, "usage", None)
        if choice_usage is not None:
            usage = choice_usage

        delta = choice.delta
        if delta.content:
            print(delta.content, end="", flush=True)
            content_parts.append(delta.content)

    print()
    return "".join(content_parts), usage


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
    args = parse_args()

    try:
        front_description = (
            read_optional_text(args.front_description_file)
            or args.front_description
        )
        side_description = (
            read_optional_text(args.side_description_file)
            or args.side_description
        )
        prompt_text = replace_photo_urls(
            read_prompt(args.prompt),
            front_url=args.front_url,
            side_url=args.side_url,
        )
        prompt_text = append_photo_descriptions(
            prompt_text,
            front_description=front_description,
            side_description=side_description,
        )
        print(f"MiniMax endpoint：{args.base_url}", file=sys.stderr)
        print(f"MiniMax model：{MINIMAX_MODEL}", file=sys.stderr)
        if not front_description and not side_description:
            print(
                "提示：MiniMax-M2.7-highspeed 不会自动读取图片 URL；"
                "如需真实看图分析，请先提供 --front-description/--side-description "
                "或对应 description 文件。",
                file=sys.stderr,
            )
        client = build_client(base_url=args.base_url)
        output_text, usage = stream_minimax_response(
            client,
            prompt_text=prompt_text,
            temperature=args.temperature,
            max_completion_tokens=args.max_completion_tokens,
            show_reasoning=args.show_reasoning,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output_text, encoding="utf-8")
        print_usage(usage, model=MINIMAX_MODEL)
        print(f"报告已保存：{args.output}", file=sys.stderr)
        return 0
    except Exception as exc:
        print(f"请求失败：{format_error_message(exc)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
