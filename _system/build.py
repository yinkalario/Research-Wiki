#!/usr/bin/env python3
"""Regenerate every generated file of a Research Wiki Vault from page frontmatter.

Usage:
    python3 _system/build.py                 # rewrite what is out of date
    python3 _system/build.py --check         # exit 1 if anything is out of date; write nothing
    python3 _system/build.py --stdout        # print the generated text instead of writing
    python3 _system/build.py --only index    # one target: index, boards, outputs, students or state

Targets:
    index   `_system/index.md` (Catalog and Summaries).
    boards  `projects/科研项目.md`, `projects/项目申请.md` and `presentations/报告.md` when present.
    outputs  `outputs/科研成果.md` when the private output workspace exists.
    students  marked directory and profile regions when student records exist.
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
from wikitools import boards, index, state, student_boards  # noqa: E402
from wikitools.common import diagnostic  # noqa: E402
from wikitools.outputs import BOARD as OUTPUT_BOARD  # noqa: E402
from wikitools.zones import BOARD, PROJECT_BOARD, TALK_BOARD  # noqa: E402

TARGETS = ("index", "boards", "outputs", "students", "state")


def generated(root, only):
    """Yield (relative path, new text) for each requested target that applies to this Vault."""
    lint = Lint(root, check_hash=False)
    if only not in ("students", "outputs"):
        lint.scan()
        lint.load_pages()
    if only in (None, "index"):
        yield index.INDEX, index.build(lint)
    if only in (None, "students") and (root / "students").is_dir():
        yield from student_boards.generate(lint)
    if only in (None, "boards"):
        if (root / "projects").is_dir() or (root / "presentations").is_dir():
            lint.project.scan()
            lint.project.check()
        if (root / "projects").is_dir():
            if any(code == "E-LIFECYCLE" for _, code, _, _ in lint.findings):
                raise ValueError("Invalid project records. Run lint --zone projects before building")
            yield PROJECT_BOARD, boards.build_projects(lint.project.book)
            yield BOARD, boards.build(lint)
        if (root / "presentations").is_dir():
            yield TALK_BOARD, boards.build_talks(lint)
    if only in (None, "outputs") and ((root / "outputs").exists() or (root / "outputs").is_symlink()):
        lint.outputs.scan()
        lint.outputs.check(external=False)
        if any(code in ("E-OUTPUT", "E-OUTFILE") for _, code, _, _ in lint.findings):
            raise ValueError("Unsafe or invalid output records. Run lint --zone outputs before building")
        yield OUTPUT_BOARD, boards.build_outputs(lint.outputs.cards, root=root)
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
        print("Check --root. The Vault needs a wiki directory.", file=sys.stderr)
        return 2
    status = 0
    try:
        outputs = list(generated(root, args.only))
        for rel, _ in outputs:
            if (root / rel).resolve() != root / rel:
                raise ValueError("Refusing a redirected build target: " + rel)
    except (OSError, ValueError) as exc:
        print("Build stopped before writing: %s" % diagnostic(exc), file=sys.stderr)
        return 2
    for rel, text in outputs:
        path = root / rel
        # Compare the stored bytes as well as the text. Universal newlines hide
        # CRLF drift, and Path.write_text(newline=...) needs Python 3.10+.
        payload = text.encode("utf-8")
        try:
            current = path.read_bytes() if path.is_file() else None
        except OSError as exc:
            print("Check the generated targets before continuing. "+diagnostic(exc), file=sys.stderr)
            return 2
        if args.stdout:
            sys.stdout.write(text)
            continue
        if current == payload:
            print("%s is current" % rel)
        elif args.check:
            print("%s is out of date: run python3 _system/build.py" % rel)
            status = 1
        else:
            try:
                path.write_bytes(payload)
            except OSError as exc:
                print("Build incomplete. Recheck all targets. "+diagnostic(exc), file=sys.stderr)
                return 2
            print("wrote %s (%d bytes)" % (rel, len(payload)))
    return status


if __name__ == "__main__":
    sys.exit(main())
