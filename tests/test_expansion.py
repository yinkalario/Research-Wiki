"""Literal file oracle independent of the metadata and ranking code."""
from pathlib import Path
import os
import json
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
sys.path.insert(0, str(SYSTEM))
from wikitools import readback, reader, retrieval  # noqa: E402


class Escalation(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        folder = self.root / "wiki/sources"
        folder.mkdir(parents=True)
        (self.root / "_system").mkdir()
        self.index = self.root / "_system/index.md"
        self.focus = folder / "Late.md"
        for n in range(13):
            name = "Late" if n == 12 else "Record%02d" % n
            (folder / (name + ".md")).write_text(
                '---\ntitle: "' + name + '"\ntype: source\nsummary: "'
                + ("Common variant" if n < 12 else "Common") +
                '"\naliases: ["Former%s"]\ntags: []\nsources: []\nstatus: active\n'
                'needs_review: false\ncreated: "2030-01-01"\nupdated: "2030-01-01"\n---\n'
                '# Entry\n## Setup\nCommon variant\n### Limit\n限制范围 %s\n## End\n' %
                (n, "rareonly" if n == 12 else n), encoding="utf-8")
        self.index.write_text(retrieval.current_index(self.root)[0], encoding="utf-8")

    def cli(self, *args):
        p = subprocess.run([sys.executable, "-B", str(SYSTEM / "lookup.py"), "--root", str(self.root),
                            "search", *args], capture_output=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout, p.stderr

    def test_single_early_hit_paging_body_and_scope(self):
        query = ("Common", "variant", "rareonly")
        first = self.cli(*query)[0]
        self.assertIn("Record00", first)
        self.assertNotIn("Late", first)
        self.assertIn("Late", self.cli(*query, "--offset", "10")[0])
        first = self.cli(*query, "--expand")[0]
        self.assertIn("Late.md · index 13", first)
        self.assertIn("section 16-17", self.cli("--expand", "rareonly")[0])
        self.assertIn("No match", self.cli("--expand", "no-such-term")[0])
        all_rows = self.cli("--expand", "限制范围", "--all")[0]
        oracle = {str(p.relative_to(self.root)): [i for i, t in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                                                if "限制范围" in t] for p in self.root.glob("wiki/**/*.md")}
        result = {p: [int(n) for n in lines.split(",")] for p, lines in re.findall(
            r"^(wiki/.+?\.md) · .*? · lines ([0-9,]+)$", all_rows, re.M)}
        self.assertEqual(oracle, result)
        self.assertEqual(self.cli("--catalog")[0] + self.cli("--summaries")[0],
                         self.index.read_text(encoding="utf-8"))

    def test_readback_past_ten_and_diversity(self):
        q = "Common variant"
        hits = json.loads(self.cli("--expand", "--question", q, "--all", "--paths-only")[0])
        self.assertEqual(len(hits), 13)
        receipt = dict(find=[dict(area="wiki", question=q, targets=[hits[-1]])])
        result = readback.verify(self.root, receipt)[0]
        self.assertEqual(result["expanded_positions"], [13])
        self.assertEqual(result["matched"], 1)
        texts = {str(i): "shared many terms" for i in range(15)}
        texts["rare"] = "rare"
        terms = ["shared", "many", "terms", "rare"]
        old = retrieval.rank(texts, terms)
        revised = retrieval.rank(texts, terms, rare_body=True)
        self.assertEqual(old[:7], revised[:7])
        self.assertEqual(revised[7], "rare")

    def test_long_question_finds_body_without_printing_fragments(self):
        with self.focus.open("a", encoding="utf-8") as out:
            out.write("\nCite rareonly in the withheld-paragraph.\n")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        query = ("--question", "Common variant rareonly sample")
        first = self.cli(*query)[0]
        self.assertIn("Late", first)
        self.assertNotIn("withheld-paragraph", first)
        self.assertIn("Visible body terms: common, variant, rareonly", self.cli(*query, "--explain")[0])
        whole = self.cli(*query, "--all")[0].splitlines()[1:]
        self.assertEqual(first.splitlines()[1:] + self.cli(*query, "--offset", "10")[0].splitlines()[1:], whole)
        self.assertEqual(13, len(set(re.findall(r"^\- \[\[(wiki/.+?)\]\]", "\n".join(whole), re.M))))
        self.assertIn("Late", self.cli("--question", "rareonly brandnewquery deepprobe exceptionalword")[0])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_hidden_text_does_not_supply_a_body_match(self):
        with self.focus.open("a", encoding="utf-8") as out:
            out.write("\n<!-- maskedword -->\n~~~\nsecretword\n~~~\n"
                      "Visible %% innercomment %% here\nstudents/Private invisiblepath\n"
                      "projects%252FPrivate decodedpath\npresentations／Private fullwidthpath\n"
                      "ｓｔｕｄｅｎｔｓ＆＃４７；Private foldedpath\n")
        query = "maskedword secretword innercomment invisiblepath decodedpath fullwidthpath foldedpath"
        out, err = self.cli("--question", query, "--explain")
        self.assertIn("0 hits", out)
        self.assertNotIn("Private", out + err)
        for code in ("/", "\\", "%2F", "／", "&#x2F;", "﹨", "%255C", "％２Ｆ"):
            self.assertIsNotNone(retrieval.CHECK_LOCATOR.search("students"+code+"A"))

    def test_dedicated_work_and_entity_among_incidental_mentions(self):
        text = self.focus.read_text(encoding="utf-8").replace("Common variant", "Observation")
        for p in self.focus.parent.glob("Record*.md"):
            p.write_text(p.read_text(encoding="utf-8").replace("Common variant", "Common variant XR19"),
                         encoding="utf-8")
        for name, kind in (("XR-19 (Example, 2030)", "source"), ("XR_19", "entity")):
            p = self.root / "wiki" / (kind+"s" if kind == "source" else "entities") / (name+".md")
            p.parent.mkdir(exist_ok=True)
            p.write_text(text.replace("Late", name).replace("type: source", "type: "+kind)
                         .replace("Former12", "Other "+name), encoding="utf-8")
        self.index.write_text(retrieval.current_index(self.root)[0], encoding="utf-8")
        out, _ = self.cli("--question", "common variant XR19 observations")
        self.assertIn("wiki/entities/XR_19", out)
        self.assertIn("wiki/sources/XR-19 (Example, 2030)", out)

    def test_complete_alias_survives_earlier_summary_hits_and_incidental_mentions(self):
        alias = "合成样本比较"
        target = "wiki/concepts/Synthetic Sample Comparison"
        names = ["wiki/concepts/Apollo%02d" % n for n in range(20)]
        names.append(target)
        rows, files = [], {}
        for i, name in enumerate(names):
            path = self.root/(name+".md")
            path.parent.mkdir(exist_ok=True)
            path.write_text("# "+path.stem+"\n"+(alias*2 if 2<=i<10 else "neutral"), encoding="utf-8")
            files[name+".md"] = path
            rows.append("- [["+path.stem+"]]" + (" · "+alias if name==target else ""))
            rows.append("- [["+name+"]] — "+(alias if i<2 else "neutral"))
        doc, terms = "\n".join(rows), retrieval.question_terms(alias)
        meta, _ = retrieval.question_rank(retrieval.page_texts(doc), terms, alias)
        self.assertEqual(meta.index(target), 2)
        out = retrieval.search(doc, terms, question=alias, files=files)
        self.assertIn(target, out)
        self.assertEqual(out.splitlines()[0], "3 hits · 1–3")

    def test_adjacent_comments_cannot_hide_evidence_or_supply_a_false_hit(self):
        for left, right in (("<!--", "-->"), ("%%", "%%")):
            lines = [left, "ignore", right+" "+left, "hiddenphrase", right+" actualquote",
                     "before "+left, "~~~", right+" finish", "visible again"]
            rows = dict(reader.evidence_lines(lines))
            text = "\n".join(rows.values())
            self.assertNotIn("hiddenphrase", text)
            self.assertIn("actualquote", rows[5])
            self.assertIn("finish", rows[8])
            self.assertIn("visible again", rows[9])
        with self.focus.open("a", encoding="utf-8") as out:
            out.write("\n<!--\nmasked\n--> <!--\nsecretitem\n--> trueafter\n_students/Private hiddenitem_\n")
        self.assertIn("0 hits", self.cli("--question", "secretitem hiddenitem noneknown otherunknown")[0])
        self.assertIn("Late", self.cli("--question", "trueafter anyother noneknown otherunknown")[0])

    def test_short_question_and_literal_terms_remain_index_only(self):
        files = retrieval.pages(self.root)
        doc = self.index.read_text(encoding="utf-8")
        with patch.object(Path, "read_text", side_effect=AssertionError("unnecessary body scan")):
            for question in (None, "common variant RareOnly", "common variant RareOnly RAREONLY"):
                words = retrieval.question_terms(question) if question else ["Common", "variant", "extra", "probe"]
                self.assertEqual(retrieval.search(doc, words, question=question),
                                 retrieval.search(doc, words, question=question, files=files))
        self.assertIn("Late", self.cli("--question", "Former12")[0])
        files.pop("wiki/sources/Late.md")
        words = ["common", "variant", "extra", "test"]
        with self.assertRaisesRegex(ValueError, "Inventory changed"):
            retrieval.search(doc, words, question=" ".join(words), files=files)

    def test_complete_title_and_alias_are_cheap_but_a_summary_phrase_is_not(self):
        title = "Folding Bench Task Collection"
        alias = "旧的折叠任务集合"
        key = "wiki/sources/"+title+" (Writer, 2030)"
        doc = ("- [["+key.split("/")[-1]+"]]\n- [["+key+"]] — conditions during outdoor recording"
               " · aliases: earlier; "+alias+" · updated 2030-05-01\n")
        files = {key+".md": self.focus}
        with patch.object(Path, "read_text", return_value="body text") as scan:
            for query in (alias+"？", title.lower(), key.split("/")[-1]):
                self.assertIn(key, retrieval.search(doc, retrieval.question_terms(query),
                                                    question=query, files=files))
            scan.assert_not_called()
            for query in ("conditions during outdoor recording", title+" observations", alias+"的环境"):
                retrieval.search(doc, retrieval.question_terms(query), question=query, files=files)
            self.assertEqual(3, scan.call_count)
            retrieval.search(doc, ["extra"]+retrieval.question_terms(alias), question=alias, files=files)
            self.assertEqual(4, scan.call_count)

    def test_preserved_timestamp_and_missing_index(self):
        old = self.index.read_bytes()
        self.focus.write_bytes(self.focus.read_bytes().replace(b'Former12', b'Former12", "NewAlias'))
        for p in self.root.glob("wiki/**/*.md"):
            os.utime(p, (5, 5))
        os.utime(self.index, (5, 5))
        for present in (True, False):
            if not present:
                self.index.unlink()  # disposable fixture
            out, err = self.cli("--expand", "NewAlias")
            self.assertIn("Stale", err)
            self.assertIn("Late.md · index 1", out)
            self.assertIn("Late", self.cli("--verify", "Former12")[0])
            self.assertEqual(self.index.exists(), present)
            if present:
                self.assertEqual(self.index.read_bytes(), old)
