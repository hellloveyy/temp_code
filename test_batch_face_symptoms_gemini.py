import json
import unittest
from pathlib import Path
from unittest import mock

import batch_face_symptoms_gemini as mod


class BatchFaceSymptomsGeminiTests(unittest.TestCase):
    def test_default_prompt_uses_face_aesthetic_framework_but_outputs_symptoms_only(self) -> None:
        self.assertIn("三庭五眼", mod.DEFAULT_PROMPT)
        self.assertIn("四高三低", mod.DEFAULT_PROMPT)
        self.assertIn("五官排列线", mod.DEFAULT_PROMPT)
        self.assertIn("症状列表", mod.DEFAULT_PROMPT)
        self.assertIn("不要输出分析过程", mod.DEFAULT_PROMPT)
        self.assertIn("重点识别范围（JSON数组）", mod.DEFAULT_PROMPT)

    def test_focus_symptom_ranges_are_embedded_as_json_array(self) -> None:
        self.assertEqual(len(mod.FOCUS_SYMPTOM_RANGES), 6)
        self.assertEqual(mod.FOCUS_SYMPTOM_RANGES[0]["症状分类"], "面部轮廓")
        self.assertIn("下颌线模糊", mod.FOCUS_SYMPTOM_RANGES[0]["症状名"])
        self.assertIn('"症状分类": "鼻部症状"', mod.FOCUS_SYMPTOM_RANGES_JSON)
        self.assertIn(mod.FOCUS_SYMPTOM_RANGES_JSON, mod.DEFAULT_PROMPT)

    def test_load_image_urls_from_text_file(self) -> None:
        with self.subTest("txt"):
            tmp_dir = Path(self._testMethodName)
            tmp_dir.mkdir(exist_ok=True)
            input_file = tmp_dir / "urls.txt"
            input_file.write_text(
                "\n".join(
                    [
                        "https://example.com/1.jpg",
                        "",
                        "# comment",
                        "https://example.com/2.png",
                    ]
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                mod.load_image_urls(input_file),
                [
                    "https://example.com/1.jpg",
                    "https://example.com/2.png",
                ],
            )

            input_file.unlink()
            tmp_dir.rmdir()

    def test_load_image_urls_from_json_file(self) -> None:
        tmp_dir = Path(self._testMethodName)
        tmp_dir.mkdir(exist_ok=True)
        input_file = tmp_dir / "urls.json"
        input_file.write_text(
            json.dumps(
                [
                    "https://example.com/1.jpg",
                    {"url": "https://example.com/2.jpg"},
                    {"image_url": "https://example.com/3.jpg"},
                ]
            ),
            encoding="utf-8",
        )

        self.assertEqual(
            mod.load_image_urls(input_file),
            [
                "https://example.com/1.jpg",
                "https://example.com/2.jpg",
                "https://example.com/3.jpg",
            ],
        )

        input_file.unlink()
        tmp_dir.rmdir()

    def test_parse_symptoms_payload_normalizes_items(self) -> None:
        payload = json.dumps(
            {
                "symptoms": [
                    {"symptom_name": "黑眼圈", "description": "眼下发暗明显"},
                    {"symptom_name": "毛孔粗大", "description": "鼻翼两侧毛孔偏明显"},
                    {"symptom_name": "", "description": "should be ignored"},
                ]
            }
        )

        self.assertEqual(
            mod.parse_symptoms_payload(payload),
            [
                {"symptom_name": "黑眼圈", "description": "眼下发暗明显"},
                {"symptom_name": "毛孔粗大", "description": "鼻翼两侧毛孔偏明显"},
            ],
        )

    def test_process_one_url_collects_success_and_error(self) -> None:
        def fake_fetch_image_bytes(url: str, timeout: int, session=None):
            return b"fake-image", "image/jpeg"

        def fake_call_gemini_api(
            *,
            api_key: str,
            model: str,
            prompt: str,
            image_bytes: bytes,
            mime_type: str,
            request_timeout: int,
            session=None,
        ):
            if "bad" in prompt:
                raise RuntimeError("model failed")
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        [
                                            {
                                                "symptom_name": "黑眼圈",
                                                "description": "眼下发暗明显",
                                            }
                                        ]
                                    )
                                }
                            ]
                        }
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 100,
                    "candidatesTokenCount": 20,
                    "totalTokenCount": 120,
                },
            }

        with mock.patch.object(mod, "fetch_image_bytes", fake_fetch_image_bytes):
            with mock.patch.object(mod, "call_gemini_api", fake_call_gemini_api):
                ok_result = mod.process_one_url(
                    image_url="https://example.com/ok.jpg",
                    api_key="test-key",
                    model="gemini-3.1-flash-lite-preview",
                    prompt="good prompt",
                    download_timeout=10,
                    request_timeout=30,
                    max_retries=1,
                )
                bad_result = mod.process_one_url(
                    image_url="https://example.com/bad.jpg",
                    api_key="test-key",
                    model="gemini-3.1-flash-lite-preview",
                    prompt="bad prompt",
                    download_timeout=10,
                    request_timeout=30,
                    max_retries=1,
                )

        self.assertTrue(ok_result["success"])
        self.assertEqual(
            ok_result["symptoms"],
            [{"symptom_name": "黑眼圈", "description": "眼下发暗明显"}],
        )
        self.assertEqual(ok_result["usage"]["totalTokenCount"], 120)

        self.assertFalse(bad_result["success"])
        self.assertIn("model failed", bad_result["error"])


if __name__ == "__main__":
    unittest.main()
