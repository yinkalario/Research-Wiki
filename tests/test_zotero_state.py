"""Private state is never queried. Everything below lives in an isolated synthetic vault."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from lint import Lint  # noqa: E402

PARENT = "zotero:user:1:AAAAAAAA"
REF = "zotero:user:1:BBBBBBBB:" + "a" * 64
INBOX = "IIIIIIII"
TOPIC = "TTTTTTTT"
DAY = "2030-01-02"
CONFIG = ("- Stable account user ID: 1\n- Inbox: `IIIIIIII`"
          "\n| Topic | TTTTTTTT | ROOTROOT | example |\n| Method | MMMMMMMM | ROOTROOT | other |\n")
WAIVER = ("## " + DAY + " — Annotation waiver | owner approved | " + REF + " | child notes only\n"
          "Owner waived the unavailable child notes for this attachment.\n")


class ZoteroState(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.system = self.root / "_system"
        self.system.mkdir()
        self.source = dict(provider="zotero", library={"type": "user", "id": "1"},
                           item_key="AAAAAAAA", attachment_key="BBBBBBBB", title="Example",
                           canonical_id=None, source_url=None, paper_version=None, content_hash="sha256:" + "a"*64,
                           open_uri="zotero://open-pdf/library/items/BBBBBBBB", captured_at=DAY,
                           ingested_at=DAY, ingest_status="complete", disposition="no_material", duplicate_of=None,
                           pages_created=[], pages_updated=[],
                           coverage=dict(mode="standard", text_pages=[1], visual_pages=[], sections=[], deferred=[]),
                           annotations=dict(status="complete", checked_at=DAY, snapshot_paths=[]))
        self.row = dict(source_refs=[REF], classification_status="complete", rules_revision="example",
                        memberships_before=[INBOX], planned_add=[TOPIC], planned_remove=[INBOX],
                        memberships_after=[TOPIC], inbox_status="removed", reason="Example", updated_at=DAY)
        self.items = {PARENT: self.row}
        self.external = {REF: self.source}
        self.config = CONFIG
        self.log = ""

    def check(self, *, error=None, warning=None, raw=None):
        doc = raw or json.dumps(dict(version=2, sources={}, external_sources=self.external, zotero_items=self.items))
        files = {"manifest.json": doc, "zotero-collections.md": self.config, "log.md": self.log}
        for name, data in files.items():
            (self.system / name).write_bytes(data.encode())
        checker = Lint(self.root)
        checker.scan()
        checker.check_manifest()
        for name, data in files.items():
            self.assertEqual((self.system / name).read_bytes(), data.encode())
        errors = [msg for severity, code, _, msg in checker.findings if severity == "ERROR" and code == "E-MANIFEST"]
        if error:
            self.assertTrue(any(error in msg for msg in errors), checker.findings)
        elif warning:
            self.assertEqual(errors, [])
            self.assertIn(warning, [code for _, code, _, _ in checker.findings])
        else:
            self.assertEqual(checker.findings, [])

    def test_exact_and_standalone(self):
        self.check()
        self.source["item_key"] = "BBBBBBBB"
        self.items = {PARENT.replace("AAAAAAAA", "BBBBBBBB"): self.row}
        self.check()

    def test_filled_starter_keys_and_protected_descendants(self):
        for quote in ("", "`"):
            with self.subTest(quote=quote):
                self.config = ("- Stable account user ID: 1\n"
                               f"- Inbox: {quote}IIIIIIII{quote} — 00 Inbox\n"
                               f"- Protected Archive root: {quote}AAAAAAAA{quote} — Archive\n"
                               f"| Topic | {quote}TTTTTTTT{quote} | ROOTROOT | area |\n"
                               "| Sub | SSSSSSSS | `AAAAAAAA` | reserved |\n"
                               "| Nested | NNNNNNNN | SSSSSSSS | reserved |\n"
                               "```\n- Inbox: XXXXXXXX\n```\n")
                self.row.update(planned_add=[TOPIC], memberships_after=[TOPIC])
                self.check()
                for key in ("AAAAAAAA", "SSSSSSSS", "NNNNNNNN"):
                    self.row.update(planned_add=[key], memberships_after=[key])
                    self.check(error="protected collection")

    def test_config_keys_are_complete_tokens(self):
        for token in ("IIIIIIIII", "`IIIIIIII", "IIIIIIII`", "IIIIIIII-junk"):
            self.config = CONFIG.replace("`IIIIIIII`", token)
            self.check(warning="W-SCOPE")
        self.config = "- Protected Projects root: TTTTTTTT\n"
        self.check(error="protected collection")

    def test_account_parent_version_and_empty(self):
        for field, value, reason in (
                ("item_key", "XXXXXXXX", "parent mismatch"),
                ("library", dict(type="user", id="2"), "library.id"),
                ("content_hash", "sha256:" + "f"*64, "digest"),
                ("provider", "other", "provider")):
            before = self.source[field]
            self.source[field] = value
            self.check(error=reason)
            self.source[field] = before
        self.items = {PARENT.replace(":1:", ":2:"): self.row}
        self.check(error="account or parent")
        self.items = {PARENT: self.row}
        for refs, reason in (([], "lacks selected"), ([REF, REF], "duplicates"), ([{}], "list"),
                             ([REF[:-1]+"0"], "not a registered"), ("", "list")):
            self.row["source_refs"] = refs
            self.check(error=reason)

    def test_removal_prerequisites(self):
        for field, value, reason in (
                ("classification_status", "pending", "before classification"),
                ("memberships_after", [INBOX, TOPIC], "contradicts"),
                ("memberships_after", [], "readback"),
                ("planned_remove", [], "readback"),
                ("inbox_status", "present", "absent"),
                ("inbox_status", "not_applicable", "included"),
                ("memberships_before", [INBOX, "UUUUUUUU"], "readback"),
                ("memberships_after", [TOPIC, "MMMMMMMM"], "readback"),
                ("rules_revision", None, "rules_revision"),
                ("updated_at", "2029-12-12", "later")):
            before = self.row[field]
            self.row[field] = value
            self.check(error=reason)
            self.row[field] = before
        self.source["disposition"] = "new"
        self.check(error="compilation pages")
        self.source["disposition"] = "no_material"
        self.source["annotations"]["checked_at"] = None
        self.check(error="dated annotation")
        self.source["annotations"]["checked_at"] = DAY
        self.source["coverage"]["text_pages"] = []
        self.check(error="coverage")
        self.source.update(ingest_status="incomplete", ingested_at=None, disposition=None)
        self.check(error="before compilation")

    def test_pending_and_staged_readback(self):
        self.row.update(classification_status="needs_review", inbox_status="present", memberships_after=[],
                        source_refs=[], planned_add=[], planned_remove=[])
        self.check(warning="W-PENDING")
        self.row.update(classification_status="complete", source_refs=[REF], planned_add=[TOPIC],
                        planned_remove=[INBOX], memberships_after=[TOPIC, INBOX])
        self.check()
        self.source["annotations"]["status"] = "failed"
        self.check(warning="W-PENDING")
        self.source.update(ingest_status="incomplete", ingested_at=None, disposition=None)
        self.row.update(classification_status="pending")
        self.check(warning="W-PENDING")

    def test_waiver_exact_version_and_scope(self):
        self.source["annotations"]["status"] = "failed"
        for log in ("", WAIVER.replace("child notes only", " "), WAIVER.replace(REF, REF[:-1]+"0"),
                    WAIVER.replace("child notes only", "N/A"), WAIVER.replace("child notes only", "<!-- missing -->"),
                    WAIVER.splitlines()[0], WAIVER.splitlines()[0]+"\n~~~\ndecided\n~~~\n",
                    "~~~\n"+WAIVER+"~~~\n", WAIVER.replace(DAY, "2030-01-03"),
                    WAIVER+WAIVER.replace("owner approved", "revoked")):
            self.log = log
            self.check(error="waiver")
        self.log = WAIVER
        self.check()
        self.source["annotations"]["status"] = "not_checked"
        self.check(error="waiver")

    def test_old_version_new_scope_and_reclassification(self):
        second = REF[:-64] + "b"*64
        self.external[second] = dict(self.source, content_hash="sha256:" + "b"*64)
        self.row.update(memberships_before=["MMMMMMMM"], planned_remove=["MMMMMMMM"])
        self.check()
        self.row["source_refs"] = [second]
        self.check()
        self.external[second].update(ingest_status="incomplete", ingested_at=None, disposition=None)
        self.check(error="before compilation")
        self.row["source_refs"] = [REF]
        self.check(warning="W-PENDING")

    def test_historical_duplicates_and_tombstones(self):
        duplicate = REF.replace("BBBBBBBB", "CCCCCCCC")
        tomb = PARENT.replace("AAAAAAAA", "DDDDDDDD")
        copy_rec = copy.deepcopy(self.source)
        copy_rec.update(attachment_key="CCCCCCCC", item_key="DDDDDDDD", disposition="duplicate",
                        duplicate_of=REF, open_uri="zotero://open-pdf/library/items/CCCCCCCC")
        copy_rec["coverage"]["text_pages"] = []
        self.external[duplicate] = copy_rec
        self.items[tomb] = dict(self.row, source_refs=[duplicate], inbox_status="not_applicable",
                                planned_add=[], planned_remove=[], memberships_after=[], merged_into=PARENT)
        self.check()
        self.items[tomb]["source_refs"] = []
        copy_rec["item_key"] = "AAAAAAAA"
        self.row["source_refs"].append(duplicate)
        self.check()
        copy_rec["duplicate_of"] = duplicate
        self.check(error="cycle")
        copy_rec["duplicate_of"] = REF
        self.items[tomb]["merged_into"] = tomb
        self.check(error="another registered")

    def test_unavailable_configuration_and_invalid_shapes(self):
        self.config = ""
        self.check(warning="W-SCOPE")
        self.check(raw='{"version":2,"sources":{},"sources":{}}', error="Duplicate")
        self.check(raw='{"version":2,"zotero_items":[]}', error="records")
        self.config = CONFIG
        self.items.clear()
        self.check(warning="W-PENDING")
        self.source["annotations"] = []
        self.check(error="annotations.status")

    def test_ambiguous_inbox_and_followup_checks(self):
        self.config += "- Inbox: `JJJJJJJJ`\n"
        self.row["memberships_after"].append("JJJJJJJJ")
        self.check(warning="W-SCOPE")
        self.config = CONFIG
        self.row["memberships_after"].pop()
        self.source["annotations"]["checked_at"] = "2030-01-04"
        self.check(warning="W-PENDING")
        self.row["classification_status"] = "pending"
        self.check(error="before classification")

    def test_raw_private_or_uncompiled_references(self):
        second = REF[:-64] + "b"*64
        self.external[second] = dict(self.source, content_hash="sha256:" + "b"*64,
                                     disposition="new", pages_created=["_system/log.md"])
        self.row["source_refs"].append(second)
        self.check(error="knowledge page")
        self.row["source_refs"].pop()
        self.check(error="knowledge page")
        self.external[second].update(disposition=None, ingest_status="incomplete",
                                     ingested_at=None, pages_created=[])
        self.check(warning="W-PENDING")
        self.external[second]["disposition"] = "new"
        self.check(error="already has disposition")
        self.check(raw='{"version":2,"sources":{"raw/x":{"snapshot_kind":"zotero_annotations","source_ref":[]}}}',
                   error="snapshot source_ref")

    def test_finalized_delta_preserves_unrelated_memberships(self):
        self.row.update(inbox_status="present", memberships_before=[INBOX, "OOOOOOOO"],
                        memberships_after=[INBOX, TOPIC])
        self.check(error="readback")
        self.row.update(inbox_status="not_applicable", memberships_before=["MMMMMMMM"],
                        memberships_after=["MMMMMMMM", TOPIC], planned_remove=["MMMMMMMM"])
        self.check(error="readback")
        self.row.update(memberships_after=[TOPIC], reason={})
        self.check(error="reason")
        self.row.update(reason="Reviewed", rules_revision="  ")
        self.check(error="rules_revision")
