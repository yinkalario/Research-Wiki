"""End-to-end post-write checks. Expectations never reach the search subprocess."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_record_check as roles  # noqa: E402
import test_source_check as intake  # noqa: E402
import verify  # noqa: E402
from wikitools import readback  # noqa: E402


def ask(area, text, *targets):
    return dict(area=area, question=text, targets=list(targets))


class Readback(unittest.TestCase):
    workspace = roles.Roles.workspace

    def run_verify(self, env, *args, ok=True):
        p = subprocess.run([sys.executable, "-B", verify.__file__, "--root", str(env.root),
                            *map(str, args)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if ok else 1, p.stdout+p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        if not ok:
            self.assertIn("Keep the intake", p.stderr)
            self.assertNotIn(str(env.root), p.stderr)
        return p.stdout if ok else p.stderr

    def test_published_synthetic_plan_and_wrong_locator_repair(self):
        doc = (Path(verify.__file__).parent/"reference/verification.md").read_text(encoding="utf-8")
        examples = [json.loads(body) for body in re.findall(r"```json\n(.*?)\n```", doc, re.S)]
        plan, = [obj for obj in examples if "sources" in obj]
        plan["sources"][0]["hash"] = verify.sha(b"observations")
        self.assertEqual(plan["sources"], [intake.INTENT])
        env = self.workspace(intake.Intake)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            goal, ticket = root/"plan.json", root/"receipt.json"
            goal.write_text(json.dumps(plan), encoding="utf-8")
            pin = self.run_verify(env, "prepare", goal, "--out", ticket).splitlines()[-1]
            env.compile()
            page = env.root/intake.SOURCE
            correct = page.read_text(encoding="utf-8")
            page.write_text(correct.replace("Table 2", "Table 1"), encoding="utf-8")
            args = ("check", ticket, "--pin", pin)
            failure = self.run_verify(env, *args, ok=False)
            self.assertIn("locator", failure)
            self.assertIn(intake.SOURCE, failure)
            self.assertIn("Table 1", page.read_text(encoding="utf-8"))
            page.write_text(correct, encoding="utf-8")
            self.assertIn("Receipt checked", self.run_verify(env, *args))

    def test_synchronized_but_obsolete_profile_cli_and_recovery(self):
        env = self.workspace(roles.student.StudentBoards)
        env.build()
        spec = roles.student_plan()
        plan = dict(records=[spec], find=[ask("students", "Initial name", spec["page"]),
                ask("students", "Who took over Echo?", roles.student.LEAD+".md", roles.student.HOME+".md")])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            goal, ticket = root/"plan.json", root/"receipt.json"
            goal.write_text(json.dumps(plan), encoding="utf-8")
            pin = self.run_verify(env, "prepare", goal, "--out", ticket).splitlines()[-1]
            roles.file_student(env)
            doc = env.content(spec["page"])
            obsolete = doc.replace('"v2"', '"v1"').replace("v1 | history", "v1 | current").replace(
                "v2 | current", "v2 | history")
            env.write(spec["page"], obsolete)
            env.build()
            env.build("--check")
            args = ("check", ticket, "--pin", pin)
            failure = self.run_verify(env, *args, ok=False)
            self.assertIn("wrong paper version", failure)
            self.assertIn("[private record]", failure)
            self.assertNotIn(spec["page"], failure)
            self.assertNotIn(spec["expect"][0], failure)
            self.assertEqual(env.content(spec["page"]), obsolete)
            env.write(spec["page"], doc)
            env.build()
            self.assertIn("Receipt checked", self.run_verify(env, *args))

    def test_knowledge_not_found_and_post_commit(self):
        env = self.workspace(intake.Intake)
        plan = dict(sources=[intake.INTENT], find=[
            ask("wiki", "Where are the results for the field trial?", intake.SOURCE),
            ask("wiki", "Fold cue", intake.TOPIC)])
        receipt = verify.prepare(env.root, plan)
        env.compile()
        with patch("subprocess.run", wraps=subprocess.run) as calls:
            got = verify.verify(env.root, receipt)
        self.assertEqual(len(got["find"]), 2)
        search = [c.args[0] for c in calls.call_args_list if "search" in c.args[0]]
        self.assertEqual(len(search), 2)
        for args in search:
            self.assertFalse(any(name in args for name in (intake.TOPIC, intake.SOURCE, intake.RAW)))
            self.assertFalse(any("sha256:" in a for a in args))
            self.assertTrue(any(a.startswith("--question=") for a in args))
        with self.assertRaisesRegex(ValueError, "missed"):
            readback.verify(env.root, dict(find=[ask("wiki", "NonexistentXYZ", intake.TOPIC)]))
        for q in (intake.TOPIC, intake.INTENT["hash"], "wiki/hidden"):
            with self.assertRaises(ValueError):
                readback.validate(dict(find=[ask("wiki", q, intake.SOURCE)]))
        self.assertRaises(ValueError, readback.validate, dict(sources=plan["sources"]))
        self.assertRaises(ValueError, readback.validate, dict(find=[ask("students", "Title", intake.SOURCE)]))

        def git(*args):
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                            "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                           cwd=env.root, check=True, capture_output=True)

        git("init", "-q")
        git("add", "--", "wiki", "_system")
        git("commit", "-qm", "Disposable intake")
        self.assertTrue(readback.committed(env.root, "HEAD", receipt))
        git("add", "-f", "--", intake.RAW)
        with self.assertRaisesRegex(ValueError, "original files"):
            readback.committed(env.root, "HEAD", receipt)
        env.write(intake.TOPIC, "change")
        self.assertRaises(ValueError, readback.committed, env.root, "HEAD", receipt)

    def test_archive_readback_legacy_name_and_false_consensus(self):
        env = self.workspace(roles.student.StudentBoards)
        env.build()
        spec = roles.student_plan()
        receipt = verify.prepare(env.root, dict(records=[spec], find=[
            ask("students", "Echo 的修改稿和回复分别是哪一轮？", spec["page"]),
            ask("students", "Initial name", spec["page"]),
            ask("students", "Who took over Echo?", roles.student.LEAD+".md", roles.student.HOME+".md")]))
        roles.file_student(env)
        env.build()
        for _ in range(2):
            self.assertEqual(len(verify.verify(env.root, receipt)["find"]), 3)
        doc = env.content(spec["page"])
        obsolete = doc.replace('"v2"', '"v1"').replace("v1 | history", "v1 | current").replace("v2 | current", "v2 | history")
        env.write(spec["page"], obsolete)
        env.build()
        env.build("--check")
        with self.assertRaisesRegex(ValueError, "wrong paper version"):
            verify.verify(env.root, receipt)
        env.write(spec["page"], doc.replace("Advisor v1: keep limits.", ""))
        env.build()
        with self.assertRaisesRegex(ValueError, "missing passage"):
            verify.verify(env.root, receipt)
        env.write(spec["page"], doc)
        env.build()
        (env.root / next(iter(spec["materials"]))).unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            verify.verify(env.root, receipt)

    def test_full_gate_for_a_pending_registered_presentation_copy(self):
        env = self.workspace(roles.talk.PresentationChecks)
        spec = roles.talk_plan()
        rc = verify.prepare(env.root, dict(records=[spec], find=[
            ask("presentations", "示例会议报告", spec["page"])]))
        env.talk()
        env.put("presentations/Inbox/copy.pdf", roles.talk.INVITE)
        build = subprocess.run([sys.executable, "-B", str(roles.talk.BUILDER), "--root", str(env.root)],
                               capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stdout+build.stderr)
        self.assertEqual(["W-PROJECT"], env.codes(env.report("--strict", code=1)))
        self.assertEqual(1, readback.gate(env.root))
        self.assertEqual(verify.verify(env.root, rc)["find"][0]["matched"], 1)
        data = verify.canonical(rc)
        receipt = env.root/"temporary.json"
        receipt.write_bytes(data)
        run = subprocess.run([sys.executable, "-B", verify.__file__, "--root", str(env.root), "check", str(receipt),
                              "--pin", verify.sha(data), "--full"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("pending K2", run.stdout)
        path = env.root/spec["page"]
        original = path.read_text(encoding="utf-8")
        env.put(spec["page"], original.replace("2030-05-20\"", "2030-05-19\""))
        self.assertEqual(env.build().returncode, 0)
        with self.assertRaisesRegex(ValueError, "lint"):
            readback.gate(env.root)
        env.put(spec["page"], original)
        self.assertEqual(env.build().returncode, 0)
        (env.root/"presentations/Inbox/copy.pdf").unlink()
        self.assertEqual(0, readback.gate(env.root))
        self.assertEqual([], env.codes(env.report("--strict")))

    def test_application_and_talk_visible_in_separate_processes(self):
        for factory, plan, write, area, question in [
                (roles.project.ProjectChecks, roles.form_plan, roles.file_form, "projects", "示例基金的申请表提交了哪个版本？"),
                (roles.talk.PresentationChecks, roles.talk_plan, lambda e: e.talk(), "presentations",
                 "示例会议的报告演示稿放映了吗？")]:
            env, spec = self.workspace(factory), plan()
            rc = verify.prepare(env.root, dict(records=[spec], find=[ask(area, question, spec["page"])]))
            write(env)
            self.assertEqual(roles.talk.PresentationChecks.build(env).returncode, 0)
            self.assertEqual(verify.verify(env.root, rc)["find"][0]["matched"], 1)
            self.assertEqual(roles.talk.PresentationChecks.build(env, "--check").returncode, 0)
            with self.assertRaisesRegex(ValueError, "build.py --check"):
                readback.gate(env.root)  # metadata deliberately lacks a matching knowledge index
            draft = next(iter(spec["drafts"]))
            path = env.root/spec["page"]
            damaged = path.read_text(encoding="utf-8").replace(spec["drafts"][draft], "sha256:"+"f"*64)
            path.write_text(damaged, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "version inventory"):
                verify.verify(env.root, rc)
