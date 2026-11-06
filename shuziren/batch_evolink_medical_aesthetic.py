#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Iterable, Iterator, Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_DIR = BASE_DIR / "模拟照片原图"
DEFAULT_OUTPUT_DIR = BASE_DIR / "模拟照片结果图"
DEFAULT_CONFIG_PATH = BASE_DIR / "evolink_config.json"
DEFAULT_AESTHETIC_PROMPT_PATH = BASE_DIR / "三庭五眼看脸_不同脸型.md"
DEFAULT_FACE_STYLE_CONTENT_PATH = BASE_DIR / "面部脸型风格美学.md"
DEFAULT_REPORT_NAME = "index.html"
DEFAULT_API_BASE_URL = "https://api.evolink.ai/v1"
DEFAULT_TEXT_API_BASE_URL = "https://direct.evolink.ai/v1"
DEFAULT_KIMI_API_BASE_URL = "https://api.moonshot.cn/v1"
DEFAULT_UPLOAD_URL = "https://files-api.evolink.ai/api/v1/files/upload/stream"
DEFAULT_MODEL = "gpt-image-2"
DEFAULT_TEXT_MODEL = "gpt-5.1"
DEFAULT_KIMI_MODEL = "kimi-k2.6"
DEFAULT_SIZE = "auto"
DEFAULT_UPLOAD_TIMEOUT = 300
DEFAULT_KIMI_TEMPERATURE = 1.0
DEFAULT_KIMI_MAX_TOKENS = 32768
SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
GENERATE_MODES = ("all", "images", "aesthetic")
GENERATE_IMAGE_MODES = {"all", "images"}
GENERATE_AESTHETIC_MODES = {"all", "aesthetic"}
DEFAULT_HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, image/*, */*",
}

DEFAULT_GENDER = "female"
GENDER_LABELS = {"female": "女性", "male": "男性"}
FACE_STYLES_BY_GENDER = {
    "female": ["幼态脸", "高级脸", "混血脸", "自然妈生脸", "成熟脸", "韩系水光脸"],
    "male": ["狼狗脸", "奶狗脸", "盐系脸", "自然妈生脸"],
}
FACE_STYLES = FACE_STYLES_BY_GENDER[DEFAULT_GENDER]
REPORT_FACE_STYLES = ["高级脸", "幼态脸", "成熟脸", "混血脸", "韩系水光脸"]
INLINE_REPORT_FACE_STYLES = {
    style
    for styles in FACE_STYLES_BY_GENDER.values()
    for style in styles
    if style != "自然妈生脸"
}
PROMPT_TEMPLATE = (
    "你是一个医美的美学设计师，这个客户希望往{face_style}的方向去整形，"
    "请你根据{face_style}的理解，给用户生成一张模拟整形效果后的照片。"
    "图上不要有任何的文字以及术前图，要保证人物的真实感。"
)


@dataclass(frozen=True)
class GenerationJob:
    source_path: Path
    output_path: Path
    face_style: str
    prompt: str
    source_image_url: str | None = None


@dataclass(frozen=True)
class GenerationResult:
    job: GenerationJob
    success: bool
    attempts: int
    error: str | None = None


@dataclass(frozen=True)
class AestheticPlanJob:
    source_path: Path
    output_path: Path
    face_style: str
    prompt: str
    source_image_url: str


@dataclass(frozen=True)
class AestheticPlanResult:
    job: AestheticPlanJob
    success: bool
    attempts: int
    error: str | None = None


class ImageGenerationClient(Protocol):
    def generate_image(
        self,
        source_image_path: Path,
        prompt: str,
        source_image_url: str | None = None,
    ) -> bytes:
        """Return generated image bytes for one source image and prompt."""


class AestheticPlanClient(Protocol):
    def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
        """Return a markdown aesthetic plan for one source image and prompt."""


class SourceUrlResolver(Protocol):
    def resolve(self, source_path: Path) -> str:
        """Return a publicly reachable URL for a local source image."""


class SourceUrlBaseResolver:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/") + "/"

    def resolve(self, source_path: Path) -> str:
        return self.base_url + quote(source_path.name)


class UploadCommandSourceUrlResolver:
    def __init__(self, command_template: str) -> None:
        self.command_template = command_template

    def resolve(self, source_path: Path) -> str:
        command = self.command_template.format(
            path=str(source_path),
            filename=source_path.name,
        )
        completed = subprocess.run(
            shlex.split(command),
            check=True,
            capture_output=True,
            text=True,
        )
        for line in completed.stdout.splitlines():
            url = line.strip()
            if url.startswith(("http://", "https://")):
                return url
        raise RuntimeError(f"上传命令未输出图片 URL: {source_path}")


class LocalImageDataUrlResolver:
    def resolve(self, source_path: Path) -> str:
        return image_path_to_data_url(source_path)


class EvolinkUploadClient:
    def __init__(
        self,
        *,
        api_key: str,
        upload_url: str = DEFAULT_UPLOAD_URL,
        request_timeout: int = DEFAULT_UPLOAD_TIMEOUT,
    ) -> None:
        self.api_key = api_key
        self.upload_url = upload_url
        self.request_timeout = request_timeout

    def upload_file(self, source_path: Path) -> str:
        data = http_post_multipart_json(
            self.upload_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            file_field_name="file",
            file_path=source_path,
            timeout=self.request_timeout,
        )
        file_url = first_uploaded_file_url(data)
        if not file_url:
            raise RuntimeError(f"上传成功但未返回文件 URL: {compact_payload(data)}")
        return file_url


class EvolinkUploadSourceUrlResolver:
    def __init__(
        self,
        upload_client: EvolinkUploadClient,
        *,
        max_attempts: int = 0,
        retry_delay_seconds: float = 5,
    ) -> None:
        self.upload_client = upload_client
        self.cache: dict[Path, str] = {}
        self.max_attempts = max_attempts
        self.retry_delay_seconds = retry_delay_seconds

    def resolve(self, source_path: Path) -> str:
        source_path = source_path.resolve()
        if source_path not in self.cache:
            self.cache[source_path] = self.upload_file_with_retry(source_path)
        return self.cache[source_path]

    def upload_file_with_retry(self, source_path: Path) -> str:
        attempts = 0
        while self.max_attempts <= 0 or attempts < self.max_attempts:
            attempts += 1
            try:
                return self.upload_client.upload_file(source_path)
            except Exception as exc:
                if not is_retryable_upload_error(exc):
                    raise
                if self.max_attempts > 0 and attempts >= self.max_attempts:
                    raise
                if self.retry_delay_seconds > 0:
                    time.sleep(self.retry_delay_seconds)
        raise RuntimeError(f"上传失败: {source_path}")


