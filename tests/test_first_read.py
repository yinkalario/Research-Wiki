"""Opt-in task scope, private isolation and batched reads using synthetic text only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
sys.path.insert(0, str(SYSTEM))
from wikitools import brief, retrieval  # noqa: E402

BOARD = ("## Current\n\n| Student | Meeting | Paper |\n|---|---|---|\n"
         "| [[students/2030_Example/Example\\|示例]] | [[students/2030_Example/Meetings/One]] "
         "| [[students/2030_Example/Notes/One-Study]] |\n")


class FirstRead(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name).resolve()
        self.put("AGENTS.md", "# Test")
        self.put("_system/owner.md", "private preference")
        self.put("_system/cards/student-prep.md", "# Student\n\nLoads: -\nOn paper: -\nOn prep: -\n")
        self.put("_system/cards/query.md", "# Read\n\nLoads: -\n")
        self.put("students/index.md", BOARD)
        self.put("students/2030_Example/Example.md", "# Example\n## Current status\nprivate body\n")
        self.put("students/2030_Example/Meetings/One.md", "# Meeting\n## Recent meeting\n")
        self.put("students/2030_Example/Notes/One-Study.md", "# Notes\n## Latest revision\nprivate note\n")
        self.put("students/2030_Example/Inbox/Intake.md", "## Opaque marker\n")
        self.put("presentations/报告.md", "## Event\n\n| Title | Deck |\n|---|---|\n"
                  "| Example | [[presentations/2030-01-01_Example/2030-01-01_Example]] |\n")
        self.put("presentations/2030-01-01_Example/2030-01-01_Example.md", "## Reuse\nno cross-area leak\n")
        self.put("wiki/sources/Public.md", '---\ntitle: "Public"\ntype: source\nsummary: "Shared"\n'
                 'aliases: []\ntags: []\nsources: []\nstatus: active\nneeds_review: false\n'
                 'created: "2030-01-01"\nupdated: "2030-01-01"\n---\n# Public\n## Discussion\n')
        self.put("_system/index.md", retrieval.current_index(self.root)[0])
        self.put("_system/manifest.json", '{"version":1,"sources":{"raw/Example.txt":{"title":"Example"}}}\n')

    def put(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body.encode())

    def run_lookup(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", str(SYSTEM / "lookup.py"), "--root", str(self.root), *args],
                           capture_output=True, encoding="utf-8")
        self.assertEqual(p.returncode, code, p.stderr)
        return p.stdout

    def test_lookup_in_a_legacy_pipe_still_writes_utf8(self):
        cmd = [sys.executable, "-B", str(SYSTEM / "lookup.py"), "--root", str(self.root),
               "rules", "student-prep:paper", "--find", "示例"]
        p = subprocess.run(cmd, capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("示例", p.stdout.decode("utf-8"))

    def test_scoped_bundle_and_matching_outline(self):
        p = self.run_lookup("rules", "student-prep:paper", "--find", "One_Study")
        self.assertLess(p.index("private preference"), p.index("Latest revision"))
        self.assertIn("Current status", p)
        for value in ("private body", "private note", "Recent meeting", "Opaque marker", "Reuse"):
            self.assertNotIn(value, p)
        prep = self.run_lookup("rules", "student-prep:prep", "--after", "student-prep:paper", "--find", "示例")
        self.assertIn("Recent meeting", prep)
        self.assertNotIn("Latest revision", prep)
        self.assertNotIn("private preference", prep)

    def test_search_and_record_boundaries(self):
        t = self.run_lookup("rules", "query", "--find", "Public")
        self.assertIn("Discussion", t)
        self.assertIn("matching lines", t)
        self.assertNotIn("Latest revision", t)
        self.assertNotIn("presentations/报告.md", t)
        combo = brief.locate(self.root, ["query", "presentation"], ["Example", "Shared"])
        self.assertIn("Discussion", combo)
        self.assertIn("Reuse", combo)
        self.assertNotIn("students/index.md", combo)
        self.assertIn("0 matching rows", brief.locate(self.root, ["student-prep"], ["absent"]))
        self.assertIn("raw/Example", brief.locate(self.root, ["ingest-standard"], ["Example"]))
        self.assertIn("raw/Example", brief.locate(self.root, ["zotero-batch"], ["Example"]))
        with self.assertRaises(ValueError):
            brief.locate(self.root, ["maintenance"], ["Example"])

    def test_board_dates_keep_all_years_when_unspecified(self):
        def find(term):
            return brief.locate(self.root, ["presentation"], [term])

        for term in ("1月1日", "1 月 01 日", "2030 年 1 月 1 日"):
            self.assertIn("##", find(term))
            self.assertIn("Reuse", find(term))
        for term in ("2029年1月1日", "1月11日", "2030年2月1日"):
            self.assertIn("0 matching rows", find(term))

    def test_multiple_records_are_atomic_with_per_record_consent(self):
        query = ("read", "wiki/sources/Public.md", "--heading", "Discussion", "--next")
        note = "students/2030_Example/Notes/One-Study.md"
        deck = "presentations/2030-01-01_Example/2030-01-01_Example.md"
        mixed = (*query, note, "--area", "students", "--line", "2", "--next", deck)
        result = self.run_lookup(*mixed, "--area", "presentations", "--all")
        self.assertLess(result.index("Discussion"), result.index("private note"))
        self.assertLess(result.index("private note"), result.index("no cross-area leak"))
        self.assertFalse(self.run_lookup(*mixed, "--all", code=2))
        self.assertFalse(self.run_lookup(*query, note, "--all", code=2))
        self.assertFalse(self.run_lookup(*query, code=2))
        self.assertFalse(self.run_lookup(*query, note, "--area", "students", "--all",
                                         "--next", note, "--all", code=2))

    def test_untrusted_board_cannot_read_inbox_or_cross_area(self):
        self.put("students/index.md", BOARD.replace("Meetings/One", "Inbox/Intake"))
        with self.assertRaises(ValueError):
            brief.locate(self.root, ["student-prep:prep"], ["示例"])
        self.put("students/index.md", BOARD.replace("students/2030_Example/Meetings/One", "presentations/报告"))
        p = brief.locate(self.root, ["student-prep:prep"], ["示例"])
        self.assertNotIn("## Event", p)
        self.assertNotIn("Deck", p)

    def test_multiple_windows_do_not_silently_replace_each_other(self):
        args = ("read", "wiki/sources/Public.md")
        t = self.run_lookup(*args, "--heading", "Public", "--heading", "Discussion")
        self.assertEqual(t.count("Lines "), 2)
        t = self.run_lookup(*args, "--line", "1-3", "--line", "12-", "--context", "0")
        self.assertIn("title:", t)
        self.assertIn("## Discussion", t)
        self.assertNotIn("aliases:", t)
        mixed = self.run_lookup(*args, "--heading", "Discussion", "--line", "1-2", "--context", "0")
        self.assertEqual(mixed.count("Lines "), 2)
        self.assertLess(mixed.index("## Discussion"), mixed.index("title:"))
        self.assertFalse(self.run_lookup(*args, "--heading", "Discussion", "--line", "1", "--columns", "A", code=2))
        self.assertFalse(self.run_lookup(*args, "--line", "3", "--outline", code=2))
        self.assertFalse(self.run_lookup(*args, code=2))
        self.assertFalse(self.run_lookup(*args, "--line", "1", "--line", "900-", code=2))
        self.assertFalse(self.run_lookup(*args, "--heading", "Public", "--heading", "D", "--columns", "A", code=2))
