# Kimi Jinghe Aesthetics Runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新建一个使用 `静和美学.md` 的 Kimi 七弧美学分析脚本，同时支持三人批量运行和自定义照片单次运行，并完全移除风格输入。

**Architecture:** 以现有 `shuziren/run_kimi_three_ting_five_eye.py` 的 Moonshot 请求、图片编码、费用统计及错误处理为稳定基线，创建隔离的新脚本。批量模型简化为三条 `BatchCase`，每条仅包含客户名称和正侧面照片；单次模式继续使用相同的双图消息和流式响应流程。

**Tech Stack:** Python 3、标准库 `argparse` / `dataclasses` / `concurrent.futures` / `unittest`、OpenAI Python SDK 的 Moonshot 兼容接口。

## Global Constraints

- 新脚本必须是 `shuziren/run_kimi_jinghe_aesthetics.py`。
- 默认提示词必须是 `shuziren/静和美学.md`。
- 默认单次输出必须是 `shuziren/kimi_jinghe_aesthetics_result.md`。
- 默认批量输出目录必须是 `shuziren/kimi_jinghe_aesthetics_batch_results`。
- 默认批量模式只处理文书、卡西、千鹤，各运行一次；不包含任何风格字段或风格组合。
- 必须保留 `--single` 和正面、侧面照片参数以支持单次运行。
- 原脚本 `shuziren/run_kimi_three_ting_five_eye.py` 保持不变。
- API 凭据只从 `MOONSHOT_API_KEY` 环境变量读取。
- 验证过程不得发起真实 API 请求。

---

## File Structure

- Create: `shuziren/run_kimi_jinghe_aesthetics.py` — 静和七弧美学命令行入口、Moonshot 请求、批量调度、结果与费用汇总。
- Create: `test_run_kimi_jinghe_aesthetics.py` — 独立加载新脚本，验证默认值、双图消息、三人批量模型、索引输出和单次/批量选择，全程不联网。
- Preserve: `shuziren/run_kimi_three_ting_five_eye.py` — 仅作为实现参考，不编辑。

### Task 1: 静和七弧美学脚本及非联网回归测试

**Files:**

- Create: `test_run_kimi_jinghe_aesthetics.py`
- Create: `shuziren/run_kimi_jinghe_aesthetics.py`
- Reference: `shuziren/run_kimi_three_ting_five_eye.py`
- Reference: `shuziren/静和美学.md`

**Interfaces:**

- Consumes: `MOONSHOT_API_KEY` 环境变量、提示词 `Path`、正面和侧面图片 `Path`。
- Produces: `BatchCase(person_name: str, front_image: Path, side_image: Path)`、`BatchResult`、`parse_args() -> argparse.Namespace`、`build_messages(...) -> list[dict[str, Any]]`、`batch_output_path(...) -> Path`、`write_batch_index(...) -> Path`、`main() -> int`。

- [ ] **Step 1: 写入会因新模块不存在而失败的测试**

创建 `test_run_kimi_jinghe_aesthetics.py`。测试通过 `importlib.util.spec_from_file_location` 加载新脚本，避免要求 `shuziren` 是安装包；核心测试内容如下：

