"""Batch extract aesthetic symptoms from image URLs with Gemini.

Example:
    export GEMINI_API_KEY=...
    python3 batch_face_symptoms_gemini.py urls.txt -o results.jsonl
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import time
from pathlib import Path
from typing import Any
from urllib import error, request


DEFAULT_MODEL = "gemini-3.1-flash-lite-preview"
DEFAULT_OUTPUT = "face_symptoms_results.jsonl"

FOCUS_SYMPTOM_RANGES = [
    {
        "症状分类": "面部轮廓",
        "症状名": [
            "下颌线模糊",
            "双下巴",
            "颧弓外扩",
            "太阳穴凹陷",
            "颧骨过高",
            "颧骨过低",
            "下颌角宽大",
            "下巴后缩/过短",
            "眉弓低平",
            "额头扁平",
            "面颊凹陷",
            "嘴凸",
            "鼻唇角模糊",
            "面中扁平/凹陷",
        ],
    },
    {
        "症状分类": "皮肤质地",
        "症状名": [
            "毛孔粗大",
            "皮肤松弛",
            "肤色暗沉/不均",
            "色斑",
            "红血丝/泛红",
            "痘印、痘坑",
            "肤质粗糙/闭口",
            "皮肤干燥/起皮",
            "干纹细纹",
        ],
    },
    {
        "症状分类": "衰老",
        "症状名": [
            "静态法令纹",
            "木偶纹/口角纹",
            "额头横纹",
            "眉间纹/川字纹",
            "鱼尾纹",
            "鼻背纹",
            "抬头纹",
            "眼周干纹",
            "眼角细纹",
            "口周细纹",
            "颈纹",
            "印第安纹",
            "泪沟",
            "面颊凹陷",
            "鼻基底凹陷",
            "太阳穴凹陷",
            "眼窝凹陷",
            "苹果肌下垂",
        ],
    },
    {
        "症状分类": "眼部症状",
        "症状名": [
            "三角眼",
            "三眼皮",
            "眉下垂",
            "眼窝凹陷",
            "上睑凹陷",
            "内眦赘皮",
            "眼尾下垂",
            "眼周脂肪粒",
            "肿眼泡",
            "泪沟",
            "黑眼圈",
            "卧蚕",
            "眼角细纹",
            "眼周干纹",
            "眼袋",
            "眼周色斑",
        ],
    },
    {
        "症状分类": "鼻部症状",
        "症状名": [
            "山根低平",
            "鼻梁塌/矮",
            "鼻头肥大",
            "鼻梁歪斜",
            "鼻翼宽厚",
            "鼻孔外露",
            "鼻尖下垂",
            "驼峰鼻",
            "鼻背过宽",
            "鼻小柱后缩",
            "鼻基底凹陷",
        ],
    },
    {
        "症状分类": "唇部与口周症状",
        "症状名": [
            "唇形模糊",
            "唇薄/干瘪",
            "唇纹深",
            "嘴角下垂",
            "唇色暗沉/发白",
            "唇峰不明显",
            "人中过长",
            "人中过短",
            "口周暗沉",
            "口角囊袋",
            "口周细纹",
        ],
    },
]
FOCUS_SYMPTOM_RANGES_JSON = json.dumps(
    FOCUS_SYMPTOM_RANGES,
    ensure_ascii=False,
    indent=2,
)

DEFAULT_PROMPT = f"""
你是一位具有中国东方审美的资深医美医生与皮肤影像评估专家。请仅依据用户提供的正面自拍照片，提取影响整体观感的核心症状列表。

分析框架：
1. 以三庭五眼、四高三低、五官排列线、肤质肤色、纹路、松弛下垂、五官和软组织作为症状提取框架。
2. 你的任务不是写完整分析报告，而是把这些框架里能够从照片直接确认的异常点，提炼成症状列表。

判定要求：
1. 只写照片里肉眼可见、证据明确的问题，不要推测病因、年龄、生活习惯、治疗方案或项目建议。
2. 不做疾病诊断，不夸大问题，不为了凑数硬写。
3. 优先输出对整体颜值影响更明显的症状，按严重程度从高到低排序。
4. 症状名称使用重点识别范围内的症状名称。
5. 最多输出 10-15 条；如果明显症状不足 10 条，就输出实际能确认的条数。
6. 轻微、不确定、可能由光线、滤镜、妆容、表情、拍摄角度造成的问题不要写。

