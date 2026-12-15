"""Synthetic intake: use independent pre-write goals, never a live Inbox or library."""
from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from wikitools import retrieval, source_check as check  # noqa: E402
from wikitools.integrity import sha  # noqa: E402

RAW = "raw/web/2030-01-02-example.md"
OLDER = "raw/web/2030-01-01-example.md"
SOURCE = "wiki/sources/Field trial.md"
TOPIC = "wiki/concepts/Folding.md"
DOI = "10.1234/fixture"
DAY = "2030-01-02"
INTENT = dict(ref=RAW, hash=sha(b"observations"), terms=["Field trial", "Fold cue"], canonical_id=DOI,
              outcome="new", pages={
                  SOURCE: dict(change="new", locator="Table 2", links=[TOPIC], aliases=["Test alias"]),
                  TOPIC: dict(change="update", locator="Figure 1", links=[SOURCE], keep=["Prior limit"])})


def record(data, **extra):
    return dict(source_url=None, canonical_id=DOI, content_hash=sha(data), captured_at=DAY, ingested_at=DAY,
                disposition="new", pages_created=[SOURCE], pages_updated=[TOPIC], **extra)


def doc(rel, body, sources, aliases=None):
    name = Path(rel).stem
    typ = "source" if "/sources/" in rel else "concept"
    return ('---\ntitle: "%s"\ntype: %s\nsummary: "Notes"\naliases: %s\ntags: []\nsources: %s\n'
            'status: active\nneeds_review: false\ncreated: "%s"\nupdated: "%s"\n---\n# %s\n%s\n'
            % (name, typ, json.dumps(aliases or []), json.dumps(sources), DAY, DAY, name, body))