def is_retryable_upload_error(error: Exception) -> bool:
    message = str(error).lower()
    return (
        "timed out" in message
        or "timeout" in message
        or "网络请求失败" in message
        or "urlopen error" in message
    )


class EvolinkImageClient:
    def __init__(
        self,
        *,
        api_key: str,
        api_base_url: str = DEFAULT_API_BASE_URL,
        model: str = DEFAULT_MODEL,
        size: str = DEFAULT_SIZE,
        request_timeout: int = 60,
        poll_interval_seconds: int = 2,
        poll_timeout_seconds: int = 300,
    ) -> None:
        self.api_key = api_key
        self.api_base_url = api_base_url.rstrip("/")
        self.model = model
        self.size = size
        self.request_timeout = request_timeout
        self.poll_interval_seconds = poll_interval_seconds
        self.poll_timeout_seconds = poll_timeout_seconds

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def generate_image(
        self,
        source_image_path: Path,
        prompt: str,
        source_image_url: str | None = None,
    ) -> bytes:
        if not source_image_url:
            raise RuntimeError(
                "Evolink 的 image_urls 需要公网可访问图片 URL，"
                "请设置 --source-url-base 或 --upload-command。"
            )

        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "size": self.size,
            "image_urls": [source_image_url],
        }

        data = http_post_json(
            f"{self.api_base_url}/images/generations",
            headers=self.headers,
            payload=payload,
            timeout=self.request_timeout,
        )
        image_ref = first_image_reference(data)
        if image_ref:
            return self.read_image_reference(image_ref)

        task_id = data.get("id") or data.get("task_id")
        if not task_id:
            raise RuntimeError(f"Evolink 未返回任务 ID 或图片结果: {compact_payload(data)}")
        return self.wait_for_task(str(task_id))

    def wait_for_task(self, task_id: str) -> bytes:
        status_url = f"{self.api_base_url}/tasks/{task_id}"
        deadline = time.time() + self.poll_timeout_seconds

        while time.time() < deadline:
            time.sleep(self.poll_interval_seconds)
            data = http_get_json(
                status_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=self.request_timeout,
            )
            status = str(data.get("status", "")).lower()

            if status in {"completed", "succeeded", "success"}:
                image_ref = first_image_reference(data)
                if not image_ref:
                    raise RuntimeError(f"任务完成但未返回图片: {compact_payload(data)}")
                return self.read_image_reference(image_ref)

            if status in {"failed", "cancelled", "canceled", "error"}:
                raise RuntimeError(f"任务失败: {compact_payload(data)}")

        raise TimeoutError(f"任务 {task_id} 等待超过 {self.poll_timeout_seconds} 秒")

    def read_image_reference(self, image_ref: str) -> bytes:
        if image_ref.startswith("data:image/"):
            return decode_data_url(image_ref)

        parsed = urlparse(image_ref)
        if parsed.scheme in {"http", "https"}:
            return http_get_bytes(image_ref, timeout=self.request_timeout)

        try:
            return base64.b64decode(image_ref, validate=True)
        except Exception as exc:
            raise RuntimeError(f"无法识别图片结果格式: {image_ref[:120]}") from exc


class EvolinkAestheticClient:
    def __init__(
        self,
        *,
        api_key: str,
        text_api_base_url: str = DEFAULT_TEXT_API_BASE_URL,
        model: str = DEFAULT_TEXT_MODEL,
        request_timeout: int = 120,
    ) -> None:
        self.api_key = api_key
        self.text_api_base_url = text_api_base_url.rstrip("/")
        self.model = model
        self.request_timeout = request_timeout

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": source_image_url},
                        },
                    ],
                }
            ],
            "temperature": 0.8,
        }
        data = http_post_json(
            f"{self.text_api_base_url}/chat/completions",
            headers=self.headers,
            payload=payload,
            timeout=self.request_timeout,
        )
        text = first_chat_text(data)
        if not text:
            raise RuntimeError(f"文本模型未返回美学方案: {compact_payload(data)}")
        return text


class KimiAestheticClient:
    def __init__(
        self,
        *,
        api_key: str,
        api_base_url: str = DEFAULT_KIMI_API_BASE_URL,
        model: str = DEFAULT_KIMI_MODEL,
        temperature: float = DEFAULT_KIMI_TEMPERATURE,
        max_tokens: int = DEFAULT_KIMI_MAX_TOKENS,
        openai_client: Any | None = None,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.openai_client = openai_client or build_moonshot_client(
            api_key=api_key,
            api_base_url=api_base_url,
        )

    def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
        response = self.openai_client.chat.completions.create(
            model=self.model,
            messages=build_kimi_aesthetic_messages(
                prompt=prompt,
                front_image_url=source_image_url,
            ),
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=0.95,
            extra_body={"thinking": {"type": "enabled"}},
        )
        text = first_openai_response_text(response)
        if not text:
            raise RuntimeError("Kimi 未返回美学方案")
        return text


def build_moonshot_client(*, api_key: str, api_base_url: str) -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("缺少 openai 依赖，请先运行：pip install openai") from exc

    return OpenAI(api_key=api_key, base_url=api_base_url)


def build_kimi_aesthetic_messages(
    *,
    prompt: str,
    front_image_url: str,
) -> list[dict[str, Any]]:
    return [
        {
            "role": "system",
            "content": prompt,
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "请根据这张正面照片完成美学分析。"
                        "报告中的侧面轮廓内容也请按提示词结构正常生成，"
                        "可结合正面可见信息和医美审美判断给出方案。"
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {"url": front_image_url},
                },
            ],
        },
    ]


