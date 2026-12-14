"""Offline checks for the private presentation workspace. All fixtures are synthetic and isolated."""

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
FOLDER = "2030-05-20_示例会议"
TALK = "presentations/" + FOLDER
RECORD = TALK + "/" + FOLDER + ".md"
INVITE = b"%PDF-1.4 synthetic invitation"
V1 = b"PK\x03\x04 synthetic slides v1"
V2 = b"PK\x03\x04 synthetic slides v2"


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def frontmatter(fields):
    return "---\n" + "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in fields.items()) + "\n---\n"


class PresentationChecks(unittest.TestCase):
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
        return sorted({f["code"] for f in result["findings"] if f["code"].startswith(("E-", "W-"))})

    def build(self, *args):
        return subprocess.run([sys.executable, "-B", str(BUILDER), "--root", str(self.root), "--only", "boards", *args],
                              capture_output=True, text=True, check=False)

    def talk(self, status="preparing", public="yes", v2_hash=None, folder=FOLDER):
        talk = "presentations/" + folder
        self.put(talk + "/资料/邀请函.pdf", INVITE)
        self.put(talk + "/版本稿/Slides_v1.pptx", V1)
        self.put(talk + "/版本稿/Slides_v2.pptx", V2)
        self.put(talk + "/素材/demo.wav", b"RIFF synthetic demo")
        self.put("presentations/Inbox/.gitkeep", "")
        body = "# 示例报告\n\n## Reuse\n\n| Slides | Source | Basis | Public | Note |\n|---|---|---|---|---|\n"
        body += "| 5-7 | [[wiki/Home]] | published | %s | 示例 |\n" % public
        body += "\n## Files\n\n| File | Template | Current | Required | Status |\n|---|---|---|---|---|\n"
        body += "| Slides | — | Slides_v2.pptx | yes | draft |\n"
        body += "\n## Versions\n\n| File | Version | Date | SHA-256 | Changes | Based on | Stage |\n|---|---|---|---|---|---|---|\n"
        body += "| Slides | Slides_v1.pptx | 2030-05-01 | %s | 初稿 | 模板 | draft |\n" % digest(V1)
        body += "| Slides | Slides_v2.pptx | 2030-05-10 | %s | 改第 5 页 | Slides_v1.pptx | shared |\n" % (v2_hash or digest(V2))
        body += "\n## Follow-ups\n\n| Person | Affiliation | Topic | Next step | Due | Status |\n|---|---|---|---|---|---|\n"
        body += "| 示例人 | 示例大学 | 合作 | 发数据 | 2030-06-01 | open |\n"
        body += "| 另一人 | 示例所 | 交流 | 已回复 | 2030-05-25 | done |\n"
        self.put(talk + "/" + folder + ".md", frontmatter({
            "type": "presentation", "title": "示例报告", "event": "示例会议", "event_type": "invited",
            "date": folder[:10], "status": status, "duration": "25+5",
            "materials": [talk + "/资料/邀请函.pdf"], "material_hashes": [digest(INVITE)],
        }) + body)

    def test_valid_talk_passes_and_board_builds(self):
        self.talk()
        self.assertEqual([], self.codes(self.report()))
        self.assertEqual(1, self.build("--check").returncode)
        self.assertEqual(0, self.build().returncode)
        self.assertEqual(0, self.build("--check").returncode)
        board = (self.root / "presentations/报告.md").read_text(encoding="utf-8")
        self.assertIn("示例人", board)
        self.assertNotIn("另一人", board)
        self.assertIn("Slides_v2.pptx", board)
        self.assertEqual([], self.codes(self.report()))

    def test_unregistered_draft_and_hash_mismatch(self):
        self.talk(v2_hash=digest(b"other"))
        self.put(TALK + "/版本稿/Slides_v3.pptx", b"PK unregistered")
        result = self.report(code=1)
        messages = " ".join(f["message"] for f in result["findings"] if f["code"] == "E-PROJFILE")
        self.assertIn("SHA-256 mismatch", messages)
        self.assertIn("Slides_v3.pptx", " ".join(f["where"] for f in result["findings"]))

    def test_public_ask_blocks_ready(self):
        self.talk(public="ask")
        self.assertEqual([], self.codes(self.report()))
        self.talk(status="ready", public="ask")
        self.assertIn("E-PROJECT", self.codes(self.report(code=1)))

    def test_complete_reuse_record(self):
        self.talk(status="delivered")
        content = (self.root / RECORD).read_text(encoding="utf-8")
        before, section = content.split("## Reuse")
        table, tail = section.split("## Files")
        row = "| 5-7 | [[wiki/Home]] | published | yes | 示例 |"
        empty = table.replace(row, "")
        for case in ("", table.replace("Public", "Other"), table.replace(" yes ", "  "),
                     table.replace("yes", "ask"), table.replace("yes", "maybe"), table.replace("yes", "no"),
                     table.replace("published", "unknown"), table.replace(" | yes |", " |"), empty,
                     table+"\n| 6 | project | verified | ask | ? |\n", empty+"No reuse.\n| 5 | x |\n",
                     empty+"~~~\nNo reuse.\n~~~\n", empty+"<!-- No reuse. -->\n", table+"No reuse.\n",
                     table+"## Reuse\n"+table, table.replace("published", "student-reported"),
                     table.replace("[[wiki/Home]]", "projects/2030_Example note"),
                     table.replace("[[wiki/Home]]", "students%2F2030_Example")):
            self.put(RECORD, before+("## Reuse"+case if case else "")+"## Files"+tail)
            self.assertIn("E-PROJECT", self.codes(self.report(code=1)), case)
        for case in (empty+"No reuse.\n\n", table, table.replace("5-7", "excluded").replace("yes", "no"),
                     table.replace("[[wiki/Home]]", "[Public](https://example.org/projects/topic)")):
            self.put(RECORD, before+"## Reuse"+case+"## Files"+tail)
            self.assertEqual([], self.codes(self.report("--strict")))
        internal = table.replace("yes", "no").replace("示例", "Internal only. Restricted review")
        self.put(RECORD, before.replace('"invited"', '"internal"')+"## Reuse"+internal+"## Files"+tail)
        self.assertEqual([], self.codes(self.report("--strict")))

    def test_scoped_owner_record(self):
        self.talk(status="ready")
        text = (self.root / RECORD).read_text(encoding="utf-8")
        text = text.replace("Public | Note |", "Public | Note | Owner record |").replace(
            "|---|---|---|---|---|", "|---|---|---|---|---|---|", 1).replace(
                "published | yes | 示例 |", "student-reported | yes | Owner approved this excerpt on 5-7 | 2030-05-09 |")
        self.put(RECORD, text)
        self.assertEqual([], self.codes(self.report("--strict")))
        for bad in (text.replace("2030-05-09", ""), text.replace("2030-05-09", "2030-02-30"),
                    text.replace("Owner approved this excerpt on 5-7", "—")):
            self.put(RECORD, bad)
            self.assertIn("E-PROJECT", self.codes(self.report(code=1)))

    def test_cross_area_markdown_targets(self):
        for link in ("[Deck](../presentations/event/slides.md)", "[Info](<../projects/Call name>)",
                     "[Form](%2E%2E%2Fprojects%2FCall)", "[deck][d]\n[d]: ../presentations/example.md",
                     "[Deck](obsidian://open?file=presentations%2Fexample)", "[[../projects/Unknown]]",
                     "<obsidian://open?file=projects%2Fexample.md>", "[d]:\n  <../projects/Call name>"):
            self.put("wiki/Home.md", "# Home\n\n"+link+"\n")
            self.assertIn("E-PRIVATE", self.codes(self.report(code=1)), link)
        self.put("wiki/Home.md", "[Public](https://example.org/projects/topic)\n~~~md\n[d](../projects/x.md)\n~~~\n")
        self.assertEqual([], self.codes(self.report("--strict")))

    def test_indirect_student_source_needs_decision(self):
        self.talk(status="ready")
        self.put("wiki/Home.md", "---\nsources: [\"students/2030_Example/Materials/Example.pdf\"]\n---\n# Home\n")
        text = (self.root / RECORD).read_text(encoding="utf-8")
        for source in ("[[wiki/Home]]", "[review](/wiki/Home.md)", "[review](obsidian://open?file=wiki%2FHome.md)",
                       "[review][doc]", "[review][material]", "[material][]", "[material]"):
            self.put(RECORD, text.replace("[[wiki/Home]]", source) +
                     "\n[DOC]: ../../wiki/Home.md\n[material]: <../../projects/2030_Example/a.md>\n")
            self.assertIn("E-PROJECT", self.codes(self.report(code=1)), source)

    def test_files_template_stays_dash(self):
        self.talk()
        path = self.root / RECORD
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("| Slides | — | Slides_v2.pptx |", "| Slides | 邀请函.pdf | Slides_v2.pptx |"), encoding="utf-8")
        messages = " ".join(f["message"] for f in self.report(code=1)["findings"] if f["code"] == "E-PROJECT")
        self.assertIn("Files Template stays", messages)

    def test_wiki_may_not_link_into_presentations(self):
        self.talk()
        self.put("wiki/Home.md", "# Home\n\n[[" + RECORD[:-3] + "]]\n")
        self.assertIn("E-PRIVATE", self.codes(self.report(code=1)))

    def test_template_default_and_library(self):
        self.put("presentations/Library/PPT制作规范.md", "# PPT 制作规范\n")
        self.put("presentations/Library/模板/学术.potx", b"PK synthetic template")
        self.talk()
        path = Path(self.root / RECORD)
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("---\n# ", 'template: "presentations/Library/模板/学术.potx"\n---\n# ', 1), encoding="utf-8")
        self.assertEqual([], self.codes(self.report()))
        self.build()
        board = (self.root / "presentations/报告.md").read_text(encoding="utf-8")
        self.assertIn("presentations/Library/模板/学术.potx", board)
        # A later talk that names a new template but has no draft yet does not change the default.
        later = "2031-01-01_后续会议"
        self.put("presentations/Library/模板/新.potx", b"PK synthetic new template")
        self.put("presentations/%s/%s.md" % (later, later), frontmatter({
            "type": "presentation", "title": "后续", "event": "后续会议", "event_type": "seminar",
            "date": later[:10], "status": "invited", "duration": "40+10",
            "template": "presentations/Library/模板/新.potx",
        }) + "# 后续\n\n## Files\n\n| File | Template | Current | Required | Status |\n|---|---|---|---|---|\n"
            "\n## Versions\n\n| File | Version | Date | SHA-256 | Changes | Based on | Stage |\n|---|---|---|---|---|---|---|\n")
        self.assertEqual([], self.codes(self.report()))
        self.build()
        board = (self.root / "presentations/报告.md").read_text(encoding="utf-8")
        self.assertIn("`presentations/Library/模板/学术.potx`", board)
        self.assertNotIn("`presentations/Library/模板/新.potx`", board)
        (self.root / ("presentations/%s/%s.md" % (later, later))).unlink()
        path.write_text(text.replace("---\n# ", 'template: "presentations/Library/模板/缺失.potx"\n---\n# ', 1), encoding="utf-8")
        self.assertIn("E-PROJECT", self.codes(self.report(code=1)))

    def test_filed_inbox_copy_warns(self):
        self.talk()
        self.put("presentations/Inbox/旧报告.pptx", b"PK synthetic earlier deck")
        self.assertEqual([], self.codes(self.report()))
        self.put("presentations/Inbox/邀请函副本.pdf", INVITE)
        self.put("presentations/Library/模板/学术.potx", b"PK synthetic template")
        self.put("presentations/Inbox/学术.potx", b"PK synthetic template")
        found = [f for f in self.report()["findings"] if f["code"] == "W-PROJECT"]
        self.assertEqual(["presentations/Inbox/学术.potx", "presentations/Inbox/邀请函副本.pdf"], sorted(f["where"] for f in found))
        self.assertIn("clear it under K2", found[0]["message"])

    def test_folder_name_and_missing_record(self):
        self.talk(folder="示例会议")
        self.put("presentations/2030-01-01_空/笔记.md", "# 笔记\n")
        result = self.report(code=1)
        messages = " ".join(f["message"] for f in result["findings"])
        self.assertIn("YYYY-MM-DD", messages)
        self.assertIn("record <folder>.md is missing", messages)


if __name__ == "__main__":
    unittest.main()
