"""Generate an index for a disposable vault and check it against lint's index rules."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
BUILDER = SYSTEM / "build_index.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SYSTEM))
from lint import Lint  # noqa: E402


def page(title, typ, summary, aliases="[]", updated="2030-01-02"):
    return (
        "---\ntitle: \"%s\"\ntype: %s\nsummary: \"%s\"\naliases: %s\ntags: []\nsources: []\n"
        "status: active\nneeds_review: false\ncreated: \"2030-01-01\"\nupdated: \"%s\"\n---\n\n# %s\n"
        % (title, typ, summary, aliases, updated, title)
    )


class BuildIndex(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "_system").mkdir()
        self.write("wiki/Home.md", "# Home\n")
        self.write("wiki/concepts/Zeta method.md", page("Zeta method", "concept", "Second concept.", '["ZM", "泽塔"]'))
        self.write("wiki/concepts/alpha idea.md", page("alpha idea", "concept", "First concept.", updated="2030-02-03"))
        self.write("wiki/sources/Paper (Doe, 2030).md", page("Paper (Doe, 2030)", "source", "A paper."))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_builder(self, *args):
        return subprocess.run([sys.executable, str(BUILDER), "--root", str(self.root), *args],
                              capture_output=True, text=True)

    def index(self):
        return (self.root / "_system/index.md").read_text(encoding="utf-8")

    def test_layout_and_order(self):
        self.assertEqual(self.run_builder().returncode, 0)
        text = self.index()
        self.assertIn("Knowledge pages: 3", text)
        self.assertIn("Last updated: 2030-02-03", text)
        self.assertIn("- [[wiki/concepts/Zeta method]] · ZM; 泽塔", text)
        self.assertIn("- [[wiki/concepts/alpha idea]] — First concept. · updated 2030-02-03", text)
        self.assertLess(text.index("concepts/alpha idea]]"), text.index("concepts/Zeta method]]"))
        self.assertLess(text.index("### Concepts"), text.index("### Sources"))
        lines = text.split("\n")
        start = lines.index("## Summaries") + 1
        self.assertIn("Summaries start at line %d." % start, text)
        self.assertNotIn("\n\n\n", text)

    def test_check_mode_and_determinism(self):
        self.assertEqual(self.run_builder("--check").returncode, 1)
        self.run_builder()
        first = self.index()
        self.assertEqual(self.run_builder("--check").returncode, 0)
        self.run_builder()
        self.assertEqual(self.index(), first)
        self.write("wiki/sources/Paper (Doe, 2030).md", page("Paper (Doe, 2030)", "source", "Changed."))
        self.assertEqual(self.run_builder("--check").returncode, 1)
        self.assertEqual(self.index(), first)

    def test_lint_accepts_generated_index(self):
        self.run_builder()
        lint = Lint(self.root, check_hash=False)
        lint.scan()
        lint.load_pages()
        lint.check_index()
        self.assertEqual([f for f in lint.findings if f[1].endswith("INDEX")], [])


if __name__ == "__main__":
    unittest.main()
