#!/usr/bin/env python3
"""Offline, read-only answer-level proxy for consolidation.

For each question in answers.json the script reads the named page (working tree, or a git
revision with --rev) and checks three things:

- kept:  every listed fact is still somewhere on the page (nothing lost);
- lead:  for 'lead' questions, every fact appears before the first Mechanism, Relationships
         or Evidence heading, the part a skimming reader actually reads;
- clean: none of the listed stale statements is still on the page.

It checks substrings, so it cannot tell whether a sentence kept its meaning; that review stays
manual. Run from the Vault root:

    python3 _system/evals/answers_eval.py [--rev HEAD] [--batch N] [--verbose]
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAD_END = re.compile(r"^## (Mechanism or structure|Relationships|Evidence and disagreement)\s*$", re.M)


def nfc(s):
    return unicodedata.normalize("NFC", s)


def read_page(root, page, rev):
    if rev:
        r = subprocess.run(["git", "-C", str(root), "show", f"{rev}:{page}"],
                           capture_output=True, text=True)
        return nfc(r.stdout) if r.returncode == 0 else None
    p = root / page
    return nfc(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--rev", default="", help="git revision to score instead of the working tree")
    ap.add_argument("--batch", help="only questions of this batch (for example 2 or 2s)")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    qs = json.loads((root / "_system/evals/answers.json").read_text(encoding="utf-8"))["questions"]
    if a.batch is not None:
        qs = [q for q in qs if str(q.get("batch")) == a.batch]
    tot = {"kept": 0, "lead": 0, "lead_n": 0, "clean": 0}
    for q in qs:
        text = read_page(root, q["page"], a.rev)
        if text is None:
            print(f"{q['id']}: page missing: {q['page']}")
            tot["lead_n"] += bool(q.get("lead"))
            continue
        m = LEAD_END.search(text)
        lead_text = text[:m.start()] if m else text
        facts = [nfc(f) for f in q["facts"]]
        lost = [f for f in facts if f not in text]
        late = [f for f in facts if f not in lead_text] if q.get("lead") else []
        stale = [s for s in q.get("stale", []) if nfc(s) in text]
        tot["kept"] += not lost
        tot["clean"] += not stale
        if q.get("lead"):
            tot["lead_n"] += 1
            tot["lead"] += not late
        if a.verbose or lost or late or stale:
            flags = []
            if lost: flags.append("lost " + ", ".join(lost))
            if late: flags.append("not in lead " + ", ".join(late))
            if stale: flags.append("stale " + " | ".join(stale))
            print(f"{q['id']}: {'; '.join(flags) or 'ok'}")
    n = len(qs)
    print(f"{a.rev or 'working tree'}: n={n}  kept={tot['kept']}/{n}  "
          f"lead={tot['lead']}/{tot['lead_n']}  clean={tot['clean']}/{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
