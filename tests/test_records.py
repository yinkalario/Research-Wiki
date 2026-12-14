"""Local record lookup must be complete, reversible and read-only."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from wikitools import records  # noqa: E402


class RecordsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "_system").mkdir()
        self.path = self.root / "_system/manifest.json"
        self.prefix = "zotero:user:42:"
        self.parent = self.prefix + "PARENT01"
        self.old = self.prefix + "OLDKEY01"
        self.one = self.prefix + "ATTACH01:" + "a" * 64
        self.two = self.prefix + "ATTACH01:" + "b" * 64
        first = dict(title="Same Title", canonical_id="arXiv:2410.12345v1", content_hash="sha256:" + "a"*64,
                     item_key="PARENT01", attachment_key="ATTACH01", ingest_status="complete")
        second = dict(first, canonical_id="10.48550/arXiv.2410.12345", ingest_status="incomplete",
                      content_hash="sha256:" + "b"*64)
        raw = {"raw/a": dict(content_hash=first["content_hash"], duplicate_of=self.one),
               "raw/b": dict(canonical_id="doi:10.1000/Test")}
        self.data = dict(version=2, sources=raw, external_sources={self.one: first, self.two: second},
                         zotero_items={self.parent: dict(source_refs=[self.one]), self.old: dict(merged_into=self.parent)})
        self.path.write_text(json.dumps(self.data), encoding="utf-8")

    def test_identity_and_complete_graph(self):
        before = self.path.stat().st_mtime_ns
        for q in ("a"*64, "sha256:"+"b"*64, "parent01", "ATTACH01", "OLDKEY01", "raw/a", "same title",
                  "arxiv:2410.12345", "https://arxiv.org/pdf/2410.12345v2.pdf", "doi:10.48550/arxiv.2410.12345"):
            res = json.loads(records.manifest(self.root, [q], limit=None, as_json=True))
            self.assertEqual(res["total"], 5, q)
            self.assertEqual(res["records"][0]["match"], "direct")
            for row in res["records"]:
                self.assertEqual(row["record"], self.data[row["map"]][row["key"]])
        self.assertEqual(before, self.path.stat().st_mtime_ns)
        self.assertIn("1 hits", records.manifest(self.root, ["https://doi.org/10.1000/test"]))
        self.assertIn("No match", records.manifest(self.root, ["not known"]))
        self.assertIn("incomplete", records.manifest(self.root, [self.old]))
        self.assertIn("next --offset 2", records.manifest(self.root, ["same"], limit=2))
        self.assertIn("Multiple candidates", records.manifest(self.root, ["same"]))

    def test_damaged_maps_cannot_claim_no_hit(self):
        for bad in ('{', '{}', '{"sources": {}, "sources": {}}', '{"version": 2, "sources": {}}',
                    '{"version": 1, "sources": {"x": {"source_refs": "oops"}}}'):
            with self.assertRaises(ValueError):
                records.candidates(bad, ["item"])

    def test_log_filters_fences_and_exact_location(self):
        s = ("# Log\n\n~~~\n## 2024-01-01 — copy | a\n~~~\n## 2024-01-01 — Copy | a\nFile A\n"
             "## 2024-01-02 — recopy | b\nFile B\n## 2024-01-01 — Cache | c\nFile C\n")
        (self.root / "_system/log.md").write_text(s, encoding="utf-8")
        self.assertIn("3 hits", records.log(self.root))
        self.assertIn("2 hits", records.log(self.root, day="2024-01-01"))
        self.assertIn("log.md:6-7", records.log(self.root, ["File A"], operation="copy"))
        self.assertNotIn("recopy", records.log(self.root, operation="copy"))
        self.assertIn("File B", records.log(self.root, ["file", "recopy"], since="2024-01-02", full=True))
        self.assertIn("0 hits", records.log(self.root, until="2023-12-31"))
        with self.assertRaises(ValueError):
            records.log(self.root, day="2024-02-31")