重点识别范围（JSON数组）：
1.肤质屏障（皮肤基础）
2.肤色匀净（皮肤质感）
3.纹理细腻（皮肤衰老度）
4.紧致提拉（松弛下垂）
5.容积饱满（凹陷、流失）
6.比例轮廓（五官线条、骨相）

关键边界：
1. 泪沟和黑眼圈要分开判断：只有存在明显睑颊断层或物理凹陷，才能写泪沟；如果只是颜色更深但表面平整，写黑眼圈或眼下暗沉，不写泪沟。
2. 太阳穴凹陷必须看到轮廓过渡不顺、颞部内收或单侧明显内凹，不能把普通阴影当凹陷。
3. 下颌缘模糊和咬肌肥大要按普通人日常标准判断，只有明显低于常见水平、确实破坏脸部线条时才写。
4. 左右不对称要排除头部轻微歪斜、表情牵动和拍摄角度影响。

输出要求：
1. 最终只输出症状列表，不要输出分析过程、结论、改善建议、免责声明或任何额外说明。
2. 输出内容必须可直接解析为 JSON
3. 症状名称使用重点识别范围内的症状名称。
""".strip()

SYMPTOMS_SCHEMA: dict[str, Any] = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "symptom_name": {"type": "string"},
            "description": {"type": "string"},
        },
        "required": ["symptom_name", "description"],
    },
}


def load_image_urls(input_path: str | Path) -> list[str]:
    path = Path(input_path)
    raw = path.read_text(encoding="utf-8").strip()
    suffix = path.suffix.lower()

    if suffix == ".json":
        data = json.loads(raw)
        return _extract_urls_from_json(data)

    if suffix == ".jsonl":
        urls: list[str] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            urls.extend(_extract_urls_from_json(item))
        return urls

    return [
        line.strip()
        for line in raw.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def _extract_urls_from_json(data: Any) -> list[str]:
    if isinstance(data, list):
        urls: list[str] = []
        for item in data:
            urls.extend(_extract_urls_from_json(item))
        return urls

    if isinstance(data, str):
        return [data.strip()] if data.strip() else []

    if isinstance(data, dict):
        for key in ("url", "image_url"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return [value.strip()]
        if "urls" in data:
            return _extract_urls_from_json(data["urls"])
        if "images" in data:
            return _extract_urls_from_json(data["images"])

    raise ValueError("输入文件格式不支持，只支持 txt/json/jsonl 的 URL 列表。")


def fetch_image_bytes(
    url: str,
    timeout: int,
    session: Any = None,
) -> tuple[bytes, str]:
    del session
    with request.urlopen(url, timeout=timeout) as response:
        image_bytes = response.read()
        mime_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if not mime_type.startswith("image/"):
        guessed_type, _ = mimetypes.guess_type(url)
        mime_type = guessed_type or "image/jpeg"
    return image_bytes, mime_type


def call_gemini_api(
    *,
    api_key: str,
    model: str,
    prompt: str,
    image_bytes: bytes,
    mime_type: str,
    request_timeout: int,
    session: Any = None,
) -> dict[str, Any]:
    del session
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 512,
            "responseMimeType": "application/json",
            "responseJsonSchema": SYMPTOMS_SCHEMA,
            "thinkingConfig": {
                "thinkingLevel": "minimal",
            },
        },
    }
    req = request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=request_timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini HTTP {exc.code}: {detail}") from exc


def extract_text_from_api_response(api_response: dict[str, Any]) -> str:
    candidates = api_response.get("candidates") or []
    if not candidates:
        prompt_feedback = api_response.get("promptFeedback", {})
        block_reason = prompt_feedback.get("blockReason")
        if block_reason:
            raise ValueError(f"模型返回空结果，blockReason={block_reason}")
        raise ValueError("模型没有返回 candidates。")

    parts = candidates[0].get("content", {}).get("parts", [])
    text_parts = [part.get("text", "") for part in parts if part.get("text")]
    if not text_parts:
        raise ValueError("模型返回中没有可解析的文本内容。")

    return "".join(text_parts).strip()


def parse_symptoms_payload(payload_text: str) -> list[dict[str, str]]:
    data = json.loads(payload_text)
    if isinstance(data, dict):
        data = data.get("symptoms", data.get("items", []))

    if not isinstance(data, list):
        raise ValueError("模型返回的 JSON 不是数组。")

    results: list[dict[str, str]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        symptom_name = str(item.get("symptom_name", "")).strip()
        description = str(item.get("description", "")).strip()
        if symptom_name and description:
            results.append(
                {
                    "symptom_name": symptom_name,
                    "description": description,
                }
            )
    return results


def process_one_url(
    *,
    image_url: str,
    api_key: str,
    model: str,
    prompt: str,
    download_timeout: int,
    request_timeout: int,
    max_retries: int,
    session: Any = None,
) -> dict[str, Any]:
    started_at = time.perf_counter()
    last_error = ""

    for attempt in range(1, max_retries + 2):
        try:
            image_bytes, mime_type = fetch_image_bytes(
                image_url,
                timeout=download_timeout,
                session=session,
            )
            api_response = call_gemini_api(
                api_key=api_key,
                model=model,
                prompt=prompt,
                image_bytes=image_bytes,
                mime_type=mime_type,
                request_timeout=request_timeout,
                session=session,
            )
            response_text = extract_text_from_api_response(api_response)
            symptoms = parse_symptoms_payload(response_text)
            return {
                "image_url": image_url,
                "success": True,
                "model": model,
                "attempt": attempt,
                "elapsed_seconds": round(time.perf_counter() - started_at, 2),
                "symptoms": symptoms,
                "usage": api_response.get("usageMetadata", {}),
            }
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            if attempt <= max_retries:
                time.sleep(min(attempt, 3))

    return {
        "image_url": image_url,
        "success": False,
        "model": model,
        "attempt": max_retries + 1,
        "elapsed_seconds": round(time.perf_counter() - started_at, 2),
        "error": last_error,
    }


def process_batch(
    *,
    image_urls: list[str],
    api_key: str,
    model: str,
    prompt: str,
    download_timeout: int,
    request_timeout: int,
    max_retries: int,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for index, image_url in enumerate(image_urls, start=1):
        result = process_one_url(
            image_url=image_url,
            api_key=api_key,
            model=model,
            prompt=prompt,
            download_timeout=download_timeout,
            request_timeout=request_timeout,
            max_retries=max_retries,
        )
        results.append(result)

        status = "OK" if result["success"] else "FAIL"
        print(f"[{index}/{len(image_urls)}] {status} {image_url}")
    return results


def write_results(results: list[dict[str, Any]], output_path: str | Path) -> None:
    path = Path(output_path)
    if path.parent != Path("."):
        path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        for item in results:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")


def resolve_prompt(prompt_file: str | None) -> str:
    if prompt_file:
        return Path(prompt_file).read_text(encoding="utf-8").strip()
    return DEFAULT_PROMPT


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批量根据照片链接提取医美症状。")
    parser.add_argument("input", help="输入文件路径，支持 txt/json/jsonl")
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"输出 JSONL 路径，默认 {DEFAULT_OUTPUT}",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Gemini 模型名，默认 {DEFAULT_MODEL}",
    )
    parser.add_argument("--prompt-file", help="自定义提示词文件路径")
    parser.add_argument("--download-timeout", type=int, default=20, help="图片下载超时秒数")
    parser.add_argument("--request-timeout", type=int, default=30, help="Gemini 请求超时秒数")
    parser.add_argument("--max-retries", type=int, default=1, help="失败重试次数")
    parser.add_argument("--api-key", default=os.getenv("GEMINI_API_KEY"), help="Gemini API Key")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.api_key:
        raise SystemExit("缺少 Gemini API Key，请设置 GEMINI_API_KEY 或通过 --api-key 传入。")

    image_urls = load_image_urls(args.input)
    if not image_urls:
        raise SystemExit("输入文件里没有可用的图片链接。")

    prompt = resolve_prompt(args.prompt_file)
    results = process_batch(
        image_urls=image_urls,
        api_key=args.api_key,
        model=args.model,
        prompt=prompt,
        download_timeout=args.download_timeout,
        request_timeout=args.request_timeout,
        max_retries=args.max_retries,
    )
    write_results(results, args.output)

    success_count = sum(1 for item in results if item["success"])
    fail_count = len(results) - success_count
    print(
        f"完成：共 {len(results)} 张，成功 {success_count}，失败 {fail_count}，结果已写入 {args.output}"
    )


if __name__ == "__main__":
    main()
