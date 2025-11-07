#!/usr/bin/env python3
"""ASR-driven audio slicer for 张菡-问答-新肤源.flac -> 声音剪切 directory."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from pathlib import Path
from typing import List, Sequence
from urllib.parse import unquote, urlsplit, urlunsplit

import dashscope
import requests
from dashscope.audio.asr import Transcription
from pydub import AudioSegment

BASE_DIR = Path(__file__).resolve().parent
FILE_NAME = "张菡-问答-新肤源.flac"
INPUT_PATH = BASE_DIR / FILE_NAME
OUTPUT_DIR = BASE_DIR / "声音剪切"
OUTPUT_NAME_PREFIX = FILE_NAME + "_chunk"

DASHSCOPE_API_KEY = os.getenv(
    "DASHSCOPE_API_KEY", ""
)
ASR_UPLOAD_ENDPOINT = "https://tmpfiles.org/api/v1/upload"
ASR_CACHE_PATH = OUTPUT_DIR / f"{FILE_NAME}_asr_result.json"

MIN_SEG_SECONDS = 10.0
MAX_SEG_SECONDS = 30.0

MIN_SEG_MS = int(MIN_SEG_SECONDS * 1000)
MAX_SEG_MS = int(MAX_SEG_SECONDS * 1000)

if DASHSCOPE_API_KEY:
    dashscope.api_key = DASHSCOPE_API_KEY


def _normalize_signed_url(url: str) -> str:
    parts = urlsplit(url)
    decoded_path = unquote(parts.path)
    return urlunsplit(
        (parts.scheme, parts.netloc, decoded_path, parts.query, parts.fragment)
    )


def _download_transcription_json(url: str) -> dict:
    resp = requests.get(_normalize_signed_url(url), timeout=60)
    resp.raise_for_status()
    return resp.json()


def _upload_audio_for_asr(file_path: Path) -> str:
    with file_path.open("rb") as fh:
        response = requests.post(
            ASR_UPLOAD_ENDPOINT,
            files={"file": (file_path.name, fh, "application/octet-stream")},
            timeout=120,
        )
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(f"Upload failed: {payload}")

    raw_url = payload["data"]["url"]
    parsed = urlsplit(raw_url)
    direct_path = "/dl" + parsed.path
    return urlunsplit(
        ("https", parsed.netloc or "tmpfiles.org", direct_path, "", "")
    )


def _load_cached_asr(cache_path: Path) -> List[dict] | None:
    if not cache_path.exists():
        return None
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if data.get("source") != str(INPUT_PATH.resolve()):
        return None
    cached_mtime = data.get("mtime")
    if cached_mtime is None:
        return None
    if abs(INPUT_PATH.stat().st_mtime - float(cached_mtime)) > 1e-6:
        return None
    return data.get("sentences") or None


def _save_cached_asr(cache_path: Path, sentences: List[dict]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": str(INPUT_PATH.resolve()),
        "mtime": INPUT_PATH.stat().st_mtime,
        "sentences": sentences,
    }
    cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _transcribe_audio_via_asr(file_path: Path) -> List[dict]:
    cached = _load_cached_asr(ASR_CACHE_PATH)
    if cached:
        return cached

    upload_url = _upload_audio_for_asr(file_path)
    response = Transcription.async_call(
        model="paraformer-v2",
        file_urls=[upload_url],
        diarization_enabled=True,
        timestamp_alignment_enabled=True,
    )
    result = Transcription.wait(response)
    if (
        result.status_code != HTTPStatus.OK
        or result.output.get("task_status") != "SUCCEEDED"
    ):
        raise RuntimeError(f"ASR task failed: {result.status_code} {result.message}")

    sentences: List[dict] = []
    for item in result.output.get("results", []):
        transcription_url = item.get("transcription_url")
        if not transcription_url:
            continue
        data = _download_transcription_json(transcription_url)
        for transcript in data.get("transcripts", []):
            sentences.extend(transcript.get("sentences", []))

    if not sentences:
        raise RuntimeError("ASR returned no sentences.")

    _save_cached_asr(ASR_CACHE_PATH, sentences)
    return sentences


def _extract_sentence_ends(sentences: Sequence[dict], duration_ms: int) -> List[int]:
    ends = sorted(
        {
            int(sentence["end_time"])
            for sentence in sentences
            if "end_time" in sentence and 0 < sentence["end_time"] < duration_ms
        }
    )
    if not ends or ends[-1] != duration_ms:
        ends.append(duration_ms)
    return ends


def build_segments(duration_ms: int, cut_points: Sequence[int]) -> List[tuple[int, int]]:
    segments: List[tuple[int, int]] = []
    cut_points = [t for t in cut_points if 0 < t <= duration_ms]
    if not cut_points or cut_points[-1] != duration_ms:
        cut_points.append(duration_ms)

    idx = 0
    start = 0

    while start < duration_ms:
        target_min = start + MIN_SEG_MS
        target_max = min(start + MAX_SEG_MS, duration_ms)
        chosen = None

        while idx < len(cut_points):
            candidate = cut_points[idx]
            if candidate <= start:
                idx += 1
                continue
            if candidate < target_min:
                idx += 1
                continue
            if candidate > target_max:
                break
            chosen = candidate
            idx += 1
            break

        if chosen is None:
            if idx < len(cut_points) and cut_points[idx] > start:
                chosen = cut_points[idx]
                idx += 1
            else:
                chosen = duration_ms

        if chosen - start < MIN_SEG_MS and segments:
            # merge into previous if too short
            prev_start, _ = segments[-1]
            segments[-1] = (prev_start, chosen)
        else:
            segments.append((start, chosen))

        start = chosen

    return segments


def export_segments(
    audio: AudioSegment,
    segments: Sequence[tuple[int, int]],
) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fmt = INPUT_PATH.suffix.lstrip(".") or "wav"

    for idx, (start, end) in enumerate(segments, 1):
        clip = audio[start:end]
        out_path = OUTPUT_DIR / f"{OUTPUT_NAME_PREFIX}_{idx:03d}.{fmt}"
        clip.export(out_path, format=fmt)
        print(f"Saved {out_path} ({(end - start) / 1000:.1f}s)")


def main() -> None:
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Input audio not found: {INPUT_PATH}")
    if not DASHSCOPE_API_KEY:
        raise RuntimeError("DASHSCOPE_API_KEY 未配置，无法调用 ASR。")

    audio = AudioSegment.from_file(INPUT_PATH).set_channels(1)
    sentences = _transcribe_audio_via_asr(INPUT_PATH)
    print(f"Loaded {len(sentences)} ASR sentences for guiding cuts.")

    cut_points = _extract_sentence_ends(sentences, len(audio))
    segments = build_segments(len(audio), cut_points)
    export_segments(audio, segments)


if __name__ == "__main__":
    main()
