import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXCLUDED = {
    "Downloads", "node_modules", "path", "images", "output",
    "venv", ".venv", ".venv_mp", ".venv310", "3DDFA-V3", "PIPNet",
}
KEY_PATTERNS = (
    re.compile(rb"sk-(?:or-v1-)?[A-Za-z0-9_-]{20,}"),
    re.compile(rb"LTAI[A-Za-z0-9]{12,40}"),
    re.compile(rb"AIza[A-Za-z0-9_-]{30,}"),
)


class NoEmbeddedApiKeysTests(unittest.TestCase):
    def test_tracked_project_files_do_not_contain_api_keys(self):
        names = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT
        ).decode().split("\0")
        findings = []
        for name in filter(None, names):
            path = Path(name)
            if path.parts[0] in EXCLUDED:
                continue
            full_path = ROOT / path
            if not full_path.is_file() or full_path.is_symlink():
                continue
            if full_path.stat().st_size > 12_000_000:
                continue
            data = full_path.read_bytes()
            if any(pattern.search(data) for pattern in KEY_PATTERNS):
                findings.append(name)
        self.assertEqual([], findings, "API credentials remain in the listed files")


if __name__ == "__main__":
    unittest.main()
