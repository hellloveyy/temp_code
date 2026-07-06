import base64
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
    / "run_kimi_three_ting_five_eye.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location(
        "run_kimi_three_ting_five_eye",
        MODULE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class KimiThreeTingFiveEyeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module()

    def test_image_path_to_data_url_uses_file_extension_and_base64(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "image_path_to_data_url"),
            "需要新增 image_path_to_data_url 生成 Kimi image_url data URL",
        )
        image_path = Path(self._testMethodName) / "front.jpeg"
        image_path.parent.mkdir(exist_ok=True)
        image_path.write_bytes(b"fake-image-bytes")

        try:
            expected_payload = base64.b64encode(b"fake-image-bytes").decode("utf-8")
            self.assertEqual(
                self.mod.image_path_to_data_url(image_path),
                f"data:image/jpeg;base64,{expected_payload}",
            )
        finally:
            image_path.unlink()
            image_path.parent.rmdir()

    def test_build_messages_sends_text_and_two_images_as_user_parts(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "build_messages"),
            "需要新增 build_messages，把图片作为 image_url part 传给 Kimi",
        )
        messages = self.mod.build_messages(
            "system prompt",
            front_image_url="data:image/jpeg;base64,front",
            side_image_url="data:image/jpeg;base64,side",
        )

        self.assertEqual(messages[0], {"role": "system", "content": "system prompt"})
        self.assertEqual(messages[1]["role"], "user")
        user_parts = messages[1]["content"]
        self.assertIsInstance(user_parts, list)
        self.assertIn("正面", user_parts[0]["text"])
        self.assertIn("侧面", user_parts[0]["text"])
        self.assertEqual(user_parts[1]["type"], "image_url")
        self.assertEqual(
            user_parts[1]["image_url"]["url"],
            "data:image/jpeg;base64,front",
        )
        self.assertEqual(user_parts[2]["type"], "image_url")
        self.assertEqual(
            user_parts[2]["image_url"]["url"],
            "data:image/jpeg;base64,side",
        )

    def test_prepare_prompt_for_request_removes_photo_placeholders(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "prepare_prompt_for_request"),
            "发送请求前需要从 prompt 里移除照片占位行",
        )
        prompt = "\n".join(
            [
                "# 用户信息",
                "- 喜欢风格：无",
                "- 用户照片：",
                "\t+ 正面：{front}",
                "\t+ 侧面：{side}",
                "# 输出格式要求",
            ]
        )

        prepared_prompt = self.mod.prepare_prompt_for_request(prompt)

        self.assertIn("- 喜欢风格：无", prepared_prompt)
        self.assertIn("# 输出格式要求", prepared_prompt)
        self.assertNotIn("{front}", prepared_prompt)
        self.assertNotIn("{side}", prepared_prompt)
        self.assertNotIn("正面：", prepared_prompt)
        self.assertNotIn("侧面：", prepared_prompt)
        self.assertNotIn("- 用户照片：", prepared_prompt)

    def test_batch_cases_cover_three_people_and_three_styles(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "BATCH_CASES"),
            "需要用一个 BATCH_CASES 数组覆盖全部批量测试组合",
        )
        cases = self.mod.BATCH_CASES

        self.assertEqual(len(cases), 9)
        self.assertEqual(
            {case.person_name for case in cases},
            {"文书", "卡西", "千鹤"},
        )
        self.assertEqual(
            {case.style for case in cases},
            {"无", "清晰利落型", "柔和圆润型"},
        )
        self.assertEqual(
            {(case.person_name, case.style) for case in cases},
            {
                (person_name, style)
                for person_name in {"文书", "卡西", "千鹤"}
                for style in {"无", "清晰利落型", "柔和圆润型"}
            },
        )

    def test_batch_case_images_match_requested_files(self) -> None:
        cases_by_person = {}
        for case in self.mod.BATCH_CASES:
            cases_by_person.setdefault(case.person_name, case)

        self.assertEqual(
            cases_by_person["卡西"].front_image,
            self.mod.BASE_DIR / "20260508-115311.jpeg",
        )
        self.assertEqual(
            cases_by_person["卡西"].side_image,
            self.mod.BASE_DIR / "20260508-115316.jpeg",
        )
        self.assertEqual(
            cases_by_person["千鹤"].front_image,
            self.mod.BASE_DIR / "20260508-115321.jpeg",
        )
        self.assertEqual(
            cases_by_person["千鹤"].side_image,
            self.mod.BASE_DIR / "20260508-115326.jpeg",
        )
        self.assertEqual(cases_by_person["文书"].front_image, self.mod.BASE_DIR / "正.jpg")
        self.assertEqual(cases_by_person["文书"].side_image, self.mod.BASE_DIR / "侧.jpg")

    def test_apply_preferred_style_replaces_prompt_style_only(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "apply_preferred_style"),
            "需要按批量组合动态替换 prompt 里的喜欢风格",
        )
        prompt = "\n".join(
            [
                "# 用户信息",
                "- 喜欢风格：",
                "    + 无",
                "- 关注症状：无",
            ]
        )

        styled_prompt = self.mod.apply_preferred_style(prompt, "清晰利落型")

        self.assertIn("- 喜欢风格：", styled_prompt)
        self.assertIn("    + 清晰利落型", styled_prompt)
        self.assertNotIn("    + 无", styled_prompt)
        self.assertIn("- 关注症状：无", styled_prompt)

    def test_batch_output_path_includes_order_person_and_style(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "batch_output_path"),
            "批量模式需要为每个组合生成独立输出路径",
        )
        case = self.mod.BatchCase(
            person_name="卡西",
            style="清晰利落型",
            front_image=self.mod.BASE_DIR / "20260508-115311.jpeg",
            side_image=self.mod.BASE_DIR / "20260508-115316.jpeg",
        )

        self.assertEqual(
            self.mod.batch_output_path(Path("out"), case, 3),
            Path("out") / "03_卡西_清晰利落型.md",
        )

    def test_write_batch_index_includes_case_and_total_elapsed_time(self) -> None:
        output_dir = Path(self._testMethodName)
        output_dir.mkdir(exist_ok=True)
        case = self.mod.BatchCase(
            person_name="卡西",
            style="无",
            front_image=self.mod.BASE_DIR / "20260508-115311.jpeg",
            side_image=self.mod.BASE_DIR / "20260508-115316.jpeg",
        )
        result_path = output_dir / "01_卡西_无.md"
        result_path.write_text("ok", encoding="utf-8")

        try:
            result = self.mod.BatchResult(
                index=1,
                case=case,
                output_path=result_path,
                elapsed_seconds=1.234,
            )
            index_path = self.mod.write_batch_index(
                output_dir,
                [result],
                model="kimi-k2.6",
                elapsed_seconds=12.345,
            )
            content = index_path.read_text(encoding="utf-8")

            self.assertIn("执行时间", content)
            self.assertIn("1.23s", content)
            self.assertIn("总执行时间：12.35s", content)
        finally:
            for child in output_dir.iterdir():
                child.unlink()
            output_dir.rmdir()

    def test_no_args_defaults_to_batch_and_single_opt_outs(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "should_run_batch"),
            "无参数运行应默认进入批量模式，--single 才是单次模式",
        )

        with mock.patch.object(sys, "argv", ["run_kimi_three_ting_five_eye.py"]):
            default_args = self.mod.parse_args()
        self.assertTrue(self.mod.should_run_batch(default_args))

        with mock.patch.object(
            sys,
            "argv",
            ["run_kimi_three_ting_five_eye.py", "--single"],
        ):
            single_args = self.mod.parse_args()
        self.assertFalse(self.mod.should_run_batch(single_args))

    def test_format_output_with_reasoning_includes_thinking_and_final_answer(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "format_output_with_reasoning"),
            "需要把 reasoning_content 和最终回答一起写入结果 Markdown",
        )

        self.assertEqual(
            self.mod.format_output_with_reasoning("最终回答", "思考过程"),
            "# 思考过程\n\n思考过程\n\n# 最终回答\n\n最终回答",
        )
        self.assertEqual(
            self.mod.format_output_with_reasoning("最终回答", ""),
            "最终回答",
        )

    def test_stream_kimi_response_outputs_reasoning_then_content_to_stdout(self) -> None:
        class FakeCompletions:
            def __init__(self) -> None:
                self.kwargs = None

            def create(self, **kwargs):
                self.kwargs = kwargs
                return iter(
                    [
                        SimpleNamespace(
                            usage=None,
                            choices=[
                                SimpleNamespace(
                                    usage=None,
                                    delta=SimpleNamespace(
                                        reasoning_content="先思考",
                                        content=None,
                                    ),
                                )
                            ],
                        ),
                        SimpleNamespace(
                            usage={"total_tokens": 2},
                            choices=[
                                SimpleNamespace(
                                    usage=None,
                                    delta=SimpleNamespace(content="再回答"),
                                )
                            ],
                        ),
                    ]
                )

        completions = FakeCompletions()
        client = SimpleNamespace(
            chat=SimpleNamespace(completions=completions),
        )

        with (
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            content, reasoning_content, usage = self.mod.stream_kimi_response(
                client,
                model="kimi-k2.6",
                prompt_text="prompt",
                front_image_url="front",
                side_image_url="side",
                temperature=1.0,
                max_tokens=16000,
                show_reasoning=False,
            )

        self.assertEqual(content, "再回答")
        self.assertEqual(reasoning_content, "先思考")
        self.assertEqual(usage, {"total_tokens": 2})
        self.assertEqual(stdout.getvalue(), "先思考再回答\n")
        self.assertEqual(stderr.getvalue(), "")
        self.assertTrue(completions.kwargs["stream"])
        self.assertEqual(
            completions.kwargs["extra_body"],
            {"thinking": {"type": "enabled"}},
        )

    def test_request_kimi_response_collects_non_stream_reasoning_content(self) -> None:
        class FakeCompletions:
            def create(self, **kwargs):
                return SimpleNamespace(
                    usage={"total_tokens": 2},
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                reasoning_content="非流式思考",
                                content="非流式回答",
                            )
                        )
                    ],
                )

        client = SimpleNamespace(
            chat=SimpleNamespace(completions=FakeCompletions()),
        )

        content, reasoning_content, usage = self.mod.request_kimi_response(
            client,
            model="kimi-k2.6",
            prompt_text="prompt",
            front_image_url="front",
            side_image_url="side",
            temperature=1.0,
            max_tokens=16000,
        )

        self.assertEqual(content, "非流式回答")
        self.assertEqual(reasoning_content, "非流式思考")
        self.assertEqual(usage, {"total_tokens": 2})

    def test_default_images_are_the_requested_local_files(self) -> None:
        self.assertTrue(
            hasattr(self.mod, "DEFAULT_FRONT_IMAGE_PATH"),
            "需要把默认正面图改为本地文件路径",
        )
        self.assertEqual(
            self.mod.DEFAULT_FRONT_IMAGE_PATH,
            self.mod.BASE_DIR / "20260508-115311.jpeg",
        )
        self.assertEqual(
            self.mod.DEFAULT_SIDE_IMAGE_PATH,
            self.mod.BASE_DIR / "20260508-115316.jpeg",
        )


if __name__ == "__main__":
    unittest.main()
