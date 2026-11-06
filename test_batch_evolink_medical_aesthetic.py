import io
import tempfile
import unittest
import json
from pathlib import Path
from unittest import mock

import shuziren.batch_evolink_medical_aesthetic as mod


def normalized_headers(headers):
    return {key.lower(): value for key, value in headers.items()}


class BatchEvolinkMedicalAestheticTests(unittest.TestCase):
    def test_render_markdown_preserves_ordered_lists_and_single_line_breaks(self) -> None:
        html = mod.render_markdown(
            "1. 目的：紧致下颌缘\n"
            "2. 目的：强化眉骨\n\n"
            "第一行\n"
            "第二行"
        )

        self.assertIn("<ol>", html)
        self.assertIn("<li>目的：紧致下颌缘</li>", html)
        self.assertIn("<li>目的：强化眉骨</li>", html)
        self.assertIn("第一行<br>\n第二行", html)
        self.assertNotIn("1. 目的：紧致下颌缘 2. 目的：强化眉骨", html)

    def test_build_jobs_creates_female_styles_per_source_image_and_report_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")

            resolver = mod.SourceUrlBaseResolver("https://cdn.example.com/input")
            report_stem = Path(mod.DEFAULT_REPORT_NAME).stem
            jobs = mod.build_jobs(
                input_dir,
                output_dir,
                source_url_resolver=resolver,
            )

        self.assertEqual([job.face_style for job in jobs], mod.FACE_STYLES)
        self.assertEqual(
            [job.output_path.name for job in jobs],
            [
                f"customer_{report_stem}_幼态脸.png",
                f"customer_{report_stem}_高级脸.png",
                f"customer_{report_stem}_混血脸.png",
                f"customer_{report_stem}_自然妈生脸.png",
                f"customer_{report_stem}_成熟脸.png",
                f"customer_{report_stem}_韩系水光脸.png",
            ],
        )
        self.assertIn("幼态脸", jobs[0].prompt)
        self.assertIn("图上不要有任何的文字以及术前图", jobs[0].prompt)
        self.assertEqual(
            jobs[0].source_image_url,
            "https://cdn.example.com/input/customer.jpeg",
        )

    def test_load_config_reads_api_key_from_json_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "evolink_config.json"
            config_path.write_text(
                '{"api_key": "test-key-from-file"}',
                encoding="utf-8",
            )

            config = mod.load_config(config_path)

        self.assertEqual(config["api_key"], "test-key-from-file")

    def test_first_uploaded_file_url_prefers_data_file_url(self) -> None:
        payload = {
            "data": {
                "file_url": "https://files.evolink.ai/photos/photo.png",
                "download_url": "https://files.evolink.ai/api/v1/files/download/file_abc123",
            }
        }

        self.assertEqual(
            mod.first_uploaded_file_url(payload),
            "https://files.evolink.ai/photos/photo.png",
        )

    def test_evolink_upload_client_posts_multipart_file(self) -> None:
        captured = {}

        def fake_open_request(request, *, timeout):
            captured["url"] = request.full_url
            captured["headers"] = dict(request.header_items())
            captured["body"] = request.data
            return (
                b'{"data": {"file_url": '
                b'"https://files.evolink.ai/photos/customer.jpeg"}}'
            )

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "customer.jpeg"
            source.write_bytes(b"source-image")

            with mock.patch.object(mod, "open_request", fake_open_request):
                client = mod.EvolinkUploadClient(api_key="test-key")
                uploaded_url = client.upload_file(source)

        self.assertEqual(uploaded_url, "https://files.evolink.ai/photos/customer.jpeg")
        self.assertEqual(
            captured["url"],
            "https://files-api.evolink.ai/api/v1/files/upload/stream",
        )
        self.assertIn(("Authorization", "Bearer test-key"), captured["headers"].items())
        normalized = normalized_headers(captured["headers"])
        self.assertIn("user-agent", normalized)
        self.assertIn("accept", normalized)
        self.assertIn(b'name="file"; filename="customer.jpeg"', captured["body"])
        self.assertIn(b"source-image", captured["body"])

    def test_upload_source_url_resolver_retries_timeout_and_caches_success(self) -> None:
        class FlakyUploadClient:
            def __init__(self) -> None:
                self.calls = 0

            def upload_file(self, source_path: Path) -> str:
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("网络请求失败: <urlopen error The write operation timed out>")
                return "https://files.evolink.ai/photos/customer.jpeg"

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "customer.jpeg"
            source.write_bytes(b"source-image")
            upload_client = FlakyUploadClient()
            resolver = mod.EvolinkUploadSourceUrlResolver(
                upload_client,
                retry_delay_seconds=0,
            )

            first_url = resolver.resolve(source)
            second_url = resolver.resolve(source)

        self.assertEqual(first_url, "https://files.evolink.ai/photos/customer.jpeg")
        self.assertEqual(second_url, "https://files.evolink.ai/photos/customer.jpeg")
        self.assertEqual(upload_client.calls, 2)

    def test_local_image_data_url_resolver_uses_original_file_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "customer.jpeg"
            source.write_bytes(b"front-image")

            data_url = mod.LocalImageDataUrlResolver().resolve(source)

        self.assertEqual(data_url, "data:image/jpeg;base64,ZnJvbnQtaW1hZ2U=")

    def test_parse_args_uses_longer_upload_timeout_by_default(self) -> None:
        args = mod.parse_args([])

        self.assertEqual(args.upload_timeout, 300)

    def test_parse_args_supports_generation_modes(self) -> None:
        self.assertEqual(mod.parse_args([]).generate_mode, "all")
        self.assertEqual(
            mod.parse_args(["--generate-mode", "aesthetic"]).generate_mode,
            "aesthetic",
        )
        self.assertEqual(
            mod.parse_args(["--generate-mode", "images"]).generate_mode,
            "images",
        )

    def test_parse_args_supports_single_debug_mode(self) -> None:
        self.assertFalse(mod.parse_args([]).single)
        self.assertTrue(mod.parse_args(["--single"]).single)

    def test_gpt_image_2_request_body_matches_documented_fields(self) -> None:
        captured_bodies = []

        def fake_open_request(request, *, timeout):
            if request.full_url.endswith("/images/generations"):
                captured_bodies.append(json.loads(request.data.decode("utf-8")))
                return (
                    b'{"id": "task-unified-1", "model": "gpt-image-2", '
                    b'"object": "image.generation.task", "status": "pending"}'
                )
            if request.full_url.endswith("/tasks/task-unified-1"):
                return (
                    b'{"id": "task-unified-1", "status": "completed", '
                    b'"results": ["https://example.com/result.png"]}'
                )
            if request.full_url == "https://example.com/result.png":
                return b"generated-image"
            raise AssertionError(f"unexpected url: {request.full_url}")

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "customer.jpeg"
            source.write_bytes(b"source")
            with mock.patch.object(mod, "open_request", fake_open_request):
                client = mod.EvolinkImageClient(
                    api_key="test-key",
                    poll_interval_seconds=0,
                )
                image_bytes = client.generate_image(
                    source,
                    "prompt",
                    "https://files.evolink.ai/customer.jpeg",
                )

        self.assertEqual(image_bytes, b"generated-image")
        self.assertEqual(
            captured_bodies,
            [
                {
                    "model": "gpt-image-2",
                    "prompt": "prompt",
                    "size": "auto",
                    "image_urls": ["https://files.evolink.ai/customer.jpeg"],
                }
            ],
        )

    def test_aesthetic_prompt_template_fills_face_style(self) -> None:
        self.assertEqual(
            mod.build_aesthetic_prompt("喜欢风格：{face_style}", "混血脸"),
            "喜欢风格：混血脸",
        )

    def test_aesthetic_prompt_template_fills_face_style_content(self) -> None:
        prompt = mod.build_aesthetic_prompt(
            "喜欢风格：{face_style}\n风格内容：{face_style_content}",
            "混血脸",
            {"混血脸": "眉眼深邃、轮廓浓颜"},
        )

        self.assertIn("喜欢风格：混血脸", prompt)
        self.assertIn("风格内容：眉眼深邃、轮廓浓颜", prompt)
        self.assertNotIn("{face_style_content}", prompt)

    def test_parse_face_style_contents_extracts_matching_top_level_sections(self) -> None:
        markdown = """# 面部脸型风格美学

# **一、高级脸**

高级核心

### 骨骼轮廓

高级骨相

# **二、幼态脸**

幼态核心

# 五、自然妈生脸

自然核心

# **六、其他脸**

其他内容
"""

        contents = mod.parse_face_style_contents(
            markdown,
            ["高级脸", "自然妈生脸"],
        )

        self.assertEqual(set(contents), {"高级脸", "自然妈生脸"})
        self.assertIn("高级核心", contents["高级脸"])
        self.assertIn("### 骨骼轮廓", contents["高级脸"])
        self.assertNotIn("幼态核心", contents["高级脸"])
        self.assertIn("自然核心", contents["自然妈生脸"])
        self.assertNotIn("其他内容", contents["自然妈生脸"])

    def test_load_face_style_content_reads_only_matching_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            content_path = Path(tmp) / "style_content.md"
            content_path.write_text(
                "# **一、高级脸**\n\n高级核心\n\n"
                "# **二、幼态脸**\n\n幼态核心\n\n"
                "# 五、自然妈生脸\n\n自然核心\n",
                encoding="utf-8",
            )

            content = mod.load_face_style_content(content_path, "高级脸")

        self.assertIn("高级核心", content)
        self.assertNotIn("幼态核心", content)
        self.assertNotIn("自然核心", content)

    def test_build_aesthetic_plan_jobs_loads_matching_face_style_content_by_style(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            content_path = root / "style_content.md"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            content_path.write_text(
                "# **一、高级脸**\n\n高级核心\n\n"
                "# **二、幼态脸**\n\n幼态核心\n",
                encoding="utf-8",
            )

            jobs = mod.build_aesthetic_plan_jobs(
                input_dir,
                output_dir,
                prompt_template="风格：{face_style}\n内容：{face_style_content}",
                face_style_content_path=content_path,
                face_styles=["高级脸"],
            )

        self.assertEqual(len(jobs), 1)
        self.assertIn("风格：高级脸", jobs[0].prompt)
        self.assertIn("内容：# **一、高级脸**", jobs[0].prompt)
        self.assertIn("高级核心", jobs[0].prompt)
        self.assertNotIn("幼态核心", jobs[0].prompt)

    def test_grouped_style_content_distinguishes_same_style_by_gender(self) -> None:
        markdown = (
            "# 面部脸型风格美学\n\n## 女性\n\n### 自然妈生脸\n\n女性自然内容\n"
            "#### 骨相\n\n女性骨相\n\n### 韩系水光脸\n\n女性水光内容\n"
            "## 男性\n\n### 自然妈生脸\n\n男性自然内容\n"
            "#### 骨相\n\n男性骨相\n\n### 盐系脸\n\n男性盐系内容\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "styles.md"
            path.write_text(markdown, encoding="utf-8")
            for gender, expected, excluded in [
                ("female", "女性自然内容", "男性自然内容"),
                ("male", "男性自然内容", "女性自然内容"),
            ]:
                with self.subTest(gender=gender):
                    content = mod.load_face_style_content(path, "自然妈生脸", gender=gender)
                    parsed = mod.parse_face_style_contents(
                        markdown, ["自然妈生脸"], gender=gender,
                    )
                    self.assertEqual(parsed["自然妈生脸"], content)
                    self.assertIn(expected, content)
                    self.assertIn("#### 骨相", content)
                    self.assertNotIn(excluded, content)
                    self.assertNotIn("水光内容", content)
                    self.assertNotIn("盐系内容", content)

            with self.assertRaisesRegex(ValueError, "韩系水光脸"):
                mod.load_face_style_content(path, "韩系水光脸", gender="male")

    def test_default_style_configuration_supplies_six_dimensions_for_each_gender(self) -> None:
        expected_styles = {
            "female": ["高级脸", "幼态脸", "自然妈生脸", "成熟脸", "混血脸", "韩系水光脸"],
            "male": ["狼狗脸", "奶狗脸", "盐系脸", "自然妈生脸"],
        }
        for gender, styles in expected_styles.items():
            contents = mod.load_face_style_contents(
                mod.DEFAULT_FACE_STYLE_CONTENT_PATH, styles, gender=gender,
            )
            for style, content in contents.items():
                with self.subTest(gender=gender, style=style):
                    for field in ["核心关键词", "骨相", "五官", "皮肤", "气质", "对应明星"]:
                        self.assertIn(f"- **{field}**：", content)
                    keywords = content.split("- **核心关键词**：", 1)[1].splitlines()[0]
                    self.assertIn(len(keywords.split("、")), (4, 5))

    def test_gender_and_selected_style_fill_real_aesthetic_prompt(self) -> None:
        content = "### 自然妈生脸\n\n男性原生轮廓"
        prompt = mod.build_aesthetic_prompt(
            mod.load_aesthetic_prompt_template(mod.DEFAULT_AESTHETIC_PROMPT_PATH),
            "自然妈生脸",
            face_style_content=content,
            gender="male",
        )
        self.assertIn("性别：男性", prompt)
        self.assertIn("喜欢风格：自然妈生脸", prompt)
        self.assertIn(content, prompt)
        self.assertNotIn("{gender}", prompt)
        self.assertNotIn("{face_style_content}", prompt)

    def test_male_plan_jobs_use_only_matching_gender_and_style_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "input"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            jobs = mod.build_aesthetic_plan_jobs(
                input_dir,
                root / "output",
                prompt_template="性别：{gender}\n风格：{face_style}\n{face_style_content}",
                face_style_content_path=mod.DEFAULT_FACE_STYLE_CONTENT_PATH,
                gender="male",
            )

        self.assertEqual([job.face_style for job in jobs], ["狼狗脸", "奶狗脸", "盐系脸", "自然妈生脸"])
        for job in jobs:
            self.assertIn("性别：男性", job.prompt)
            self.assertIn(f"### {job.face_style}", job.prompt)
            self.assertNotIn("### 韩系水光脸", job.prompt)
            self.assertEqual(job.prompt.count("- **核心关键词**："), 1)

    def test_single_plan_job_does_not_load_remaining_style_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "input"
            input_dir.mkdir()
            (input_dir / "a.jpeg").write_bytes(b"first")
            (input_dir / "b.jpeg").write_bytes(b"second")
            content_path = root / "styles.md"
            content_path.write_text("# 风格\n\n## 男性\n\n### 狼狗脸\n\n首个风格内容", encoding="utf-8")
            jobs = mod.build_aesthetic_plan_jobs(
                input_dir,
                root / "output",
                prompt_template="{face_style_content}",
                face_style_content_path=content_path,
                gender="male",
                single=True,
            )

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].source_path.name, "a.jpeg")
        self.assertEqual(jobs[0].face_style, "狼狗脸")
        self.assertIn("首个风格内容", jobs[0].prompt)

    def test_cli_rejects_styles_outside_selected_gender(self) -> None:
        with mock.patch("sys.stderr", io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                mod.parse_args(["--gender", "male", "--face-styles", "韩系水光脸"])
        self.assertEqual(error.exception.code, 2)

    def test_main_selected_male_style_writes_markdown_and_inline_report(self) -> None:
        class AestheticClient:
            def __init__(self, **kwargs) -> None:
                pass

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                return f"## 男性方案\n\n{prompt}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "input"
            output_dir = root / "output"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            stdout = io.StringIO()
            with mock.patch.dict(mod.os.environ, {"MOONSHOT_API_KEY": "test-key"}):
                with mock.patch.object(mod, "KimiAestheticClient", AestheticClient):
                    with mock.patch("sys.stdout", stdout):
                        exit_code = mod.main([
                            "--single", "--gender", "male", "--face-styles", "狼狗脸",
                            "--input-dir", str(input_dir), "--output-dir", str(output_dir),
                        ])
            plans = list(output_dir.glob("*.md"))
            self.assertEqual(len(plans), 1)
            content = plans[0].read_text(encoding="utf-8")
            report = (output_dir / "index.html").read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertIn("性别：男性", content)
        self.assertIn("喜欢风格：狼狗脸", content)
        self.assertIn("- **核心关键词**：", content)
        self.assertNotIn("{face_style_content}", content)
        self.assertNotIn("韩系水光脸", content)
        self.assertIn("<th>狼狗脸</th>", report)
        self.assertIn("<h2>男性方案</h2>", report)
        self.assertNotIn("<th>幼态脸</th>", report)
        self.assertIn("性别：男性", stdout.getvalue())

    def test_aesthetic_plan_path_uses_report_name_and_markdown_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "customer.jpeg"
            output_dir = Path(tmp) / "out"

            path = mod.build_aesthetic_plan_path(
                source,
                output_dir,
                "高级脸",
                report_name="index_v2.html",
            )

        self.assertEqual(path.name, "customer_index_v2_高级脸_美学方案.md")

    def test_evolink_aesthetic_client_sends_prompt_and_image_url(self) -> None:
        captured_body = {}

        def fake_open_request(request, *, timeout):
            captured_body.update(json.loads(request.data.decode("utf-8")))
            return json.dumps(
                {"choices": [{"message": {"content": "## 1.风格定位\n方案"}}]},
                ensure_ascii=False,
            ).encode("utf-8")

        with mock.patch.object(mod, "open_request", fake_open_request):
            client = mod.EvolinkAestheticClient(
                api_key="test-key",
                text_api_base_url="https://direct.evolink.ai/v1",
                model="gpt-5.1",
            )
            content = client.generate_plan(
                source_image_url="https://files.evolink.ai/customer.jpeg",
                prompt="喜欢风格：高级脸",
            )

        self.assertEqual(content, "## 1.风格定位\n方案")
        self.assertEqual(captured_body["model"], "gpt-5.1")
        user_content = captured_body["messages"][0]["content"]
        self.assertEqual(user_content[0]["text"], "喜欢风格：高级脸")
        self.assertEqual(
            user_content[1]["image_url"]["url"],
            "https://files.evolink.ai/customer.jpeg",
        )

    def test_kimi_aesthetic_client_sends_front_image_without_side_image(self) -> None:
        class Message:
            content = "## 1.风格定位\nKimi 报告"
            reasoning_content = "hidden reasoning"

        class Choice:
            message = Message()

        class Response:
            choices = [Choice()]
            usage = {"total_tokens": 10}

        class FakeCompletions:
            def __init__(self) -> None:
                self.kwargs = {}

            def create(self, **kwargs):
                self.kwargs = kwargs
                return Response()

        class FakeClient:
            def __init__(self) -> None:
                self.completions = FakeCompletions()
                self.chat = type("Chat", (), {"completions": self.completions})()

        fake_client = FakeClient()
        client = mod.KimiAestheticClient(
            api_key="kimi-key",
            model="kimi-k2.6",
            openai_client=fake_client,
        )

        content = client.generate_plan(
            source_image_url="data:image/jpeg;base64,ZmFrZQ==",
            prompt="喜欢风格：高级脸",
        )

        self.assertEqual(content, "## 1.风格定位\nKimi 报告")
        self.assertEqual(fake_client.completions.kwargs["model"], "kimi-k2.6")
        messages = fake_client.completions.kwargs["messages"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[0]["content"], "喜欢风格：高级脸")
        user_content = messages[1]["content"]
        image_parts = [
            item for item in user_content
            if item.get("type") == "image_url"
        ]
        self.assertEqual(len(image_parts), 1)
        self.assertEqual(
            image_parts[0]["image_url"]["url"],
            "data:image/jpeg;base64,ZmFrZQ==",
        )
        self.assertIn("侧面轮廓", user_content[0]["text"])

    def test_generate_one_aesthetic_plan_retries_and_writes_markdown(self) -> None:
        class FlakyAestheticClient:
            def __init__(self) -> None:
                self.calls = 0

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("temporary text failure")
                return "## 1.风格定位\n- 内容"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output_path = root / "plan.md"
            client = FlakyAestheticClient()
            job = mod.AestheticPlanJob(
                source_path=root / "customer.jpeg",
                output_path=output_path,
                face_style="高级脸",
                prompt="prompt",
                source_image_url="https://files.evolink.ai/customer.jpeg",
            )

            result = mod.generate_one_aesthetic_plan(
                job,
                client=client,
                max_attempts=0,
                retry_delay_seconds=0,
            )
            generated_markdown = output_path.read_text(encoding="utf-8")

        self.assertTrue(result.success)
        self.assertEqual(client.calls, 2)
        self.assertEqual(generated_markdown, "## 1.风格定位\n- 内容")

    def test_json_requests_include_default_headers_for_gateway(self) -> None:
        captured = {}

        def fake_open_request(request, *, timeout):
            captured["headers"] = dict(request.header_items())
            return b'{"ok": true}'

        with mock.patch.object(mod, "open_request", fake_open_request):
            mod.http_post_json(
                "https://api.evolink.ai/v1/images/generations",
                headers={"Authorization": "Bearer test-key"},
                payload={"model": "gpt-image-2"},
                timeout=60,
            )

        normalized = normalized_headers(captured["headers"])
        self.assertIn("user-agent", normalized)
        self.assertIn("accept", normalized)
        self.assertEqual(captured["headers"]["Authorization"], "Bearer test-key")

    def test_completed_jobs_are_overwritten_by_default_unless_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            report_stem = Path(mod.DEFAULT_REPORT_NAME).stem
            (output_dir / f"customer_{report_stem}_高级脸.png").write_bytes(b"done")

            overwritten = mod.build_jobs(input_dir, output_dir)
            skipped = mod.build_jobs(input_dir, output_dir, overwrite=False)

        self.assertEqual(len(overwritten), 6)
        self.assertEqual(len(skipped), 5)

    def test_generate_one_job_retries_until_image_is_saved(self) -> None:
        class FlakyClient:
            def __init__(self) -> None:
                self.calls = 0

            def generate_image(
                self,
                source_image_path: Path,
                prompt: str,
                source_image_url: str | None = None,
            ) -> bytes:
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("temporary api failure")
                return b"generated-image"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.jpeg"
            output = root / "result.png"
            source.write_bytes(b"source")
            client = FlakyClient()
            job = mod.GenerationJob(
                source_path=source,
                output_path=output,
                face_style="高级脸",
                prompt="prompt",
            )

            result = mod.generate_one_job(
                job,
                client=client,
                max_attempts=0,
                retry_delay_seconds=0,
            )
            generated_bytes = output.read_bytes()

        self.assertTrue(result.success)
        self.assertEqual(client.calls, 2)
        self.assertEqual(generated_bytes, b"generated-image")

    def test_run_batch_aesthetic_mode_only_writes_plans(self) -> None:
        class ImageClient:
            def __init__(self) -> None:
                self.calls = 0

            def generate_image(
                self,
                source_image_path: Path,
                prompt: str,
                source_image_url: str | None = None,
            ) -> bytes:
                self.calls += 1
                return b"generated-image"

        class AestheticClient:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str]] = []

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                self.calls.append((source_image_url, prompt))
                return f"## 方案\n{prompt}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            image_client = ImageClient()
            aesthetic_client = AestheticClient()

            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=image_client,
                aesthetic_client=aesthetic_client,
                aesthetic_prompt_template="风格：{face_style}",
                max_workers=2,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=None,
                generate_mode="aesthetic",
            )

            image_paths = [
                mod.build_output_path(source, output_dir, face_style)
                for face_style in mod.FACE_STYLES
            ]
            plan_paths = [
                mod.build_aesthetic_plan_path(source, output_dir, face_style)
                for face_style in mod.FACE_STYLES
            ]
            plan_texts = [path.read_text(encoding="utf-8") for path in plan_paths]
            image_exists = [path.exists() for path in image_paths]
            plan_exists = [path.exists() for path in plan_paths]
            report_exists = (output_dir / mod.DEFAULT_REPORT_NAME).exists()

        self.assertEqual(image_client.calls, 0)
        self.assertEqual(len(aesthetic_client.calls), len(mod.FACE_STYLES))
        self.assertTrue(
            all(url.startswith("data:image/jpeg;base64,") for url, _ in aesthetic_client.calls)
        )
        self.assertTrue(all(result.success for result in results))
        self.assertFalse(any(image_exists))
        self.assertTrue(all(plan_exists))
        self.assertIn("风格：幼态脸", plan_texts[0])
        self.assertTrue(report_exists)

    def test_run_batch_single_aesthetic_mode_only_writes_first_plan(self) -> None:
        class AestheticClient:
            def __init__(self) -> None:
                self.calls: list[str] = []

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                self.calls.append(prompt)
                return f"## 方案\n{prompt}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            first_source = input_dir / "a_customer.jpeg"
            second_source = input_dir / "b_customer.jpeg"
            first_source.write_bytes(b"first")
            second_source.write_bytes(b"second")
            aesthetic_client = AestheticClient()

            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=None,
                aesthetic_client=aesthetic_client,
                aesthetic_prompt_template="风格：{face_style}",
                max_workers=2,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=None,
                generate_mode="aesthetic",
                single=True,
            )

            first_plan = mod.build_aesthetic_plan_path(
                first_source,
                output_dir,
                "幼态脸",
            )
            second_first_style_plan = mod.build_aesthetic_plan_path(
                second_source,
                output_dir,
                "幼态脸",
            )
            first_second_style_plan = mod.build_aesthetic_plan_path(
                first_source,
                output_dir,
                "高级脸",
            )
            first_plan_exists = first_plan.exists()
            second_first_style_plan_exists = second_first_style_plan.exists()
            first_second_style_plan_exists = first_second_style_plan.exists()

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].success)
        self.assertEqual(aesthetic_client.calls, ["风格：幼态脸"])
        self.assertTrue(first_plan_exists)
        self.assertFalse(second_first_style_plan_exists)
        self.assertFalse(first_second_style_plan_exists)

    def test_run_batch_single_aesthetic_mode_prints_request_prompt(self) -> None:
        class AestheticClient:
            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                return f"## 方案\n{prompt}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            stdout = io.StringIO()

            with mock.patch("sys.stdout", stdout):
                mod.run_batch(
                    input_dir=input_dir,
                    output_dir=output_dir,
                    client=None,
                    aesthetic_client=AestheticClient(),
                    aesthetic_prompt_template="请求脸型：{face_style}",
                    max_workers=1,
                    max_attempts=1,
                    retry_delay_seconds=0,
                    overwrite=True,
                    report_name=mod.DEFAULT_REPORT_NAME,
                    source_url_resolver=None,
                    generate_mode="aesthetic",
                    single=True,
                )

        output = stdout.getvalue()
        self.assertIn("single 模式美学方案请求提示词：", output)
        self.assertIn("请求脸型：幼态脸", output)

    def test_run_batch_writes_report_before_long_running_aesthetic_jobs(self) -> None:
        class BlockingAestheticClient:
            def __init__(self, report_path: Path) -> None:
                self.report_path = report_path

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                html = self.report_path.read_text(encoding="utf-8")
                if "<th>原始照片</th>" not in html:
                    raise AssertionError("report was not written before jobs started")
                return "## 方案"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME

            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=None,
                aesthetic_client=BlockingAestheticClient(report_path),
                aesthetic_prompt_template="风格：{face_style}",
                max_workers=1,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=None,
                generate_mode="aesthetic",
            )

        self.assertTrue(all(result.success for result in results))

    def test_run_batch_refreshes_report_after_each_generated_aesthetic_plan(self) -> None:
        class IncrementalAestheticClient:
            def __init__(self, report_path: Path) -> None:
                self.report_path = report_path
                self.calls = 0

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                self.calls += 1
                if self.calls == 2:
                    html = self.report_path.read_text(encoding="utf-8")
                    if '<section class="inline-report">' not in html:
                        raise AssertionError("report did not refresh after first plan")
                return "## 方案"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME

            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=None,
                aesthetic_client=IncrementalAestheticClient(report_path),
                aesthetic_prompt_template="风格：{face_style}",
                max_workers=1,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=None,
                generate_mode="aesthetic",
            )

        self.assertTrue(all(result.success for result in results))

    def test_main_aesthetic_mode_uses_kimi_without_evolink_key(self) -> None:
        class FakeKimiClient:
            instances = []

            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs
                self.instances.append(self)

        captured = {}

        def fake_run_batch(**kwargs):
            captured.update(kwargs)
            return []

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            prompt_path = root / "prompt.md"
            face_style_content_path = root / "style_content.md"
            input_dir.mkdir()
            prompt_path.write_text(
                "风格：{face_style}\n内容：{face_style_content}",
                encoding="utf-8",
            )
            face_style_content_path.write_text(
                "# **一、高级脸**\n\n高级核心\n\n# **二、幼态脸**\n\n幼态核心\n\n"
                "# **三、成熟脸**\n\n成熟核心\n\n# **四、混血脸**\n\n混血核心\n\n"
                "# 五、自然妈生脸\n\n自然核心\n",
                encoding="utf-8",
            )

            with mock.patch.dict(mod.os.environ, {"MOONSHOT_API_KEY": "kimi-key"}):
                with mock.patch.object(
                    mod,
                    "read_api_key",
                    side_effect=AssertionError("aesthetic mode should not read Evolink key"),
                ):
                    with mock.patch.object(
                        mod,
                        "KimiAestheticClient",
                        FakeKimiClient,
                        create=True,
                    ):
                        with mock.patch.object(mod, "run_batch", fake_run_batch):
                            exit_code = mod.main(
                                [
                                    "--generate-mode",
                                    "aesthetic",
                                    "--input-dir",
                                    str(input_dir),
                                    "--output-dir",
                                    str(output_dir),
                                    "--aesthetic-prompt",
                                    str(prompt_path),
                                    "--face-style-content",
                                    str(face_style_content_path),
                                ]
                            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(captured["generate_mode"], "aesthetic")
        self.assertIsNone(captured["client"])
        self.assertIsInstance(captured["aesthetic_client"], FakeKimiClient)
        self.assertIsNone(captured["source_url_resolver"])
        self.assertEqual(
            captured["aesthetic_prompt_template"],
            "风格：{face_style}\n内容：{face_style_content}",
        )
        self.assertEqual(captured["aesthetic_face_style_content_path"], face_style_content_path)
        self.assertNotIn("aesthetic_face_style_contents", captured)
        self.assertEqual(FakeKimiClient.instances[0].kwargs["api_key"], "kimi-key")

    def test_main_single_mode_uses_aesthetic_mode_without_evolink_key(self) -> None:
        class FakeKimiClient:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        captured = {}

        def fake_run_batch(**kwargs):
            captured.update(kwargs)
            return []

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            prompt_path = root / "prompt.md"
            face_style_content_path = root / "style_content.md"
            input_dir.mkdir()
            prompt_path.write_text("风格：{face_style}", encoding="utf-8")
            face_style_content_path.write_text(
                "# **一、高级脸**\n\n高级核心\n\n# **二、幼态脸**\n\n幼态核心\n\n"
                "# **三、成熟脸**\n\n成熟核心\n\n# **四、混血脸**\n\n混血核心\n\n"
                "# 五、自然妈生脸\n\n自然核心\n",
                encoding="utf-8",
            )

            with mock.patch.dict(mod.os.environ, {"MOONSHOT_API_KEY": "kimi-key"}):
                with mock.patch.object(
                    mod,
                    "read_api_key",
                    side_effect=AssertionError("single mode should not read Evolink key"),
                ):
                    with mock.patch.object(mod, "KimiAestheticClient", FakeKimiClient, create=True):
                        with mock.patch.object(mod, "run_batch", fake_run_batch):
                            exit_code = mod.main(
                                [
                                    "--single",
                                    "--input-dir",
                                    str(input_dir),
                                    "--output-dir",
                                    str(output_dir),
                                    "--aesthetic-prompt",
                                    str(prompt_path),
                                    "--face-style-content",
                                    str(face_style_content_path),
                                ]
                            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(captured["generate_mode"], "aesthetic")
        self.assertTrue(captured["single"])
        self.assertIsNone(captured["client"])
        self.assertIsNone(captured["source_url_resolver"])
        self.assertEqual(captured["aesthetic_face_style_content_path"], face_style_content_path)

    def test_run_batch_images_mode_skips_aesthetic_client(self) -> None:
        class ImageClient:
            def __init__(self) -> None:
                self.calls = 0

            def generate_image(
                self,
                source_image_path: Path,
                prompt: str,
                source_image_url: str | None = None,
            ) -> bytes:
                self.calls += 1
                return f"generated-{prompt}".encode("utf-8")

        class Resolver:
            def resolve(self, source_path: Path) -> str:
                return f"https://files.evolink.ai/{source_path.name}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            image_client = ImageClient()

            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=image_client,
                aesthetic_client=None,
                aesthetic_prompt_template=None,
                max_workers=2,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=Resolver(),
                generate_mode="images",
            )

            image_paths = [
                mod.build_output_path(source, output_dir, face_style)
                for face_style in mod.FACE_STYLES
            ]
            plan_paths = [
                mod.build_aesthetic_plan_path(source, output_dir, face_style)
                for face_style in mod.FACE_STYLES
            ]
            image_exists = [path.exists() for path in image_paths]
            plan_exists = [path.exists() for path in plan_paths]
            report_exists = (output_dir / mod.DEFAULT_REPORT_NAME).exists()

        self.assertEqual(image_client.calls, len(mod.FACE_STYLES))
        self.assertEqual(len(results), len(mod.FACE_STYLES))
        self.assertTrue(all(image_exists))
        self.assertFalse(any(plan_exists))
        self.assertTrue(report_exists)

    def test_run_batch_all_mode_uses_local_front_image_for_aesthetic_reports(self) -> None:
        class ImageClient:
            def __init__(self) -> None:
                self.urls: list[str | None] = []

            def generate_image(
                self,
                source_image_path: Path,
                prompt: str,
                source_image_url: str | None = None,
            ) -> bytes:
                self.urls.append(source_image_url)
                return b"generated-image"

        class AestheticClient:
            def __init__(self) -> None:
                self.urls: list[str] = []

            def generate_plan(self, *, source_image_url: str, prompt: str) -> str:
                self.urls.append(source_image_url)
                return "## 方案"

        class UploadedUrlResolver:
            def resolve(self, source_path: Path) -> str:
                return f"https://files.evolink.ai/{source_path.name}"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            (input_dir / "customer.jpeg").write_bytes(b"source")
            image_client = ImageClient()
            aesthetic_client = AestheticClient()

            mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=image_client,
                aesthetic_client=aesthetic_client,
                aesthetic_prompt_template="风格：{face_style}",
                max_workers=2,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name=mod.DEFAULT_REPORT_NAME,
                source_url_resolver=UploadedUrlResolver(),
                generate_mode="all",
            )

        self.assertTrue(
            all(url == "https://files.evolink.ai/customer.jpeg" for url in image_client.urls)
        )
        self.assertTrue(
            all(url.startswith("data:image/jpeg;base64,") for url in aesthetic_client.urls)
        )

    def test_render_report_creates_table_like_preview_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME
            for face_style in mod.FACE_STYLES:
                result_path = mod.build_output_path(
                    source,
                    output_dir,
                    face_style,
                    report_name=report_path.name,
                )
                result_path.write_bytes(b"image")
                plan_path = mod.build_aesthetic_plan_path(
                    source,
                    output_dir,
                    face_style,
                    report_name=report_path.name,
                )
                plan_path.write_text(
                    f"## {face_style}\n- 美学方案",
                    encoding="utf-8",
                )

            report_path = mod.render_report(
                source_images=[source],
                output_dir=output_dir,
                report_path=report_path,
            )
            html = report_path.read_text(encoding="utf-8")

        self.assertIn("<th>原始照片</th>", html)
        self.assertNotIn("查看美学报告", html)
        self.assertNotIn("aestheticDialog", html)
        self.assertNotIn("aestheticPlans", html)
        self.assertIn('<section class="inline-report">', html)
        self.assertIn("<h2>高级脸</h2>", html)
        self.assertIn("<li>美学方案</li>", html)
        report_stem = Path(mod.DEFAULT_REPORT_NAME).stem
        for face_style in ["高级脸", "幼态脸", "成熟脸", "混血脸", "韩系水光脸"]:
            self.assertIn(f"<th>{face_style}</th>", html)
            self.assertIn(f"customer_{report_stem}_{face_style}.png", html)
        self.assertIn("<h2>成熟脸</h2>", html)
        self.assertNotIn("<th>自然妈生脸</th>", html)
        self.assertNotIn(f"customer_{report_stem}_自然妈生脸.png", html)

    def test_render_report_places_inline_reports_under_matching_face_style_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME

            for face_style in mod.FACE_STYLES:
                result_path = mod.build_output_path(
                    source,
                    output_dir,
                    face_style,
                    report_name=report_path.name,
                )
                result_path.write_bytes(b"image")

            plan_path = mod.build_aesthetic_plan_path(
                source,
                output_dir,
                "高级脸",
                report_name=report_path.name,
            )
            plan_path.write_text("## 高级脸报告", encoding="utf-8")
            mod.build_aesthetic_plan_path(source, output_dir, "成熟脸").write_text(
                "## 成熟脸报告", encoding="utf-8",
            )
            mod.build_aesthetic_plan_path(source, output_dir, "自然妈生脸").write_text(
                "## 自然妈生脸报告", encoding="utf-8",
            )

            report_path = mod.render_report(
                source_images=[source],
                output_dir=output_dir,
                report_path=report_path,
            )
            html = report_path.read_text(encoding="utf-8")

        source_cell = html.split("<td>", 1)[1].split("</td>", 1)[0]
        mature_cell = html.split('alt="customer_index_成熟脸.png">', 1)[1].split("</td>", 1)[0]
        self.assertNotIn("inline-report", source_cell)
        self.assertIn("inline-report", mature_cell)
        self.assertIn("<h2>成熟脸报告</h2>", mature_cell)
        self.assertNotIn("自然妈生脸", html)
        self.assertIn("<h2>高级脸报告</h2>", html)
        self.assertEqual(html.count('class="inline-report"'), 2)
        self.assertNotIn("查看美学报告", html)

    def test_rerunning_mature_style_keeps_other_female_report_columns(self) -> None:
        class ImageClient:
            def generate_image(self, source_image_path, prompt, source_image_url=None) -> bytes:
                return b"new mature image"

        class AestheticClient:
            def generate_plan(self, **kwargs) -> str:
                return "## 成熟脸方案\n\n1. 新方案"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "input"
            output_dir = root / "output"
            input_dir.mkdir()
            (input_dir / "customer.jpg").write_bytes(b"source")
            results = mod.run_batch(
                input_dir=input_dir,
                output_dir=output_dir,
                client=ImageClient(),
                aesthetic_client=AestheticClient(),
                aesthetic_prompt_template="{face_style}",
                max_workers=1,
                max_attempts=1,
                retry_delay_seconds=0,
                overwrite=True,
                report_name="index.html",
                source_url_resolver=None,
                generate_mode="all",
                gender="female",
                face_styles=["成熟脸"],
            )
            report = (output_dir / "index.html").read_text(encoding="utf-8")
            self.assertEqual([p.name for p in output_dir.glob("*.png")], ["customer_index_成熟脸.png"])
            self.assertEqual([p.name for p in output_dir.glob("*.md")], ["customer_index_成熟脸_美学方案.md"])

        self.assertEqual(len(results), 2)
        self.assertTrue(all(result.success for result in results))
        for style in ["高级脸", "幼态脸", "成熟脸", "混血脸", "韩系水光脸"]:
            self.assertIn(f"<th>{style}</th>", report)
        self.assertNotIn("自然妈生脸", report)
        self.assertIn("<h2>成熟脸方案</h2>", report)

    def test_render_report_escapes_inline_aesthetic_plan_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME
            plan_path = mod.build_aesthetic_plan_path(
                source,
                output_dir,
                "高级脸",
                report_name=report_path.name,
            )
            plan_text = "## 高级脸报告\n<script>不应破坏页面</script>"
            plan_path.write_text(plan_text, encoding="utf-8")

            report_path = mod.render_report(
                source_images=[source],
                output_dir=output_dir,
                report_path=report_path,
            )
            html = report_path.read_text(encoding="utf-8")

        self.assertIn("<h2>高级脸报告</h2>", html)
        self.assertIn("&lt;script&gt;不应破坏页面&lt;/script&gt;", html)
        self.assertNotIn('<script type="application/json" id="aestheticPlans">', html)
        self.assertNotIn("</script>", html.lower())

    def test_render_report_renders_markdown_inline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            report_path = output_dir / mod.DEFAULT_REPORT_NAME
            plan_path = mod.build_aesthetic_plan_path(
                source,
                output_dir,
                "高级脸",
                report_name=report_path.name,
            )
            plan_path.write_text(
                "## 1. 风格定位\n\n**优势**：轮廓清晰\n\n- 症状名称：太阳穴凹陷",
                encoding="utf-8",
            )

            report_path = mod.render_report(
                source_images=[source],
                output_dir=output_dir,
                report_path=report_path,
            )
            html = report_path.read_text(encoding="utf-8")

        self.assertIn('<section class="inline-report">', html)
        self.assertIn('<div class="markdown-report">', html)
        self.assertIn("<h2>1. 风格定位</h2>", html)
        self.assertIn("<strong>优势</strong>", html)
        self.assertIn("<li>症状名称：太阳穴凹陷</li>", html)
        self.assertNotIn("function renderMarkdown", html)
        self.assertIn(".markdown-report h2", html)
        self.assertNotIn('<pre class="markdown-report"', html)

    def test_render_report_keeps_legacy_image_names_when_tagged_image_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_dir = root / "模拟照片原图"
            output_dir = root / "模拟照片结果图"
            input_dir.mkdir()
            output_dir.mkdir()
            source = input_dir / "customer.jpeg"
            source.write_bytes(b"source")
            (output_dir / "customer_高级脸.png").write_bytes(b"legacy-image")

            report_path = mod.render_report(
                source_images=[source],
                output_dir=output_dir,
                report_path=output_dir / mod.DEFAULT_REPORT_NAME,
            )
            html = report_path.read_text(encoding="utf-8")

        self.assertIn('src="customer_高级脸.png"', html)


if __name__ == "__main__":
    unittest.main()