def decode_data_url(data_url: str) -> bytes:
    try:
        _, encoded = data_url.split(",", 1)
    except ValueError as exc:
        raise ValueError("图片 data URL 格式不正确") from exc
    return base64.b64decode(encoded)


def image_path_to_data_url(image_path: Path) -> str:
    mime_type = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def http_post_json(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: int,
) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=body, headers=with_default_headers(headers), method="POST")
    return decode_json_response(open_request(request, timeout=timeout))


def http_post_multipart_json(
    url: str,
    *,
    headers: dict[str, str],
    file_field_name: str,
    file_path: Path,
    timeout: int,
) -> dict[str, Any]:
    boundary = f"----codex-evolink-{uuid.uuid4().hex}"
    body = build_multipart_file_body(
        boundary=boundary,
        field_name=file_field_name,
        file_path=file_path,
    )
    multipart_headers = {
        **with_default_headers(headers),
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }
    request = Request(url, data=body, headers=multipart_headers, method="POST")
    return decode_json_response(open_request(request, timeout=timeout))


def build_multipart_file_body(
    *,
    boundary: str,
    field_name: str,
    file_path: Path,
) -> bytes:
    mime_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    header = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field_name}"; '
        f'filename="{file_path.name}"\r\n'
        f"Content-Type: {mime_type}\r\n"
        "\r\n"
    ).encode("utf-8")
    footer = f"\r\n--{boundary}--\r\n".encode("utf-8")
    return header + file_path.read_bytes() + footer


def http_get_json(url: str, *, headers: dict[str, str], timeout: int) -> dict[str, Any]:
    request = Request(url, headers=with_default_headers(headers), method="GET")
    return decode_json_response(open_request(request, timeout=timeout))


def http_get_bytes(url: str, *, timeout: int) -> bytes:
    request = Request(url, headers=with_default_headers({}), method="GET")
    return open_request(request, timeout=timeout)


def with_default_headers(headers: dict[str, str]) -> dict[str, str]:
    return {**DEFAULT_HTTP_HEADERS, **headers}


def open_request(request: Request, *, timeout: int) -> bytes:
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.read()
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body[:500]}") from exc
    except URLError as exc:
        raise RuntimeError(f"网络请求失败: {exc}") from exc


