"""Portable rule resolution and staged reading. All mutation stays in temp."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT / "_system"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SYSTEM))
from wikitools.rules import bundle, check_cards  # noqa: E402


class ReadingTests(unittest.TestCase):
    def route(self, *tasks, **options):
        text, diagnostics = bundle(ROOT, tasks, strict=True, **options)
        self.assertFalse(diagnostics)
        return text

    def test_all_cards_have_resolvable_actions(self):
        self.assertEqual(check_cards(ROOT), 11)
        self.assertIn("# Private exchange", self.route("exchange"))
        self.assertIn("## K2 ", self.route("exchange:receive"))
        self.assertNotIn("## K2 ", self.route("exchange"))
        self.assertNotIn("# Private exchange", self.route("query"))
        self.assertIn("# Outputs area", self.route("output"))
        self.assertIn("type: research_output", self.route("output:create"))
        self.assertNotIn("type: research_output", self.route("query"))
        for card in (SYSTEM / "cards").glob("*.md"):
            text = self.route(card.stem, entry=True)
            for n in range(1, 13):
                self.assertIn("**I%d**" % n, text)
            self.assertIn("Confirmation boundary (K5)", text)
            self.assertIn("Push only on request", text)
            if (SYSTEM / "owner.md").exists():
                self.assertIn((SYSTEM / "owner.md").read_text(encoding="utf-8").strip(), text)

    def test_client_neutral_entry_and_local_applications(self):
        self.assertEqual((ROOT/"CLAUDE.md").read_text(encoding="utf-8").strip(), "@AGENTS.md")
        for task in ("query","project-apply:create","project-run:report","output:write",
                     "student-prep:paper","presentation:debrief"):
            route = self.route(task,entry=True)
            self.assertIn("Use Research alone by default",route)
            self.assertNotIn("# Private exchange",route)
            self.assertNotIn("--professional-root",route)
            self.assertNotRegex(route,r"(?i)\.\.[/\\]professional[_ ]wiki")
        form = self.route("project-apply:create")
        self.assertIn("leave just that field pending",form)
        self.assertIn("leave unsupported fields pending",form)
        self.assertIn("--professional-root FOLDER",self.route("exchange"))

    def test_query_cannot_accidentally_enter_ingest(self):
        t = self.route("query")
        self.assertIn("No changes", t)
        self.assertNotIn("## Adapter", t)
        t = self.route("query:original")
        self.assertIn("## Adapter", t)
        self.assertIn("## Evidence identity", t)
        self.assertNotIn("# Card: Standard", t)

    def test_cross_area_and_escalation(self):
        t = self.route("student-prep", "presentation")
        self.assertEqual(t.count("## K4 "), 1)
        self.assertEqual(t.count("## K1 "), 1)
        self.assertNotIn("## K3 ", t)
        self.assertNotIn("## K6 ", t)
        self.assertIn("## K2 ", self.route("student-prep:prep"))
        extra = self.route("student-prep:file", after=["student-prep:prep"])
        self.assertIn("## K6 ", extra)
        self.assertIn("## Filing", extra)
        self.assertNotIn("## K2 ", extra)
        self.assertNotIn("## K4 ", extra)
        self.assertIn("## K3 ", self.route("presentation:slides"))
        self.assertIn("## K3 ", self.route("project-apply:write"))
        self.assertIn("only if the owner is confirmed as the actual presenter", self.route("presentation"))
        for card in ("student-prep", "presentation", "project-apply"):
            text = self.route(card + ":question")
            self.assertIn("## K6 ", text)
            self.assertIn("question_status", text)
            self.assertIn("## Budgets", text)

        self.assertIn("without the project name", self.route("project-apply:question"))
        self.assertIn("after the owner agrees", self.route("presentation:question"))
        self.assertIn("## Ideas", self.route("student-prep:question"))
        self.assertIn("## Invariants", self.route("student-prep:file", after=["student-prep"], entry=True))

    def test_gates_before_ingest_and_release(self):
        for action in ["classify", "restructure"]:
            self.assertIn("## K6 ", self.route("zotero-batch:" + action))
        t = self.route("zotero-batch:ingest", "ingest-standard:deep")
        self.assertEqual(t.count("# Card: Standard"), 1)
        for s in ("## K2 ", "## K6 ", "## Discovery", "## Annotations",
                  "## Classification", "## Connection scope", "## Key equations"):
            self.assertIn(s, t)
        for s in ("## 11.", "# Students area", "# Projects area", "# Zotero area"):
            self.assertIn(s, self.route("maintenance:release"))

    def test_no_authority_or_path_from_arbitrary_input(self):
        for task in ["../secret", "/tmp/owner", "query#x", "query:../x"]:
            with self.assertRaises(ValueError):
                bundle(ROOT, [task])
        bad = subprocess.run([sys.executable, "-B", str(SYSTEM / "lookup.py"), "rules", "query", "bogus"],
                             text=True, capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertFalse(bad.stdout)

    def test_expansion_fallback_and_cycle(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            folder = root / "_system/cards"
            folder.mkdir(parents=True)
            (root / "_system/students.md").write_text("# Test\n## A\nOne\n## B\nTwo\n", encoding="utf-8")
            card = folder / "one.md"
            (root / "AGENTS.md").write_text("| Read | one |\n| Absent | missing |\n", encoding="utf-8")
            card.write_text("# One\n\nLoads: -\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disagree"):
                check_cards(root)
            card.write_text("# One\n\nLoads: -\n\nOn save: projects.md\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "together"):
                bundle(root, ["one"])
            card.write_text("# One\n\nLoads: students.md#A\nOn write: students.md#B\n", encoding="utf-8")
            self.assertNotIn("Two", bundle(root, ["one"])[0])
            t, notes = bundle(root, ["one:unknown"])
            self.assertTrue(notes)
            self.assertIn("Two", t)
            card.write_text("# One\n\nLoads: students.md#Missing\n", encoding="utf-8")
            t, notes = bundle(root, ["one"])
            self.assertIn("Two", t)
            self.assertTrue(notes)
            with self.assertRaises(ValueError):
                bundle(root, ["one"], strict=True)
            for broken in ["cards/one.md", "../owner.md", "log.md", "students.md#A ../s"]:
                card.write_text("# One\n\nLoads: " + broken + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    bundle(root, ["one"])
            card.write_text("# One\n\nLoads: projects.md\n", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                bundle(root, ["one"])


if __name__ == "__main__":
    unittest.main()
