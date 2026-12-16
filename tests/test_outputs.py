"""Synthetic private output records only. Never populate the working Vault."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT / "_system"
sys.path.insert(0, str(SYSTEM))

import build
from lint import Lint
import verify
from wikitools import brief, index, outputs, private_search, reader, readback, retrieval
from wikitools.integrity import sha


class OutputFixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.put("wiki/Home.md", "# Home\n")
        self.put("_system/manifest.json", '{"version":2,"sources":{},"external_sources":{},"zotero_items":{}}')
        (self.root / "outputs").mkdir()

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def board(self):
        [(path, text)] = list(build.generated(self.root, "outputs"))
        self.assertEqual(path, outputs.BOARD)
        self.put(path, text)
        return text

    def lint(self, *expected):
        check = Lint(self.root)
        check.run()
        issues = [(code, reason) for _, code, path, reason in check.findings
                  if path.startswith("outputs/") or code.startswith("E-OUT") or code == "E-PRIVATE"]
        self.assertEqual({code for code, _ in issues}, set(expected), issues)
        return check

    def card(self, number, kind="paper", *, events=None, files=None, refs="", relations="", **updates):
        key = "OUT-%04d" % number
        name = "outputs/%s/%s-Example.md" % (outputs.KINDS[kind], key)
        files = files or {}
        events = events or [["2030-01-01", "tracking", "prototype", "decision", "Group meeting decision 2"]]
        fm = dict(type="research_output", id=key, kind=kind, title="Fixture %s" % number,
                  stage=events[-1][1], as_of="2031-04-01", aliases=[], participants=["Lin · developer"],
                  identifiers=[], share="none", materials=list(files), material_hashes=list(files.values()),
                  missing_materials=[])
        fm.update(updates)
        metadata = "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in fm.items())
        self.put(name, "---\n" + metadata + "\n---\n\n# " + fm["title"] +
                 "\n\n## Contribution\n\nA portable acoustic calibration fixture.\n\n## Events\n\n"
                 "| Date | Event | Version | Source | Evidence |\n|---|---|---|---|---|\n" +
                 "".join("| " + " | ".join(row) + " |\n" for row in events) +
                 "\n## References\n\n" + refs + "\n\n## Relations\n\n| Relation | Target | Basis |\n|---|---|---|\n"
                 + relations)
        return name


class Registration(OutputFixture):
    def test_empty_and_all_categories(self):
        self.put("wiki/sources/Reading.md", "Reading alone")
        self.put("outputs/Inbox/idea.md", "Do not make this an output")
        clean = self.board()
        self.assertIn("已登记 0 项", clean)
        self.assertNotIn("Reading alone", clean)
        self.assertIn("OUT-0001", clean)
        for i, kind in enumerate(outputs.KINDS, 1):
            self.card(i, kind)
        board = self.board()
        self.assertIn("已登记 6 项", board)
        self.assertIn("OUT-0007", board)
        self.assertEqual(board, self.board())
        self.assertEqual(6, len(self.lint().outputs.cards))

    def test_independent_material_and_receipt(self):
        name = "outputs/软件与系统/OUT-0011-Example.md"
        material = name[:-3] + "/Materials/v2.zip"
        data = b"synthetic package 2"
        files = {material: sha(data)}
        rows = [["2030-04-02", "released", "v2", "file", "[[" + material + "]]"]]
        expected = dict(id="OUT-0011", kind="software", title="Wave Bench", stage="released",
                        participants=["Lin · developer"], identifiers=[], as_of="2031-04-01", events=rows)
        spec = dict(page=name, materials=files, output=expected)
        receipt = verify.prepare(self.root, dict(records=[spec], find=[
            dict(area="outputs", question="Wave Bench", targets=[name])]))
        original = self.put(material, data)
        self.card(11, "software", title="Wave Bench", files=files, events=rows)
        self.board()
        self.lint()
        self.assertEqual(verify.verify(self.root, receipt)["records"][0]["originals"], 1)
        original.write_bytes(b"different")
        self.lint("E-OUTFILE")
        with self.assertRaises(ValueError):
            verify.verify(self.root, receipt)

    def test_bad_identity_or_stage_cannot_generate(self):
        self.card(1, "dataset", id="OUT-0002")
        self.card(3, stage="published")
        self.lint("E-OUTPUT")
        with self.assertRaises(ValueError):
            self.board()

    def test_full_read_and_search_never_open_materials_or_inbox(self):
        card = self.card(1)
        for path in ("outputs/Inbox/unfiled.md", card[:-3] + "/Materials/private.md",
                     "outputs/论文/other.md", "outputs/论文/notes/OUT-0002-Hidden.md"):
            self.put(path, "HiddenValue")
            with self.assertRaises(ValueError):
                reader.page_text(self.root, path, "outputs")
        self.assertIn("0 hits", private_search.locate(self.root, "outputs", ["HiddenValue"]))
        self.lint("E-OUTFILE", "E-OUTPUT")


class Identity(OutputFixture):
    def test_titles_resubmission_and_years(self):
        original = "Different Array"
        first = [["2028", "preprint", "v1", "owner", "Author confirmed public preprint"]]
        paper = self.card(4, title=original, events=first)
        rows = first + [
            ["2028-06-07", "submitted", "A/28/16", "owner", "Portal confirmation 16"],
            ["2028-08-21", "rejected", "A/28/16", "owner", "Decision 16"],
            ["2028-12-18", "submitted", "B/28/25", "owner", "Portal confirmation 25"],
            ["2029-04", "accepted", "revision", "owner", "Acceptance letter 25"],
            ["2030-01", "published", "online", "owner", "Online issue"],
            ["2031-02", "published", "print", "owner", "Print issue"]]
        intent = dict(id="OUT-0004", kind="paper", stage="published", title="Variable Array",
                      as_of="2031-04-01", events=rows, participants=["Lin · developer"],
                      identifiers=["submission:A/28/16", "submission:B/28/25", "doi:10.1234/fixture"])
        plan = dict(records=[dict(page=paper, materials={}, output=intent)],
                    find=[dict(area="outputs", question=original, targets=[paper])])
        receipt = verify.prepare(self.root, plan)
        self.card(4, title=intent["title"], identifiers=intent["identifiers"], events=rows)
        self.board()
        with self.assertRaisesRegex(ValueError, "former title"):
            verify.verify(self.root, receipt)
        self.card(4, title=intent["title"], identifiers=intent["identifiers"], events=rows, aliases=[original])
        board = self.board()
        self.lint()
        self.assertTrue(verify.verify(self.root, receipt)["find"])
        self.assertIn("| 2028 | 2 | 0 | 0 |", board)
        self.assertIn("| 2029 | 0 | 1 | 0 |", board)
        self.assertIn("| 2030 | 0 | 0 | 1 |", board)
        self.assertNotIn("| 2031 |", board)
        self.assertIn("已登记 1 项", board)

    def test_volume_is_not_article_identity_or_automatic_merge(self):
        context = ["volume-doi:10.1234/volume"]
        a = self.card(1, identifiers=context + ["doi:10.1234/AA"])
        self.card(2, identifiers=context + ["doi:10.1234/BB"])
        self.lint()
        self.card(2, identifiers=["doi:https://doi.org/10.1234/aa"])
        self.assertEqual(len(self.lint("W-OUTPUT").outputs.cards), 2)
        self.card(2, title="Fixture-1")
        self.lint("W-OUTPUT")
        self.card(2, title="Fixture-1",
                  relations="| extends | [[%s]] | Independent journal study |\n" % a[:-3])
        self.lint()

    def test_award_cites_two_papers_without_inheriting_roles(self):
        papers = [self.card(i, participants=["Rin · 通讯作者"]) for i in (4, 5)]
        links = "".join("| based-on | [[%s]] | Award notice item %d |\n" % (p[:-3], i)
                        for i, p in enumerate(papers))
        award = self.card(9, "award", relations=links, participants=["Lab X · 名单列名团队"],
                          identifiers=["award:Award/2030/Track X/Lab X"],
                          events=[["2030", "awarded", "notice", "owner", "List, team entry 1"]])
        self.lint()
        board = self.board()
        self.assertEqual(board.count("基于本项"), 2)
        self.assertEqual(board.count("| 获奖 | 已获奖 |"), 1)
        self.assertNotIn("Rin", next(line for line in board.splitlines() if "| 获奖 | 已获奖" in line))
        hits = private_search.locate(self.root, "outputs", ["OUT-0009"], links=True)
        self.assertIn(award, hits)
        self.assertEqual(hits.count("linked · "), 2)
        self.card(9, "award", relations=links + "| uses | [[outputs/数据集/OUT-0022-Missing]] | Method |\n")
        self.lint("E-OUTPUT", "E-OUTFILE")

    def test_preserve_student_evidence_and_knowledge_route(self):
        path = "students/2028_S/Materials/论文/2030-01-01_Submission.pdf"
        data = b"registered file"
        self.put(path, data)
        self.put("students/2028_S/S.md", "---\ntype: student\n---\n# S")
        self.put("students/2028_S/Notes/First.md",
                 '---\ntype: student_note\nstudent: "[[students/2028_S/S]]"\nmaterials: ["' +
                 path + '"]\nmaterial_hashes: ["' + sha(data) + '"]\nmissing_materials: []\n---\n'
                 '## Decisions\nSubmission receipt. [[' + path + ']]\n')
        self.put("wiki/sources/Method.md", "# Method\n\n## Evidence\n")
        refs = "[[students/2028_S/Notes/First#Decisions]] and [[wiki/sources/Method#Evidence]]"
        events = [["2030", "submitted", "R1", "file", "[[" + path + "]]"],
                  ["unknown", "accepted", "R1", "pending", "Need decision"]]
        self.card(1, events=events, stage="submitted", refs=refs)
        self.assertEqual(self.lint().outputs.materials, {})
        self.assertIn("| 2030 | 1 | 0 | 0 |", self.board())
        duplicate = "outputs/论文/OUT-0002-Example/Materials/copy.pdf"
        self.put(duplicate, data)
        self.card(2, files={duplicate: sha(data)}, refs="[[" + duplicate + "]]")
        self.lint("E-OUTFILE")

    def test_software_and_dataset_reverse_link(self):
        dataset = self.card(1, "dataset")
        code = self.card(2, "software", relations="| uses | [[%s]] | Training set |\n" % dataset[:-3])
        self.assertIn("使用本项", self.board())
        results = private_search.locate(self.root, "outputs", ["OUT-0001"], links=True)
        self.assertIn("linked · " + code, results)
        self.assertTrue(results.splitlines()[1].startswith(dataset))
        self.lint()


class Boundaries(OutputFixture):
    def test_same_bytes_different_registered_paths(self):
        folder = "projects/2030_Example"
        paths = [folder + "/内部资料/" + label + ".pdf" for label in ("Draft", "Adopted")]
        for path in paths:
            self.put(path, b"same content")
        self.put(folder + "/Example.md", "---\ntype: project\ntitle: Example\nstatus: active\n"
                 "materials: %s\nmaterial_hashes: %s\n---\n# Example\n" %
                 (json.dumps(paths, ensure_ascii=False), json.dumps([sha(b"same content")] * 2)))
        self.card(1, "other", events=[["2030", "delivered", "v1", "file", "[[" + paths[0] + "]]"]],
                  refs="[[" + paths[1] + "]]")
        for full in (False, True):
            check = Lint(self.root, check_hash=full)
            check.run()
            self.assertFalse([f for f in check.findings if f[2].startswith(("outputs/", "projects/"))])

    def test_number_old_title_role_and_category(self):
        name = self.card(31, "dataset", title="New Catalogue", aliases=["Original Almanac"],
                         participants=["Sample Team · 数据整理"])
        self.board()
        for query in ("OUT-0031", "Original Almanac", "数据整理", "数据集"):
            hits, _ = readback.locate(self.root, "outputs", query, False)
            self.assertEqual(hits, [name])
            self.assertIn(name, brief.locate(self.root, ["output"], [query]))
        self.assertNotIn("Original Almanac", retrieval.current_index(self.root)[0])
        self.assertNotIn(name, reader.body(self.root, ["Almanac", "OUT-0031"]))
        self.assertNotIn("Original Almanac", brief.locate(self.root, ["query"], ["Almanac"]))
        with self.assertRaises(ValueError):
            reader.page_text(self.root, name, "wiki")
        with self.assertRaises(ValueError):
            reader.page_text(self.root, name.replace("outputs/", "outputs/../outputs/"), "outputs")
        escape = self.root/"outputs/论文/OUT-0031-Escape.md"
        escape.parent.mkdir()
        escape.symlink_to(self.root/"wiki/Home.md")
        with self.assertRaises(ValueError):
            reader.page_text(self.root, "outputs/论文/OUT-0031-Escape.md", "outputs")

    def test_public_references_and_metadata(self):
        name = self.card(41)
        self.board()
        variants = ["[[" + name[:-3] + "]]", "[hidden](../outputs%252Fprivate)",
                    "<obsidian://open?file=outputs%2Fprivate>", "OUT-0041", "outputs&#47;secret"]
        for text in variants:
            with self.subTest(text=text):
                self.put("wiki/Home.md", "# Home\n" + text)
                self.lint("E-PRIVATE")
                self.assertTrue(index.private_locator(text))
        self.put("wiki/Home.md", "# Home\n")
        self.put("wiki/sources/Leak.md", "---\ntype: source\naliases: [OUT-0041]\n---\n# A\n")
        with self.assertRaisesRegex(ValueError, "Private locator"):
            list(build.generated(self.root, "index"))
        self.assertFalse(index.private_locator("https://example.org/outputs/sample"))

    def test_unregistered_or_redirected_file_is_not_evidence(self):
        path = "outputs/数据集/OUT-0021-Example/Materials/v1.data"
        data = b"private"
        source = self.put("outputs/Inbox/v1.data", data)
        folder = (self.root / path).parent
        folder.mkdir(parents=True)
        (self.root / path).symlink_to(source)
        self.card(21, "dataset", refs="[[" + path + "]]", files={path: sha(data)})
        self.lint("E-OUTPUT", "E-OUTFILE")
        with self.assertRaises(ValueError):
            self.board()

    def test_private_git_allowlist(self):
        self.put(".gitignore", (ROOT / ".gitignore").read_bytes())
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        card = self.card(3)
        originals = [card[:-3] + "/Materials/test." + ext for ext in ("md", "pdf", "zip")]
        hidden = originals + ["outputs/Inbox/OUT-0008-Hidden.md", "outputs/Inbox/drop.pdf",
                              "outputs/论文/private.txt", "outputs/论文/OUT-0003-Example/Materials/OUT-0040-test.md"]
        names = hidden + [card, outputs.BOARD, "outputs/其他成果/.gitkeep"]
        result = subprocess.run(["git", "-c", "core.quotepath=false", "check-ignore", "--stdin"],
                                cwd=self.root, input="\n".join(names) + "\n", text=True, check=True, capture_output=True)
        self.assertEqual(set(result.stdout.splitlines()), set(hidden))
