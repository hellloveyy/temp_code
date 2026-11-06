import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = (
    Path(__file__).resolve().parent
    / "shuziren"
    / "run_kimi_jinghe.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location(
        "run_kimi_jinghe",
        MODULE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class KimiJingheCostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module()

    @staticmethod
    def usage() -> dict[str, int]:
        return {
            "prompt_tokens": 2_000_000,
            "cached_tokens": 1_000_000,
            "completion_tokens": 1_000_000,
            "total_tokens": 3_000_000,
        }

    def test_calculate_cost_uses_kimi_k3_cny_rates(self) -> None:
        cost = self.mod.calculate_cost(self.usage())

        self.assertEqual(cost["uncached_input_tokens"], 1_000_000)
        self.assertEqual(cost["input_cny"], 20.0)
        self.assertEqual(cost["cached_input_cny"], 2.0)
        self.assertEqual(cost["output_cny"], 100.0)
        self.assertEqual(cost["total_cny"], 122.0)

    def test_print_usage_and_cost_reports_cny_without_exchange_rate(self) -> None:
        with mock.patch("sys.stderr", new_callable=io.StringIO) as stderr:
            self.mod.print_usage_and_cost(self.usage(), model="kimi-k3")

        output = stderr.getvalue()
        self.assertIn("估算费用：¥122.0000", output)
        self.assertNotIn("USD", output)
        self.assertNotIn("汇率", output)

    def test_batch_index_reports_cny_cost_and_total(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            case = self.mod.BatchCase(
                person_name="卡西",
                style="无",
                front_image=Path("front.jpeg"),
                side_image=Path("side.jpeg"),
            )
            result_path = output_dir / "01_卡西_无.md"
            result_path.write_text("ok", encoding="utf-8")
            result = self.mod.BatchResult(
                index=1,
                case=case,
                output_path=result_path,
                usage=self.usage(),
                elapsed_seconds=1.25,
            )

            index_path = self.mod.write_batch_index(
                output_dir,
                [result],
                model="kimi-k3",
                elapsed_seconds=2.5,
            )
            content = index_path.read_text(encoding="utf-8")

        self.assertIn("估算费用 CNY", content)
        self.assertIn("122.000000", content)
        self.assertIn("总估算费用：¥122.000000", content)
        self.assertNotIn("估算费用 USD", content)


if __name__ == "__main__":
    unittest.main()