```python
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = (
    Path(__file__).resolve().parent
    / "shuziren"
    / "run_kimi_jinghe_aesthetics.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location(
        "run_kimi_jinghe_aesthetics",
        MODULE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class KimiJingheAestheticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module()

    def test_defaults_target_jinghe_prompt_and_outputs(self) -> None:
        self.assertEqual(
            self.mod.DEFAULT_PROMPT_PATH,
            self.mod.BASE_DIR / "静和美学.md",
        )
        self.assertEqual(
            self.mod.DEFAULT_OUTPUT_PATH,
            self.mod.BASE_DIR / "kimi_jinghe_aesthetics_result.md",
        )
        self.assertEqual(
            self.mod.DEFAULT_BATCH_OUTPUT_DIR,
            self.mod.BASE_DIR / "kimi_jinghe_aesthetics_batch_results",
        )

    def test_batch_cases_cover_each_person_once_without_style(self) -> None:
        cases = self.mod.BATCH_CASES
        self.assertEqual(len(cases), 3)
        self.assertEqual(
            [case.person_name for case in cases],
            ["文书", "卡西", "千鹤"],
        )
        self.assertTrue(all(not hasattr(case, "style") for case in cases))

    def test_batch_output_path_uses_order_and_person_only(self) -> None:
        case = self.mod.BatchCase(
            person_name="卡西",
            front_image=Path("front.jpeg"),
            side_image=Path("side.jpeg"),
        )
        self.assertEqual(
            self.mod.batch_output_path(Path("out"), case, 2),
            Path("out") / "02_卡西.md",
        )

    def test_build_messages_contains_front_and_side_images(self) -> None:
        messages = self.mod.build_messages(
            "system prompt",
            front_image_url="front-data-url",
            side_image_url="side-data-url",
        )
        self.assertEqual(messages[0], {"role": "system", "content": "system prompt"})
        self.assertIn("正面", messages[1]["content"][0]["text"])
        self.assertIn("侧面", messages[1]["content"][0]["text"])
        self.assertEqual(
            messages[1]["content"][1]["image_url"]["url"],
            "front-data-url",
        )
        self.assertEqual(
            messages[1]["content"][2]["image_url"]["url"],
            "side-data-url",
        )

    def test_default_mode_is_batch_and_single_opts_out(self) -> None:
        with mock.patch.object(sys, "argv", ["run_kimi_jinghe_aesthetics.py"]):
            default_args = self.mod.parse_args()
        self.assertTrue(self.mod.should_run_batch(default_args))

        with mock.patch.object(
            sys,
            "argv",
            ["run_kimi_jinghe_aesthetics.py", "--single"],
        ):
            single_args = self.mod.parse_args()
        self.assertFalse(self.mod.should_run_batch(single_args))

    def test_batch_index_has_no_style_column_or_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            case = self.mod.BatchCase(
                person_name="卡西",
                front_image=Path("front.jpeg"),
                side_image=Path("side.jpeg"),
            )
            output_path = output_dir / "01_卡西.md"
            output_path.write_text("ok", encoding="utf-8")
            result = self.mod.BatchResult(
                index=1,
                case=case,
                output_path=output_path,
                elapsed_seconds=1.25,
            )

            index_path = self.mod.write_batch_index(
                output_dir,
                [result],
                model="kimi-k2.6",
                elapsed_seconds=2.5,
            )
            content = index_path.read_text(encoding="utf-8")

        self.assertIn("Kimi 静和七弧美学批量测试结果", content)
        self.assertIn("| 序号 | 人 | 状态 |", content)
        self.assertIn("总执行时间：2.50s", content)
        self.assertNotIn("风格", content)
        self.assertNotIn("清晰利落型", content)
        self.assertNotIn("柔和圆润型", content)
```

同时复用旧测试中对 `image_path_to_data_url`、`format_output_with_reasoning`、流式 `stream_kimi_response` 和非流式 `request_kimi_response` 的假客户端断言，确保移植公共请求能力时不回退。所有假客户端只返回本地 `SimpleNamespace` 数据。

- [ ] **Step 2: 运行测试并确认因目标脚本不存在而失败**

Run:

```bash
python -m unittest test_run_kimi_jinghe_aesthetics.py -v
```

Expected: `ERROR`，错误包含 `FileNotFoundError`，路径指向 `shuziren/run_kimi_jinghe_aesthetics.py`。

- [ ] **Step 3: 创建最小可用的新脚本**

以 `shuziren/run_kimi_three_ting_five_eye.py` 为请求实现基线，用 `apply_patch` 创建新文件。保留以下公共函数的现有行为：

```text
read_prompt
resolve_image_path
image_path_to_data_url
prepare_prompt_for_request
build_messages
get_usage_value
get_dynamic_text_field
format_output_with_reasoning
get_cached_tokens
calculate_cost
format_elapsed_seconds
print_usage_and_cost
build_client
stream_kimi_response
request_kimi_response
format_error_message
```

