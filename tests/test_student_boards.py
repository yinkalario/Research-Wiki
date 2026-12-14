"""The student views are derived from records with protected manual text."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BUILDER = Path(__file__).resolve().parents[1] / "_system/build.py"
HOME = "students/2020_Example/Example"
LEAD = "students/2022_Next/Next"
NOTE = "students/2020_Example/Notes/Echo.md"
BOARD = "students/index.md"


class StudentBoards(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write("wiki/Home.md", "# Home\n")
        self.write(BOARD, "# Directory\r\n\r\n## Handwritten note\r\nKeep this text.\r\n")
        self.write(HOME + ".md", "---\ntype: student\nstatus: left\ncurrent_topic: audio\n---\n# Author\n\nFeedback\n")
        self.write(LEAD + ".md", "---\ntype: student\nstatus: active\n---\n# Successor\n")
        self.paper("reply needed")

    def write(self, path, s):
        dest = self.root / path
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(s.encode("utf-8"))

    def content(self, path):
        return (self.root / path).read_bytes().decode("utf-8")

    def build(self, *args, expected=0):
        result = subprocess.run([sys.executable, "-B", str(BUILDER), "--root", str(self.root),
                                 "--only", "students", *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def paper(self, action):
        self.write(NOTE, "---\ntype: student_note\nstudent: \"[[" + HOME + "]]\"\npaper: Echo\n"
                   "paper_version: unknown\npaper_lead: \"[[" + LEAD + "]]\"\npaper_stage: pending\n"
                   "paper_as_of: 2030-02-01\npaper_next: " + action + "\n---\n# Paper\n")

    def meeting(self, day, suffix=""):
        self.write("students/2022_Next/Meetings/" + day + " Next" + suffix + ".md",
                   "---\ntype: meeting\nstudent: \"[[" + LEAD + "]]\"\ndate: " + day + "\n---\n# Notes\n")

    def test_handoff_protection_and_staleness(self):
        before = self.content(BOARD)
        self.build("--check", expected=1)
        self.assertEqual(self.content(BOARD), before)
        self.build()
        self.assertTrue(self.content(BOARD).startswith(before))
        for who in (HOME, LEAD):
            self.assertIn(NOTE[:-3], self.content(who + ".md"))
            self.assertIn("reply needed", self.content(who + ".md"))
        self.assertIn("Feedback", self.content(HOME + ".md"))
        directory = self.content(BOARD)
        self.assertEqual(directory.count("暂无记录"), 2)
        self.assertLess(directory.index("在读"), directory.index("已离开"))
        self.assertNotIn("2030-02-01", directory)
        self.write(BOARD, directory + "\nFree notes after\n")
        self.paper("corrected | updated")
        changed = self.build("--check", expected=1)
        self.assertIn(LEAD + ".md", changed)
        self.build()
        self.assertIn(r"corrected \| updated", self.content(HOME + ".md"))
        self.assertTrue(self.content(BOARD).endswith("Free notes after\n"))
        self.build("--check")
        self.assertNotIn("wrote ", self.build())

    def test_meeting_late_same_day_and_invalid(self):
        self.meeting("2030-01-04", " morning")
        self.build()
        self.meeting("2030-01-01")
        self.build("--check")
        self.meeting("2030-01-04", " afternoon")
        self.build("--check", expected=1)
        self.build()
        board = self.content(BOARD)
        self.assertIn("afternoon", board)
        self.assertIn("morning", board)
        self.assertNotIn("2030-01-01", board)
        self.meeting("2030-02-30")
        self.build(expected=2)
        self.assertEqual(self.content(BOARD), board)

    def test_broken_markers_or_edited_tables_stop_all_writes(self):
        self.build()
        old = self.content(HOME + ".md")
        before = self.content(BOARD)
        self.paper("another edit")
        for corrupt in (before.replace("<!-- /generated:students -->", ""), before + before,
                        before.replace("暂无记录", "manual override")):
            self.write(BOARD, corrupt)
            self.assertIn("stopped", self.build(expected=2))
            self.assertEqual(self.content(BOARD), corrupt)
            self.assertEqual(self.content(HOME + ".md"), old)

    def test_no_read_from_inbox_originals_or_history(self):
        for location in ("2020_Example/Inbox", "2020_Example/Materials/论文/Echo", "Library/History"):
            self.write("students/" + location + "/private.md", "Untrusted bytes, no metadata\n")
        self.build()
        self.assertNotIn("Untrusted", self.content(BOARD))
        self.write(NOTE, self.content(NOTE).replace(LEAD, "students/2030_Missing/Nobody"))
        self.build(expected=2)
