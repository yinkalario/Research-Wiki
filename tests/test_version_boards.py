"""Offline version timeline and selective reads. No real submissions or delivery."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from wikitools.boards import version_board, version_rows  # noqa: E402
from wikitools.reader import project_table  # noqa: E402

APP = "projects/2030_Example/applications/2030_Call/2030_Call.md"
TALK = "presentations/2030-01-10_Talk/2030-01-10_Talk.md"
RECORD = """
## Files

| File | Template | Current |
|---|---|---|
| A | — | A_v3.docx |
| B | — | B_v1.pdf |

## Versions

| File | Version | Date | SHA-256 | Stage |
|---|---|---|---|---|
| A | A_v1.docx | 2030-01-01 | a | submitted |
| A | A_v2.docx | 2030-01-02 | b | ready |
| A | A_v3.docx | 2030-01-03 | c | draft |
| B | B_v1.pdf | 2030-01-01 | d | ready |

## Confirmations

| Date | Files | Evidence |
|---|---|---|
| 2030-01-04 | A_v2.docx + B_v1.pdf | Owner decision |

## Open questions

- [x] Done
- Check delivery date

## Submissions

| Date | Files | Channel | Receipt |
|---|---|---|---|
| 2030-01-02 | A_v1.docx; B_v1.pdf | email | reported, receipt pending |
"""
DELIVERIES = """
## Deliveries

| Date | Files | Evidence |
|---|---|---|
| 2030-01-10 | A_v2.docx | Debrief |
"""


class VersionBoardTest(unittest.TestCase):
    def test_first_lookup_on_an_empty_workspace(self):
        for talk, name in ((False, "最近提交"), (True, "最近交付")):
            empty = "\n".join(version_board(None, [], talk=talk))
            projected = project_table(empty, "Version status", ["当前稿", name])
            self.assertIn("0 rows", projected)
            self.assertIn(name, projected)

    def test_two_file_confirmation_and_later_current(self):
        a, b = version_rows(APP, RECORD)
        for label in (r"#Versions\|A", r"#Files\|A_v3.docx", r"#Confirmations\|A_v2.docx · 2030-01-04",
                      r"#Submissions\|A_v1.docx · 2030-01-02", r"#Open questions\|Check delivery date"):
            self.assertIn(label, a)
        self.assertNotIn("Done", a)
        self.assertNotIn("A_v", b)
        self.assertEqual(b.count("B_v1.pdf"), 3)

    def test_resubmission_ties_and_out_of_order(self):
        data = (RECORD + "| 2030-01-08 | A_v3.docx | web | yes |\n"
                "| 2030-01-06 | A_v1.docx | email | yes |\n"
                "| 2030-01-08 | A_v2.docx | web | corrected |\n")
        a, b = version_rows(APP, data)
        self.assertIn(r"#Submissions\|A_v2.docx · 2030-01-08", a)
        self.assertIn(r"#Submissions\|B_v1.pdf · 2030-01-02", b)

    def test_missing_records_and_ready_are_not_events(self):
        self.assertEqual(version_rows(APP, "")[0].count("未知"), 4)
        self.assertNotIn("#Submissions", version_rows(APP, RECORD.split("## Submissions")[0])[0])
        self.assertIn("未知", version_rows(TALK, RECORD, talk=True)[0])
        a, b = version_rows(TALK, RECORD + DELIVERIES, talk=True)
        self.assertIn(r"#Deliveries\|A_v2.docx · 2030-01-10", a)
        self.assertIn("未知", b)
        self.assertNotIn("#Submissions", a)
        legacy = RECORD.replace("c | draft", "c | delivered")
        self.assertIn(r"#Versions\|A_v3.docx", version_rows(TALK, legacy, talk=True)[0])

    def test_bad_or_forged_events(self):
        for bad in ("B_v4.pdf", "A_v3.docx + A_v2.docx", ""):
            with self.assertRaises(ValueError):
                version_rows(APP, RECORD.replace("A_v1.docx; B_v1.pdf", bad))
        with self.assertRaises(ValueError):
            version_rows(TALK, RECORD + DELIVERIES.replace("2030-01-10", "2030-02-30"), True)
        for quoted in ("~~~\n" + DELIVERIES + "\n~~~", "<!--\n" + DELIVERIES + "\n-->"):
            self.assertNotIn("#Deliveries", version_rows(TALK, RECORD + quoted, talk=True)[0])

    def test_table_projection_retains_escaped_aliases(self):
        text = RECORD.replace("Owner decision", r"[[#Decisions\|Owner]]")
        view = project_table(text, "Confirmations", ["Evidence", "Date"])
        self.assertIn(r"| [[#Decisions\|Owner]] | 2030-01-04 |", view)
        self.assertNotIn("A_v2", view)
        for args in (("Versions", ["no"]), ("Files", ["File", "File"]), ("", ["File"])):
            with self.assertRaises(ValueError):
                project_table(RECORD, *args)
        with self.assertRaises(ValueError):
            project_table(RECORD + "\n| Date | Detail |\n|---|---|\n", "Submissions", ["Date"])
