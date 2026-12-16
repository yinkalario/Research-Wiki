"""Lossless line locators and opt-in record windows. No traversal of private areas."""
import re
from pathlib import PurePosixPath

from .common import unmanaged
from .index import nfc, private_locator
from .retrieval import pages, window
from .rules import read_file

ZONES = ("wiki", "students", "projects", "presentations", "outputs")
OPAQUE = {"inbox", "materials", "官方资料", "内部资料", "资料", "素材", "版本稿", "模板", "figures", "证明材料"}
MARKER = re.compile(r"^ {0,3}(```+|~~~+)(.*)")
TITLE = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")


def body(root, terms, *, offset=0, limit=10, preview=0):
    """OR search, one hit per matching physical line including frontmatter."""
    if preview < 0 or not terms or any(not t.strip() for t in terms):
        raise ValueError("Supply literal terms and a nonnegative preview length")
    terms = [nfc(t).casefold() for t in terms]
    hits = []
    for name, path in sorted(pages(root.resolve()).items()):
        numbers, first = [], ""
        for i, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            text = nfc(line).casefold()
            if any(t in text for t in terms):
                if not numbers:
                    first = "[private locator withheld]" if private_locator(line) else line.strip()
                numbers.append(str(i))
        if numbers:
            hits.append((name, numbers, first))
    end, info = window(len(hits), offset, limit)
    out = ["%s (files) · %d matching lines" % (info, sum(len(r[1]) for r in hits))]
    for name, nums, first in hits[offset:end]:
        out.append(name + ":" + ",".join(nums))
        if preview:
            out.append("  " + first[:preview] + ("…" if len(first) > preview else ""))
    if not hits:
        out.append("No literal hit in wiki/. Try aliases, shorter terms and both languages.")
    return "\n".join(out) + "\n"


def evidence_lines(lines):
    """Keep physical positions. Parse fences and both comment forms in a single pass."""
    yaml = bool(lines and lines[0].lstrip("\ufeff").strip() == "---")
    fence = ""
    end = None
    for line_no, line in enumerate(lines, 1):
        line = line.rstrip("\r\n")
        if yaml:
            if line_no > 1 and line.strip() in ("---", "..."):
                yaml = False
            continue
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{%d,}[ \t]*" % len(fence), line):
                fence = ""
            continue
        m = None if end else MARKER.match(line)
        if m and (m[1][0] != "`" or "`" not in m[2]):
            fence = m[1]
            continue
        if end is None and "<!--" not in line and "%%" not in line:
            yield line_no, line
            continue
        output = []
        while line:
            if end:
                _, found, line = line.partition(end)
                if not found:
                    break
                end = None
            hit = re.search(r"<!--|%%", line)
            if not hit:
                output.append(line)
                break
            output.extend([line[:hit.start()], "\0"])
            end = "-->" if hit.group() == "<!--" else "%%"
            line = line[hit.end():]
        visible = "".join(output)
        if visible.replace("\0", "").strip():
            yield line_no, visible


def visible_lines(lines):
    """Keep hidden fragments separate without sending a control character to the reader."""
    for number, line in evidence_lines(lines):
        yield number, line.replace("\0", " ")


def narrative(text):
    return "\n".join(line for _, line in evidence_lines(text.splitlines()))


def headings(lines):
    """Yield ATX headings outside frontmatter, fenced blocks and HTML comments."""
    for line_no, line in visible_lines(lines):
        m = TITLE.match(line)
        if m:
            yield line_no, len(m[1]), re.sub(r"[ \t]+#+[ \t]*$", "", m[2])


def page_text(root, rel, area):
    """Explicit opt-in for a private compiled page, never an original or Inbox."""
    path = PurePosixPath(rel)
    if area == "outputs":
        from .outputs import BOARD, card_path
        if rel != BOARD and not card_path(rel):
            raise ValueError("Choose an output card or the generated overview")
    if (area not in ZONES or len(path.parts) < 2 or area != path.parts[0] or unmanaged(path.parts)
            or path.as_posix() != rel or path.suffix != ".md" or "\\" in rel
            or any(x.startswith(".") or x.casefold() in OPAQUE for x in path.parts)
            or any(ord(c) < 32 for c in rel)):
        raise ValueError("Use a Vault-relative .md record path and its exact --area")
    return read_file(root, rel)


def extract(text, *, outline=False, heading=None, line=None, context=2, all_text=False):
    """Select a unique heading subtree or contiguous lines. Never elide their contents."""
    lines = text.splitlines(keepends=True)
    if all_text:
        return text
    titles = list(headings(lines))
    if outline:
        return "".join("%d %s %s\n" % (n, "#" * level, label) for n, level, label in titles)
    if line is not None:
        match = re.fullmatch(r"(\d+)(?:-(\d*))?", line)
        if not match or context < 0:
            raise ValueError("Use --line N or N-M with nonnegative context")
        start = int(match[1])
        end = len(lines) if match[2] == "" else int(match[2] or match[1])
        if not 1 <= start <= end <= len(lines):
            raise ValueError("Line outside document (1–%d)" % len(lines))
        start, end = max(1, start - context), min(len(lines), end + context)
    elif heading:
        matches = [(n, level) for n, level, label in titles if nfc(label).casefold() == nfc(heading).casefold()]
        if len(matches) != 1:
            raise ValueError("%d matching headings %s. Use --outline and --line N-M, or --all"
                             % (len(matches), [n for n, _ in matches]))
        start, level = matches[0]
        end = next((n-1 for n, depth, _ in titles if n > start and depth <= level), len(lines))
    else:
        raise ValueError("Choose --outline, --heading, --line, or --all")
    return "Lines %d–%d of %d\n" % (start, end, len(lines)) + "".join(lines[start-1:end])


def project_table(text, heading, columns):
    """Select columns without truncating any rows or dropping their source links."""
    from .zones import section_table, section_lines
    from .common import table_rows, DELIMITER
    if not heading:
        raise ValueError("--columns requires a unique level-two --heading")
    extract(text, heading=heading)  # enforce the same ambiguity checks as an ordinary read
    block = section_lines(text, heading) or []
    if sum(bool(DELIMITER.fullmatch(block[i+1].strip())) for i in table_rows(block) if i+1 < len(block)) != 1:
        raise ValueError("Use a section with exactly one table or read the whole section")
    rows = section_table(text, heading)
    if not rows or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError("Expected one regular table under a level-two heading")
    header = [nfc(c).casefold() for c in rows[0]]
    names = [nfc(c).casefold() for c in columns]
    if any(header.count(c) != 1 for c in names) or len(set(names)) != len(names):
        raise ValueError("Choose unique columns from " + ", ".join(rows[0]))
    idx = [header.index(c) for c in names]
    lines = ["| " + " | ".join(row[i] for i in idx) + " |" for row in rows]
    lines.insert(1, "|" + "---|" * len(idx))
    return "## " + heading + " · %d rows (selected columns)\n\n" % (len(rows) - 1) + "\n".join(lines) + "\n"
