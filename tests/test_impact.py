"""Approved operation drills on separate snapshots. No edits of production records."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify  # noqa: E402
import test_record_check as roles  # noqa: E402
from wikitools import impact, retrieval  # noqa: E402
from wikitools.integrity import content  # noqa: E402
from wikitools.private_search import locate  # noqa: E402

OLD, OTHER, NEW, SIDE, HUB, EXTRA = ["wiki/concepts/"+s+".md" for s in
                                    ("Legacy", "Branch", "Current", "Limits", "Reference", "Unrelated")]
BASE = "raw/other/2030-01-01-source.txt"
FOCUS = "Valid only on B."
EARLIER = "All splits pass."
RECORD = "2029 report: All splits pass. ^original"
NEGATIVE = "2030 review: still unverified on A."
BRANCH = "Earlier boundary. ^boundary"


def write(root, rel, body):
    path = root/rel
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(body, encoding="utf-8")


def doc(root, rel, body, aliases=None, summary=FOCUS, lead=FOCUS, archived=False):
    name = Path(rel).stem
    fm = dict(title=name, type="concept", aliases=aliases or [], summary=summary, tags=[], sources=[BASE],
              status="archived" if archived else "active", created="2029-01-01", updated="2030-01-01",
              needs_review=False, evidence_basis="single-source")
    write(root, rel, roles.talk.frontmatter(fm) + "# " + name + "\n\n## Current understanding\n\n" +
          lead + "\n\n## Evidence and disagreement\n\n" + body + "\n")


def build(root):
    write(root, "_system/index.md", retrieval.current_index(root, verify=True)[0])


def initial(root):
    write(root, BASE, "Evidence bytes")
    write(root, "_system/log.md", "# History\nEarlier decision.\n")
    doc(root, OLD, RECORD+"\n"+NEGATIVE+"\n[[Reference]]", ["Earlier title"], EARLIER, EARLIER)
    doc(root, OTHER, BRANCH + "\n[[Reference]]")
    doc(root, HUB, "[[Legacy#^original]] [[Branch]]", summary=EARLIER, lead=EARLIER)
    doc(root, EXTRA, "Unrelated text")
    build(root)


def derived(root):
    write(root, BASE, "Evidence bytes")
    write(root, "_system/log.md", "# History\nEarlier decision.\nApproved revision.\n")
    doc(root, NEW, RECORD+"\n[[Reference]] [[Limits]]", ["Earlier title", "Legacy"])
    doc(root, SIDE, NEGATIVE + "\n" + BRANCH + "\n[[Reference]] [[Current]]")
    doc(root, OTHER, BRANCH + "\n[[Limits#^boundary]]", archived=True)
    doc(root, HUB, "[[Current#^original]] [[Limits#^boundary]] [[Branch]]")
    doc(root, EXTRA, "Unrelated text")
    build(root)


def intent():
    return {
        "impact": [dict(area="wiki", routes={OLD: [NEW, SIDE], OTHER: [OTHER, SIDE]}, allow=[HUB],
                        current={HUB: dict(summary=FOCUS, lead=[FOCUS], exclude=[EARLIER], links=[NEW, SIDE]),
                                 NEW: dict(links=[HUB, SIDE]), SIDE: dict(links=[HUB, NEW])})],
        "protect": [dict(page=OLD, into=[NEW, SIDE], exact=[RECORD, NEGATIVE]),
                    dict(page=OTHER, into=[OTHER, SIDE], exact=[BRANCH])],
        "find": [dict(area="wiki", question="Earlier title", targets=[NEW]),
                 dict(area="wiki", question="Current", targets=[NEW]),
                 dict(area="wiki", question="Branch Limits", targets=[OTHER, SIDE])]}


class Impact(unittest.TestCase):
    workspace = roles.Roles.workspace

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.old, self.new = base/"before", base/"after"
        initial(self.old)
        self.receipt = verify.prepare(self.old, intent())
        derived(self.new)

    def test_merge_split_rename_and_rollback(self):
        receipt = self.receipt
        inverses = receipt["before"]["impact"][0]["inverse"]
        self.assertEqual(inverses[SIDE], [OLD, OTHER])
        self.assertEqual(content(self.old/BASE), content(self.new/BASE))
        result = verify.verify(self.new, receipt)
        self.assertEqual(result["impact"][0]["untouched"], 1)
        original = {p: content(p) for p in self.new.rglob("*") if p.is_file()}
        derived(self.new)
        self.assertEqual(result, verify.verify(self.new, receipt))
        self.assertEqual(original, {p: content(p) for p in self.new.rglob("*") if p.is_file()})
        # Switching back to the original snapshot restores historical navigation.
        before = verify.prepare(self.old, intent())
        self.assertEqual(receipt, before)
        for q in ("Earlier title", "Legacy"):
            self.assertIn(OLD, verify.readback.locate(self.old, "wiki", q, False)[0])

    def test_current_history_impact_and_boundaries(self):
        spec = self.receipt["plan"]["impact"][0]
        before = self.receipt["before"]["impact"][0]
        for name, old, new, error in [
                (HUB, 'summary: "' + FOCUS, 'summary: "' + EARLIER, "stale summary"),
                (HUB, "\n"+FOCUS, "\n"+FOCUS+" "+EARLIER, "stale current"),
                (HUB, "[[Current#^original]]", "", "lost its block"),
                (HUB, "Current#^original", "Current#^wrong", "missing or ambiguous block"),
                (HUB, "Current#^original", "Limits#^boundary", "lost its block"),
                (NEW, "[[Reference]]", "", "missing required"),
                (SIDE, "[[Reference]]", "[[projects/Private/Private]]", "forbidden private"),
                (EXTRA, "Unrelated", "Changed", "unplanned change"),
                ("_system/log.md", "Earlier decision.", "Gone.", "history")]:
            with self.subTest(target=name, fault=error):
                derived(self.new)
                source = (self.new/name).read_text(encoding="utf-8")
                write(self.new, name, source.replace(old, new))
                with self.assertRaisesRegex(ValueError, error):
                    impact.check(self.new, spec, before)
        derived(self.new)
        write(self.new, "wiki/entities/Current.md", "ambiguous")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            impact.links(impact.inventory(self.new, "wiki"), "wiki")

    def test_dated_resubmission_and_handover(self):
        env = self.workspace(roles.student.StudentBoards)
        env.build()
        spec = roles.student_plan()
        prior = verify.prepare(env.root, dict(records=[spec], find=[
            dict(area="students", question="Initial name", targets=[spec["page"]])]))
        roles.file_student(env)
        older = "2029: declined under Initial name. ^first-call"
        env.write(spec["page"], env.content(spec["page"]) + older + "\n2030: revision planned under Later title.\n")
        env.write(spec["page"], env.content(spec["page"]).replace('["Initial name"]', '["Initial name", "Later title"]'))
        env.build()
        env.build("--check")
        verify.verify(env.root, prior)
        for name in ("Initial name", "Later title", "Echo"):
            found = locate(env.root, "students", [name], links=True, limit=None)
            self.assertIn(spec["page"], found)
            self.assertIn(roles.student.LEAD+".md", found)
            self.assertIn(roles.student.HOME+".md", found)
        self.assertIn(older, env.content(spec["page"]))
        self.assertIn("pending", env.content(roles.student.LEAD+".md"))
        self.assertEqual(len(list((env.root/roles.STUDENT_PATH).glob("*.txt"))), len(roles.DATA))
