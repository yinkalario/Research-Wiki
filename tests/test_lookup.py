"""Search production paths through a synthetic Vault. No network or private data."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import unicodedata

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SYSTEM))
from wikitools import retrieval as r  # noqa: E402


def example(count=12):
    rows = ["- [[Page %02d]] · shared" % i for i in range(count)]
    rows += ["- [[wiki/concepts/Page %02d]] — 双耳 sound" % i for i in range(count)]
    return "\n".join(rows) + "\n"


class Search(unittest.TestCase):
    def test_identifier_prefilter_keeps_exact_pattern_matches(self):
        texts = {str(i): prefix+"Ä"+gap+"x"+gap+"１２"+suffix
                 for i, (prefix, gap, suffix) in enumerate(
                     (a, b, c) for a in ("a", "", "字", "Ä") for b in
                     (" ", "_", ".", "‐", "‑", "–", "−", "-", "", "-_ .", "\n", "　")
                     for c in ("", "字", "z", "2"))}
        q = "Äx12"
        pattern = r.identifier_patterns(q, [q])["äx12"]
        expected = {k for k, v in texts.items() if pattern.search(unicodedata.normalize("NFKC", v).casefold())}
        actual = r.question_rank(texts, [q], q)[1]
        self.assertTrue(expected)
        self.assertEqual(set(actual), expected)

    def test_question_aliases_variants_and_ambiguity(self):
        doc = ("- [[New name]] · Older name · 双耳模型 · ABC‑Net\n"
               "- [[wiki/entities/New name]] — one English title\n"
               "- [[wiki/sources/Second]] — ABCNET\n"
               "- [[wiki/sources/Unrelated]] — ABCNETwork\n")
        for q in ("abc_net", "ABC NET", "abc-net", "ＡＢＣＮＥＴ", "ABC–Net"):
            hits = r.search(doc, r.question_terms(q), question=q, explain=True, limit=None)
            self.assertIn("New name", hits)
            self.assertIn("Second", hits)
            self.assertEqual(sum("abcnet" in line.split("identifiers: ")[1].split(", ")
                                 for line in hits.splitlines() if "identifiers: " in line), 2, hits)
        for q in ("双耳模型指哪个？", "OLDER name"):
            self.assertIn("New name", r.search(doc, r.question_terms(q), question=q))
        self.assertNotIn("Second", r.search(doc, ["abc_net"]))
        self.assertEqual(r.question_terms("声"), ["声"])

    def test_question_retains_literal_head_and_recovers_second_object(self):
        doc = example(15) + "- [[wiki/sources/Rare]] — XR-19\n"
        q = "shared sound XR19"
        terms = r.question_terms(q)
        original = r.rank(r.page_texts(doc), terms)
        new, _ = r.question_rank(r.page_texts(doc), terms, q)
        self.assertEqual(original[:7], new[:7])
        self.assertIn("wiki/sources/Rare", new[:10])
        self.assertEqual(set(original) | {"wiki/sources/Rare"}, set(new))
        run = lambda **kw: r.search(doc, terms, question=q, **kw).splitlines()[1:]
        self.assertEqual(run() + run(offset=10), run(limit=None))

    def test_rank_and_paging(self):
        doc = example()
        self.assertEqual(r.rank(r.page_texts(doc), ["双耳", "02"])[0], "wiki/concepts/Page 02")
        first = r.search(doc, ["shared"])
        self.assertIn("12 hits", first)
        self.assertIn("--offset 10", first)
        self.assertNotIn("Page 10", first)
        second = r.search(doc, ["shared"], offset=10)
        whole = r.search(doc, ["shared"], limit=None)
        self.assertEqual(first.splitlines()[1:] + second.splitlines()[1:], whole.splitlines()[1:])
        with self.assertRaises(ValueError):
            r.search(doc, [" "])
        for kwargs in (dict(limit=0), dict(offset=-1), dict(offset=12)):
            with self.assertRaises(ValueError):
                r.search(doc, ["shared"], **kwargs)

    def test_unicode_aliases_and_manual_fallback(self):
        doc = example() + "- [[wiki/concepts/Page 11]] — alias: cafe\u0301\n"
        self.assertIn("Page 11", r.search(doc, ["CAFÉ"]))
        self.assertIn("双耳", r.question_terms("Clinical data 和双耳声音？"))
        self.assertIn("Page 01", r.search(doc, r.question_terms("可以生成双耳吗？")))
        self.assertIn("full Catalog", r.search(doc, ["missing"]))
        self.assertRaises(ValueError, r.page_lines, doc + "- [[wiki/entities/Page 01]]")

    def test_stale_memory_rebuild_and_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            p = root / "wiki/sources/Sample.md"
            p.parent.mkdir(parents=True)
            p.write_text('---\ntitle: "Sample"\ntype: source\nsummary: "Updated"\n'
                         'aliases: ["MixedCase"]\ntags: []\nsources: []\nstatus: active\n'
                         'needs_review: false\ncreated: "2026-12-01"\nupdated: "2026-12-01"\n---\n'
                         '# Sample\nNo accidental hit from the body.\n', encoding="utf-8")
            (root / "students").mkdir()
            (root / "students/Private.md").write_text("private_marker", encoding="utf-8")
            (root / "_system").mkdir()
            idx = root / "_system/index.md"
            cmd = [sys.executable, "-B", str(SYSTEM / "lookup.py"), "--root", d, "search"]
            first = subprocess.run(cmd + ["mixedcase"], capture_output=True, encoding="utf-8")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn("Updated", first.stdout)
            self.assertIn("Stale", first.stderr)
            self.assertFalse(idx.exists())
            text, _ = r.current_index(root)
            self.assertNotIn("private_marker", text)
            self.assertNotIn("accidental", text)
            idx.write_text(text.replace("Updated", "Old"), encoding="utf-8")
            result = subprocess.run(cmd + ["--verify", "Updated"], capture_output=True, encoding="utf-8")
            self.assertIn("Updated", result.stdout)
            self.assertIn("Old", idx.read_text(encoding="utf-8"))
            try:
                (p.parent / "Escaped.md").symlink_to(root / "students/Private.md")
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                r.current_index(root)

    def test_dirty_subset_matches_force_verify_and_does_not_touch_index(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            folder = root / "wiki/sources"
            folder.mkdir(parents=True)
            (root / "_system").mkdir()
            index = root / "_system/index.md"
            page = ('---\ntitle: "{name}"\ntype: source\nsummary: "Initial"\naliases: []\n'
                    'tags: []\nsources: []\nstatus: active\nneeds_review: false\n'
                    'created: "2030-01-01"\nupdated: "2030-01-01"\n---\n# {name}\n')
            for name in ("One", "Two"):
                (folder / (name+".md")).write_text(page.format(name=name), encoding="utf-8")
            index.write_bytes(r.current_index(root)[0].encode())
            changed = folder / "One.md"
            for p, when in ((folder / "Two.md", 10), (index, 20)):
                os.utime(p, (when, when))
            before = index.read_bytes()
            for summary, count in (("Initial", 1), ("New summary", 2)):
                changed.write_text(page.format(name="One").replace("Initial", summary)+"new body", encoding="utf-8")
                os.utime(changed, (30, 30))
                with patch.object(r, "rendered", wraps=r.rendered) as rendered:
                    got = r.current_index(root)
                    self.assertEqual(rendered.call_count, count)
                    self.assertEqual(set(rendered.call_args_list[0].args[1]), {"wiki/sources/One.md"})
                self.assertEqual(got, r.current_index(root, verify=True))
                self.assertEqual(bool(got[1]), count == 2)
                self.assertEqual(index.read_bytes(), before)
                self.assertEqual(index.stat().st_mtime, 20)
            try:
                (root / "wiki/redirect").symlink_to(root / "_system", target_is_directory=True)
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                r.current_index(root)


if __name__ == "__main__":
    unittest.main()
