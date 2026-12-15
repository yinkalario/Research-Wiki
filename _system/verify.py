#!/usr/bin/env python3
"""Offline intake checks against a pinned pre-write receipt. Never modify the Vault."""
import argparse
import json
import os
import subprocess
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikitools import impact, readback, record_check, retention, source_check  # noqa: E402
from wikitools.common import diagnostic  # noqa: E402
from wikitools.integrity import canonical, checked_digest, content, fields, parse, require, sha  # noqa: E402

GROUPS = {"sources": source_check, "records": record_check, "protect": retention, "impact": impact}


def prepare(root, plan):
    require(isinstance(plan, dict) and set(plan) & set(GROUPS) and set(plan) <= set(GROUPS) | {"find"},
            "choose a supported operation")
    readback.validate(plan)
    mappings = {s["page"]: s["into"] for s in plan.get("protect", [])}
    for group in plan.get("impact", []):
        require(all(mappings.get(key) == value for key, value in group["routes"].items()),
                "include matching protection and query plans for each structural change")
    before = {}
    for name, specs in plan.items():
        if name == "find":
            continue
        require(isinstance(specs, list) and specs, "empty plan section " + name)
        if name in ("records", "protect"):
            require(len({s["page"] for s in specs}) == len(specs), "duplicate record in intake")
        if name == "sources":
            require(len({s["ref"] for s in specs}) == len(specs), "duplicate source in intake")
            primary = [s["hash"] for s in specs if s["outcome"] in source_check.ACTIVE]
            require(len(set(primary)) == len(primary), "compile each byte identity only once")
        before[name] = [GROUPS[name].plan(root, spec) for spec in specs]
    return dict(format=1, plan=plan, before=before)


def review_items(root, receipt):
    output = {}
    specs = receipt["plan"].get("protect", [])
    old = receipt["before"].get("protect", [])
    require(len(specs) == len(old), "unmatched protection plans")
    for spec, before in zip(specs, old):
        items = retention.compare(root, spec, before)
        require(not output.keys() & items.keys(), "repeated review request")
        output.update(items)
    return output


def verify(root, receipt, observed=None, decisions=None):
    fields(receipt, {"format", "plan", "before"})
    plan, before = receipt["plan"], receipt["before"]
    require(receipt["format"] == 1 and before and set(plan)-{"find"} == set(before) <= set(GROUPS), "invalid receipt")
    results = {}
    for name, specs in plan.items():
        if name == "find":
            continue
        require(specs and len(specs) == len(before[name]), "missing pre-write checks")
        evidence = decisions if name == "protect" else observed
        results[name] = [GROUPS[name].check(root, spec, previous, evidence)
                         for spec, previous in zip(specs, before[name])]
    results["find"] = readback.verify(root, plan)
    return results


def save(path, data, root):
    path = path.absolute()
    require(path.parent.resolve() == path.parent and root not in path.parents and path.suffix == ".json",
            "choose a new .json receipt in a private OS temporary directory outside the Vault")
    with path.open("xb") as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(data)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    sub = p.add_subparsers(dest="action", required=True)
    start = sub.add_parser("prepare", help="record intent, duplicate candidates and pre-change state")
    start.add_argument("plan", type=Path)
    start.add_argument("--out", type=Path, required=True)
    inspect = sub.add_parser("inspect", help="show protected passages requiring independent semantic review")
    inspect.add_argument("receipt", type=Path)
    inspect.add_argument("--pin", required=True)
    finish = sub.add_parser("check", help="reopen registrations, pages and bytes")
    finish.add_argument("receipt", type=Path)
    finish.add_argument("--pin", required=True)
    finish.add_argument("--committed", metavar="REV", help="also verify HEAD and the relevant committed files")
    finish.add_argument("--full", action="store_true", help="also require current builds and full strict lint first")
    finish.add_argument("--reviews", type=Path, help="review decisions bound to the before and after documents")
    finish.add_argument("--attachment", nargs=2, metavar=("REF", "FRESH_FILE"), action="append", default=[])
    args = p.parse_args(argv)
    try:
        root = args.root.resolve()
        if args.action == "prepare":
            receipt = prepare(root, parse(args.plan.read_bytes()))
            data = canonical(receipt)
            save(args.out, data, root)
            print("Keep this pin separately. Inspect candidates and protected content before edits.")
            for entry in receipt["before"].get("sources", []):
                print(json.dumps({k: entry[k] for k in ("exact", "possible_records", "possible_pages")},
                                 ensure_ascii=False))
            for entry in receipt["before"].get("impact", []):
                print(json.dumps({k: entry[k] for k in ("incoming", "inverse")}, ensure_ascii=False))
            print(sha(data))
        else:
            data = args.receipt.read_bytes()
            require(sha(data) == checked_digest(args.pin), "receipt changed or wrong pin")
            receipt = parse(data)
            if args.action == "inspect":
                print(json.dumps(review_items(root, receipt), ensure_ascii=False, indent=2))
                return 0
            observed = {}
            for ref, name in args.attachment:
                path = Path(name)
                require(ref not in observed and path.is_file() and not path.is_symlink(), "bad attachment input")
                observed[ref] = content(path)
            pending = readback.gate(root) if args.full else 0
            results = verify(root, receipt, observed, parse(args.reviews.read_bytes()) if args.reviews else None)
            if args.committed:
                results["commit"] = readback.committed(root, args.committed, receipt)
            print(json.dumps(results, ensure_ascii=False))
            if pending:
                print("%d verified presentation Inbox copies pending K2. Keep them until commit checks pass. "
                      "Review with lint.py --strict --verbose and repeat after cleanup." % pending)
            print("Receipt checked. Semantic review, complete lint and any external readback remain separate.")
    except (ValueError, OSError, KeyError, IndexError, TypeError, AttributeError, RuntimeError,
            subprocess.SubprocessError) as exc:
        print("Verification blocked. Keep the intake and correct the record. " + diagnostic(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
