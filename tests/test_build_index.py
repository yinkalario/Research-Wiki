"""Generate an index for a disposable vault and check it against lint's index rules."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
BUILDER = SYSTEM / "build.py"
ALIAS = SYSTEM / "build_index.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SYSTEM))
from lint import Lint  # noqa: E402
from wikitools import index, retrieval  # noqa: E402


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
        return subprocess.run([sys.executable, str(BUILDER), "--root", str(self.root), "--only", "index", *args],
                              capture_output=True, text=True)

    def index(self):
        return (self.root / "_system/index.md").read_text(encoding="utf-8")

    def test_layout_and_order(self):
        self.assertEqual(self.run_builder().returncode, 0)
        text = self.index()
        self.assertIn("Knowledge pages: 3", text)
        self.assertIn("Last updated: 2030-02-03", text)
        self.assertIn("- [[Zeta method]] · ZM; 泽塔", text)
        self.assertIn("- [[Paper (Doe, 2030)]]\n", text)
        self.assertIn("- [[Home]] ·", text)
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

    def test_catalog_parts_are_whole_utf8_rows(self):
        for i in range(96):
            self.write("wiki/concepts/屏幕%d.md" % i,
                       page("屏幕%d" % i, "concept", "Short.", '["'+("测量"*80)+'"]'))
        self.assertEqual(self.run_builder().returncode, 0)
        text = self.index()
        parts = index.catalog_parts(text)
        self.assertGreater(len(parts), 2)
        self.assertEqual("".join(parts), index.catalog_text(text))
        self.assertTrue(all(0 < len(p.encode()) <= index.CATALOG_BUDGET for p in parts))
        self.assertEqual(len(retrieval.page_lines(text)), 100)
        self.assertEqual(retrieval.search(text, ["屏幕95"]).count("wiki/concepts/屏幕95"), 1)
        self.assertEqual(len(index.catalog_parts(text.replace("· page 2\n", "· page 3\n"))), 1)
        cmd = [sys.executable, "-B", str(SYSTEM/"lookup.py"), "--root", str(self.root), "search"]
        def seek(*args):
            return subprocess.run(cmd + list(args), capture_output=True, text=True)
        self.assertEqual(seek("--catalog-page", "2").stdout, parts[1])
        self.assertEqual(seek("--catalog").stdout, "".join(parts))
        self.assertEqual(seek("--summaries").stdout, text[len("".join(parts)):])
        for n in (0, len(parts)+1):
            self.assertNotEqual(seek("--catalog-page", str(n)).returncode, 0)
        self.assertEqual(self.run_builder("--check").returncode, 0)

    def test_single_oversize_row_stays_visible(self):
        alias = "界" * 7000
        self.write("wiki/concepts/Long.md", page("Long", "concept", "Long.", '["'+alias+'"]'))
        self.assertEqual(self.run_builder().returncode, 0)
        parts = index.catalog_parts(self.index())
        self.assertEqual(sum(alias in part for part in parts), 1)
        lint = Lint(self.root)
        lint.run()
        self.assertEqual(sum(code == "W-CATALOG" for _, code, _, _ in lint.findings), 1)

    def test_all_outputs_are_utf8_lf_and_check_never_writes(self):
        for name in ("presentations", "projects"):
            (self.root / name).mkdir()
        self.write("_system/STATE.md", "# 状态\n\n- Inventory (generated): old\n")
        command = [sys.executable, "-B", str(BUILDER), "--root", str(self.root)]
        outputs = [self.root / rel for rel in (
            "_system/index.md", "projects/项目申请.md", "presentations/报告.md", "_system/STATE.md")]

        def run(*args, expected=0):
            result = subprocess.run(command + list(args), capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stderr + result.stdout)

        run("--check", expected=1)
        self.assertFalse(outputs[0].exists())
        run()
        first = [p.read_bytes() for p in outputs]
        for buf in first:
            self.assertTrue(buf.decode("utf-8").endswith("\n"))
            self.assertNotIn(b"\r", buf)
        for p, buf in zip(outputs, first):
            p.write_bytes(buf.replace(b"\n", b"\r\n"))
        run("--check", expected=1)
        self.assertTrue(all(b"\r\n" in p.read_bytes() for p in outputs))
        run()
        times = [p.stat().st_mtime_ns for p in outputs]
        run("--check")
        run()
        self.assertEqual(first, [p.read_bytes() for p in outputs])
        self.assertEqual(times, [p.stat().st_mtime_ns for p in outputs])

    def test_source_aliases_move_to_summaries(self):
        self.write("wiki/sources/Paper (Doe, 2030).md", page("Paper (Doe, 2030)", "source", "A paper.", '["DoePaper"]'))
        self.run_builder()
        catalog, summaries = self.index().split("\n## Summaries\n")
        self.assertNotIn("DoePaper", catalog)
        self.assertIn("- [[wiki/sources/Paper (Doe, 2030)]] — A paper. · aliases: DoePaper · updated 2030-01-02", summaries)

    def test_long_alias_lists_overflow_to_summaries(self):
        self.write("wiki/concepts/Zeta method.md", page("Zeta method", "concept", "Second concept.", '["A1", "A2", "A3", "A4", "A5"]'))
        self.run_builder()
        catalog, summaries = self.index().split("\n## Summaries\n")
        self.assertIn("- [[Zeta method]] · A1; A2; A3\n", catalog)
        self.assertIn("- [[wiki/concepts/Zeta method]] — Second concept. · aliases: A4; A5 · updated 2030-01-02", summaries)

    def test_deprecated_alias_builds_the_same_index(self):
        self.run_builder()
        first = self.index()
        (self.root / "_system/index.md").unlink()
        result = subprocess.run([sys.executable, str(ALIAS), "--root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.index(), first)

    def test_state_inventory_line(self):
        self.write("_system/STATE.md", "# State\n\n- Inventory (generated): old\n- Other line\n")
        result = subprocess.run([sys.executable, str(BUILDER), "--root", str(self.root), "--only", "state"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        state = (self.root / "_system/STATE.md").read_text(encoding="utf-8")
        line = [x for x in state.split("\n") if x.startswith("- Inventory (generated):")][0]
        self.assertIn("1 Sources", line)
        self.assertIn("2 Concepts", line)
        self.assertNotIn("Promote", line)
        self.assertIn("- Other line", state)
        check = subprocess.run([sys.executable, str(BUILDER), "--root", str(self.root), "--only", "state", "--check"],
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout)

    def test_lint_accepts_generated_index(self):
        self.run_builder()
        lint = Lint(self.root, check_hash=False)
        lint.scan()
        lint.load_pages()
        lint.check_index()
        self.assertEqual([f for f in lint.findings if f[1].endswith("INDEX")], [])


if __name__ == "__main__":
    unittest.main()
