"""Shared offline evaluation I/O. Never mutate the fixture, baseline or pages."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "_system"))
from wikitools.records import unique_map  # noqa: E402


def arguments(summary):
    parser = argparse.ArgumentParser(description=summary)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--cases", type=Path, help="separate JSON fixture, same format")
    parser.add_argument("--strict", action="store_true", help="exit 1 on a failed check or regression")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--json", action="store_true", help="write a reusable unrounded result to stdout")
    compare = parser.add_mutually_exclusive_group()
    compare.add_argument("--baseline", type=Path, help="compare a saved JSON result with exactly the selected cases")
    compare.add_argument("--compare-root", type=Path, help="score the same questions against a second Vault first")
    return parser


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_map)


def strings(values, empty=False):
    return (isinstance(values, list) and (values or empty)
            and all(isinstance(v, str) and v.strip() for v in values))


def page_path(name):
    p = PurePosixPath(name)
    if not name.startswith("wiki/") or ".." in p.parts or "\\" in name or p.as_posix() != name:
        raise ValueError("expected a Vault-relative wiki/ page")
    return name


def digest(question):
    raw = json.dumps(question, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate(questions):
    seen = set()
    for q in questions:
        key = q["id"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("missing or duplicate case id")
        seen.add(key)


def baseline(args, questions, evaluate):
    prior = None
    if args.compare_root:
        prior = evaluate(args.compare_root.resolve(), questions)
    elif args.baseline:
        obj = load(args.baseline)
        prior = obj.get("results", obj)
    if prior is not None:
        if set(prior) != {q["id"] for q in questions}:
            raise ValueError("different case ids in baseline and selection")
        for q in questions:
            old = prior[q["id"]]
            if old.get("digest", digest(q)) != digest(q):
                raise ValueError("changed question " + q["id"])
    return prior


def print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def run(main):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        return main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print("Evaluation input error: " + str(exc), file=sys.stderr)
        return 2