def decode_json_response(body: bytes) -> dict[str, Any]:
    text = body.decode("utf-8", errors="replace")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise RuntimeError(f"接口未返回 JSON: {text[:500]}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"接口返回格式不是对象: {compact_payload(data)}")
    return data


def compact_payload(payload: Any, limit: int = 800) -> str:
    text = repr(payload)
    if len(text) <= limit:
        return text
    return text[:limit] + "...[truncated]"


def first_image_reference(payload: Any) -> str | None:
    for item in iter_image_items(payload):
        if isinstance(item, str) and item.strip():
            return item.strip()
        if not isinstance(item, dict):
            continue
        for key in ("url", "image_url", "b64_json", "base64", "data"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def first_uploaded_file_url(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None

    candidates: list[Any] = []
    data = payload.get("data")
    if isinstance(data, dict):
        candidates.append(data)
    candidates.append(payload)

    for item in candidates:
        for key in ("file_url", "download_url", "url"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def first_chat_text(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None

    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        first_choice = choices[0]
        if isinstance(first_choice, dict):
            message = first_choice.get("message")
            if isinstance(message, dict):
                content = message.get("content")
                return normalize_text_content(content)
            text = first_choice.get("text")
            if isinstance(text, str) and text.strip():
                return text.strip()

    text = payload.get("output_text")
    if isinstance(text, str) and text.strip():
        return text.strip()
    return None


def first_openai_response_text(response: Any) -> str | None:
    if isinstance(response, dict):
        return first_chat_text(response)

    choices = dynamic_value(response, "choices")
    if isinstance(choices, list) and choices:
        first_choice = choices[0]
        message = dynamic_value(first_choice, "message")
        content = dynamic_value(message, "content")
        text = normalize_text_content(content)
        if text:
            return text

        text = dynamic_value(first_choice, "text")
        if isinstance(text, str) and text.strip():
            return text.strip()

    text = dynamic_value(response, "output_text")
    if isinstance(text, str) and text.strip():
        return text.strip()
    return None


def dynamic_value(obj: Any, key: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def normalize_text_content(content: Any) -> str | None:
    if isinstance(content, str) and content.strip():
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str) and text.strip():
                    parts.append(text.strip())
        if parts:
            return "\n".join(parts)
    return None


def iter_image_items(payload: Any):
    if isinstance(payload, str):
        yield payload
        return

    if isinstance(payload, list):
        for item in payload:
            yield from iter_image_items(item)
        return

    if not isinstance(payload, dict):
        return

    for key in ("data", "results", "images", "output"):
        value = payload.get(key)
        if isinstance(value, (list, dict)):
            yield from iter_image_items(value)

    yield payload


def discover_source_images(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"原图文件夹不存在: {input_dir}")
    if not input_dir.is_dir():
        raise NotADirectoryError(f"原图路径不是文件夹: {input_dir}")

    return sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_SUFFIXES
    )


def build_prompt(face_style: str) -> str:
    return PROMPT_TEMPLATE.format(face_style=face_style)


def load_aesthetic_prompt_template(prompt_path: Path) -> str:
    if not prompt_path.exists():
        raise FileNotFoundError(f"美学方案提示词文件不存在: {prompt_path}")
    return prompt_path.read_text(encoding="utf-8")


def normalize_face_style_heading(line: str) -> str:
    heading = line.lstrip("#").strip().strip("*").strip()
    heading = re.sub(r"^[一二三四五六七八九十]+[、.．]\s*", "", heading)
    return heading.strip().strip("*").strip()


def select_face_styles(gender: str, face_styles: list[str] | None = None) -> list[str]:
    if gender not in FACE_STYLES_BY_GENDER:
        raise ValueError(f"未知性别配置: {gender}")
    available = FACE_STYLES_BY_GENDER[gender]
    styles = available if face_styles is None else face_styles
    if not styles:
        raise ValueError("至少选择一个脸型")
    invalid = [style for style in styles if style not in available]
    if invalid:
        raise ValueError(f"{GENDER_LABELS[gender]}不支持脸型: {', '.join(invalid)}")
    return list(dict.fromkeys(styles))


def iter_face_style_sections(
    lines: Iterable[str],
    face_styles: list[str],
    *,
    gender: str = DEFAULT_GENDER,
) -> Iterator[tuple[str, str]]:
    requested_styles = set(face_styles)
    gender_label = GENDER_LABELS[gender]
    current_gender: str | None = None
    current_style: str | None = None
    style_level = 0
    current_lines: list[str] = []

    for raw_line in lines:
        line = raw_line.rstrip("\r\n")
        match = re.match(r"^(#{1,6})\s+", line)
        if match:
            level = len(match.group(1))
            heading = normalize_face_style_heading(line)
            if current_style is not None and level <= style_level:
                yield current_style, "\n".join(current_lines).strip()
                current_style = None
                current_lines = []

            if level == 1:
                current_gender = None
            elif level == 2:
                current_gender = heading if heading in GENDER_LABELS.values() else None

            # Grouped documents use ## gender / ### style; legacy files use # style.
            is_style_heading = level == 1 or (level == 3 and current_gender == gender_label)
            if is_style_heading and heading in requested_styles:
                current_style = heading
                style_level = level
                current_lines = [line]
                continue

        if current_style is not None:
            current_lines.append(line)

    if current_style is not None:
        yield current_style, "\n".join(current_lines).strip()


def parse_face_style_contents(
    markdown: str,
    face_styles: list[str],
    *,
    gender: str = DEFAULT_GENDER,
) -> dict[str, str]:
    sections = dict(iter_face_style_sections(markdown.splitlines(), face_styles, gender=gender))
    missing_styles = [face_style for face_style in face_styles if face_style not in sections]
    if missing_styles:
        raise ValueError(f"风格内容文件缺少脸型: {', '.join(missing_styles)}")

    return sections


def load_face_style_contents(
    content_path: Path,
    face_styles: list[str] | None = None,
    *,
    gender: str = DEFAULT_GENDER,
) -> dict[str, str]:
    if not content_path.exists():
        raise FileNotFoundError(f"脸型风格内容文件不存在: {content_path}")
    return parse_face_style_contents(
        content_path.read_text(encoding="utf-8"),
        face_styles if face_styles is not None else select_face_styles(gender),
        gender=gender,
    )


def load_face_style_content(
    content_path: Path,
    face_style: str,
    *,
    gender: str = DEFAULT_GENDER,
) -> str:
    if not content_path.exists():
        raise FileNotFoundError(f"脸型风格内容文件不存在: {content_path}")

    with content_path.open(encoding="utf-8") as stream:
        for _, content in iter_face_style_sections(stream, [face_style], gender=gender):
            return content

    raise ValueError(f"风格内容文件缺少脸型（{GENDER_LABELS[gender]}）: {face_style}")


def build_aesthetic_prompt(
    prompt_template: str,
    face_style: str,
    face_style_contents: Mapping[str, str] | None = None,
    *,
    face_style_content: str | None = None,
    gender: str = DEFAULT_GENDER,
) -> str:
    if face_style_content is None and face_style_contents is not None:
        face_style_content = face_style_contents.get(face_style, "")
        if not face_style_content:
            raise KeyError(f"缺少 {face_style} 的风格美学内容")
    if face_style_content is None:
        face_style_content = ""
    return (
        prompt_template.replace("{gender}", GENDER_LABELS[gender])
        .replace("{face_style}", face_style)
        .replace("{face_style_content}", face_style_content)
    )


def report_name_tag(report_name: str) -> str:
    tag = Path(report_name).stem.strip()
    return tag or "report"


def build_output_path(
    source_path: Path,
    output_dir: Path,
    face_style: str,
    *,
    report_name: str = DEFAULT_REPORT_NAME,
) -> Path:
    return output_dir / f"{source_path.stem}_{report_name_tag(report_name)}_{face_style}.png"


def build_aesthetic_plan_path(
    source_path: Path,
    output_dir: Path,
    face_style: str,
    *,
    report_name: str = DEFAULT_REPORT_NAME,
) -> Path:
    return output_dir / (
        f"{source_path.stem}_{report_name_tag(report_name)}_{face_style}_美学方案.md"
    )


def build_jobs(
    input_dir: Path,
    output_dir: Path,
    *,
    overwrite: bool = True,
    report_name: str = DEFAULT_REPORT_NAME,
    face_styles: list[str] | None = None,
    gender: str = DEFAULT_GENDER,
    source_url_resolver: SourceUrlResolver | None = None,
) -> list[GenerationJob]:
    styles = select_face_styles(gender, face_styles)
    jobs: list[GenerationJob] = []

    for source_path in discover_source_images(input_dir):
        source_image_url = (
            source_url_resolver.resolve(source_path)
            if source_url_resolver
            else None
        )
        for face_style in styles:
            output_path = build_output_path(
                source_path,
                output_dir,
                face_style,
                report_name=report_name,
            )
            if output_path.exists() and not overwrite:
                continue
            jobs.append(
                GenerationJob(
                    source_path=source_path,
                    output_path=output_path,
                    face_style=face_style,
                    prompt=build_prompt(face_style),
                    source_image_url=source_image_url,
                )
            )

    return jobs


def build_aesthetic_plan_jobs(
    input_dir: Path,
    output_dir: Path,
    *,
    prompt_template: str,
    face_style_content_path: Path | None = None,
    face_style_contents: Mapping[str, str] | None = None,
    overwrite: bool = True,
    report_name: str = DEFAULT_REPORT_NAME,
    face_styles: list[str] | None = None,
    gender: str = DEFAULT_GENDER,
    single: bool = False,
    source_url_resolver: SourceUrlResolver | None = None,
) -> list[AestheticPlanJob]:
    styles = select_face_styles(gender, face_styles)
    jobs: list[AestheticPlanJob] = []
    resolver = source_url_resolver or LocalImageDataUrlResolver()
    face_style_content_cache: dict[str, str] = {}

    for source_path in discover_source_images(input_dir):
        source_image_url = resolver.resolve(source_path)
        for face_style in styles:
            output_path = build_aesthetic_plan_path(
                source_path,
                output_dir,
                face_style,
                report_name=report_name,
            )
            if output_path.exists() and not overwrite:
                continue
            face_style_content = None
            if face_style_content_path is not None:
                if face_style not in face_style_content_cache:
                    face_style_content_cache[face_style] = load_face_style_content(
                        face_style_content_path,
                        face_style,
                        gender=gender,
                    )
                face_style_content = face_style_content_cache[face_style]
            jobs.append(
                AestheticPlanJob(
                    source_path=source_path,
                    output_path=output_path,
                    face_style=face_style,
                    prompt=build_aesthetic_prompt(
                        prompt_template,
                        face_style,
                        face_style_contents,
                        face_style_content=face_style_content,
                        gender=gender,
                    ),
                    source_image_url=source_image_url,
                )
            )
            if single:
                return jobs

    return jobs


def generate_one_job(
    job: GenerationJob,
    *,
    client: ImageGenerationClient,
    max_attempts: int = 0,
    retry_delay_seconds: float = 5,
    on_success: Callable[[], None] | None = None,
) -> GenerationResult:
    attempts = 0
    last_error: str | None = None

    while max_attempts <= 0 or attempts < max_attempts:
        attempts += 1
        try:
            image_bytes = client.generate_image(
                job.source_path,
                job.prompt,
                job.source_image_url,
            )
            if not image_bytes:
                raise RuntimeError("接口返回了空图片")
            atomic_write_bytes(job.output_path, image_bytes)
            if on_success:
                on_success()
            return GenerationResult(job=job, success=True, attempts=attempts)
        except Exception as exc:
            last_error = str(exc)
            if max_attempts > 0 and attempts >= max_attempts:
                break
            if retry_delay_seconds > 0:
                time.sleep(retry_delay_seconds)

    return GenerationResult(
        job=job,
        success=False,
        attempts=attempts,
        error=last_error,
    )


def generate_one_aesthetic_plan(
    job: AestheticPlanJob,
    *,
    client: AestheticPlanClient,
    max_attempts: int = 0,
    retry_delay_seconds: float = 5,
    on_success: Callable[[], None] | None = None,
) -> AestheticPlanResult:
    attempts = 0
    last_error: str | None = None

    while max_attempts <= 0 or attempts < max_attempts:
        attempts += 1
        try:
            markdown = client.generate_plan(
                source_image_url=job.source_image_url,
                prompt=job.prompt,
            )
            if not markdown.strip():
                raise RuntimeError("文本模型返回了空美学方案")
            atomic_write_text(job.output_path, markdown)
            if on_success:
                on_success()
            return AestheticPlanResult(job=job, success=True, attempts=attempts)
        except Exception as exc:
            last_error = str(exc)
            if max_attempts > 0 and attempts >= max_attempts:
                break
            if retry_delay_seconds > 0:
                time.sleep(retry_delay_seconds)

    return AestheticPlanResult(
        job=job,
        success=False,
        attempts=attempts,
        error=last_error,
    )


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp")
    tmp_path.write_bytes(content)
    tmp_path.replace(path)


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


def render_report(
    *,
    source_images: list[Path],
    output_dir: Path,
    report_path: Path,
    face_styles: list[str] | None = None,
) -> Path:
    styles = REPORT_FACE_STYLES if face_styles is None else face_styles
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for source_path in source_images:
        cells = [
            image_cell(
                relative_path_for_html(report_path.parent, source_path),
                source_path.name,
            )
        ]
        for face_style in styles:
            result_path = resolve_result_image_path(
                source_path=source_path,
                output_dir=output_dir,
                face_style=face_style,
                report_name=report_path.name,
            )
            plan_path = build_aesthetic_plan_path(
                source_path,
                output_dir,
                face_style,
                report_name=report_path.name,
            )
            plan_html = None
            if face_style in INLINE_REPORT_FACE_STYLES and plan_path.exists():
                plan_html = render_markdown(plan_path.read_text(encoding="utf-8").strip())

            if result_path.exists():
                cells.append(
                    result_image_cell(
                        relative_path_for_html(report_path.parent, result_path),
                        result_path.name,
                        report_html=plan_html,
                    )
                )
            elif plan_path.exists():
                cells.append(missing_cell(report_html=plan_html))
            else:
                cells.append('<td class="missing">未生成</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")

    headers = "".join(
        f"<th>{html.escape(title)}</th>"
        for title in ["原始照片", *styles]
    )
    body = "\n".join(rows)
    document = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>医美模拟效果图</title>
  <style>
    body {{
      margin: 0;
      background: #ffffff;
      color: #1f2933;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    .wrap {{
      box-sizing: border-box;
      width: 100%;
      padding: 12px;
      overflow-x: hidden;
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      min-width: 0;
      table-layout: fixed;
      border: 1px solid #d9dee7;
    }}
    th {{
      background: #f3f4f6;
      border: 1px solid #d9dee7;
      font-size: 18px;
      font-weight: 700;
      padding: 14px 12px;
      text-align: left;
    }}
    td {{
      border: 1px solid #d9dee7;
      padding: 10px;
      vertical-align: top;
      background: #fff;
    }}
    img {{
      display: block;
      width: 100%;
      max-height: 360px;
      object-fit: contain;
      background: #f8fafc;
    }}
    .missing {{
      color: #9aa4b2;
      font-size: 15px;
      text-align: center;
      vertical-align: middle;
    }}
    .inline-report {{
      margin-top: 10px;
      border-top: 1px solid #e2e8f0;
      padding-top: 10px;
    }}
    .markdown-report {{
      max-height: 560px;
      overflow: auto;
      overflow-wrap: break-word;
      word-break: break-word;
      border: 1px solid #e2e8f0;
      border-radius: 6px;
      padding: 13px 14px 16px;
      color: #111827;
      font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      font-size: 14px;
      line-height: 1.76;
      background: #fbfcfe;
    }}
    .markdown-report h1,
    .markdown-report h2,
    .markdown-report h3,
    .markdown-report h4 {{
      color: #0f172a;
      line-height: 1.35;
      margin: 1.1em 0 0.5em;
      font-weight: 800;
    }}
    .markdown-report h1:first-child,
    .markdown-report h2:first-child,
    .markdown-report h3:first-child {{
      margin-top: 0;
    }}
    .markdown-report h1 {{
      font-size: 20px;
      padding-bottom: 8px;
      border-bottom: 1px solid #e2e8f0;
    }}
    .markdown-report h2 {{
      font-size: 18px;
      padding-left: 9px;
      border-left: 3px solid #2563eb;
    }}
    .markdown-report h3 {{
      font-size: 16px;
      color: #1f2937;
    }}
    .markdown-report h4 {{
      font-size: 15px;
      color: #334155;
    }}
    .markdown-report p {{
      margin: 0.72em 0;
    }}
    .markdown-report strong {{
      font-weight: 800;
      color: #0f172a;
      background: linear-gradient(180deg, transparent 62%, #dbeafe 0);
      padding: 0 2px;
    }}
    .markdown-report ul,
    .markdown-report ol {{
      margin: 0.55em 0 0.85em;
      padding-left: 1.25em;
    }}
    .markdown-report li {{
      margin: 0.32em 0;
      padding-left: 0.1em;
    }}
    .markdown-report hr {{
      border: 0;
      border-top: 1px solid #e2e8f0;
      margin: 18px 0;
    }}
    .markdown-report code {{
      background: #f1f5f9;
      border: 1px solid #e2e8f0;
      border-radius: 4px;
      padding: 1px 5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.92em;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <table>
      <thead>
        <tr>{headers}</tr>
      </thead>
      <tbody>
        {body}
      </tbody>
    </table>
  </div>
</body>
</html>
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(document, encoding="utf-8")
    return report_path


def resolve_result_image_path(
    *,
    source_path: Path,
    output_dir: Path,
    face_style: str,
    report_name: str,
) -> Path:
    candidates = [
        build_output_path(
            source_path,
            output_dir,
            face_style,
            report_name=report_name,
        ),
        output_dir / f"{source_path.stem}_{face_style}.png",
    ]
    if face_style == "自然妈生脸":
        candidates.append(output_dir / f"{source_path.stem}_自然原生脸.png")

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def json_for_script_tag(value: Any) -> str:
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def render_markdown(markdown: str) -> str:
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parts: list[str] = []
    paragraph: list[str] = []
    list_type: str | None = None

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            parts.append(
                "<p>"
                + "<br>\n".join(render_inline_markdown(line) for line in paragraph)
                + "</p>"
            )
            paragraph = []

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            parts.append(f"</{list_type}>")
            list_type = None

    def open_list(next_list_type: str) -> None:
        nonlocal list_type
        if list_type != next_list_type:
            close_list()
            parts.append(f"<{next_list_type}>")
            list_type = next_list_type

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            close_list()
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            parts.append(f"<h{level}>{render_inline_markdown(heading.group(2))}</h{level}>")
            continue

        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            flush_paragraph()
            close_list()
            parts.append("<hr>")
            continue

        bullet = re.match(r"^[-+*]\s+(.*)$", stripped)
        if bullet:
            flush_paragraph()
            open_list("ul")
            parts.append(f"<li>{render_inline_markdown(bullet.group(1))}</li>")
            continue

        ordered = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if ordered:
            flush_paragraph()
            open_list("ol")
            parts.append(f"<li>{render_inline_markdown(ordered.group(1))}</li>")
            continue

        close_list()
        paragraph.append(stripped)

    flush_paragraph()
    close_list()
    return "\n".join(parts)


def render_inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def image_cell(relative_src: str, alt_text: str) -> str:
    return (
        "<td>"
        f'<img src="{html.escape(relative_src)}" alt="{html.escape(alt_text)}">'
        "</td>"
    )


def result_image_cell(
    relative_src: str,
    alt_text: str,
    *,
    report_html: str | None = None,
) -> str:
    return (
        "<td>"
        f'<img src="{html.escape(relative_src)}" alt="{html.escape(alt_text)}">'
        f"{inline_report_html(report_html)}"
        "</td>"
    )


def missing_cell(*, report_html: str | None = None) -> str:
    return (
        '<td class="missing">'
        "未生成"
        f"{inline_report_html(report_html)}"
        "</td>"
    )


def inline_report_html(report_html: str | None) -> str:
    if not report_html:
        return ""
    return f'<section class="inline-report"><div class="markdown-report">{report_html}</div></section>'


def missing_cell_with_report_button(*, report_key: str, report_title: str) -> str:
    return (
        '<td class="missing">'
        "未生成"
        f"{report_button(report_key=report_key, report_title=report_title)}"
        "</td>"
    )


def report_button(*, report_key: str, report_title: str) -> str:
    return (
        '<button class="report-button" type="button" '
        f'data-report-key="{html.escape(report_key)}" '
        f'data-report-title="{html.escape(report_title)}">'
        "查看美学报告"
        "</button>"
    )


def report_button_key(source_path: Path, face_style: str) -> str:
    return f"{source_path.name}::{face_style}"


def report_button_title(source_path: Path, face_style: str) -> str:
    return f"{source_path.name} {face_style} 美学报告"


def build_source_aesthetic_markdown(
    *,
    source_path: Path,
    output_dir: Path,
    report_name: str,
) -> str:
    sections: list[str] = []
    for face_style in FACE_STYLES:
        plan_path = build_aesthetic_plan_path(
            source_path,
            output_dir,
            face_style,
            report_name=report_name,
        )
        if plan_path.exists():
            content = plan_path.read_text(encoding="utf-8").strip()
        else:
            content = "未生成"
        sections.append(f"# {face_style}\n\n{content}")
    return "\n\n---\n\n".join(sections)


def relative_path_for_html(base_dir: Path, path: Path) -> str:
    relative = os.path.relpath(path, start=base_dir)
    return Path(relative).as_posix()


def load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise RuntimeError(f"配置文件不是合法 JSON: {config_path}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"配置文件顶层必须是 JSON 对象: {config_path}")
    return data


def read_api_key(args: argparse.Namespace) -> str | None:
    cli_or_env_key = args.api_key or os.getenv("EVOLINK_API_KEY")
    if cli_or_env_key:
        return cli_or_env_key.strip()

    config = load_config(args.config)
    api_key = str(config.get("api_key", "")).strip()
    if api_key and not api_key.startswith("请在这里填写"):
        return api_key
    return None


def read_kimi_api_key() -> str | None:
    api_key = os.getenv("MOONSHOT_API_KEY", "").strip()
    return api_key or None


def run_batch(
    *,
    input_dir: Path,
    output_dir: Path,
    client: ImageGenerationClient | None,
    aesthetic_client: AestheticPlanClient | None,
    aesthetic_prompt_template: str | None,
    max_workers: int,
    max_attempts: int,
    retry_delay_seconds: float,
    overwrite: bool,
    report_name: str,
    source_url_resolver: SourceUrlResolver | None,
    generate_mode: str = "all",
    aesthetic_face_style_content_path: Path | None = None,
    aesthetic_face_style_contents: Mapping[str, str] | None = None,
    single: bool = False,
    gender: str = DEFAULT_GENDER,
    face_styles: list[str] | None = None,
) -> list[GenerationResult | AestheticPlanResult]:
    if generate_mode not in GENERATE_MODES:
        raise ValueError(f"未知生成模式: {generate_mode}")
    styles = select_face_styles(gender, face_styles)
    report_styles = (
        REPORT_FACE_STYLES
        if gender == DEFAULT_GENDER
        else styles
    )

    source_images = discover_source_images(input_dir)
    if not source_images:
        raise RuntimeError(f"没有在原图文件夹中找到图片: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    jobs: list[GenerationJob] = []
    plan_jobs: list[AestheticPlanJob] = []

    if generate_mode in GENERATE_IMAGE_MODES:
        if client is None:
            raise RuntimeError("生成图片需要图片生成客户端")
        jobs = build_jobs(
            input_dir,
            output_dir,
            overwrite=overwrite,
            report_name=report_name,
            source_url_resolver=source_url_resolver,
            face_styles=styles,
            gender=gender,
        )
        if single:
            jobs = jobs[:1]

    if generate_mode in GENERATE_AESTHETIC_MODES:
        if aesthetic_client is None:
            raise RuntimeError("生成美学方案需要文本生成客户端")
        if aesthetic_prompt_template is None:
            raise RuntimeError("生成美学方案需要提示词模板")
        plan_jobs = build_aesthetic_plan_jobs(
            input_dir,
            output_dir,
            prompt_template=aesthetic_prompt_template,
            face_style_content_path=aesthetic_face_style_content_path,
            face_style_contents=aesthetic_face_style_contents,
            overwrite=overwrite,
            report_name=report_name,
            source_url_resolver=LocalImageDataUrlResolver(),
            face_styles=styles,
            gender=gender,
            single=single,
        )
        if single:
            plan_jobs = plan_jobs[:1]
            if generate_mode == "all":
                jobs = []
            if plan_jobs:
                print("single 模式美学方案请求提示词：")
                print(plan_jobs[0].prompt)

    if not jobs and not plan_jobs:
        report_path = output_dir / report_name
        render_report(
            source_images=source_images,
            output_dir=output_dir,
            report_path=report_path,
            face_styles=report_styles,
        )
        print(f"全部结果已存在，已更新文档: {report_path}")
        return []

    print(f"发现 {len(source_images)} 张原图，需要生成 {len(jobs)} 张结果图、{len(plan_jobs)} 份美学方案。")
    print(f"并发数: {max_workers}，重试策略: {'不限次数' if max_attempts <= 0 else max_attempts}")

    report_path = output_dir / report_name
    report_lock = Lock()

    def refresh_report() -> None:
        with report_lock:
            render_report(
                source_images=source_images,
                output_dir=output_dir,
                report_path=report_path,
                face_styles=report_styles,
            )

    refresh_report()
    print(f"结果文档已初始化: {report_path}")

    results: list[GenerationResult | AestheticPlanResult] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(
                generate_one_job,
                job,
                client=client,
                max_attempts=max_attempts,
                retry_delay_seconds=retry_delay_seconds,
                on_success=refresh_report,
            )
            for job in jobs
        ]
        futures.extend(
            executor.submit(
                generate_one_aesthetic_plan,
                job,
                client=aesthetic_client,
                max_attempts=max_attempts,
                retry_delay_seconds=retry_delay_seconds,
                on_success=refresh_report,
            )
            for job in plan_jobs
        )
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            if isinstance(result.job, AestheticPlanJob):
                item_name = result.job.output_path.name
                item_type = "美学方案"
            else:
                item_name = result.job.output_path.name
                item_type = "图片"
            if result.success:
                print(
                    f"完成{item_type}: {item_name} "
                    f"(尝试 {result.attempts} 次)"
                )
            else:
                print(
                    f"失败{item_type}: {item_name} "
                    f"(尝试 {result.attempts} 次) {result.error}"
                )

    refresh_report()
    print(f"结果文档已生成: {report_path}")
    return results


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批量生成客户医美模拟效果图")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--aesthetic-prompt", type=Path, default=DEFAULT_AESTHETIC_PROMPT_PATH)
    parser.add_argument("--face-style-content", type=Path, default=DEFAULT_FACE_STYLE_CONTENT_PATH)
    parser.add_argument(
        "--gender", choices=GENDER_LABELS, default=DEFAULT_GENDER,
        help="风格配置性别：female=女性（默认），male=男性；一批原图使用同一配置",
    )
    parser.add_argument(
        "--face-styles", nargs="+",
        help="只生成所选性别下的指定脸型；省略时生成该性别全部脸型",
    )
    parser.add_argument("--report-name", default=DEFAULT_REPORT_NAME)
    parser.add_argument(
        "--generate-mode",
        choices=GENERATE_MODES,
        default="all",
        help="生成内容：all=图片+美学方案，images=只生成图片，aesthetic=只生成美学方案",
    )
    parser.add_argument(
        "--source-url-base",
        default=os.getenv("EVOLINK_SOURCE_URL_BASE"),
        help="原图已公开托管时的 URL 前缀，脚本会拼接文件名",
    )
    parser.add_argument(
        "--upload-command",
        default=os.getenv("EVOLINK_UPLOAD_COMMAND"),
        help="上传本地原图并在 stdout 输出 URL 的命令，可用 {path} 和 {filename}",
    )
    parser.add_argument("--api-key")
    parser.add_argument(
        "--api-base-url",
        default=os.getenv("EVOLINK_API_BASE_URL", DEFAULT_API_BASE_URL),
    )
    parser.add_argument("--model", default=os.getenv("EVOLINK_MODEL", DEFAULT_MODEL))
    parser.add_argument(
        "--text-api-base-url",
        default=os.getenv("EVOLINK_TEXT_API_BASE_URL", DEFAULT_TEXT_API_BASE_URL),
    )
    parser.add_argument("--text-model", default=os.getenv("EVOLINK_TEXT_MODEL", DEFAULT_TEXT_MODEL))
    parser.add_argument(
        "--kimi-api-base-url",
        default=os.getenv("MOONSHOT_API_BASE_URL", DEFAULT_KIMI_API_BASE_URL),
    )
    parser.add_argument("--kimi-model", default=os.getenv("MOONSHOT_MODEL", DEFAULT_KIMI_MODEL))
    parser.add_argument(
        "--kimi-temperature",
        type=float,
        default=float(os.getenv("MOONSHOT_TEMPERATURE", DEFAULT_KIMI_TEMPERATURE)),
    )
    parser.add_argument(
        "--kimi-max-tokens",
        type=int,
        default=int(os.getenv("MOONSHOT_MAX_TOKENS", DEFAULT_KIMI_MAX_TOKENS)),
    )
    parser.add_argument("--size", default=os.getenv("EVOLINK_IMAGE_SIZE", DEFAULT_SIZE))
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=0,
        help="0 表示一直重试直到成功",
    )
    parser.add_argument("--retry-delay-seconds", type=float, default=5)
    parser.add_argument("--request-timeout", type=int, default=60)
    parser.add_argument(
        "--upload-timeout",
        type=int,
        default=int(os.getenv("EVOLINK_UPLOAD_TIMEOUT", DEFAULT_UPLOAD_TIMEOUT)),
    )
    parser.add_argument("--upload-url", default=os.getenv("EVOLINK_UPLOAD_URL", DEFAULT_UPLOAD_URL))
    parser.add_argument("--poll-interval-seconds", type=int, default=2)
    parser.add_argument("--poll-timeout-seconds", type=int, default=300)
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="已有结果图时跳过；默认会重新生成并替换",
    )
    parser.add_argument(
        "--single",
        action="store_true",
        help="调试模式：只生成第一张原图第一个脸型的美学方案，不生成图片",
    )
    args = parser.parse_args(argv)
    try:
        select_face_styles(args.gender, args.face_styles)
    except ValueError as exc:
        parser.error(str(exc))
    return args


def build_source_url_resolver(args: argparse.Namespace) -> SourceUrlResolver | None:
    api_key = getattr(args, "resolved_api_key", None)
    if args.upload_command:
        return UploadCommandSourceUrlResolver(args.upload_command)
    if args.source_url_base:
        return SourceUrlBaseResolver(args.source_url_base)
    if api_key:
        return EvolinkUploadSourceUrlResolver(
            EvolinkUploadClient(
                api_key=api_key,
                upload_url=args.upload_url,
                request_timeout=args.upload_timeout,
            ),
            max_attempts=args.max_attempts,
            retry_delay_seconds=args.retry_delay_seconds,
        )
    return None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    generate_mode = "aesthetic" if args.single else args.generate_mode
    api_key = None
    source_url_resolver = None
    if generate_mode in GENERATE_IMAGE_MODES:
        api_key = read_api_key(args)
        if not api_key:
            print(f"请先在配置文件填写 api_key: {args.config}", file=sys.stderr)
            return 2
        args.resolved_api_key = api_key
        source_url_resolver = build_source_url_resolver(args)
        if not source_url_resolver:
            print(
                "未能初始化原图上传。请检查 api_key，或设置 --source-url-base / --upload-command。",
                file=sys.stderr,
            )
            return 2

    client = None
    if generate_mode in GENERATE_IMAGE_MODES:
        client = EvolinkImageClient(
            api_key=api_key,
            api_base_url=args.api_base_url,
            model=args.model,
            size=args.size,
            request_timeout=args.request_timeout,
            poll_interval_seconds=args.poll_interval_seconds,
            poll_timeout_seconds=args.poll_timeout_seconds,
        )

    aesthetic_client = None
    aesthetic_prompt_template = None
    aesthetic_face_style_content_path = None
    if generate_mode in GENERATE_AESTHETIC_MODES:
        kimi_api_key = read_kimi_api_key()
        if not kimi_api_key:
            print("请先设置环境变量 MOONSHOT_API_KEY", file=sys.stderr)
            return 2
        aesthetic_client = KimiAestheticClient(
            api_key=kimi_api_key,
            api_base_url=args.kimi_api_base_url,
            model=args.kimi_model,
            temperature=args.kimi_temperature,
            max_tokens=args.kimi_max_tokens,
        )
        aesthetic_prompt_template = load_aesthetic_prompt_template(args.aesthetic_prompt)
        aesthetic_face_style_content_path = args.face_style_content

    run_batch(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        client=client,
        aesthetic_client=aesthetic_client,
        aesthetic_prompt_template=aesthetic_prompt_template,
        aesthetic_face_style_content_path=aesthetic_face_style_content_path,
        max_workers=max(1, args.max_workers),
        max_attempts=args.max_attempts,
        retry_delay_seconds=args.retry_delay_seconds,
        overwrite=not args.skip_existing,
        report_name=args.report_name,
        source_url_resolver=source_url_resolver,
        generate_mode=generate_mode,
        single=args.single,
        gender=args.gender,
        face_styles=args.face_styles,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
