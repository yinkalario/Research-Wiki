"""Exercise the private project lifecycle on disposable records and invented data only."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_outputs import OutputFixture, ROOT, SYSTEM
from test_project_lint import frontmatter

import build
from lint import Lint
from wikitools import brief, impact, index, integrity, private_search, reader, record_check
from wikitools.zones import BOARD, PROJECT_BOARD

A = "projects/2030_试制"
B = "projects/2031_方法"


def template(name, folder=A, **values):
    text = (SYSTEM / "templates" / (name + ".md")).read_text(encoding="utf-8")
    values.update(YYYY_short=folder.split("/")[1], short=folder.split("_")[1], date="2031-04-01")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def row(*fields):
    return "| " + " | ".join(fields) + " |\n"


def append(text, heading, item):
    first, table = text.split("## " + heading + "\n", 1)
    content, delimiter, tail = table.partition("\n## ")
    return first + "## " + heading + "\n" + content.rstrip() + "\n" + item + delimiter + tail


class Lifecycle(OutputFixture):
    def home(self, folder=A, key="RP-0001", state="paused", status="none", legacy=False):
        title = "项目主页" if not legacy else folder.split("_")[1]
        page = folder + "/" + title + ".md"
        text = template("project", folder, question="为何开裂", goal="复测样品", action="校准并复测 B07",
                        **{"RP-number": key})
        text = (text.replace("research_state: exploring", "research_state: " + state)
                .replace("status: none", "status: " + status).replace("Blocker | —", "Blocker | 夹具未校准")
                .replace("Resume | —", "Resume | 更换夹具"))
        goal = row("G01", "追加三项对照", "任务书第 4 页")
        self.put(page, append(text, "Goals", goal))
        history = template("project_timeline", folder).replace("/项目主页]]", "/" + title + "]]")
        history += row("E01", "2030-12-28", "2031-01-03", "暂缓放大", "unknown", "同一夹具", "校准", "—", "—")
        self.put(folder + "/项目历程.md", history)
        return page

    def inspect(self, *expected):
        lint = Lint(self.root)
        lint.scan()
        lint.student.scan()
        lint.outputs.scan()
        lint.project.scan()
        lint.project.check()
        self.assertEqual({code for _, code, _, _ in lint.findings}, set(expected), lint.findings)
        return lint

    def views(self):
        views = dict(build.generated(self.root, "boards"))
        for path, value in views.items():
            self.put(path, value)
        return views[PROJECT_BOARD]

    def test_free_project_pause_resume_and_independent_status(self):
        home = self.home()
        board = self.views()
        self.inspect()
        self.assertIn("暂停 | 无正式立项", board)
        self.assertIn("更换夹具 | 校准并复测 B07 | 未知", board)
        self.assertIn("暂缓放大", board)
        self.assertIn(home, private_search.locate(self.root, "projects", ["复测样品"], links=True))
        self.assertIn("同一夹具", reader.page_text(self.root, A + "/项目历程.md", "projects"))
        self.assertFalse((self.root / A / "01_项目申请").exists())
        for status, label in (("declined", "未获批"), ("active", "在研"), ("completed", "已结题")):
            self.home(state="active", status=status)
            self.assertIn("推进 | " + label, self.views())
            self.assertIn("RP-0001", (self.root / PROJECT_BOARD).read_text())
            self.inspect()

    def test_duplicate_home_duplicate_id_and_invalid_pause(self):
        home = self.home(legacy=True)
        original = (self.root / home).read_text()
        self.put(A + "/项目主页.md", original)
        self.inspect("E-LIFECYCLE")
        with self.assertRaises(ValueError):
            self.views()
        self.assertFalse((self.root / PROJECT_BOARD).exists())
        (self.root / A / "项目主页.md").unlink()
        self.home(B)
        self.inspect("E-LIFECYCLE")
        self.home(B, "RP-0002")
        self.put(home, original.replace("更换夹具", "—"))
        self.inspect("E-LIFECYCLE")
        self.put(home, original)
        self.inspect()

    def test_unmanaged_work_is_pruned_from_scans_reads_git_and_receipts(self):
        home = self.home()
        base = A + "/02_项目实施"
        names = ["data/坏.md", "a.py", "x/data.bin", "笔记.md", "a/.gitkeep"]
        for name, data in zip(names, [b"\xff\xfe", "raise Exception()", b"\x00", "Run SentinelTask now", ""]):
            self.put(base + "/" + name, data)
        (self.root / base / "loop").symlink_to(self.root)
        import os
        original = os.scandir

        def guard(path):
            self.assertNotIn("02_项目实施", str(path))
            return original(path)

        with patch("os.scandir", guard):
            self.assertNotIn("SentinelTask", self.views())
            self.assertFalse(any(base in path for path in self.inspect().files))
            self.assertFalse(any(base in path for path in impact.inventory(self.root, "projects")))
            self.assertIn("No match", private_search.locate(self.root, "projects", ["SentinelTask"]))
            self.assertNotIn("SentinelTask", dict(build.generated(self.root, "index"))["_system/index.md"])
        note = base + "/笔记.md"
        with self.assertRaises(ValueError):
            reader.page_text(self.root, note, "projects")
        with self.assertRaises(ValueError):
            integrity.local(self.root, note, {"projects"})
        self.put(".gitignore", (ROOT / ".gitignore").read_bytes())
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        for name in names + ["loop"]:
            subprocess.run(["git", "check-ignore", "-q", "--", base + "/" + name], cwd=self.root, check=True)
        self.assertEqual(1, subprocess.run(["git", "check-ignore", "-q", "--", home], cwd=self.root).returncode)

    def test_designated_evidence_can_be_verified_without_its_workspace(self):
        page = self.home()
        name, data = A + "/内部资料/观察表.md", b"sample B07"
        digest = integrity.sha(data)
        request = dict(page=page, materials={name: digest}, expect=["B07", "观察表.md"])
        before = record_check.plan(self.root, request)
        original = self.put(name, data)
        text = (self.root / page).read_text().replace("materials: []", 'materials: ["' + name + '"]', 1)
        text = text.replace("material_hashes: []", 'material_hashes: ["' + digest + '"]')
        self.put(page, text.replace("Evidence | unknown", "Evidence | [[" + name + "]] B07"))
        self.assertIn("观察表.md", self.views())
        self.assertIn(page, brief.locate(self.root, ["project-run"], ["B07"]))
        current = (self.root / PROJECT_BOARD).read_text()
        self.put(PROJECT_BOARD, current.replace("内部资料", "Inbox"))
        with self.assertRaises(ValueError):
            brief.locate(self.root, ["project-run"], ["B07"])
        self.put(PROJECT_BOARD, current)
        self.assertEqual(self.inspect().project.registered[name], digest)
        record_check.check(self.root, request, before)
        with self.assertRaises(ValueError):
            reader.page_text(self.root, name, "projects")
        original.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            record_check.check(self.root, request, before)
        self.inspect("E-PROJFILE")

    def test_project_identity_is_private_even_when_encoded(self):
        self.home()
        for value in ("RP-0001", "RP%252D0001", "ＲＰ－０００１"):
            self.put("wiki/Home.md", "# Home\n" + value)
            self.lint("E-PRIVATE")
            self.assertTrue(index.private_locator(value))

    def test_existing_evidence_and_explicit_missing_original(self):
        page = self.home()
        original = self.put("students/2029_A/Materials/论文/Work/test.pdf", b"first version")
        rel = original.relative_to(self.root).as_posix()
        text = (self.root / page).read_text().replace("missing_materials: []", 'missing_materials: ["calibration"]')
        self.put(page, text.replace("Evidence | unknown", "Evidence | [[" + rel + "]] p.2"))
        self.assertIn("原件待核", self.views())
        self.inspect("W-PROJECT")
        self.assertEqual(list(self.root.rglob("test.pdf")), [original])
        self.put(page, text + "\n[[" + A + "/02_项目实施/untested]]\n")
        self.inspect("W-PROJECT", "E-LINK")

    def matter(self, area="03_项目汇报", kind="annual", stage="submitted", name="2031_年报", home="项目主页"):
        place = A + "/" + area + "/" + name
        path = place + "/" + name + ".md"
        meta = template("application", **{"call title": name}).replace("/项目主页]]", "/" + home + "]]")
        meta = meta.replace("kind: proposal", "kind: " + kind).replace("stage: preparing", "stage: " + stage)
        for key, value in dict(audience="专家组", coverage="2030年度", cutoff="2030-12-31", basis="任务书第 4 页").items():
            meta = meta.replace(key + ': ""', key + ': "' + value + '"')
        meta = append(meta, "Files", row("Form", "—", "Form_v2.pdf", "yes", "ready"))
        for num in ("1", "2"):
            filename = "Form_v" + num + ".pdf"
            payload = (name + num).encode()
            self.put(place + "/版本稿/" + filename, payload)
            meta = append(meta, "Versions", row("Form", filename, "2031-01-0" + num,
                          integrity.sha(payload), "revision", "base", "owner", "—", "ready"))
        meta = append(meta, "Confirmations", row("2031-01-03", "Form_v2.pdf", "owner approval"))
        if stage != "ready":
            meta = append(meta, "Submissions", row("2031-01-01", "Form_v1.pdf", "portal", "receipt A"))
        if stage == "declined":
            meta = append(meta, "Outcomes", row("2031-02-01", "declined", "signed decision"))
        meta = append(meta, "Progress", row("G01", "追加三项对照", "1", "1", "表2", "2", "复查"))
        meta = append(meta, "Feedback", row("2031-02-01", "suggested", "更换夹具", "会议纪要第 1 项"))
        return self.put(path, meta)

    def test_applications_in_both_layouts_and_one_owner(self):
        page = self.home(state="active", legacy=True)
        old = self.matter("applications", "midterm", name="2030_中期", home="试制")
        new = self.matter("01_项目申请", "resource", "declined", name="2031_额度", home="试制")
        first = self.views()
        self.inspect()
        self.assertIn("推进 | 无正式立项", first)
        self.assertIn("中期 | ", first)
        self.assertIn("未获批", first)
        self.assertIn("Form_v1.pdf · 2031-01-01", first)
        self.assertIn("Form_v2.pdf · 2031-01-03", first)
        self.assertIn(page[:-3], first)
        for path in (old, new):
            self.assertIn(path.relative_to(self.root).as_posix()[:-3], (self.root / BOARD).read_text())
        self.matter("03_项目汇报", "midterm", name="2030_中期", home="试制")
        self.inspect("E-LIFECYCLE")
        with self.assertRaises(ValueError):
            self.views()
        self.assertEqual(first, (self.root / PROJECT_BOARD).read_text())

    def test_corrections_flag_formal_report_preserving_delivery(self):
        self.home()
        report = self.matter()
        form = report.parent / "版本稿/Form_v1.pdf"
        previous = (report.read_bytes(), form.read_bytes())
        ref = report.relative_to(self.root).as_posix()[:-3]
        self.views()
        history = A + "/项目历程.md"
        plan = dict(page=history, materials={}, expect=["新证据"])
        before = record_check.plan(self.root, plan)
        old = (self.root / history).read_text()
        correction = row("E02", "2031-02-20", "2031-02-21", "更正批次", "新证据第2行", "编号误录",
                         "更正下次表述", "E01", "[[" + ref + "]]")
        self.put(history, old + correction)
        board = self.views()
        self.inspect()
        self.assertIn("专家组 | 2030年度 | 2030-12-31 | 任务书第 4 页", board)
        self.assertIn("#Feedback", board)
        self.assertIn("建议", board)
        self.assertNotIn("已核验", board)
        self.assertIn("E02", board.split("## 更正影响")[1])
        self.assertEqual(previous, (report.read_bytes(), form.read_bytes()))
        record_check.check(self.root, plan, before)
        self.put(history, old.replace("同一夹具", "重写旧结论") + correction)
        with self.assertRaisesRegex(ValueError, "historical"):
            record_check.check(self.root, plan, before)

    def test_talk_student_summary_and_unfiled_oral_update(self):
        home = self.home()
        formal = self.matter(stage="ready")
        name = "2031-03-01_交流"
        base = "presentations/" + name
        talk = template("presentation", **{"talk title": "独立报告", "YYYY-MM-DD": "2031-03-01"})
        talk = (talk.replace('projects: []', 'projects: ["[[' + home[:-3] + ']]"]')
                .replace('duration: ""', 'duration: "20"').replace('event: ""', 'event: "工作坊"')
                .replace('audience: ""', 'audience: "同业"').replace("status: invited", "status: delivered"))
        talk = append(talk, "Reuse", "No reuse.\n")
        talk = append(talk, "Files", row("Deck", "—", "Deck_v1.pptx", "yes", "ready"))
        self.put(base + "/版本稿/Deck_v1.pptx", b"deck")
        talk = append(talk, "Versions", row("Deck", "Deck_v1.pptx", "2031-02-28", integrity.sha(b"deck"),
                                            "base", "—", "delivered"))
        talk = append(talk, "Deliveries", row("2031-03-01", "Deck_v1.pptx", "speaker log"))
        self.put(base + "/" + name + ".md", talk)
        self.put(A + "/03_项目汇报/简报.md", frontmatter(dict(type="project_summary", title="小结",
                 project="[[" + home[:-3] + "]]", audience="组内", coverage="2031 Q1",
                 cutoff="2031-03-30", basis="观察表第3行", feedback="unknown")) + "# Summary")
        student = "students/2029_A/Meetings/2031-02-24"
        self.put(student + ".md", "# 学生组会\n")
        self.put(home, append((self.root / home).read_text(), "Other reports",
                              row("[[" + student + "]]", "课题组", "2031 Q1", "2031-02-24", "表3", "待复测")))
        board = self.views()
        self.inspect()
        for name in ("学生报告", "阶段小结", "学术报告", "年度", "Deck_v1.pptx · 2031-03-01"):
            self.assertIn(name, board)
        self.assertEqual(list(self.root.rglob("*.pptx")), [self.root / base / "版本稿/Deck_v1.pptx"])
        self.assertNotIn("#Submissions", board)
        self.assertNotIn("临时口头更新", board)
        self.put(formal, formal.read_text().replace("stage: ready", "stage: submitted"))
        self.inspect("E-LIFECYCLE")

    def student_work(self):
        thesis = "students/2028_S/Materials/论文/Echo/2030-02-01_Echo.pdf"
        original = self.put(thesis, b"%PDF synthetic Echo publication")
        digest = integrity.content(original)
        self.put("students/2028_S/S.md", "---\ntype: student\nstatus: left\n---\n# S")
        self.put("students/2030_T/T.md", "---\ntype: student\nstatus: active\n---\n# T\n[[students/2028_S/Notes/Echo]]")
        note = self.put("students/2028_S/Notes/Echo.md", frontmatter(dict(
            type="student_note", student="[[students/2028_S/S]]", paper="Echo", paper_version="published",
            paper_stage="published", paper_as_of="2030-02-01", paper_next="check acknowledgement",
            paper_lead="[[students/2030_T/T]]", paper_archive="receipts",
            materials=[thesis], material_hashes=[digest], missing_materials=[])) +
            "# Echo\n\n## Archived versions\n\n| SHA-256 | Kind | Version | Role |\n|---|---|---|---|\n" +
            row(digest, "manuscript", "published", "current") + "\n[[" + thesis + "]]\n")
        self.put("wiki/sources/Method.md", "# Method\n\n## Evidence\n")
        card = self.card(42, events=[["2030-02-01", "published", "journal", "file", "[[" + thesis + "]]"]],
                         refs="[[students/2028_S/Notes/Echo#Archived versions]] [[wiki/sources/Method#Evidence]]")
        return card, note, original

    def connect(self, folder, card, *, legacy=False, verdict="eligible"):
        home = folder.split("_")[1] if legacy else "项目主页"
        base = folder + "/04_项目成果/"
        assoc = template("project_outputs", folder).replace("/项目主页]]", "/" + home + "]]")
        assoc += row("[[" + card[:-3] + "]]", "G01", "对照实验" if legacy else "建模", "yes", "funded",
                     "absent" if legacy else "acknowledged", "出版版第6页")
        self.put(base + "项目成果.md", assoc)
        meta = template("project_targets", folder).replace("/项目主页]]", "/" + home + "]]")
        meta = append(meta, "Targets", row("T01", "G01", "2030年度", "R1", "发表3篇", "任务书第4页",
                                           "篇", "3", "正式出版且标注", "预印本", "OUT"))
        meta += row("T01", "2030年度", "R1", "OUT-0042", verdict, "2031-01-01", "评审组", "签署表第2项")
        return self.put(base + "考核指标.md", meta)

    def test_single_output_two_projects_independent_assessment_and_delivery(self):
        self.home()
        self.home(B, "RP-0002", legacy=True)
        card, note, original = self.student_work()
        preserved = {p: p.read_bytes() for p in (note, original, self.root / card)}
        self.connect(A, card)
        self.connect(B, card, legacy=True, verdict="pending")
        report = self.matter()
        text = append(report.read_text(), "Output use", row("OUT-0042", "Form_v1.pdf", "第5页", "—"))
        self.put(report, append(text, "Output use", row("OUT-0042", "Form_v2.pdf", "第7页", "—")))
        overview = self.views()
        group = self.board()
        self.assertIn("已登记 1 项", group)
        self.assertIn("| 2030 | 0 | 0 | 1 |", group)
        for key in ("RP-0001", "RP-0002"):
            self.assertIn(key, group.split("## 关联项目")[1])
        assoc = overview.split("## 项目成果")[1].split("## 考核差距")[0]
        self.assertIn("已认定", assoc)
        self.assertIn("未见标注", assoc)
        self.assertIn("Form_v1.pdf", assoc)
        self.assertNotIn("Form_v2.pdf", assoc)
        self.assertIn("未见交付记录", assoc)
        self.assertIn(r"#Assessments\|1]] | 0 | 2 |", overview)
        self.assertIn(r"#Assessments\|0]] | 1 | 3 |", overview)
        lint = self.inspect()
        lint.student.check()
        lint.outputs.check()
        self.assertEqual(lint.findings, [])
        self.assertEqual(len(lint.outputs.cards), 1)
        self.assertEqual(list(self.root.rglob("*Echo.pdf")), [original])
        self.assertEqual(preserved, {p: p.read_bytes() for p in preserved})
        self.assertEqual(group, dict(build.generated(self.root, None))["outputs/科研成果.md"])

    def test_period_and_rule_do_not_inherit_eligibility_or_rewrite_history(self):
        self.home()
        path = self.connect(A, self.card(42), verdict="pending")
        old = path.read_text()
        request = dict(page=path.relative_to(self.root).as_posix(), materials={}, expect=["核对原件"])
        pinned = record_check.plan(self.root, request)
        updated = old + row("T01", "2030年度", "R1", "OUT-0042", "eligible", "2031-02-01", "评审组", "核对原件")
        for period, rule in (("2031年度", "R1"), ("2030年度", "R2")):
            updated = append(updated, "Targets", row("T01", "G01", period, rule, "发表3篇", "任务书第4页",
                                                     "篇", "3", "含标注", "预印本", "OUT"))
        self.put(path, updated)
        board = self.views()
        self.assertEqual(board.count(r"#Assessments\|0]] | 1 | 3 |"), 2)
        self.assertEqual(board.count(r"#Assessments\|1]] | 0 | 2 |"), 1)
        record_check.check(self.root, request, pinned)
        self.put(path, updated.replace("pending", "eligible"))
        with self.assertRaisesRegex(ValueError, "historical"):
            record_check.check(self.root, request, pinned)
        self.put(path, updated.replace("核对原件", "unknown"))
        self.inspect("E-LIFECYCLE")

    def test_orphan_assessment_and_duplicate_or_dangling_out_stop_build(self):
        self.home()
        card = self.card(42)
        target = self.connect(A, card)
        old = target.read_text()
        self.put(target, old.replace("OUT-0042", "OUT-0002"))
        self.inspect("E-LIFECYCLE")
        self.put(target, old)
        rel = target.with_name("项目成果.md")
        data = rel.read_text()
        self.put(rel, data + data.splitlines()[-1] + "\n")
        with self.assertRaises(ValueError):
            self.views()
        with self.assertRaises(ValueError):
            self.board()
        self.put(rel, data.replace("OUT-0042", "OUT-0043"))
        self.inspect("E-LIFECYCLE", "E-LINK")

    def test_joint_report_has_one_owner_and_uses_only_dated_packages(self):
        home = self.home()
        other = self.home(B, "RP-0002")
        card = self.card(42)
        self.connect(A, card)
        self.connect(B, card, verdict="pending")
        report = self.matter()
        homes = '["[[' + home[:-3] + ']]", "[[' + other[:-3] + ']]"]'
        text = report.read_text().replace("projects: []", "projects: " + homes)
        text = append(text, "Output use", row("OUT-0042", "Form_v1.pdf", "附表 A", "—"))
        self.put(report, text)
        self.inspect("E-LIFECYCLE")
        text = text.replace("附表 A | —", "附表 A | [[" + home[:-3] + "]]")
        self.put(report, append(text, "Submissions", row("2031-01-03", "Form_v2.pdf", "portal", "receipt B")))
        board = self.views()
        self.inspect()
        self.assertIn("Form_v2.pdf · 2031-01-03", board)
        uses = board.split("## 项目成果")[1].split("## 考核差距")[0]
        self.assertIn("Form_v1.pdf", uses)
        self.assertNotIn("Form_v2.pdf", uses)
        self.assertEqual(uses.count("附表 A"), 1)
        self.assertEqual(board.split("## 汇报记录")[1].count("专家组"), 2)
        self.assertEqual(list(self.root.rglob("Form_v1.pdf")), [report.parent / "版本稿/Form_v1.pdf"])

    def test_project_specific_proof_has_one_owner_and_never_enters_search(self):
        self.home()
        self.connect(A, self.card(42))
        base = A + "/04_项目成果/"
        proof = base + "证明材料/Proof.md"
        data = b"UniqueProofMarker"
        page = self.root / base / "项目成果.md"
        value = page.read_text().replace('materials: []', 'materials: ["' + proof + '"]', 1)
        self.put(page, value.replace('material_hashes: []', 'material_hashes: ["' + integrity.sha(data) + '"]'))
        self.put(proof, data)
        self.inspect()
        self.assertIn("No match", private_search.locate(self.root, "projects", ["UniqueProofMarker"]))
        with self.assertRaises(ValueError):
            reader.page_text(self.root, proof, "projects")
        source = A + "/内部资料/Raw.md"
        home = self.root / A / "项目主页.md"
        meta = home.read_text().replace('materials: []', 'materials: ["' + source + '"]', 1)
        self.put(home, meta.replace('material_hashes: []', 'material_hashes: ["' + integrity.sha(data) + '"]'))
        self.put(source, data)
        self.inspect("E-PROJFILE")
