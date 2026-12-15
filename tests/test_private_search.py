"""One private scope per lookup and no access to uncompiled material."""
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest

SYSTEM = Path(__file__).resolve().parents[1] / "_system"
sys.path.insert(0, str(SYSTEM))
from wikitools import reader, retrieval  # noqa: E402
from wikitools.index import private_locator  # noqa: E402
from wikitools.private_search import locate  # noqa: E402


class Scope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "_system").mkdir()
        self.write("wiki/sources/Alpha.md", '---\ntitle: "Alpha"\ntype: source\nsummary: "Shared"\n'
                   'aliases: []\ntags: []\nsources: []\nstatus: active\nneeds_review: false\n'
                   'created: "2030-01-01"\nupdated: "2030-01-01"\n---\n# Alpha\n'
                   'Example [[students/2020_A/Materials/PrivateTitle.md]]')
        self.write("students/2020_A/Notes/One.md", "Shared\nFormer_title\nlead [[students/2022_B/B]]")
        self.write("students/2022_B/B.md", "Next lead\n[[students/2020_A/Notes/One]]")
        self.write("students/2022_B/Notes/Other.md", "Shared but unrelated\n[[projects/C/Hidden]]")
        self.write("projects/C/Hidden.md", "Shared\n2022 submission")
        self.write("presentations/D/Hidden.md", "Shared\n2023 delivered")
        for name in ("students/2020_A/Materials/PrivateTitle.md", "students/2022_B/Inbox/A.md",
                     "projects/C/官方资料/Old.md", "presentations/D/版本稿/Draft.md"):
            self.write(name, "Shared\nRestrictedOnly")

    def write(self, path, text):
        place = self.root / path
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(text, encoding="utf-8")

    def test_local_links_same_name_and_raw_are_separate(self):
        res = locate(self.root, "students", ["former-title"], links=True)
        self.assertIn("One.md · 2", res)
        self.assertIn("linked · students/2022_B/B.md", res)
        self.assertNotIn("Other.md", res)
        for area, n in (("students", 2), ("projects", 1), ("presentations", 1)):
            out = locate(self.root, area, ["Shared"], links=True)
            self.assertTrue(out.startswith("%d hits" % n), out)
            for other in set(reader.ZONES) - {area}:
                self.assertNotIn(other + "/", out)
            self.assertIn("0 hits", locate(self.root, area, ["RestrictedOnly"]))
        self.assertRaises(ValueError, locate, self.root, "wiki", ["Shared"])
        raw = subprocess.run([sys.executable, "-B", str(SYSTEM/"lookup.py"), "--root", str(self.root),
                              "records", "Shared"], capture_output=True)
        self.assertEqual((raw.returncode, raw.stdout), (2, b""))

    def test_last_paper_from_generated_table_cell(self):
        files = ["students/2020_A/Notes/Paper%02d" % n for n in range(1, 31)]
        for name in files:
            self.write(name + ".md", "Record")
        self.write("students/2020_A/A.md", "RecentHome\n" + "\n".join(
            "| [[%s\\|Paper]] |" % name for name in files))
        rows = locate(self.root, "students", ["RecentHome"], links=True)
        self.assertEqual(rows.count("linked · "), 30)
        self.assertIn(files[-1]+".md", rows)

    def test_redirection_and_metadata_contamination(self):
        preview = reader.body(self.root, ["Example"], preview=200)
        self.assertNotIn("PrivateTitle", preview)
        self.assertIn("withheld", preview)
        index, _ = retrieval.current_index(self.root)
        self.assertNotIn("PrivateTitle", index)
        self.write("_system/index.md", index.replace("Shared", "projects%2FC%2FHidden"))
        clean, warning = retrieval.current_index(self.root)
        self.assertEqual(clean, index)
        self.assertTrue(warning)
        page = self.root / "wiki/sources/Alpha.md"
        page.write_bytes(page.read_bytes().replace(b"Shared", b"students/2020_A/Notes/One"))
        self.assertRaisesRegex(ValueError, "Private locator", retrieval.current_index, self.root, True)
        try:
            (self.root/"students/2022_B/Alias").symlink_to(self.root/"projects")
        except (NotImplementedError, OSError):
            return
        self.assertRaises(ValueError, locate, self.root, "students", ["Shared"])

    def test_encoded_private_targets_and_no_machine_paths_on_errors(self):
        for token in ("students%252F", "projects&#47;", "presentations%26sol%3B",
                      "ＳＴＵＤＥＮＴＳ／", "Students\\", "students%EF%BC%8F"):
            self.assertTrue(private_locator("Example [["+token+"Local/Notes/Unknown]]"), token)
        self.assertFalse(private_locator("Research projects and students in class"))
        for prefix, tail in (("_", "_"), ("__", "__"), ("**", "**")):
            self.assertTrue(private_locator(prefix+"students/Imaginary/Dummy.md"+tail))
            self.assertTrue(private_locator(prefix+"projects"+tail+"%2FLocal"))
        self.assertFalse(private_locator("postgraduates and nonstudents/teachers"))
        self.assertFalse(private_locator("[Topic](https://example.org/projects/asr)"))
        self.assertTrue(private_locator("https://example.org/projects/asr [[projects/Local/Private]]"))
        self.assertTrue(private_locator("https://example.org/?dest=students/Local/Notes/Hidden"))
        missing = self.root/"DoNotDisclose"
        for app, root, args in (
                ("lookup", self.root, ["read","wiki/DoNotDisclose.md"]),
                ("lookup", self.root, ["read","students/DoNotDisclose.md","--area","students"]),
                ("lookup", self.root, ["records","--area","students","NoRecord", "--offset","-1"]),
                ("verify", self.root, ["check",str(missing),"--pin","0"*64]),
                ("build", missing, ["--check"]), ("lint", missing, ["--strict"])):
            result = subprocess.run([sys.executable, "-B", str(SYSTEM/(app+".py")), "--root", str(root), *args],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(result.stderr)
            for name in ("DoNotDisclose",str(self.root),"Traceback","PrivateTitle","RestrictedOnly"):
                self.assertNotIn(name, result.stderr+result.stdout)

    def test_private_query_path_is_not_repeated_in_diagnostics(self):
        result = subprocess.run([sys.executable,"-B",str(SYSTEM/"lookup.py"),"--root",str(self.root),
                                 "search","--question","students%2FA%2FDoNotDisclose"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode,0)
        self.assertNotIn("DoNotDisclose",result.stderr+result.stdout)
        for term in ("students/Imaginary/Materials/DoNotDisclose.md", "__projects%2FX%2FDoNotDisclose__"):
            result = subprocess.run([sys.executable, "-B", str(SYSTEM/"lookup.py"), "--root", str(self.root),
                                     "search", term, "--question", "ordinary open topic query", "--explain"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertNotIn("DoNotDisclose", result.stdout+result.stderr)
