"""Read-only literal matches and Markdown windows in synthetic areas."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_system"))
from wikitools.reader import body, extract, page_text  # noqa: E402

TEXT = """---
title: "标题"
## Not a heading
---
# Sample
## Part 1
| Data | Exception |
|---|---|
| [[raw/p.pdf#page=4]] | x < 0 |
### Detail
````py
## Ignore
```
## Still ignored
````
~~~
## In code
~~~
<!--
## In comment
-->
## Part 2 ##
### Detail
last line"""


class Reader(unittest.TestCase):
    def test_heading_context_and_duplicates(self):
        outline = extract(TEXT, outline=True)
        self.assertEqual(outline, "5 # Sample\n6 ## Part 1\n10 ### Detail\n22 ## Part 2\n23 ### Detail\n")
        first = extract(TEXT, heading="part 1")
        self.assertEqual(first.split("\n", 1)[1], "".join(TEXT.splitlines(True)[5:21]))
        self.assertIn("[[raw/p.pdf#page=4]]", first)
        self.assertIn("### Detail", first)
        self.assertNotIn("## Part 2", first)
        for title in ("Detail", "Ignore", "absent"):
            with self.assertRaises(ValueError):
                extract(TEXT, heading=title)
        self.assertTrue(extract(TEXT, heading="part 2").endswith("last line"))
        self.assertEqual(extract(TEXT, all_text=True), TEXT)

    def test_ranges_are_explicit(self):
        self.assertTrue(extract(TEXT, line="7-8", context=1).startswith("Lines 6–9 of 24"))
        self.assertIn("#page=4", extract(TEXT, line="7-8", context=1))
        for invalid in ("0", "25", "9-1", "-1", "1-2-3", "1x"):
            with self.assertRaises(ValueError):
                extract(TEXT, line=invalid)
        self.assertEqual(extract(TEXT, line="24", context=0).split("\n", 1)[1], "last line")

    def test_body_and_area_boundaries(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in ("wiki/concepts/甲.md", "wiki/concepts/乙.md", "students/Example/Notes/Private.md",
                        "students/Example/Materials/论文/S.md", "presentations/Inbox/P.md"):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("研究\nSame saME\nnoise\n\n数据\n", encoding="utf-8")
            out = body(root, ["研究", "数据", "same"], limit=None)
            self.assertEqual(out.count(":1,2,5"), 2)
            self.assertIn("6 matching lines", out)
            self.assertNotIn("Private", out)
            self.assertIn("next --offset 1", body(root, ["研究"], limit=1))
            self.assertIn("  研…", body(root, ["研究"], preview=1))
            self.assertIn("No literal hit", body(root, ["missing"]))
            self.assertIn("研究", page_text(root, "students/Example/Notes/Private.md", "students"))
            for path, area in [("students/Example/Notes/Private.md", "wiki"), ("students/../wiki/x.md", "students"),
                               ("students/Example/Materials/论文/S.md", "students"), ("presentations/Inbox/P.md", "presentations"),
                               ("/wiki/Bad.md", "wiki"), ("wiki/.test.md", "wiki")]:
                with self.assertRaises(ValueError):
                    page_text(root, path, area)


if __name__ == "__main__":
    unittest.main()
