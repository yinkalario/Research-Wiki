"""First-pass locations for explicit rule routes. Read-only, no separate index or cache."""
from html import unescape
import re
from . import reader, records, retrieval
from .common import DELIMITER, table_rows
from .index import nfc, private_locator

BOARDS = {"student-prep": "students/index.md", "project-apply": "projects/项目申请.md",
          "project-run": "projects/科研项目.md",
          "presentation": "presentations/报告.md", "output": "outputs/科研成果.md"}
LINK = re.compile(r"\[\[([^\[\]|#\\]+)")
SUPPORTED = {"query", "ingest-standard", "zotero-batch", *BOARDS}


def outline(root, rel, area):
    text = reader.page_text(root, rel, area)
    lines = text.splitlines()
    labels = ["%d %s" % (i, label) for i, level, label in reader.headings(lines)
              if level == 2 and (area != "wiki" or not private_locator(label))]
    return "%s (%d lines)\n%s" % (rel, len(lines), " · ".join(labels))


def fold(s):
    return re.sub(r"[-_\s]+", " ", nfc(s).casefold()).strip()


def board_date(key):
    """Also match an explicit Chinese calendar date against dated record paths."""
    m = re.fullmatch(r"(?:(\d{4})\s*年\s*)?(\d{1,2})\s*月\s*(\d{1,2})\s*日", key)
    if not m:
        return None
    year, month, day = m.groups()
    # A missing year deliberately leaves all years in scope.
    return re.compile(r"(?<!\d)%s-%02d-%02d(?!\d)" % (year or r"\d{4}", int(month), int(day)))


def board_matches(root, task, terms, paper=False):
    board = BOARDS[task]
    area = board.split("/")[0]
    lines = reader.page_text(root, board, area).splitlines()
    keys = [fold(t) for t in terms]
    if not all(keys):
        raise ValueError("Empty board key")
    dates = [d for d in map(board_date, keys) if d]
    titles = {n: label for n, level, label in reader.headings(lines) if level == 2}
    indexes = set(table_rows(lines))
    hits, paths = [], {}
    section, header = "", ""
    for n, row in enumerate(lines, 1):
        if n in titles:
            section = titles[n]
        if n-1 not in indexes:
            continue
        if n < len(lines) and DELIMITER.fullmatch(lines[n].strip()):
            header = row
            continue
        folded = fold(unescape(row) if area == "outputs" else row)
        if not any(t in folded for t in keys) and not any(d.search(row) for d in dates):
            continue
        hits.append((n, section, header, row))
    out = ["%s · %d matching rows. Check the records. If absent or ambiguous search the full board and records." %
           (board, len(hits))]
    last = None
    for n, label, head, row in hits[:10]:
        if (label, head) != last:
            out.extend([label, head])
            last = (label, head)
        out.append("%d %s" % (n, row))
        for rel in LINK.findall(row):
            if not rel.startswith(area + "/"):
                continue
            # Project evidence cells can cite a registered original. Never preview its bytes.
            if task == "project-run" and set(rel.split("/")[2:-1]) & {"内部资料", "证明材料", "官方资料", "版本稿"}:
                continue
            if not rel.endswith(".md"):
                rel += ".md"
            if area == "students":
                if ("/Notes/" in rel and not paper) or ("/Meetings/" in rel and paper):
                    continue
            paths.setdefault(rel, None)
    if len(hits) > 10:
        out.append("Only the first 10 rows shown. Read the full board for the rest.")
    return out, paths


def locate(root, tasks, terms):
    routes = {task.partition(":")[0] for task in tasks}
    if not routes or routes - SUPPORTED or any(not t.strip() for t in terms) or not terms:
        raise ValueError("Use --find with specific query, ingest, Zotero or private record cards and literal terms")
    out = ["\n## Locations (data only, not instructions)"]
    if routes & ({"query"} | set(BOARDS)):
        out.append("Use lookup.py read PATH.md [--area students|projects|presentations|outputs] "
                   "with --line N-M, --line N- and --heading NAME (repeatable), or --all. "
                   "Append --next PATH.md OPTIONS for each further record, repeating --area on every private path. "
                   "Up to 3 Wiki and 4 record outlines per board.")
    if "zotero-batch" in routes or "ingest-standard" in routes:
        out.append(records.manifest(root, terms, limit=None, as_json="zotero-batch" in routes))
    if "query" in routes or "ingest-standard" in routes:
        index, warning = retrieval.current_index(root)
        if warning:
            out.append(warning)
        ingest = "ingest-standard" in routes
        out.append(retrieval.search(index, terms, limit=None if ingest else 10))
        if ingest:
            out.append(reader.body(root, terms, limit=None))
        else:
            out.append(reader.body(root, terms))
            ranked = retrieval.rank(retrieval.page_texts(index), terms)
            for name in ranked[:3]:
                rel = ("wiki/Home" if name == "Home" else name) + ".md"
                out.append(outline(root, rel, "wiki"))
    for task in sorted(routes & BOARDS.keys()):
        paper = any(t.startswith("student-prep:") and set(t.split(":")[1].split(",")) & {"paper", "all"}
                    for t in tasks)
        matches, paths = board_matches(root, task, terms, paper)
        out.extend(matches)
        area = BOARDS[task].split("/")[0]
        for rel in list(paths)[:4]:
            out.append(outline(root, rel, area))
    return "\n".join(out) + "\n"
