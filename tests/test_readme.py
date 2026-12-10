"""The English and Chinese READMEs stay short and keep the same sections."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUDGET = 20000


class Readme(unittest.TestCase):
    def test_budget_and_parallel_sections(self):
        en, zh = ROOT / "README.md", ROOT / "README.zh-CN.md"
        if not en.is_file() or not zh.is_file():
            self.skipTest("README files absent")
        for path in (en, zh):
            self.assertLessEqual(len(path.read_bytes()), BUDGET, path.name)
        count = lambda p: len(re.findall(r"(?m)^## ", p.read_text(encoding="utf-8")))
        self.assertEqual(count(en), count(zh))


if __name__ == "__main__":
    unittest.main()
