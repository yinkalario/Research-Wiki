#!/usr/bin/env python3
"""Offline, read-only helper for Research Wiki. Run without flags for help."""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikitools import brief, reader, records, retrieval, rules  # noqa: E402
from wikitools.common import diagnostic  # noqa: E402
from wikitools.index import catalog_parts, catalog_text, private_locator  # noqa: E402


def show_rules(root, args):
    if args.check:
        print("%d cards: all dependencies and headings resolve" % rules.check_cards(root))
        return
    if not args.tasks:
        raise ValueError("Choose a task from AGENTS.md, or use rules --check")
    text, notes = rules.bundle(root, args.tasks, entry=args.entry, after=args.after)
    for note in notes:
        print(note, file=sys.stderr)
    sys.stdout.write(text)
    if args.find:
        if notes:
            raise ValueError("Review fallback rules first, then locate records separately")
        sys.stdout.write(brief.locate(root, args.tasks, args.find))


def show_search(root, args):
    if args.paths_only and not args.expand:
        raise ValueError("--paths-only requires --expand")
    files = {} if args.question and not args.expand else None
    index, warning = retrieval.current_index(root, args.verify or args.expand, inventory_out=files)
    if warning:
        print(warning, file=sys.stderr)
    if args.catalog_page is not None:
        parts = catalog_parts(index)
        if not 1 <= args.catalog_page <= len(parts):
            raise ValueError("Choose a Catalog page from 1 to %d" % len(parts))
        print("Catalog page %d of %d" % (args.catalog_page, len(parts)), file=sys.stderr)
        sys.stdout.write(parts[args.catalog_page - 1])
        return
    if args.catalog or args.summaries:
        catalog = catalog_text(index)
        sys.stdout.write(catalog if args.catalog else index[len(catalog):])
        return
    terms = args.terms
    if args.question:
        terms = terms + retrieval.question_terms(args.question)
        message = "Check aliases, bilingual terms and wiki/ body matches."
        if not any(private_locator(t) for t in [args.question, *args.terms]):
            message += " Terms: " + ", ".join(terms)
        print(message, file=sys.stderr)
    if args.expand:
        from wikitools.expansion import expand
        sys.stdout.write(expand(root, index, terms, args.question, limit=args.limit, offset=args.offset,
                                paths_only=args.paths_only))
        return
    sys.stdout.write(retrieval.search(index, terms, limit=args.limit, offset=args.offset,
                                     question=args.question, explain=args.explain, files=files))


def show_body(root, args):
    sys.stdout.write(reader.body(root, args.terms, limit=args.limit, offset=args.offset, preview=args.preview))


def show_records(root, args):
    from wikitools.private_search import locate
    terms = args.terms + (retrieval.question_terms(args.question) if args.question else [])
    sys.stdout.write(locate(root, args.area, terms, question=args.question,
                            limit=args.limit, offset=args.offset, links=args.links))


def show_manifest(root, args):
    sys.stdout.write(records.manifest(root, args.terms, limit=args.limit, offset=args.offset, as_json=args.json))


def show_log(root, args):
    sys.stdout.write(records.log(root, args.terms, operation=args.operation, day=args.date, since=args.since,
                                 until=args.until, full=args.full, limit=args.limit, offset=args.offset))


class Window(argparse.Action):
    """Keep the requested order when a record needs both sections and line spans."""

    def __call__(self, parser, namespace, values, option_string=None):
        previous = getattr(namespace, self.dest) or []
        setattr(namespace, self.dest, previous + [{option_string[2:]: values}])


def page_window(root, args):
    text = reader.page_text(root, args.path, args.area)
    windows = args.windows or []
    if windows and (args.all or args.outline):
        raise ValueError("Choose windows, --outline or --all")
    if args.columns:
        if len(windows) != 1 or "heading" not in windows[0]:
            raise ValueError("--columns needs one heading")
        return reader.project_table(text, windows[0]["heading"], args.columns)
    prefix = "%d lines\n" % len(text.splitlines()) if args.outline else ""
    if not windows:
        windows = [dict(outline=args.outline, all_text=args.all)]
    output = [reader.extract(text, context=args.context, **w) for w in windows]
    return prefix + "\n".join(output)


def show_pages(root, args, parser):
    """Validate the entire request before output. Area consent applies to one path."""
    pages = []
    while True:
        pages.append((args.path, page_window(root, args)))
        if args.next is None:
            break
        args = parser.parse_args(args.next)
    if len(pages) == 1:
        sys.stdout.write(pages[0][1])
    else:
        sys.stdout.write("\n".join("## %s\n%s" % (path, s) for path, s in pages))


