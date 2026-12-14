"""Regression switches are tested only on synthetic pages in disposable roots."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
RETRIEVAL = SYSTEM / "evals/retrieval_eval.py"
ANSWERS = SYSTEM / "evals/answers_eval.py"
PREAMBLE = "# Test\n\n## Catalog\n\n- [[Case]]\n\n"
PAGE = "wiki/sources/Case"
BODY = "# Case\n\n关键事实\n\n## Mechanism or structure\n\nSource location\n"


class OfflineScores(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "_system/evals").mkdir(parents=True)
        (self.root / "wiki/sources").mkdir(parents=True)
        self.index = self.root / "_system/index.md"
        self.index.write_bytes((PREAMBLE + "## Summaries\n\n- [[" + PAGE + "]] term\n").encode())
        self.page = self.root / (PAGE + ".md")
        self.page.write_bytes(BODY.encode())
        self.retrieval = dict(id="a", split="dev", q="一项问题？", terms=["term"], expect=[PAGE])
        self.answer = dict(id="q1", batch=1, q="关键事实？", page=PAGE+".md", facts=["关键事实"],
                           lead=True, stale=["过时断言"])
        self.cases("retrieval", [self.retrieval, dict(self.retrieval, id="b", split="holdout", expect=["wiki/Absent"])])
        self.cases("answers", [self.answer, dict(self.answer, batch=2)])

    def cases(self, name, rows):
        data = dict(version=1, questions=rows)
        (self.root / ("_system/evals/" + name + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def result(self, script, *args, rc=0):
        cmd = [sys.executable, "-B", str(script), "--root", str(self.root), "--strict", "--json", *args]
        proc = subprocess.run(cmd, capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, rc, proc.stderr + proc.stdout[:1000])
        if rc != 2:
            return json.loads(proc.stdout)

    def test_json_survives_legacy_pipe_encoding(self):
        self.cases("answers", [dict(self.answer, id="说明")])
        p = subprocess.run([sys.executable, "-B", str(ANSWERS), "--root", str(self.root), "--json"],
                           capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("说明", p.stdout.decode("utf-8"))

    def test_split_strict_and_catalog_newline(self):
        report = self.result(RETRIEVAL)
        self.assertEqual(list(report["results"]), ["a"])
        self.assertEqual(len(PREAMBLE.encode()), report["first_pass_bytes"])
        self.assertEqual(self.result(RETRIEVAL, "--split", "holdout", rc=1)["results"]["b"]["missing"], ["wiki/Absent"])
        self.result(RETRIEVAL, "--split", "all", rc=1)
        self.page.unlink()
        self.assertIn(PAGE, self.result(RETRIEVAL, rc=1)["results"]["a"]["missing"])

    def test_small_decline_not_hidden_by_rounding(self):
        def indexed(n):
            return "".join("- [[wiki/sources/A%03d]] term\n" % i for i in range(n)) + "- [[" + PAGE + "]] term\n"
        self.index.write_text(indexed(99), encoding="utf-8")
        old = self.result(RETRIEVAL)
        baseline = self.root / "result.json"
        baseline.write_text(json.dumps(old), encoding="utf-8")
        self.result(RETRIEVAL, "--baseline", str(baseline))
        self.index.write_text(indexed(100), encoding="utf-8")
        new = self.result(RETRIEVAL, "--baseline", str(baseline), rc=1)
        self.assertEqual(new["changes"]["a"]["ranks"][PAGE], [100, 101])
        self.assertEqual("%.2f" % old["metrics"]["dev"]["MRR"], "%.2f" % new["metrics"]["dev"]["MRR"])
        self.assertIn("dev: lower MRR", new["failures"])
        self.cases("retrieval", [dict(self.retrieval, terms=["changed"])])
        self.result(RETRIEVAL, "--baseline", str(baseline), rc=2)

    def test_missing_index_or_unranked(self):
        self.index.write_text("# Empty", encoding="utf-8")
        self.result(RETRIEVAL, rc=1)
        self.index.write_text("- [[" + PAGE + "]]\n", encoding="utf-8")
        self.assertIn("a: unranked expected page", self.result(RETRIEVAL, rc=1)["failures"])

    def test_answers_scope_lost_late_stale_and_missing(self):
        old = self.result(ANSWERS)
        self.assertEqual(set(old["results"]), {"1/q1", "2/q1"})
        self.assertEqual(self.result(ANSWERS, "--exclude-batch", "2")["metrics"]["n"], 1)
        baseline = self.root / "answer-result.json"
        baseline.write_text(json.dumps(old), encoding="utf-8")
        for text, field in ((BODY+"过时断言", "stale"), (BODY.replace("关键事实", ""), "lost"),
                            (BODY.replace("关键事实", "")+"关键事实", "late")):
            self.page.write_text(text, encoding="utf-8")
            bad = self.result(ANSWERS, "--baseline", str(baseline), rc=1)
            self.assertTrue(bad["results"]["1/q1"][field])
            self.assertNotEqual(bad["changes"]["2/q1"]["before"], bad["changes"]["2/q1"]["after"])
        self.page.unlink()
        self.assertTrue(self.result(ANSWERS, rc=1)["results"]["1/q1"]["missing"])

    def test_empty_or_changed_scope_and_unsafe_path(self):
        self.result(ANSWERS, "--batch", "unknown", rc=1)
        self.cases("answers", [dict(self.answer, page="wiki/../private.md")])
        self.result(ANSWERS, rc=2)
        self.cases("retrieval", [])
        self.result(RETRIEVAL, rc=1)
        self.cases("retrieval", [self.retrieval, self.retrieval])
        self.result(RETRIEVAL, rc=2)
