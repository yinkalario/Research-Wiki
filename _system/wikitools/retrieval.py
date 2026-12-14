"""Read-only index search. Share the exact evaluation ranking with the CLI."""
import os
from pathlib import Path
import re
from collections import defaultdict

from .index import INDEX, nfc
from .rules import read_file

LINK = re.compile(r"^- \[\[([^\]|#]+)")


def page_lines(index_text):
    """Pair short Catalog links with full Summaries links. Keep original case."""
    rows, full = [], {}
    for line in index_text.splitlines():
        match = LINK.match(line)
        if not match:
            continue
        key = nfc(match.group(1).strip()).removesuffix(".md")
        if "/" in key:
            stem = key.rsplit("/", 1)[1]
            if stem in full and full[stem] != key:
                raise ValueError("Ambiguous basename: " + stem + ". Search wiki/ directly")
            full[stem] = key
        rows.append((key, nfc(line)))
    result = defaultdict(list)
    for key, line in rows:
        result[full.get(key, key)].append(line)
    return dict(result)


def page_texts(index_text):
    return {key: ("\n" + "\n".join(lines)).lower() for key, lines in page_lines(index_text).items()}


def rank(texts, terms):
    """Same substring, count and path tiebreaks as v4.2.2."""
    terms = [nfc(t).lower() for t in terms]
    if not terms or any(not t.strip() for t in terms):
        raise ValueError("Supply non-empty search terms")
    scores = []
    for rel, text in texts.items():
        hits = [term for term in terms if term in text]
        if hits:
            scores.append((-len(hits), -sum(text.count(h) for h in hits), rel))
    return [rel for _, _, rel in sorted(scores)]


def question_terms(question):
    """Optional literal token and CJK bigram discovery. No semantic expansion."""
    words = re.findall(r"[\u3400-\u9fff]+|[a-zA-Z0-9][a-zA-Z0-9.+_-]*", nfc(question))
    terms = []
    skip = {"an", "and", "are", "how", "the", "this", "which", "what", "with", "from", "does",
            "that", "have", "paper", "papers", "work", "for", "can", "was", "did", "has", "you"}
    for word in words:
        if "\u3400" <= word[0] <= "\u9fff":
            if len(word) > 1:
                terms.extend(word[i:i+2] for i in range(len(word) - 1))
        elif len(word) > 1 and word.lower() not in skip:
            terms.append(word.rstrip("."))
    return list(dict.fromkeys(terms))


def inventory(root, since=None):
    """Collect regular pages and newer records in one directory walk. Never follow symlinks."""
    folder = root / "wiki"
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError("Expected wiki/ as a local directory")
    found, newer = {}, {}
    todo = [(folder, "wiki/")]
    while todo:
        parent, prefix = todo.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                if entry.is_symlink():
                    raise ValueError("Link under wiki/: " + entry.name)
                name = nfc(prefix + entry.name)
                if entry.is_dir(follow_symlinks=False):
                    todo.append((entry.path, name + "/"))
                elif entry.name.endswith(".md"):
                    if not entry.is_file(follow_symlinks=False) or name in found:
                        raise ValueError("Ineligible or duplicate page " + name)
                    found[name] = Path(entry.path)
                    if since is not None and entry.stat(follow_symlinks=False).st_mtime_ns > since:
                        newer[name] = found[name]
    return found, newer


def pages(root):
    return inventory(root)[0]


def rendered(root, files):
    from lint import Lint
    from .index import build
    lint = Lint(root, check_hash=False)
    lint.files.update(files)
    lint.load_pages()
    if lint.findings:
        raise ValueError("Invalid Wiki metadata. Run lint and search wiki/ manually")
    return build(lint)


def current_index(root, verify=False):
    """Check coverage on every lookup. Rebuild in memory when suspect or requested."""
    root = root.resolve()
    path = root / INDEX
    text = read_file(root, INDEX) if path.is_file() else ""
    files, newer = inventory(root, path.stat().st_mtime_ns if text and not verify else None)
    rows = page_lines(text)
    paths = {("wiki/Home" if k == "Home" else k) + ".md" for k in rows}
    rebuild = not text or "## Summaries\n" not in text or paths != set(files) or verify
    if not rebuild and newer:
        # A body-only edit leaves the generated file and its mtime unchanged.
        # Compare exactly the same generated rows, without maintaining a cache.
        if len(newer) < len(files):
            expected = page_lines(rendered(root, newer))
            rebuild = any(rows.get(key) != lines for key, lines in expected.items())
        else:
            rebuild = True
    if rebuild:
        fresh = rendered(root, files)
        if fresh != text:
            return fresh, "Stale or missing index. Using a live in-memory catalog. Check bilingual full text too."
    return text, ""


def window(total, offset=0, limit=10):
    if offset < 0 or (limit is not None and limit < 1):
        raise ValueError("Use a nonnegative offset and a positive limit")
    if total and offset >= total:
        raise ValueError("Offset is outside %d hits" % total)
    end = total if limit is None else min(total, offset + limit)
    msg = "%d hits" % total
    if total:
        msg += " · %d–%d" % (offset + 1, end)
    if end < total:
        msg += " · next --offset %s or --all" % end
    return end, msg


def search(index_text, terms, *, limit=10, offset=0):
    """Return original rows, full coverage information and a manual fallback."""
    rows = page_lines(index_text)
    ranked = rank({r: "\n".join(lines).lower() for r, lines in rows.items()}, terms)
    end, label = window(len(ranked), offset, limit)
    out = [label]
    if not ranked:
        out.append("Check aliases and bilingual terms in the full Catalog, Summaries and wiki/ text.")
    for key in ranked[offset:end]:
        out.extend(rows[key])
    return "\n".join(out) + "\n"