def window_options(p):
    group = p.add_mutually_exclusive_group()
    group.add_argument("--limit", type=int, default=10, help="maximum results (default 10)")
    group.add_argument("--all", dest="limit", action="store_const", const=None, help="do not truncate")
    p.add_argument("--offset", type=int, default=0, help="skip this many matches")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    sub = ap.add_subparsers(dest="command")
    p = sub.add_parser("rules", help="load cards, owner and required sections")
    p.add_argument("tasks", nargs="*", help="task[:action,...] or task:all")
    p.add_argument("--entry", action="store_true", help="include AGENTS.md if not already read")
    p.add_argument("--find", nargs="+", help="also locate literal terms within the named tasks")
    p.add_argument("--after", nargs="+", default=[], help="omit already-read task bundles from this snapshot")
    p.add_argument("--check", action="store_true", help="check all declared routes and sizes")
    p.set_defaults(run=show_rules)
    p = sub.add_parser("search", help="search all knowledge titles, aliases and summaries")
    p.add_argument("terms", nargs="*", help="literal terms or quoted phrases, in either language")
    p.add_argument("--question", help="also rank visible prose at four distinct terms, except direct name lookups")
    p.add_argument("--explain", action="store_true", help="show matched terms and whole identifiers per page")
    view = p.add_mutually_exclusive_group()
    view.add_argument("--catalog", action="store_true", help="print the full Catalog")
    view.add_argument("--catalog-page", type=int, help="one numbered Catalog part, starting at 1")
    view.add_argument("--summaries", action="store_true", help="print all Summaries")
    view.add_argument("--expand", action="store_true", help="verify metadata and rank all wiki/ body locations")
    p.add_argument("--paths-only", action="store_true", help="return expanded page paths as a JSON list")
    p.add_argument("--verify", action="store_true", help="compare generated metadata even if timestamps are unchanged")
    window_options(p)
    p.set_defaults(run=show_search)
    p = sub.add_parser("body", help="locate literal terms throughout wiki/ by file and line number")
    p.add_argument("terms", nargs="+")
    p.add_argument("--preview", type=int, default=0, help="characters of first matching line per file")
    window_options(p)
    p.set_defaults(run=show_body)
    p = sub.add_parser("records", help="locate compiled records in one private area", allow_abbrev=False)
    p.add_argument("--area", choices=reader.ZONES[1:], required=True)
    p.add_argument("terms", nargs="*")
    p.add_argument("--question")
    p.add_argument("--links", action="store_true", help="include same-area direct links and backlinks")
    window_options(p)
    p.set_defaults(run=show_records)
    p = sub.add_parser("read", help="read compiled pages or individual sections", allow_abbrev=False)
    p.add_argument("path", help="Vault-relative path, including .md")
    p.add_argument("--area", choices=reader.ZONES, default="wiki", help="opt in explicitly for a private area")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--outline", action="store_true")
    p.add_argument("--heading", action=Window, dest="windows", help="exact heading plus subtree (repeatable)")
    p.add_argument("--line", action=Window, dest="windows", help="N, N-M or N- to EOF (repeatable)")
    group.add_argument("--all", action="store_true")
    p.add_argument("--context", type=int, default=2, help="additional lines before and after --line")
    p.add_argument("--columns", nargs="+", help="selected column names of the single table under --heading")
    p.add_argument("--next", nargs=argparse.REMAINDER,
                   help="repeat with another PATH and its own options, including any private --area")
    p.set_defaults(run=lambda root, args, parser=p: show_pages(root, args, parser))
    p = sub.add_parser("manifest", help="find any ID, hash, key, title fragment or raw path plus related records")
    p.add_argument("terms", nargs="+")
    p.add_argument("--json", action="store_true", help="include complete records as JSON")
    window_options(p)
    p.set_defaults(run=show_manifest)
    p = sub.add_parser("log", help="locate operations by literal terms (all required), operation and ISO dates")
    p.add_argument("terms", nargs="*")
    p.add_argument("--operation", help="exact operation before the vertical bar")
    for key in ("--date", "--since", "--until"):
        p.add_argument(key, help="YYYY-MM-DD (inclusive)")
    p.add_argument("--full", action="store_true", help="show complete entries")
    window_options(p)
    p.set_defaults(run=show_log)
    args = ap.parse_args(argv)
    if not args.command:
        ap.print_help()
        return 0
    try:
        return args.run(args.root.resolve(), args) or 0
    except (ValueError, OSError, RuntimeError) as exc:
        detail = diagnostic(exc)
        if private_locator(detail):
            detail = "Review the selected area and private record boundaries"
        print("lookup: %s. Use the full relevant files manually. Do not write with missing rules." % detail,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
