"""Run the public checker against a disposable vault containing only synthetic evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "_system/lint.py"
PAGE = "wiki/concepts/Example method.md"
LEDGER = "_system/evidence-reviews.json"
DATE = "2030-03-11"


def digest(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


class EvidenceReviews(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.pages = set()
        self.manifest = {"version": 2, "sources": {}, "external_sources": {}, "zotero_items": {}}
        self.a, self.b, self.c = [self.raw(name) for name in ("primary", "comparison", "third")]
        self.page(PAGE, [self.a, self.b])

    def put(self, path, text):
        dest = self.root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")

    def raw(self, name):
        path = "raw/other/" + name + ".txt"
        self.put(path, name)
        self.manifest["sources"][path] = {
            "source_url": None, "canonical_id": None, "content_hash": digest(name),
            "captured_at": DATE, "ingested_at": DATE, "disposition": "new",
            "pages_created": [], "pages_updated": []}
        return path

    def page(self, path, sources, refs=(), review=False, links=()):
        kind = {"concepts": "concept", "entities": "entity", "sources": "source"}[path.split("/")[1]]
        title = Path(path).stem
        fields = {"title": title, "type": kind, "summary": title, "aliases": [], "tags": [],
                  "sources": list(sources), "source_refs": list(refs), "status": "active",
                  "needs_review": review, "created": DATE, "updated": DATE}
        if kind in ("concept", "entity"):
            fields["evidence_basis"] = "single-source"
        self.put(path, "---\n" + "\n".join(k + ": " + json.dumps(v) for k, v in fields.items())
                 + "\n---\n# " + title + "\n" + "\n".join("[[" + link[:-3] + "]]" for link in links))
        self.pages.add(path)
        self.put("_system/index.md", "\n".join("- [[" + p[:-3] + "]] — updated " + DATE
                                               for p in sorted(self.pages)))

    def run_json(self, *args, code=0):
        self.put("_system/manifest.json", json.dumps(self.manifest))
        proc = subprocess.run([sys.executable, "-B", str(CHECKER), "--root", str(self.root), *args],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def warnings(self, code=1):
        return [f["where"] for f in self.run_json("--json", "--strict", code=code)["findings"]
                if f["code"] == "W-EVIDENCE"]

    def remember(self):
        snapshot = self.run_json("--review-snapshot", PAGE)
        row = {"reviewed_on": DATE, "reason": "The second reference supplies a comparison.",
               "evidence": snapshot}
        self.put(LEDGER, json.dumps({"version": 1, "reviews": {PAGE: row}}))
        return snapshot

    def test_only_reviewed_page_and_rule_are_quiet(self):
        self.assertEqual(self.warnings(), [PAGE])
        snapshot = self.remember()
        self.assertEqual(snapshot["cited"], {self.a: digest("primary"), self.b: digest("comparison")})
        self.assertEqual(snapshot["related"], {})
        original = (self.root / LEDGER).read_bytes()
        self.page(PAGE, [self.b, self.a])
        self.manifest["sources"][self.a]["captured_at"] = "2030-03-10"
        self.assertEqual(self.warnings(code=0), [])
        self.assertEqual(original, (self.root / LEDGER).read_bytes())
        other = "wiki/entities/Example artifact.md"
        self.page(other, [self.b, self.a])
        self.page(PAGE, [self.b, self.a], review=True)
        findings = self.run_json("--json", "--strict", code=1)["findings"]
        self.assertEqual([(f["where"], f["code"]) for f in findings if f["severity"] == "WARN"],
                         [(PAGE, "W-REVIEW"), (other, "W-EVIDENCE")])

    def test_added_removed_and_replaced_direct_evidence(self):
        self.remember()
        for references in ([self.a, self.b, self.c], [self.a], [self.a, self.c]):
            with self.subTest(references=references):
                self.page(PAGE, references)
                self.assertEqual(self.warnings(), [PAGE])

    def test_changed_bytes_and_missing_original(self):
        self.remember()
        self.put(self.a, "revised")
        found = self.run_json("--json", "--strict", code=1)["findings"]
        self.assertIn("E-RAWHASH", [f["code"] for f in found])
        self.assertIn(PAGE, [f["where"] for f in found if f["code"] == "W-EVIDENCE"])
        self.manifest["sources"][self.a]["content_hash"] = digest("revised")
        self.assertEqual(self.warnings(), [PAGE])
        (self.root / self.a).unlink()
        found = self.run_json("--json", "--strict", code=1)["findings"]
        self.assertIn("E-REF", [f["code"] for f in found])
        self.assertIn(PAGE, [f["where"] for f in found if f["code"] == "W-EVIDENCE"])

    def test_malformed_ledger_never_silences_unreviewed_pages(self):
        self.remember()
        missing_reason = json.loads((self.root / LEDGER).read_text())
        del missing_reason["reviews"][PAGE]["reason"]
        for data in ("{invalid", json.dumps(missing_reason)):
            with self.subTest(data=data):
                self.put(LEDGER, data)
                findings = self.run_json("--json", "--strict", code=1)["findings"]
                self.assertIn(PAGE, [f["where"] for f in findings if f["code"] == "W-EVIDENCE"])
                self.assertTrue(any(f["where"] == LEDGER and f["severity"] != "INFO" for f in findings))

    def test_new_linked_source_evidence(self):
        source = "wiki/sources/Example paper.md"
        self.page(source, [self.b], links=[PAGE])
        self.page(PAGE, [self.a, self.b], links=[source])
        self.remember()
        self.page(source, [self.b, self.c], links=[PAGE])
        self.assertEqual(self.warnings(), [PAGE])

    def external(self, text, attachment="AAAAAAAA", item="BBBBBBBB"):
        sha = digest(text)
        ref = "zotero:user:1:" + attachment + ":" + sha.split(":")[1]
        record = {"provider": "zotero", "library": {"type": "user", "id": "1"}, "item_key": item,
                  "attachment_key": attachment, "title": "Synthetic paper", "canonical_id": None,
                  "source_url": None, "paper_version": None, "content_hash": sha,
                  "open_uri": "zotero://open-pdf/library/items/" + attachment, "captured_at": DATE,
                  "ingested_at": DATE, "ingest_status": "complete", "disposition": "new",
                  "duplicate_of": None, "pages_created": [], "pages_updated": [],
                  "coverage": {"mode": "standard", "visual_pages": [], "text_pages": [1]},
                  "annotations": {"status": "complete", "snapshot_paths": []}}
        self.manifest["external_sources"][ref] = record
        item_key = "zotero:user:1:" + item
        item_record = self.manifest["zotero_items"].setdefault(item_key, {
            "source_refs": [], "classification_status": "complete", "rules_revision": "fixture",
            "memberships_before": [], "planned_add": [], "planned_remove": [],
            "memberships_after": [], "inbox_status": "not_applicable", "reason": "fixture",
            "updated_at": DATE})
        item_record["source_refs"].append(ref)
        return ref

    def test_related_annotation_snapshot_and_new_attachment_on_same_item(self):
        paper = self.external("first edition")
        self.page(PAGE, [self.a], refs=[paper])
        self.remember()
        annotation = self.raw("highlights")
        self.manifest["sources"][annotation].update(snapshot_kind="zotero_annotations",
                                                   source_ref=paper, payload_hash=digest("highlights"))
        self.manifest["external_sources"][paper]["annotations"]["snapshot_paths"] = [annotation]
        self.assertEqual(self.warnings(), [PAGE])
        self.assertEqual(self.remember()["related"], {annotation: digest("highlights")})
        self.assertEqual(self.warnings(code=0), [])
        self.external("revised edition", attachment="EEEEEEEE")
        self.assertEqual(self.warnings(), [PAGE])

    def test_raw_manifest_association_and_quick_check(self):
        self.remember()
        self.put(self.a, "unregistered edit")
        self.assertEqual(self.run_json("--json", "--strict", "--no-hash")["stats"]["matched_evidence_reviews"], 1)
        self.assertEqual(self.warnings(), [PAGE])
        self.put(self.a, "primary")
        self.manifest["sources"][self.c]["pages_updated"] = [PAGE]
        self.assertEqual(self.warnings(), [PAGE])

    def test_registered_version_changes_even_when_page_still_cites_original(self):
        first = self.external("version one")
        self.page(PAGE, [self.a], refs=[first])
        self.remember()
        self.external("unrelated paper", attachment="CCCCCCCC", item="DDDDDDDD")
        self.assertEqual(self.warnings(code=0), [])
        self.external("version two")
        self.assertEqual(self.warnings(), [PAGE])


if __name__ == "__main__":
    unittest.main()
