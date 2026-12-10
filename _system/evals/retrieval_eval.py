#!/usr/bin/env python3
"""Offline, read-only proxy for index-first retrieval.

For each question in retrieval.json, every page's index text (all index lines whose first
link is that page) is scored by how many of the question's search terms it contains
(case-insensitive substring). Ties break on total occurrences, then on path. The script
reports hit@5, recall@10 and MRR per split, plus the bytes an agent reads in the first pass.

It measures how findable pages are from the index alone. It does not replace reading the
pages, and it is not an evaluation of answer quality. Run from the Vault root:

    python3 _system/evals/retrieval_eval.py [--split dev|holdout|all] [--verbose]
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"^- \[\[([^\]|#]+)")


def nfc(s):
    return unicodedata.normalize("NFC", s)


def page_texts(index_text):
    """Join every index line to the page its first link names.

    Catalog links may use the page basename (`[[Title]]`); they are resolved to the full
    path that the Summaries line of the same page uses.
    """
    rows = []
    for line in index_text.splitlines():
        m = LINK.match(line)
        if m:
            rel = nfc(m.group(1).strip())
            rows.append((rel[:-3] if rel.endswith(".md") else rel, nfc(line).lower()))
    full = {rel.rsplit("/", 1)[-1]: rel for rel, _ in rows if "/" in rel}
    texts = {}
    for rel, line in rows:
        rel = full.get(rel, rel)
        texts[rel] = texts.get(rel, "") + "\n" + line
    return texts


def first_pass_bytes(index_text):
    """Bytes of the compact catalog when the index has one, else the whole file."""
    m = re.search(r"^## Catalog\n(.*?)(?=^## |\Z)", index_text, re.M | re.S)
    return len((m.group(1) if m else index_text).encode("utf-8"))


def rank(texts, terms):
    terms = [nfc(t).lower() for t in terms]
    scored = []
    for rel, text in texts.items():
        hits = [t for t in terms if t in text]
        if hits:
            scored.append((-len(hits), -sum(text.count(t) for t in hits), rel))
    return [rel for _, _, rel in sorted(scored)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--split", default="all", choices=["dev", "holdout", "all"])
    ap.add_argument("--verbose", "-v", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)
    index_text = (root / "_system/index.md").read_text(encoding="utf-8")
    questions = json.loads((root / "_system/evals/retrieval.json").read_text(encoding="utf-8"))["questions"]
    texts = page_texts(index_text)

    missing = sorted({e for q in questions for e in q["expect"] if nfc(e) not in texts})
    if missing:
        print("Expected pages absent from the index:", *missing, sep="\n  ")

    splits = ["dev", "holdout"] if args.split == "all" else [args.split]
    for split in splits:
        qs = [q for q in questions if q["split"] == split]
        hit5 = rec10 = mrr = 0.0
        for q in qs:
            ranked = rank(texts, q["terms"])
            expect = [nfc(e) for e in q["expect"]]
            pos = [ranked.index(e) + 1 for e in expect if e in ranked]
            first = min(pos) if pos else None
            hit5 += bool(first and first <= 5)
            rec10 += sum(p <= 10 for p in pos) / len(expect)
            mrr += 1.0 / first if first else 0.0
            if args.verbose:
                print("%s rank=%s  %s" % (q["id"], first, q["q"]))
        n = len(qs) or 1
        print("%-8s n=%d  hit@5=%.2f  recall@10=%.2f  MRR=%.2f" % (split, len(qs), hit5 / n, rec10 / n, mrr / n))
    print("index bytes: total=%d  first-pass=%d" % (len(index_text.encode("utf-8")), first_pass_bytes(index_text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
