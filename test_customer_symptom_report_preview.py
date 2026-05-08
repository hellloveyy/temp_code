import unittest
from pathlib import Path


class CustomerSymptomReportPreviewTests(unittest.TestCase):
    def test_report_preview_contains_required_medical_report_markers(self) -> None:
        html_path = Path(
            "/Users/lizhihua/Downloads/temp_code/shuziren/customer_symptom_report_preview.html"
        )
        self.assertTrue(html_path.exists())

        content = html_path.read_text(encoding="utf-8")
        self.assertIn("客户症状识别报告", content)
        self.assertIn("李志华", content)
        self.assertIn("症状分类", content)
        self.assertIn("产品推荐理由", content)


if __name__ == "__main__":
    unittest.main()
