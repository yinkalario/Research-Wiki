"""On-demand locations within one explicitly requested private area. Never index them."""
from collections import defaultdict
import os
from pathlib import Path
import re

from . import reader, retrieval
from .common import unmanaged
from .index import nfc
from .outputs import KINDS, card_path

AREAS = reader.ZONES[1:]
SEPARATORS = re.compile(r"[ _‐‑–−-]+")
WIKILINK = re.compile(r"\[\[([^\[\]|#\\\n]+)(?:\\?[#|][^\[\]\n]*)?\]\]")


def files(root, area):
    if area not in AREAS:
        raise ValueError("Choose a single private --area")
    start = root.resolve() / area
    if start.is_symlink() or not start.is_dir():
        raise ValueError("Requested area unavailable")
    found = {}
    stack = [start]
    while stack:
        parent = stack.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                if area == "projects" and unmanaged(Path(entry.path).relative_to(start.parent).parts):
                    continue
                if entry.name.startswith((".", "~$")) or entry.name.casefold() in reader.OPAQUE:
                    continue
                if entry.is_symlink():
                    raise ValueError("Unexpected symbolic link in requested area")
                path = Path(entry.path)
                if area == "outputs":
                    # Search cards only. The generated board would link every result to every other one.
                    if entry.is_dir(follow_symlinks=False):
                        if parent == start and entry.name in KINDS.values():
                            stack.append(path)
                        continue
                    if not card_path(nfc(path.relative_to(start.parent).as_posix())):
                        continue
                if entry.is_dir(follow_symlinks=False):
                    stack.append(path)
                elif path.suffix == ".md":
                    rel = nfc(path.relative_to(start.parent).as_posix())
                    if (not entry.is_file(follow_symlinks=False) or rel in found or "\\" in rel
                            or any(ord(c) < 32 for c in rel)):
                        raise ValueError("Ambiguous or invalid record in requested area")
                    found[rel] = path
    return found


def fold(value):
    return SEPARATORS.sub(" ", nfc(value).casefold()).strip()


def locate(root, area, terms, *, question=None, limit=10, offset=0, links=False):
    """OR across record names and content. Only show full-path compiled neighbours in the same scope."""
    terms = list(dict.fromkeys(fold(t) for t in terms))
    if not terms or not all(terms):
        raise ValueError("Give search terms or --question")
    paths = files(root, area)
    texts, adjacent = {}, defaultdict(set)
    for name, path in paths.items():
        value = path.read_text(encoding="utf-8")
        lines = map(str.strip, SEPARATORS.sub(" ", nfc(value).casefold()).split("\n"))
        texts[name] = fold(name) + "\n" + "\n".join(lines)
        if links:
            for target in WIKILINK.findall(value):
                target = nfc(target.strip()).removesuffix(".md") + ".md"
                if target in paths and target != name:
                    adjacent[name].add(target)
                    adjacent[target].add(name)
    ranked = (retrieval.question_rank(texts, terms, question)[0] if question
              else retrieval.rank(texts, terms))
    if area == "outputs":
        # Prefer the owning card to references from awards or related works.
        ranked.sort(key=lambda p: not any(fold(p.split("/")[-1]).startswith(t + " ") for t in terms
                                          if re.fullmatch(r"out \d{4,}", t)))
    end, label = retrieval.window(len(ranked), offset, limit)
    out = ["%s · %d compiled records in %s/ only. Check identity, roles and dates." % (label, len(paths), area)]
    for name in ranked[offset:end]:
        nums = [str(n) for n, line in enumerate(texts[name].split("\n")[1:], 1)
                if any(t in line for t in terms)]
        out.append(name + " · " + (",".join(nums) or "name or identifier"))
        if links:
            for neighbour in sorted(adjacent[name]):
                out.append("  linked · " + neighbour)
    if not ranked:
        out.append("No match in this area. Check the board, alternate names and dated records.")
    return "\n".join(out) + "\n"