新脚本的默认常量和批量数据模型必须精确为：

```python
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROMPT_PATH = BASE_DIR / "静和美学.md"
DEFAULT_OUTPUT_PATH = BASE_DIR / "kimi_jinghe_aesthetics_result.md"
DEFAULT_BATCH_OUTPUT_DIR = BASE_DIR / "kimi_jinghe_aesthetics_batch_results"

DEFAULT_FRONT_IMAGE_PATH = BASE_DIR / "20260508-115311.jpeg"
DEFAULT_SIDE_IMAGE_PATH = BASE_DIR / "20260508-115316.jpeg"


@dataclass(frozen=True)
class BatchCase:
    person_name: str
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


BATCH_CASES = [
    BatchCase("文书", BASE_DIR / "正.jpg", BASE_DIR / "侧.jpg"),
    BatchCase(
        "卡西",
        BASE_DIR / "20260508-115311.jpeg",
        BASE_DIR / "20260508-115316.jpeg",
    ),
    BatchCase(
        "千鹤",
        BASE_DIR / "20260508-115321.jpeg",
        BASE_DIR / "20260508-115326.jpeg",
    ),
]
```

`parse_args` 保留设计文档列出的全部参数，将说明文字改为静和七弧美学，并让 `--output` 引用已定义的 `DEFAULT_OUTPUT_PATH`。批量选择保持：

```python
def should_run_batch(args: argparse.Namespace) -> bool:
    return not args.single
```

删除 `STYLE_CASES`、`PERSON_CASES`、`PersonCase`、`apply_preferred_style` 以及所有 `case.style` 访问。批量路径精确实现为：

```python
def batch_output_path(output_dir: Path, case: BatchCase, index: int) -> Path:
    return output_dir / f"{index:02d}_{case.person_name}.md"
```

`run_batch_case` 直接执行：

```python
prompt_text = prepare_prompt_for_request(prompt_template)
```

`write_batch_index` 使用标题 `# Kimi 静和七弧美学批量测试结果`，明细表头使用：

```markdown
| 序号 | 人 | 状态 | 输入 tokens | 输出 tokens | 估算费用 USD | 执行时间 | 结果文件 |
```

`run_batch` 以 `len(BATCH_CASES)` 计算任务数和默认并发上限；日志只包含序号、客户名、耗时与结果路径。`main` 保留默认批量和 `--single` 流式单次两条路径。

- [ ] **Step 4: 运行新脚本的非联网测试并确认通过**

Run:

```bash
python -m unittest test_run_kimi_jinghe_aesthetics.py -v
```

Expected: 所有测试 `OK`，且没有 Moonshot 网络请求。

- [ ] **Step 5: 执行最快的命令行和静态验证**

Run:

```bash
python -m py_compile shuziren/run_kimi_jinghe_aesthetics.py
python shuziren/run_kimi_jinghe_aesthetics.py --help
rg -n 'STYLE_CASES|PERSON_CASES|apply_preferred_style|case\.style|喜欢风格|清晰利落型|柔和圆润型' shuziren/run_kimi_jinghe_aesthetics.py
git diff --check -- shuziren/run_kimi_jinghe_aesthetics.py test_run_kimi_jinghe_aesthetics.py
```

Expected: `py_compile` 和 `--help` 退出状态为 0；`rg` 无匹配并返回 1；`git diff --check` 无输出并返回 0。

- [ ] **Step 6: 检查改动范围并提交**

Run:

```bash
git status --short
git diff -- shuziren/run_kimi_jinghe_aesthetics.py test_run_kimi_jinghe_aesthetics.py
git add -- shuziren/run_kimi_jinghe_aesthetics.py test_run_kimi_jinghe_aesthetics.py
git diff --cached --check
git commit -m "feat: add Kimi Jinghe aesthetics runner"
```

Expected: 提交仅包含新运行脚本和新测试文件；用户已有的其他工作区修改保持原样。
