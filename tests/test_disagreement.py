"""Fictional evidence. No scientific decision or live record is changed."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
sys.path.insert(0, str(SYSTEM))
from lint import Lint  # noqa: E402
from wikitools import retention  # noqa: E402
from wikitools.integrity import canonical, sha  # noqa: E402

PAGE = "wiki/concepts/Fixture Filter.md"
EVENTS = [
    ("2030-01-04", "Student report v1. Dry A, validation, macro F1. Baseline 0.69. Filter 0.74. Table 1."),
    ("2030-01-05", 'Advisor transcript v1. Line 1. "Check the noisy split before generalizing."'),
    ("2030-02-08", "Independent check v2. Noisy B test. Table 2. Macro F1 0.58 filter, 0.62 baseline."
                   " Median latency 15 ms filter, 22 ms baseline. Lower latency is better."),
    ("2030-02-10", "Student report v3. Table 3. On the stated B test with the v2 filter,"
                   " macro F1 0.66 vs baseline 0.62. Split membership and seeds not attached."),
    ("2030-02-08", "Historical transcription only. Table 2 B test, filter macro F1 0.85.")
]
ORIGINALS = ["raw/other/" + day + "-fixture.txt" for day, _ in EVENTS]
ORIGINALS[-1] = "raw/other/2030-02-08-first-copy.txt"
HISTORY = [
    "2030-01-04 · Student report v1 on dry A validation. Macro F1 rose from 0.69 to 0.74. [[%s]], Table 1." % ORIGINALS[0],
    '2030-01-05 · Advisor verbatim: "Check the noisy split before generalizing." [[%s]], line 1.' % ORIGINALS[1],
    "2030-01-05 · [Inference] Promising only on A validation. No noisy test yet. ^early-assessment",
]
LATER = [
    "2030-02-08 · Independent check v2 on noisy B test. Baseline 0.62, filter 0.58 macro F1."
    " Median latency fell from 22 to 15 ms. [[%s]], Table 2." % ORIGINALS[2],
    "2030-02-09 · Correction. The first transcription read 0.85. Reopened Table 2, which says 0.58."
    " Only the copied digits were corrected. [[%s]], line 1 and [[%s]], Table 2." % (ORIGINALS[4], ORIGINALS[2]),
    "2030-02-10 · Student report v3 says 0.66 vs 0.62 on the stated noisy B test with the v2 filter."
    " No split membership or seeds supplied. [[%s]], Table 3." % ORIGINALS[3],
]
EARLY = "[Inference] Dry A validation improved in the student report. No evidence on B yet."
CURRENT = ("[Inference] As of 2030-02-10, only A validation has a reported gain without counterevidence."
           " B latency improved in the independent check. B macro F1 remains disputed.")
OPEN = "Pending owner judgment. Compare split membership, seeds and metric code. Do not select the newer result."


def put(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())


def transition(root, final):
    rows = {}
    for ref, (day, data) in list(zip(ORIGINALS, EVENTS))[:len(EVENTS) if final else 2]:
        p = root/ref
        if p.exists():
            if p.read_bytes() != data.encode():
                raise ValueError("original changed")
        else:
            put(root, ref, data)
        rows[ref] = dict(source_url=None, canonical_id=None, content_hash=sha(data.encode()),
                         captured_at=day, ingested_at=day, disposition="update",
                         pages_updated=[PAGE], pages_created=[])
    day = "2030-02-10" if final else "2030-01-05"
    put(root, "_system/manifest.json", canonical(dict(version=2, last_updated=day,
        sources=rows, external_sources={}, zotero_items={})))
    put(root, "wiki/Home.md", "# Home\n[[Fixture Filter]]\n")
    put(root, "_system/STATE.md", "# Focus\n" + ("[[Fixture Filter]] " + OPEN if final else "") + "\n")
    focus = CURRENT if final else EARLY
    fields = dict(title="Fixture Filter", type="concept", summary=focus, aliases=["Fixture Method"],
                  tags=[], sources=list(rows), status="active", needs_review=final,
                  created="2030-01-05", updated=day)
    body = ("# Fixture Filter\n\n## Current understanding\n\n" + focus + "\n\n## Evidence and disagreement\n\n" +
            "\n\n".join(HISTORY + (LATER if final else [])) + ("\n\n"+OPEN if final else "") + "\n")
    put(root, PAGE, "---\n" + "\n".join(k+": "+json.dumps(v) for k, v in fields.items()) + "\n---\n" + body)
    subprocess.run([sys.executable, "-B", str(SYSTEM/"build.py"), "--root", str(root), "--only", "index"],
                   capture_output=True, check=True)


class Disagreement(unittest.TestCase):
    def test_dated_opposing_evidence_and_review_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            transition(root, False)
            spec = dict(page=PAGE, into=[PAGE], exact=HISTORY)
            before = retention.plan(root, spec)
            transition(root, True)
            retention.check(root, spec, before)
            saved = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            transition(root, True)
            self.assertEqual(saved, {p: p.read_bytes() for p in root.rglob("*") if p.is_file()})
            checker = Lint(root)
            checker.run()
            self.assertEqual([(code, path) for level, code, path, _ in checker.findings if level != "INFO"],
                             [("W-REVIEW", PAGE)])
            self.assertTrue(checker.meta[PAGE]["needs_review"])
            self.assertEqual(checker.meta[PAGE]["summary"], CURRENT)
            self.assertEqual(checker.body[PAGE].count(CURRENT), 1)
            self.assertNotIn(EARLY, checker.body[PAGE])
            self.assertIn(OPEN, (root/"_system/STATE.md").read_text(encoding="utf-8"))
            r = subprocess.run([sys.executable, "-B", str(SYSTEM/"lint.py"), "--root", str(root), "--strict"],
                               capture_output=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn(b"W-REVIEW", r.stdout)
            pinned = dict(spec, exact=HISTORY+LATER+[CURRENT, OPEN])
            now = retention.plan(root, pinned)
            for omission in pinned["exact"]:
                put(root, PAGE, saved[root/PAGE].decode().replace(omission+"\n", ""))
                with self.assertRaises(ValueError):
                    retention.check(root, pinned, now)
