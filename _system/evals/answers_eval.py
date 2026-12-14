#!/usr/bin/env python3
"""Check page-level facts, lead placement and stale statements. Offline, read-only.

By default use the working tree. --rev reads committed text for the current
questions. --strict fails on missing, lost, late or stale facts. Compare a
saved --json result via --baseline, or the same questions via --compare-root.
Literal checks do not replace manual review of meaning and sources.
"""
import re
import subprocess
import sys

sys.dont_write_bytecode = True
import score  # noqa: E402
from wikitools.retrieval import nfc, pages  # noqa: E402

LEAD_END = re.compile(r"^## (Mechanism or structure|Relationships|Evidence and disagreement)\s*$", re.M)


def revision(root, rev):
    if not rev or rev.startswith("-"):
        raise ValueError("invalid git revision")
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", rev+"^{commit}"],
                       capture_output=True, text=True)
    if r.returncode or not re.fullmatch(r"[0-9a-f]{40,64}", r.stdout.strip()):
        raise ValueError("unknown git revision")
    return r.stdout.strip()


def evaluate(root, questions, rev=None):
    files = None if rev else pages(root)
    cache, rows = {}, {}
    for q in questions:
        page = score.page_path(nfc(q["page"]))
        if not page.endswith(".md") or not score.strings(q["facts"]) or not score.strings(q.get("stale", []), True):
            raise ValueError("bad page, facts or stale list for " + q["id"])
        if page not in cache:
            if rev:
                r = subprocess.run(["git", "-C", str(root), "show", rev+":"+page],
                                   capture_output=True, encoding="utf-8")
                cache[page] = nfc(r.stdout) if not r.returncode else None
            else:
                cache[page] = nfc(files[page].read_text(encoding="utf-8")) if page in files else None
        text = cache[page]
        body = text or ""
        match = LEAD_END.search(body)
        lead = body[:match.start()] if match else body
        rows[q["id"]] = dict(digest=score.digest(q), missing=text is None, lead=bool(q.get("lead")),
                             lost=[x for x in q["facts"] if nfc(x) not in body],
                             late=[x for x in q["facts"] if q.get("lead") and nfc(x) not in lead],
                             stale=[x for x in q.get("stale", []) if nfc(x) in body])
    return rows


def metrics(rows):
    present = [r for r in rows.values() if not r["missing"]]
    return dict(n=len(rows), kept=sum(not r["lost"] for r in present),
                clean=sum(not r["stale"] for r in present),
                lead_n=sum(r["lead"] for r in rows.values()),
                lead=sum(r["lead"] and not r["late"] for r in present))


def issues(row):
    return (["missing page"] if row["missing"] else []) + [
        name + " " + value for name in ("lost", "late", "stale") for value in row[name]]


def main():
    cli = score.arguments(__doc__.splitlines()[0])
    cli.add_argument("--rev", help="read pages from this commit instead of the working tree")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--batch", action="append", help="only this batch (repeatable)")
    group.add_argument("--exclude-batch", action="append", help="omit this batch (repeatable)")
    opt = cli.parse_args()
    root = opt.root.resolve()
    questions = score.load(opt.cases or root / "_system/evals/answers.json")["questions"]
    qs = [q for q in questions if (not opt.batch or str(q.get("batch")) in opt.batch)
          and str(q.get("batch")) not in (opt.exclude_batch or [])]
    # The same local ID can occur in several independent batches.
    qs = [dict(q, id=str(q.get("batch", ""))+"/"+q["id"]) for q in qs]
    score.validate(qs)
    prior = score.baseline(opt, qs, evaluate)
    rows = evaluate(root, qs, revision(root, opt.rev) if opt.rev else None)
    report = dict(metrics=metrics(rows), results=rows, failures=[] if rows else ["no selected questions"])
    if prior is not None:
        report.update(baseline_metrics=metrics(prior), changes={})
    for key, row in rows.items():
        failures = issues(row)
        if failures:
            report["failures"].append(key)
        if prior is not None:
            before = issues(prior[key])
            report["changes"][key] = dict(before=before, after=failures)
            if not opt.json:
                print(key, before or "ok", "->", failures or "ok")
        elif not opt.json and (failures or opt.verbose):
            print(key, ", ".join(failures) or "ok")
    if opt.json:
        score.print_json(report)
    else:
        print((opt.rev or "working tree") +
              ": n=%(n)d  kept=%(kept)d/%(n)d  lead=%(lead)d/%(lead_n)d  clean=%(clean)d/%(n)d" % report["metrics"])
        if not rows:
            print("no selected questions")
    return int(opt.strict and bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(score.run(main))
