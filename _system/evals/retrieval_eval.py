#!/usr/bin/env python3
"""Score index-only retrieval. Default dev. Use holdout only for one locked final comparison.

--strict fails on missing pages or results, empty splits and any worsened
expected rank against --baseline FILE or --compare-root OLD. Supply --json
to save a result with every rank and top ten. No files are changed.
"""
from fractions import Fraction
import sys

sys.dont_write_bytecode = True
import score  # noqa: E402
from wikitools.index import catalog_bytes as first_pass_bytes  # noqa: E402
from wikitools.retrieval import nfc, page_texts, pages, rank  # noqa: E402,F401


def evaluate(root, questions):
    texts = page_texts((root / "_system/index.md").read_text(encoding="utf-8"))
    available = pages(root)
    results = {}
    for q in questions:
        if not score.strings(q["terms"]) or not score.strings(q["expect"]):
            raise ValueError("missing search terms or expectations in " + q["id"])
        expect = [score.page_path(nfc(p)).removesuffix(".md") for p in q["expect"]]
        if len(set(expect)) != len(expect):
            raise ValueError("duplicate expected page in " + q["id"])
        ranked = rank(texts, q["terms"])
        positions = {p: i for i, p in enumerate(ranked, 1)}
        results[q["id"]] = dict(
            digest=score.digest(q), positions={p: positions.get(p) for p in expect}, top10=ranked[:10],
            missing=[p for p in expect if p not in texts or p + ".md" not in available])
    return results


def metrics(rows):
    sums = [Fraction(0) for _ in range(3)]
    for row in rows:
        values = row["positions"].values()
        if not values or any(p is not None and (type(p) is not int or p < 1) for p in values):
            raise ValueError("invalid baseline positions")
        found = [p for p in values if p is not None]
        first = min(found) if found else None
        sums[0] += int(bool(first and first <= 5))
        sums[1] += Fraction(sum(p <= 10 for p in found), len(values))
        sums[2] += Fraction(1, first) if first else 0
    return {name: total / (len(rows) or 1) for name, total in zip(("hit@5", "recall@10", "MRR"), sums)}


def summarize(rows):
    return {key: float(value) for key, value in metrics(rows).items()}


def compare(before, after):
    if set(before["positions"]) != set(after["positions"]):
        raise ValueError("expected pages changed")
    changes, worse = {}, False
    for page, value in after["positions"].items():
        old = before["positions"][page]
        if old != value:
            changes[page] = [old, value]
            worse |= old is not None and (value is None or old < value)
    return dict(ranks=changes, worse=worse, top10_changed=before.get("top10") != after["top10"])


def main():
    cli = score.arguments(__doc__.splitlines()[0])
    cli.add_argument("--split", default="dev", choices=["dev", "holdout", "all"])
    opt = cli.parse_args()
    root = opt.root.resolve()
    splits = ["dev", "holdout"] if opt.split == "all" else [opt.split]
    source = opt.cases or root / "_system/evals/retrieval.json"
    all_cases = score.load(source)["questions"]
    questions = [q for q in all_cases if q["split"] in splits]
    score.validate(questions)
    prior = score.baseline(opt, questions, evaluate)
    results = evaluate(root, questions)
    text = (root / "_system/index.md").read_text(encoding="utf-8")
    report = dict(results=results, metrics={}, first_pass_bytes=first_pass_bytes(text),
                  index_bytes=len(text.encode("utf-8")), failures=[])
    if prior is not None:
        report.update(baseline=prior, changes={}, baseline_metrics={})
    for split in splits:
        subset = [q["id"] for q in questions if q["split"] == split]
        if not subset:
            report["failures"].append(split + ": no selected questions")
        current = [results[key] for key in subset]
        report["metrics"][split] = summarize(current)
        if prior is not None:
            previous = [prior[key] for key in subset]
            report["baseline_metrics"][split] = summarize(previous)
            old, new = metrics(previous), metrics(current)
            report["failures"].extend(split + ": lower " + k for k in old if old[k] > new[k])
        for key in subset:
            row = results[key]
            if row["missing"]:
                report["failures"].append(key + ": missing from index or disk: " + ", ".join(row["missing"]))
            if prior is not None:
                delta = report["changes"][key] = compare(prior[key], row)
                if delta["worse"]:
                    report["failures"].append(key + ": expected rank decreased")
                if not opt.json:
                    print(key, prior[key]["positions"], "->", row["positions"],
                          "top10 changed" if delta["top10_changed"] else "")
            elif not opt.json and opt.verbose:
                print(key, row["positions"])
            if any(v is None for v in row["positions"].values()):
                report["failures"].append(key + ": unranked expected page")
        if not opt.json:
            m = report["metrics"][split]
            print("%s n=%d  hit@5=%.9f  recall@10=%.9f  MRR=%.9f" %
                  (split, len(subset), m["hit@5"], m["recall@10"], m["MRR"]))
    if opt.json:
        score.print_json(report)
    else:
        for reason in report["failures"]:
            print(reason)
        print("index bytes: total=%(index_bytes)d  first-pass=%(first_pass_bytes)d" % report)
    return int(opt.strict and bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(score.run(main))
