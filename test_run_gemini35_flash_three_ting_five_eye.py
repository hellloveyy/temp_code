import io
import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


MODULE_PATH = (
    Path(__file__).resolve().parent
    / "shuziren"
    / "run_gemini35_flash_three_ting_five_eye.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location(
        "run_gemini35_flash_three_ting_five_eye",
        MODULE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakePart:
    def __init__(
        self,
        *,
        text=None,
        data=None,
        mime_type=None,
        thought=False,
    ) -> None:
        self.text = text
        self.data = data
        self.mime_type = mime_type
        self.thought = thought

    @classmethod
    def from_text(cls, *, text):
        return cls(text=text)

    @classmethod
    def from_bytes(cls, *, data, mime_type):
        return cls(data=data, mime_type=mime_type)


class FakeContent:
    def __init__(self, *, role, parts) -> None:
        self.role = role
        self.parts = parts


class FakeThinkingConfig:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs


class FakeGenerateContentConfig:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs


class FakeTypes:
    Part = FakePart
    Content = FakeContent
    ThinkingConfig = FakeThinkingConfig
    GenerateContentConfig = FakeGenerateContentConfig


class Gemini35FlashThreeTingFiveEyeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module()

    def test_defaults_use_gemini35_flash_and_medium_thinking(self) -> None:
        self.assertEqual(self.mod.GEMINI_MODEL, "gemini-3.5-flash")

        with mock.patch.object(sys, "argv", ["run_gemini35_flash_three_ting_five_eye.py"]):
            args = self.mod.parse_args()

        self.assertEqual(args.model, "gemini-3.5-flash")
        self.assertEqual(args.thinking_level, "medium")
        self.assertTrue(self.mod.should_run_batch(args))

    def test_single_opt_outs_of_default_batch_mode(self) -> None:
        with mock.patch.object(
            sys,
            "argv",
            ["run_gemini35_flash_three_ting_five_eye.py", "--single"],
        ):
            args = self.mod.parse_args()

        self.assertFalse(self.mod.should_run_batch(args))

    def test_image_path_to_part_uses_bytes_and_mime_type(self) -> None:
        image_path = Path(self._testMethodName) / "front.jpeg"
        image_path.parent.mkdir(exist_ok=True)
        image_path.write_bytes(b"fake-image-bytes")

        try:
            part = self.mod.image_path_to_part(image_path, FakeTypes)
        finally:
            image_path.unlink()
            image_path.parent.rmdir()

        self.assertEqual(part.data, b"fake-image-bytes")
        self.assertEqual(part.mime_type, "image/jpeg")

    def test_build_contents_sends_prompt_text_and_two_images(self) -> None:
        front_part = FakePart.from_bytes(data=b"front", mime_type="image/jpeg")
        side_part = FakePart.from_bytes(data=b"side", mime_type="image/jpeg")

        contents = self.mod.build_contents(
            front_image_part=front_part,
            side_image_part=side_part,
            types_module=FakeTypes,
        )

        self.assertEqual(len(contents), 1)
        self.assertEqual(contents[0].role, "user")
        self.assertIn("正面", contents[0].parts[0].text)
        self.assertIn("侧面", contents[0].parts[0].text)
        self.assertIs(contents[0].parts[1], front_part)
        self.assertIs(contents[0].parts[2], side_part)

    def test_build_config_enables_thoughts_and_uses_thinking_level(self) -> None:
        config = self.mod.build_config(
            prompt_text="system prompt",
            max_output_tokens=8192,
            thinking_level="high",
            include_thoughts=True,
            types_module=FakeTypes,
        )

        self.assertEqual(config.kwargs["max_output_tokens"], 8192)
        thinking_config = config.kwargs["thinking_config"]
        self.assertEqual(
            thinking_config.kwargs,
            {"thinking_level": "high", "include_thoughts": True},
        )
        system_instruction = config.kwargs["system_instruction"]
        self.assertEqual(system_instruction.role, "system")
        self.assertEqual(system_instruction.parts[0].text, "system prompt")

    def test_stream_gemini_response_outputs_thoughts_then_content_to_stdout(self) -> None:
        class FakeModels:
            def __init__(self) -> None:
                self.kwargs = None

            def generate_content_stream(self, **kwargs):
                self.kwargs = kwargs
                return iter(
                    [
                        SimpleNamespace(
                            usage_metadata=None,
                            candidates=[
                                SimpleNamespace(
                                    content=SimpleNamespace(
                                        parts=[
                                            FakePart(text="先思考", thought=True),
                                        ]
                                    )
                                )
                            ],
                        ),
                        SimpleNamespace(
                            usage_metadata={"total_token_count": 2},
                            candidates=[
                                SimpleNamespace(
                                    content=SimpleNamespace(
                                        parts=[
                                            FakePart(text="再回答", thought=False),
                                        ]
                                    )
                                )
                            ],
                        ),
                    ]
                )

        models = FakeModels()
        client = SimpleNamespace(models=models)
        contents = [object()]
        config = object()

        with mock.patch("sys.stdout", new_callable=io.StringIO) as stdout:
            content, thought_text, usage = self.mod.stream_gemini_response(
                client,
                model="gemini-3.5-flash",
                contents=contents,
                config=config,
            )

        self.assertEqual(content, "再回答")
        self.assertEqual(thought_text, "先思考")
        self.assertEqual(usage, {"total_token_count": 2})
        self.assertEqual(stdout.getvalue(), "先思考再回答\n")
        self.assertEqual(models.kwargs["model"], "gemini-3.5-flash")
        self.assertIs(models.kwargs["contents"], contents)
        self.assertIs(models.kwargs["config"], config)

    def test_request_gemini_response_collects_non_stream_thoughts(self) -> None:
        class FakeModels:
            def generate_content(self, **kwargs):
                return SimpleNamespace(
                    usage_metadata={"total_token_count": 2},
                    candidates=[
                        SimpleNamespace(
                            content=SimpleNamespace(
                                parts=[
                                    FakePart(text="非流式思考", thought=True),
                                    FakePart(text="非流式回答", thought=False),
                                ]
                            )
                        )
                    ],
                )

        client = SimpleNamespace(models=FakeModels())

        content, thought_text, usage = self.mod.request_gemini_response(
            client,
            model="gemini-3.5-flash",
            contents=[object()],
            config=object(),
        )

        self.assertEqual(content, "非流式回答")
        self.assertEqual(thought_text, "非流式思考")
        self.assertEqual(usage, {"total_token_count": 2})

    def test_format_output_with_thoughts_includes_thinking_and_final_answer(self) -> None:
        self.assertEqual(
            self.mod.format_output_with_thoughts("最终回答", "思考总结"),
            "# 思考过程\n\n思考总结\n\n# 最终回答\n\n最终回答",
        )
        self.assertEqual(
            self.mod.format_output_with_thoughts("最终回答", ""),
            "最终回答",
        )

    def test_batch_cases_cover_three_people_and_three_styles(self) -> None:
        cases = self.mod.BATCH_CASES

        self.assertEqual(len(cases), 9)
        self.assertEqual(
            {(case.person_name, case.style) for case in cases},
            {
                (person_name, style)
                for person_name in {"文书", "卡西", "千鹤"}
                for style in {"无", "清晰利落型", "柔和圆润型"}
            },
        )


if __name__ == "__main__":
    unittest.main()