class Intake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.data = dict(version=2, last_updated=DAY, sources={}, external_sources={}, zotero_items={})
        self.write(OLDER, "previous")
        old = record(b"previous")
        old.update(pages_created=[TOPIC], pages_updated=[])
        self.data["sources"][OLDER] = old
        self.write(TOPIC, doc(TOPIC, "Prior limit", [OLDER], ["Fold cue"]))
        self.save()
        self.build()

    def write(self, name, text):
        p = self.root/name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(text, encoding="utf-8")

    def save(self):
        self.write(check.MANIFEST, json.dumps(self.data))

    def build(self):
        self.write("_system/index.md", retrieval.current_index(self.root, verify=True)[0])

    def compile(self):
        self.write(RAW, "observations")
        self.data["sources"][RAW] = record(b"observations")
        self.save()
        self.write(SOURCE, doc(SOURCE, "Table 2 [[Folding]]", [RAW], ["Test alias"]))
        self.write(TOPIC, doc(TOPIC, "Prior limit\nFigure 1 [[wiki/sources/Field trial]]", [OLDER, RAW], ["Fold cue"]))
        self.build()

    def test_replay_renamed_resend_and_collision(self):
        before = check.plan(self.root, INTENT)
        self.assertIn(OLDER, before["possible_records"])
        self.assertIn(TOPIC[:-3], before["possible_pages"])
        self.compile()
        for _ in range(2):
            self.assertTrue(check.check(self.root, INTENT, before)["registered"])
        repeat = dict(INTENT, terms=["Renamed delivery"], outcome="reuse", pages={})
        check.check(self.root, repeat, check.plan(self.root, repeat))
        with self.assertRaisesRegex(ValueError, "already compiled"):
            check.plan(self.root, dict(INTENT, ref="raw/web/renamed.md", outcome="no_material", pages={}))
        with self.assertRaisesRegex(ValueError, "collision"):
            check.plan(self.root, dict(repeat, hash=sha(b"changed")))

    def test_cli_pinned_receipt_and_duplicate(self):
        with tempfile.TemporaryDirectory() as folder:
            scratch = Path(folder).resolve()
            plan, receipt = scratch/"plan.json", scratch/"receipt.json"
            plan.write_text(json.dumps({"sources": [INTENT], "find": [
                dict(area="wiki", question="What did the field trial say about folding?", targets=[SOURCE, TOPIC]),
                dict(area="wiki", question="Fold cue", targets=[TOPIC])]}), encoding="utf-8")
            command = [sys.executable, "-B", str(Path(__file__).resolve().parents[1]/"_system/verify.py"),
                       "--root", str(self.root)]

            def run(*args, ok=True):
                r = subprocess.run(command+list(map(str, args)), capture_output=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0 if ok else 1, r.stderr)
                return r.stdout

            pin = run("prepare", plan, "--out", receipt).splitlines()[-1]
            run("prepare", plan, "--out", receipt, ok=False)
            run("check", receipt, "--pin", pin, ok=False)
            self.compile()
            run("check", receipt, "--pin", pin)
            receipt.write_bytes(receipt.read_bytes()+b" ")
            run("check", receipt, "--pin", pin, ok=False)
        key = "raw/web/2030-01-03-copy.md"
        duplicate = dict(INTENT, ref=key, outcome="duplicate", duplicate_of=RAW, pages={})
        before = check.plan(self.root, duplicate)
        self.write(key, "observations")
        row = self.data["sources"][key] = dict(record(b"observations"), disposition="duplicate",
                                              duplicate_of=RAW, pages_created=[], pages_updated=[])
        self.save()
        check.check(self.root, duplicate, before)
        row["duplicate_of"] = OLDER
        self.save()
        with self.assertRaisesRegex(ValueError, "duplicate target"):
            check.check(self.root, duplicate, before)

    def test_missing_index_page_locator_reverse_alias_or_history(self):
        before = check.plan(self.root, INTENT)
        self.compile()
        for rel, old, new, error in [
                ("_system/index.md", "Notes", "Obsolete", "stale index"),
                (TOPIC, "[[wiki/sources/Field trial]]", "[[Other]]", "missing link"),
                (SOURCE, "Table 2", "Table 1", "locator"),
                (SOURCE, "Table 2", "Result <!-- Table 2 -->", "locator"),
                (TOPIC, "Prior limit", "", "protected"),
                (TOPIC, "Prior limit", "<!-- Prior limit -->", "protected"),
                (SOURCE, RAW, OLDER, "wrong source"),
                (SOURCE, "Test alias", "Wrong", "alias"),
                (RAW, "observations", "other", "bytes")]:
            with self.subTest(rel=rel, old=old):
                self.write(rel, (self.root/rel).read_text(encoding="utf-8").replace(old, new))
                if rel == SOURCE:
                    self.build()
                with self.assertRaisesRegex(ValueError, error):
                    check.check(self.root, INTENT, before)
                self.compile()
        (self.root/SOURCE).unlink()
        with self.assertRaises(ValueError):
            check.check(self.root, INTENT, before)

    def test_no_material_and_external_replacement(self):
        skip = dict(INTENT, outcome="no_material", pages={})
        before = check.plan(self.root, skip)
        self.write(RAW, "observations")
        self.data["sources"][RAW] = dict(record(b"observations"), pages_created=[], pages_updated=[],
                                           disposition="no_material")
        self.save()
        check.check(self.root, skip, before)
        parent = "zotero:user:1:AAAAAAAA"
        ref = "zotero:user:1:BBBBBBBB:" + sha(b"replacement")[7:]
        expected = dict(parent=parent, annotations="not_checked", classification="pending")
        ext = dict(skip, ref=ref, hash=sha(b"replacement"), external=expected)
        before = check.plan(self.root, ext)
        self.data["external_sources"][ref] = dict(record(b"replacement"), item_key="AAAAAAAA",
            annotations={"status": "not_checked"}, pages_created=[], pages_updated=[],
            disposition="no_material", ingest_status="complete")
        row = dict(source_refs=[ref], classification_status="pending")
        self.data["zotero_items"][parent] = row
        self.save()
        actual = {ref: ext["hash"]}
        self.assertEqual(check.check(self.root, ext, before, actual)["classification"], "pending")
        for wrong in (None, {ref: sha(b"observations")}):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                check.check(self.root, ext, before, wrong)
        for key, value in (("classification_status", "complete"), ("source_refs", [ref[:-64]+"c"*64])):
            self.data["zotero_items"][parent] = dict(row, **{key: value})
            self.save()
            with self.assertRaises(ValueError):
                check.check(self.root, ext, before, actual)
        self.data["zotero_items"][parent] = row
        for change in (dict(ingest_status="incomplete"), dict(annotations={"status": "failed"})):
            old = copy.deepcopy(self.data["external_sources"][ref])
            self.data["external_sources"][ref].update(change)
            self.save()
            with self.assertRaises(ValueError):
                check.check(self.root, ext, before, actual)
            self.data["external_sources"][ref] = old
