"""Offline integration cases. All fixtures are synthetic and isolated."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile


CHECKER = Path(__file__).resolve().parents[1] / "_system" / "lint.py"
PERSON = "students/2025_Example Student"
PROFILE = PERSON + "/Example Student"
RECORD = PERSON + "/Meetings/2025-01-07 Example Student.md"
SHELF = PERSON + "/Materials/组会汇报"
MATERIAL = SHELF + "/2025-01-07_演示 (v1).md"
REPORT = b"# Untouched raw notes\n[[an unverified claim, not a live Wiki link]]\n"
DIGEST = "sha256:" + hashlib.sha256(REPORT).hexdigest()


class StudentChecks(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory()
        self.root = Path(self.sandbox.name)
        self.put("wiki/Home.md", "# Home\n")
        self.put("_system/index.md", "Knowledge pages: 0\n")
        self.put("_system/manifest.json", '{"version":2,"sources":{},"external_sources":{},"zotero_items":{}}')

    def tearDown(self):
        self.sandbox.cleanup()

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))

    def report(self, *args, code=0):
        run = subprocess.run([sys.executable, "-B", str(CHECKER), "--root", str(self.root), "--json", *args],
                             capture_output=True, text=True, check=False)
        self.assertEqual(code, run.returncode, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def meeting(self, materials=(MATERIAL,), hashes=(DIGEST,), missing=(), body=""):
        fm = {"type": "meeting", "student": "[[" + PROFILE + "]]", "date": "2025-01-07",
              "materials": list(materials), "material_hashes": list(hashes), "missing_materials": list(missing)}
        self.put(RECORD, "---\n" + "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in fm.items())
                 + "\n---\n# Meeting\n" + body)

    def student(self):
        self.put(PROFILE + ".md", "---\ntype: student\n---\n# Example Student\n[[" + RECORD[:-3] + "|Meeting]]\n")
        self.put(MATERIAL, REPORT)
        self.meeting(body="[Notes](<../Materials/组会汇报/2025-01-07_演示 (v1).md>)\n[[../Materials/组会汇报/2025-01-07_演示 (v1).md]]\n")

    def question(self, source):
        page = "wiki/questions/Example question"
        fields = {"title": "Example question", "type": "question", "summary": "An example question", "aliases": [],
                  "tags": [], "sources": [source], "status": "active", "needs_review": False,
                  "created": "2025-01-07", "updated": "2025-01-07"}
        self.put(page + ".md", "---\n" + "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in fields.items())
                 + "\n---\n# Example question\n[[" + source + "]]\n")
        self.put("_system/index.md", "Knowledge pages: 1\n- [[" + page + "]] — Question. updated 2025-01-07\n")

    def test_empty_and_v2(self):
        result = self.report("--strict")
        self.assertNotIn("students", result["stats"])
        self.assertEqual(result["findings"], [])
        (self.root / "students").mkdir()
        self.assertEqual(result, self.report("--strict"))

    def test_student_only_repeated_with_date_free_note_and_raw_markdown(self):
        self.student()
        note = PERSON + "/Notes/Check-in.md"
        self.put(note, "---\ntype: student_note\nmaterials: []\nmaterial_hashes: []\n---\n[[" + PROFILE + "]]\n")
        self.put("students/Library/History/Legacy student log.md", "# History\n[[" + note[:-3] + "|Private note]]\n")
        before = sorted(p.relative_to(self.root) for p in self.root.rglob("*"))
        first = self.report("--strict")
        self.assertEqual(first["stats"]["students"], {"profiles": 1, "meetings": 1, "notes": 1, "available_materials": 1})
        self.assertEqual(first, self.report("--strict"))
        self.assertEqual(before, sorted(p.relative_to(self.root) for p in self.root.rglob("*")))

    def test_meeting_original_is_valid_evidence_for_knowledge_page(self):
        self.student()
        self.question(MATERIAL)
        self.assertNotIn("ERROR", self.report("--strict")["counts"])
        self.question(RECORD)
        result = self.report(code=1)
        self.assertIn("E-REF", [f["code"] for f in result["findings"]])

    def test_missing_original_has_own_status_and_strict_behavior(self):
        self.student()
        self.meeting(missing=("01_Raw/old-poster.pptx",))
        first = self.report()
        self.assertEqual(first["stats"]["students"]["missing_materials"], 1)
        self.assertEqual(first["counts"], {"WARN": 1})
        self.assertEqual(first, self.report("--strict", code=1))
        (self.root / MATERIAL).unlink()
        self.assertIn("E-MATERIAL", [f["code"] for f in self.report(code=1)["findings"]])

    def test_hash_change_and_duplicate_registration(self):
        self.student()
        self.put(MATERIAL, b"changed")
        self.assertTrue(any("SHA-256 mismatch" in f["message"] for f in self.report(code=1)["findings"]))
        self.report("--no-hash", "--strict")
        self.put(MATERIAL, REPORT)
        self.meeting(materials=(MATERIAL, MATERIAL), hashes=(DIGEST, DIGEST))
        self.assertTrue(any("twice" in f["message"] for f in self.report(code=1)["findings"]))

    def test_links_including_private_history_and_traversal(self):
        self.student()
        self.put("students/Library/History/Legacy student log.md", "[[Gone]]\n[Old](absent.pdf)\n")
        self.meeting(body="[Outside](../../../../../../outside.md)\n")
        found = self.report(code=1)["findings"]
        self.assertEqual(3, sum(f["code"] == "E-LINK" for f in found))

    def test_wikilink_alias_in_table_cell_and_header(self):
        self.student()
        index = "students/index.md"
        target = "[[" + PROFILE
        good = target + r"\|Profile]]"
        bad = target + "|Profile]]"
        table = "Student | Status\n--- | ---\n%s | active\n"
        self.put(index, table % good + "\nIn prose: " + bad + "\n")
        self.report("--strict")
        self.put(index, table % bad)
        self.assertTrue(any(r"\|" in f["message"] for f in self.report(code=1)["findings"]))
        self.put(index, "| " + bad + " | Status |\n|---|---|\n| A | active |\n")
        self.assertTrue(any(r"\|" in f["message"] for f in self.report(code=1)["findings"]))

    def test_migrating_table_aliases_twice(self):
        source = Path(self.sandbox.name) / "legacy"
        vault = Path(self.sandbox.name) / "restored"
        vault.mkdir()
        (source / "00_Wiki").mkdir(parents=True)
        owner = source / "01_Students" / "2025_Example Student"
        owner.mkdir(parents=True)
        page = owner / "Example Student.md"
        page.write_text("---\ntype: student\n---\n| [[Example Student]] | Where |\n|---|---|\n"
                        "| [[Example Student#Work\\|A]] | [[Example Student|B]] |\n\n"
                        "Outside: [[Example Student|C]]\n", encoding="utf-8")
        report = vault.parent / "report.json"
        command = [sys.executable, "-B", str(CHECKER.parent / "migrations/archive/migrate_students.py"),
                   "--source", str(source), "--vault", str(vault), "--all", "--report", str(report)]
        subprocess.run(command, check=True, capture_output=True)
        result = (vault / (PROFILE + ".md")).read_text(encoding="utf-8")
        self.assertIn("| [[" + PROFILE + r"\|Example Student]] | Where |", result)
        self.assertIn("| [[" + PROFILE + r"#Work\|A]] | [[" + PROFILE + r"\|B]] |", result)
        self.assertIn("Outside: [[" + PROFILE + "|C]]", result)
        subprocess.run(command, check=True, capture_output=True)
        self.assertEqual({"unchanged": 1}, json.loads(report.read_text())["output_counts"])

    def test_office_owner_files_and_unregistered_originals(self):
        self.student()
        folders = {SHELF: "E-MATERIAL", "raw/other": "W-RAW"}
        for folder in folders:
            for name in ("~$ogress.DOCX", "~$update.ppt", "~$Talk.PPTX", "~$show.ppsm", "~$master.potx"):
                self.put(folder + "/" + name, b"owner information")
        self.assertEqual(self.report("--strict")["stats"]["students"]["available_materials"], 1)

        # The real document can be unregistered even when its owner file is present.
        def packaged(part, xml):
            with BytesIO() as buffer:
                with ZipFile(buffer, "w") as package:
                    package.writestr(part, xml)
                return buffer.getvalue()

        document = packaged("word/document.xml", "<document/>")
        presentation = packaged("ppt/presentation.xml", "<presentation/>")
        ole_header = bytes.fromhex("d0cf11e0a1b11ae1")
        examples = {
            "Progress.docx": document,
            "~$Budget.docx": document,
            "~$Archive.doc": ole_header,
            "Talk.PPTX": presentation,
            "update.ppt": ole_header,
            "~$Budget.pptx": presentation,
            "~$Archive.ppt": ole_header,
            "~$Notes.rtf": b"{\\rtf1 notes}",
            "~$Chart.pdf": b"%PDF",
        }
        expected = set()
        for folder, code in folders.items():
            for name, data in examples.items():
                path = folder + "/" + name
                self.put(path, data)
                expected.add((code, path))
        findings = self.report("--strict", code=1)["findings"]
        self.assertEqual({(item["code"], item["where"]) for item in findings}, expected)

    def test_orphan_files_and_wrong_owner(self):
        self.student()
        self.put(SHELF + "/2025-01-07_unlisted.pdf", b"extra")
        rel = self.root / RECORD
        rel.write_text(rel.read_text().replace(PROFILE, "students/Other"), encoding="utf-8")
        found = self.report(code=1)["findings"]
        self.assertEqual({"E-STUDENT", "E-MATERIAL"}, {f["code"] for f in found})

    def test_materials_shelf_layout_and_shared_registration(self):
        self.student()
        note = PERSON + "/Notes/2025-01-08 Talk.md"
        self.put(note, "---\ntype: student_note\nstudent: \"[[" + PROFILE + "]]\"\ndate: 2025-01-08\nmaterials: "
                 + json.dumps([MATERIAL], ensure_ascii=False) + "\nmaterial_hashes: " + json.dumps([DIGEST]) + "\n---\n# Talk\n")
        self.put(PERSON + "/Materials/论文/.gitkeep", b"")
        self.report("--strict")
        bad = {PERSON + "/Materials/杂项/2025-01-07_a.pdf", PERSON + "/Materials/其他/a.pdf",
               PERSON + "/Materials/论文/2025-13-45_a.pdf",
               PERSON + "/Meetings/2025-01-07/materials/2025-01-07_a.pdf"}
        for path in bad:
            self.put(path, b"x")
        found = {(f["code"], f["where"]) for f in self.report(code=1)["findings"]}
        self.assertTrue(all(("E-MATERIAL", path) in found for path in bad), found)


if __name__ == "__main__":
    unittest.main()
