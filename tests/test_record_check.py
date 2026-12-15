"""Exercise predeclared roles with production generators in disposable workspaces."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_project_lint as project  # noqa: E402
import test_presentation_lint as talk  # noqa: E402
import test_student_boards as student  # noqa: E402
from wikitools import record_check as check  # noqa: E402
from wikitools.students import receipt_links  # noqa: E402
from wikitools.integrity import sha  # noqa: E402

STUDENT_PATH = "students/2020_Example/Materials/论文/Echo/"
DATA = {"2030-01-01_Paper.txt": "original", "2030-02-01_Paper.txt": "revised",
        "2030-01-07_Reply.txt": "first reply", "2030-01-09_Reply.txt": "second reply"}
ROLES = [("manuscript", "v1", "history"), ("manuscript", "v2", "current"),
         ("response", "r1", "history"), ("response", "r2", "parallel")]


def student_plan():
    materials = {STUDENT_PATH + k: sha(v.encode()) for k, v in DATA.items()}
    return dict(page=student.NOTE, materials=materials, aliases=["Initial name"], expect=["Advisor v1: keep limits."],
                paper=dict(owner=student.HOME+".md", lead=student.LEAD+".md", stage="pending", version="v2",
                           receipts={key: list(row) for key, row in zip(materials.values(), ROLES)}))


def file_student(env):
    for name, value in DATA.items():
        env.write(STUDENT_PATH+name, value)
    plan = student_plan()
    fields = dict(type="student_note", student="[[" + student.HOME + "]]", paper="Echo",
                  paper_version="v2", paper_as_of="2030-02-01", paper_stage="pending",
                  paper_lead="[[" + student.LEAD + "]]", paper_next="Check",
                  paper_archive="receipts", aliases=["Initial name"], materials=list(plan["materials"]),
                  material_hashes=list(plan["materials"].values()), missing_materials=[])
    body = ("# Echo\n\n## Archived versions\n\n| SHA-256 | Kind | Version | Role |\n|---|---|---|---|\n" +
            "".join("| %s | %s |\n" % (digest, " | ".join(row)) for digest, row in plan["paper"]["receipts"].items())
            + "\nAdvisor v1: keep limits.\n\n" + "\n".join("[[" + p + "]]" for p in plan["materials"]) + "\n")
    env.write(student.NOTE, talk.frontmatter(fields)+body)


def form_plan():
    return dict(page=project.RECORD, materials={project.APP+"/官方资料/申请表.docx": sha(project.BLANK)},
                drafts={"申请表_v1.docx": sha(project.V1), "申请表_v2.docx": sha(project.V2),
                        "Appendix_v1.pdf": sha(b"appendix")}, files={
                    "申请表": dict(current="申请表_v2.docx",
                                confirmed=["2030-01-06", "申请表_v2.docx", "owner"],
                                actual=["2030-01-04", "申请表_v1.docx", "email", "reported, receipt pending"]),
                    "Appendix": dict(current="Appendix_v1.pdf", confirmed=None, actual=None)})


def file_form(env):
    env.project(versions=[("申请表", "申请表_v1.docx", sha(project.V1)), ("申请表", "申请表_v2.docx", sha(project.V2)),
                          ("Appendix", "Appendix_v1.pdf", sha(b"appendix"))],
                files=[("申请表", "申请表.docx", "申请表_v2.docx"), ("Appendix", "—", "Appendix_v1.pdf")])
    env.put(project.APP+"/版本稿/Appendix_v1.pdf", b"appendix")
    record = (env.root/project.RECORD).read_text(encoding="utf-8")
    env.put(project.RECORD, record + "| 2030-01-04 | 申请表_v1.docx | email | reported, receipt pending |\n\n"
            "## Confirmations\n\n| Date | Files | Evidence |\n|---|---|---|\n| 2030-01-06 | 申请表_v2.docx | owner |\n")


def talk_plan():
    return dict(page=talk.RECORD, materials={talk.TALK+"/资料/邀请函.pdf": sha(talk.INVITE)},
                drafts={"Slides_v1.pptx": sha(talk.V1), "Slides_v2.pptx": sha(talk.V2)},
                files={"Slides": dict(current="Slides_v2.pptx", confirmed=None, actual=None)})


class Roles(unittest.TestCase):
    def workspace(self, cls):
        env = cls()
        env.setUp()
        env.root = env.root.resolve()
        self.addCleanup(env.tearDown if hasattr(env, "sandbox") else env.doCleanups)
        return env

    def test_paper_rounds_lead_feedback_and_latest_meeting(self):
        env = self.workspace(student.StudentBoards)
        env.meeting("2030-01-04")
        env.build()
        spec = student_plan()
        before = check.plan(env.root, spec)
        file_student(env)
        with self.assertRaisesRegex(ValueError, "stale profile"):
            check.check(env.root, spec, before)
        env.build()
        env.build("--check")
        self.assertEqual(check.check(env.root, spec, before)["originals"], 4)
        self.assertIn("2030-01-04", env.content(student.BOARD))
        for name, old, new in ((student.NOTE, "keep limits", "omit limits"),
                               (student.NOTE, "r2 | parallel", "r2 | support"),
                               (student.HOME+".md", "Feedback", "Rewrite"),
                               (STUDENT_PATH+next(iter(DATA)), "original", "substitute")):
            old_body = env.content(name)
            env.write(name, old_body.replace(old, new))
            with self.assertRaises(ValueError):
                check.check(env.root, spec, before)
            env.write(name, old_body)
        env.meeting("2030-02-03")
        with self.assertRaisesRegex(ValueError, "meeting"):
            check.check(env.root, spec, before)

    def test_heading_and_labeled_links_against_received_bytes(self):
        env = self.workspace(student.StudentBoards)
        env.build()
        spec = student_plan()
        before = check.plan(env.root, spec)
        file_student(env)
        env.build()
        body = env.content(student.NOTE)
        old, current = list(spec["materials"])[:2]
        doc = body.replace("# Echo\n", "# Echo · Second title\n")
        env.write(student.NOTE, doc.replace("Echo ·", "Echoes ·"))
        with self.assertRaisesRegex(ValueError, "heading disagrees"):
            check.check(env.root, spec, before)
        valid = "[["+current+"|v2]]"
        swapped = "[["+old+"|v2]]"
        prefix = doc+"\n## Feedback\n\n"
        line = prefix.count("\n")+1
        for label in (swapped, "[["+old+"#page=1|V2 · title]]", "[["+old+r"\|v2]]"):
            env.write(student.NOTE, prefix+label+"\n")
            with self.assertRaisesRegex(ValueError, "line %s: version label" % line):
                check.check(env.root, spec, before)
        for label in (valid, "[["+old+"|v1]]", "[["+old+"|v10]]",
                      "<!-- "+swapped+" -->", "`"+swapped+"`", "~~~\n"+swapped+"\n~~~"):
            env.write(student.NOTE, prefix+label+"\n")
            self.assertEqual(check.check(env.root, spec, before)["originals"], 4)

    def test_manuscript_cannot_be_registered_as_a_generic_note(self):
        env = self.workspace(student.StudentBoards)
        spec = student_plan()
        del spec["paper"]
        env.write(student.NOTE, "---\ntype: student_note\n---\n# Draft\n")
        with self.assertRaisesRegex(ValueError, "paper"):
            check.plan(env.root, spec)
        spec["materials"] = {}
        file_student(env)
        legacy = env.content(student.NOTE).replace('paper_archive: "receipts"\n', "")
        env.write(student.NOTE, "\n".join(s for s in legacy.splitlines() if not s.startswith("paper")))
        before = check.plan(env.root, spec)
        env.write(student.NOTE, legacy)
        with self.assertRaisesRegex(ValueError, "paper"):
            check.check(env.root, spec, before)
        with self.assertRaisesRegex(ValueError, "paper"):
            check.plan(env.root, spec)

    def test_hidden_feedback_is_missing(self):
        env = self.workspace(student.StudentBoards)
        env.build()
        spec = student_plan()
        before = check.plan(env.root, spec)
        file_student(env)
        env.build()
        doc, quote = env.content(student.NOTE), spec["expect"][0]
        for mask in ("<!-- {} -->", "old <!--\n{}\n-->", "%% {} %%", "~~~\n{}\n~~~"):
            env.write(student.NOTE, doc.replace(quote, mask.format(quote)))
            with self.assertRaisesRegex(ValueError, "missing passage"):
                check.check(env.root, spec, before)
            with self.assertRaisesRegex(ValueError, "protected text"):
                check.plan(env.root, dict(spec, keep=[quote]))
        env.write(student.NOTE, doc.replace(quote, "> "+quote+" <!-- old comment -->"))
        self.assertEqual(check.check(env.root, spec, before)["originals"], 4)

    def test_descriptive_version_labels(self):
        fm = dict(materials=["A", "B"], material_hashes=["a", "b"])
        labels = {"a": "v1 · manuscript", "b": "v2 · manuscript"}
        self.assertTrue(receipt_links(fm, ["[[A|v2 · manuscript · page 7]]"], labels))
        self.assertIsNone(receipt_links(fm, ["[[B|v2 · manuscript · page 7]]"], labels))
        labels["a"] = "v2"
        self.assertTrue(receipt_links(fm, ["[[A|v2 · manuscript · page 7]]"], labels))
        self.assertIsNone(receipt_links(fm, ["[[B|v2 · manuscript · page 7]]"], labels))

    def test_project_home_internal_document_and_no_draft_invitation(self):
        env = self.workspace(project.ProjectChecks)
        home = dict(page=project.HOME, materials={project.PROJECT+"/内部资料/任务书.pdf": sha(project.BOOK)})
        before = check.plan(env.root, home)
        env.project()
        self.assertEqual(talk.PresentationChecks.build(env).returncode, 0)
        self.assertEqual(check.check(env.root, home, before)["originals"], 1)
        env = self.workspace(talk.PresentationChecks)
        spec = dict(talk_plan(), files={}, drafts={})
        before = check.plan(env.root, spec)
        env.talk(status="invited")
        env.build()
        with self.assertRaisesRegex(ValueError, "inventory"):
            check.check(env.root, spec, before)
        data = (env.root/talk.RECORD).read_text(encoding="utf-8")
        env.put(talk.RECORD, "\n".join(x for x in data.splitlines() if not x.startswith("| Slides | —")
                                      and not x.startswith("| Slides | Slides_v"))+"\n")
        for name in talk_plan()["drafts"]:
            (env.root/talk.TALK/"版本稿"/name).unlink()
        self.assertEqual(env.build().returncode, 0)
        self.assertEqual(check.check(env.root, spec, before)["originals"], 1)
        self.assertEqual([], env.codes(env.report("--strict")))

    def test_actual_older_no_receipt_and_second_file(self):
        env = self.workspace(project.ProjectChecks)
        spec = form_plan()
        before = check.plan(env.root, spec)
        file_form(env)
        self.assertEqual(talk.PresentationChecks.build(env).returncode, 0)
        self.assertEqual(talk.PresentationChecks.build(env, "--check").returncode, 0)
        check.check(env.root, spec, before)
        for field, wrong in (("current", "申请表_v1.docx"), ("confirmed", None),
                             ("actual", ["2030-01-04", "申请表_v2.docx", "email", "reported, receipt pending"]),
                             ("actual", ["2030-01-04", "申请表_v1.docx", "email", "confirmed receipt"])):
            altered = deepcopy(spec)
            altered["files"]["申请表"][field] = wrong
            with self.assertRaises(ValueError):
                check.check(env.root, altered, before)
        env.put("projects/项目申请.md", "# Old\n")
        with self.assertRaisesRegex(ValueError, "board"):
            check.check(env.root, spec, before)

    def test_export_never_implies_delivery_and_tampered_base(self):
        env = self.workspace(talk.PresentationChecks)
        spec = talk_plan()
        before = check.plan(env.root, spec)
        env.talk()
        template = "presentations/Library/模板/Template.potx"
        env.put(template, b"template")
        record = (env.root/talk.RECORD).read_text(encoding="utf-8").replace(
            "| 模板 |", "| " + template + ", " + sha(b"template") + " |")
        env.put(talk.RECORD, record + "\n## Export check\n\nPDF exported.\n")
        self.assertEqual(env.build().returncode, 0)
        self.assertEqual(env.build("--check").returncode, 0)
        check.check(env.root, spec, before)
        altered = deepcopy(spec)
        altered["files"]["Slides"]["actual"] = ["2030-05-10", "Slides_v2.pptx", "export"]
        with self.assertRaisesRegex(ValueError, "Deliveries"):
            check.check(env.root, altered, before)
        env.put(talk.RECORD, record.replace('"preparing"', '"delivered"'))
        with self.assertRaisesRegex(ValueError, "without a recorded event"):
            check.check(env.root, spec, before)
        env.put(talk.RECORD, record)
        env.put(template, b"other bytes")
        with self.assertRaisesRegex(ValueError, "colliding"):
            check.check(env.root, spec, before)
        self.assertIn("E-PROJFILE", env.codes(env.report(code=1)))
