"""Offline checks for the private project workspace. All fixtures are synthetic and isolated."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SYSTEM = Path(__file__).resolve().parents[1] / "_system"
CHECKER = SYSTEM / "lint.py"
BUILDER = SYSTEM / "build.py"
PROJECT = "projects/2030_示例项目"
HOME = PROJECT + "/示例项目.md"
CALL = "2030_示例基金申请"
APP = PROJECT + "/applications/" + CALL
RECORD = APP + "/" + CALL + ".md"
BLANK = b"PK\x03\x04 synthetic blank form"
V1 = b"PK\x03\x04 synthetic draft v1"
V2 = b"PK\x03\x04 synthetic draft v2"
BOOK = b"%PDF-1.4 synthetic task book"


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def frontmatter(fields):
    return "---\n" + "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in fields.items()) + "\n---\n"


class ProjectChecks(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory()
        self.root = Path(self.sandbox.name)
        self.put("wiki/Home.md", "# Home\n")
        self.put("_system/index.md", "Knowledge pages: 0\n")
        self.put("_system/manifest.json", '{"version":2,"sources":{},"external_sources":{},"zotero_items":{}}')

    def tearDown(self):
        self.sandbox.cleanup()

    def put(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))

    def report(self, *args, code=0):
        run = subprocess.run([sys.executable, "-B", str(CHECKER), "--root", str(self.root), "--json", *args],
                             capture_output=True, text=True, check=False)
        self.assertEqual(code, run.returncode, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def codes(self, result):
        return sorted({f["code"] for f in result["findings"]})

    def project(self, versions=None, files=None, stage="preparing", mapping=""):
        self.put(PROJECT + "/内部资料/任务书.pdf", BOOK)
        self.put(HOME, frontmatter({
            "type": "project", "title": "示例项目", "status": "active",
            "materials": [PROJECT + "/内部资料/任务书.pdf"], "material_hashes": [digest(BOOK)],
        }) + "# 示例项目\n\n[[" + RECORD[:-3] + "\\|申请]]\n")
        self.put(PROJECT + "/母本/2 研究目标与内容.md", frontmatter({
            "type": "project_module", "project": "[[" + HOME[:-3] + "]]", "outline": "二 2.1–2.2",
        }) + "# 研究目标与内容\n\n## 2.2.1 研究内容一\n\n第一段。 ^rc1\n")
        self.put(APP + "/官方资料/申请表.docx", BLANK)
        self.put(APP + "/版本稿/申请表_v1.docx", V1)
        self.put(APP + "/版本稿/申请表_v2.docx", V2)
        if versions is None:
            versions = [("申请表", "申请表_v1.docx", digest(V1)), ("申请表", "申请表_v2.docx", digest(V2))]
        if files is None:
            files = [("申请表", "申请表.docx", "申请表_v2.docx")]
        body = "# 申请\n\n## Files\n\n| File | Template | Current | Required | Status |\n|---|---|---|---|---|\n"
        body += "".join("| %s | %s | %s | yes | draft |\n" % f for f in files)
        body += "\n## Versions\n\n| File | Version | Date | SHA-256 | Changes |\n|---|---|---|---|---|\n"
        body += "".join("| %s | %s | 2030-01-02 | %s | 研究内容 |\n" % v for v in versions)
        body += "\n## Mapping\n\n| Form section | Master | Note |\n|---|---|---|\n" + mapping
        body += "\n## Submissions\n\n| Date | Files | Channel | Receipt |\n|---|---|---|---|\n"
        self.put(RECORD, frontmatter({
            "type": "application", "title": "示例基金申请", "project": "[[" + HOME[:-3] + "]]", "projects": [],
            "kind": "proposal", "funder": "示例基金", "deadline": "2030-03-01", "stage": stage,
            "materials": [APP + "/官方资料/申请表.docx"], "material_hashes": [digest(BLANK)],
        }) + body)

    def test_absent_workspace_is_silent(self):
        result = self.report("--strict")
        self.assertNotIn("projects", result["stats"])
        self.assertEqual(result["findings"], [])

    def test_valid_project_passes(self):
        self.project(mapping="| 研究内容 | [[" + PROJECT + "/母本/2 研究目标与内容#^rc1]] | |\n")
        self.put(PROJECT + "/Inbox/手改稿.docx", b"PK\x03\x04 unrouted")
        result = self.report("--strict")
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["stats"]["projects"]["versions"], 2)
        self.assertEqual(result["stats"]["projects"]["applications"], 1)

    def test_hash_mismatch_and_unregistered_draft(self):
        self.project(versions=[("申请表", "申请表_v1.docx", digest(V1))], files=[("申请表", "申请表.docx", "申请表_v1.docx")])
        self.put(APP + "/版本稿/申请表_v1.docx", b"PK\x03\x04 edited in place")
        result = self.report(code=1)
        messages = [f["message"] for f in result["findings"] if f["code"] == "E-PROJFILE"]
        self.assertTrue(any("mismatch" in m for m in messages), messages)
        self.assertTrue(any(f["where"].endswith("申请表_v2.docx") for f in result["findings"]), result["findings"])

    def test_version_order_name_and_current(self):
        self.project(versions=[("申请表", "申请表_v2.docx", digest(V2)), ("申请表", "申请表_v1.docx", digest(V1))],
                     files=[("申请表", "申请表.docx", "申请表_v1.docx")])
        result = self.report(code=1)
        self.assertIn("E-PROJECT", self.codes(result))
        self.assertIn("W-PROJECT", self.codes(result))

    def test_stage_and_anchor(self):
        self.project(stage="draft", mapping="| 研究内容 | [[" + PROJECT + "/母本/2 研究目标与内容#^rc9]] | |\n")
        result = self.report(code=1)
        messages = " ".join(f["message"] for f in result["findings"])
        self.assertIn("stage must be one of", messages)
        self.assertIn("block anchor not found", messages)

    def test_wiki_may_not_link_into_projects(self):
        self.project()
        self.put("wiki/Home.md", "# Home\n[[" + HOME[:-3] + "]]\n")
        result = self.report(code=1)
        self.assertIn("E-PRIVATE", self.codes(result))

    def test_short_links_do_not_reach_projects_from_wiki_or_students(self):
        self.project()
        self.put("wiki/Home.md", "# Home\n[[示例项目]]\n")
        result = self.report(code=1)
        self.assertTrue(any(f["code"] == "E-LINK" and f["where"] == "wiki/Home.md" for f in result["findings"]))

    def test_board_build_and_check(self):
        self.project()
        run = lambda *a: subprocess.run([sys.executable, "-B", str(BUILDER), "--root", str(self.root), "--only", "boards", *a],
                                        capture_output=True, text=True, check=False)
        self.assertEqual(1, run("--check").returncode)
        self.assertEqual(0, run().returncode)
        self.assertEqual(0, run("--check").returncode)
        board = (self.root / "projects/项目申请.md").read_text(encoding="utf-8")
        self.assertIn("2030-03-01", board)
        self.assertIn("申请表_v2.docx", board)
        self.assertEqual(self.report("--strict")["findings"], [])
        page = (self.root / RECORD).read_text(encoding="utf-8")
        event = ("\n## Confirmations\n\n| Date | Files | Evidence |\n|---|---|---|\n"
                 "| 2030-01-05 | 申请表_v1.docx | Author review |\n")
        self.put(RECORD, page + event)
        self.assertEqual(1, run("--check").returncode)
        self.assertEqual(0, run().returncode)
        self.assertEqual(0, run("--check").returncode)
        updated = (self.root / "projects/项目申请.md").read_text(encoding="utf-8")
        self.assertIn("申请表_v1.docx · 2030-01-05", updated)
        self.assertEqual(self.report("--strict")["findings"], [])
        self.put(RECORD, page + event.replace("_v1.", "_v9."))
        self.assertIn("E-PROJECT", self.codes(self.report(code=1)))


if __name__ == "__main__":
    unittest.main()
