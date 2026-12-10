#!/usr/bin/env python3
"""Regenerate every generated file of a Research Wiki Vault from page frontmatter.

Usage:
    python3 _system/build.py                 # rewrite what is out of date
    python3 _system/build.py --check         # exit 1 if anything is out of date; write nothing
    python3 _system/build.py --stdout        # print the generated text instead of writing
    python3 _system/build.py --only index    # one target: index, boards or state

Targets:
    index   `_system/index.md` (Catalog and Summaries).
    boards  `projects/项目申请.md` and `presentations/报告.md`, when those directories exist.
    state   the `- Inventory (generated):` line of `_system/STATE.md`, when STATE has one.

Never edit a generated file by hand: change the page frontmatter, then rebuild.
Output is deterministic. Standard library only.
"""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint import Lint  # noqa: E402
from wikitools import boards, index, state  # noqa: E402
from wikitools.zones import BOARD, TALK_BOARD  # noqa: E402

TARGETS = ("index", "boards", "state")


def generated(root, only):
    """Yield (relative path, new text) for each requested target that applies to this Vault."""
    lint = Lint(root, check_hash=False)
    lint.scan()
    lint.load_pages()
    if only in (None, "index"):
        yield index.INDEX, index.build(lint)
    if only in (None, "boards"):
        if (root / "projects").is_dir() or (root / "presentations").is_dir():
            lint.project.scan()
            lint.project.check()
        if (root / "projects").is_dir():
            yield BOARD, boards.build(lint)
        if (root / "presentations").is_dir():
            yield TALK_BOARD, boards.build_talks(lint)
    if only in (None, "state"):
        text = state.build(lint, root)
        if text is not None:
            yield state.STATE, text


def main(argv=None, only=None):
    ap = argparse.ArgumentParser(description="Regenerate the index, the private boards and the STATE inventory line.")
    ap.add_argument("--root", default=None, help="Vault root (default: parent of this script's directory)")
    ap.add_argument("--only", choices=TARGETS, default=only, help="build one target")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="exit 1 if a target is out of date; write nothing")
    mode.add_argument("--stdout", action="store_true", help="print the generated text instead of writing it")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    if not (root / "wiki").is_dir():
        print("Not a Research Wiki Vault root: %s" % root, file=sys.stderr)
        return 2
    status = 0
    for rel, text in generated(root, args.only):
        path = root / rel
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if args.stdout:
            sys.stdout.write(text)
            continue
        if current == text:
            print("%s is current" % rel)
        elif args.check:
            print("%s is out of date: run python3 _system/build.py" % rel)
            status = 1
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print("wrote %s (%d bytes)" % (rel, len(text.encode("utf-8"))))
    return status


if __name__ == "__main__":
    sys.exit(main())
