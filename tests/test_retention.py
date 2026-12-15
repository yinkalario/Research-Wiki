"""Non-destructive examples of edits, corrections and lost evidence."""
from pathlib import Path
import tempfile
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from wikitools import retention  # noqa: E402
import verify  # noqa: E402

PAGE = "students/2030_Example/Notes/Calibration.md"
RAW = "students/2030_Example/Materials/论文/2030-01-03_Method.txt"
NEW = "students/2030_Example/Materials/论文/Calibration/2030-01-03_Method.txt"
EXACT = ["Advisor v1: Keep the original baseline.", "| Room A | clean | 0.73 |",
         "No improvement on real recordings.", "The small sample excludes night-time scenes."]
ORIGINAL = """---
title: "Calibration"
aliases: ["Old name"]
material_hashes: ["sha256:%s"]
materials: ["%s"]
---
# Calibration

## Feedback
Advisor v1: Keep the original baseline.

## Evidence
| Room | Condition | F1 |
|---|---|---|
| Room A | clean | 0.73 |
| Room B | noisy | 0.51 |

No improvement on real recordings.
The small sample excludes night-time scenes.
Dated finding 2029. ^historical
In Room B, F1 was 0.51 on noisy clips.
[[%s]] · zotero://open-pdf/library/items/AAAAAAAA?page=3
""" % ("3"*64, RAW, RAW)
BEFORE = "In Room B, F1 was 0.51 on noisy clips."
AFTER = "On noisy clips from Room B the F1 was 0.51."


def spec():
    return dict(page=PAGE, into=[PAGE], exact=EXACT,
                review=[{"from": BEFORE, "to": AFTER, "target": PAGE, "reason": "Shorten, retain scope"}])


class Retention(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.write(PAGE, ORIGINAL)
        self.write(RAW, "Evidence version 1")
        self.goal = spec()
        self.plan = {"protect": [self.goal],
                     "find": [dict(area="students", question="Old name", targets=[PAGE])]}
        self.before = verify.prepare(self.root, self.plan)

    def write(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_silent_losses_and_lost_context(self):
        substitutions = [(s, "") for s in EXACT] + [
            ("| Room A | clean |", "| Room C | noisy |"), ("^historical", "^now"), ("Old name", "New name"),
            ("page=3", "page=4"), ("3"*64, "7"*64), (BEFORE, AFTER.replace("noisy", "clean")),
            (EXACT[1], "<!--\n" + EXACT[1] + "\n-->")]
        for old, new in substitutions:
            with self.subTest(old=old):
                self.write(PAGE, ORIGINAL.replace(old, new).replace(BEFORE, AFTER))
                with self.assertRaisesRegex(ValueError, "Calibration.md"):
                    verify.review_items(self.root, self.before)

    def test_no_advisor_quote_alias_or_aggregate_in_error_output(self):
        for phrase in [EXACT[0], "Old name", BEFORE]:
            self.write(PAGE, ORIGINAL.replace(phrase, ""))
            with self.assertRaises(ValueError) as caught:
                verify.review_items(self.root, self.before)
            self.assertNotIn(phrase, str(caught.exception))
            self.assertNotIn(AFTER, str(caught.exception))
            self.assertNotIn("Calibration", verify.diagnostic(caught.exception))
            self.assertIn("private record", verify.diagnostic(caught.exception))

    def test_negative_review_and_context_drift(self):
        self.write(PAGE, ORIGINAL.replace(BEFORE, AFTER))
        items = verify.review_items(self.root, self.before)
        key, = items
        self.assertIn("Room B", items[key]["before"]["context"])
        review = dict(reviewer="independent fixture", approved=True, basis="Same room, noise, metric and value")
        for mark in (None, {}, {key: dict(review, approved=False)}, {key: dict(review, basis="yes")}):
            with self.assertRaisesRegex(ValueError, "review needed"):
                verify.verify(self.root, self.before, decisions=mark)
        verify.verify(self.root, self.before, decisions={key: review})
        self.write(PAGE, ORIGINAL.replace(BEFORE, AFTER + " Never measured."))
        with self.assertRaisesRegex(ValueError, "review needed"):
            verify.verify(self.root, self.before, decisions={key: review})

    def test_approved_correction_and_mapped_move(self):
        note = "2030 correction to a transcription error. Original Room B text said 0.51, see Table 2."
        corrected = "Room B, noisy clips, F1 0.52."
        self.goal["review"][0].update(to=corrected, history=note, reason="Transcription erratum")
        self.goal["move"] = {RAW: NEW}
        before = retention.plan(self.root, self.goal)
        updated = ORIGINAL.replace(BEFORE, corrected).replace(RAW, NEW).replace("noisy | 0.51", "noisy | 0.52")
        self.write(PAGE, updated)
        self.write(NEW, "Different")
        with self.assertRaisesRegex(ValueError, "move"):
            retention.compare(self.root, self.goal, before)
        self.write(NEW, "Evidence version 1")
        with self.assertRaisesRegex(ValueError, "history"):
            retention.compare(self.root, self.goal, before)
        self.write(PAGE, updated + "\n" + note)
        key, = retention.compare(self.root, self.goal, before)
        retention.check(self.root, self.goal, before, {
            key: dict(reviewer="independent fixture", approved=True, basis="Original and dated correction preserved")})
