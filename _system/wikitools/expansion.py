"""Exhaustive escalation from metadata to physical locations. No disk index writes."""
import json
from . import reader, retrieval
from .index import nfc


def locations(text, terms):
    """All matching literal lines and the section around the most informative hit."""
    lines = text.split("\n")
    matches = [(i, sum(t in line for t in terms)) for i, line in enumerate(lines, 1)]
    hits = [i for i, count in matches if count]
    if not hits:
        return [], None
    peak = max(matches, key=lambda pair: pair[1])[0]
    headings = list(reader.headings(lines))
    parent = next(((i, level) for i, level, _ in reversed(headings) if i <= peak), None)
    start, end = peak, peak
    if parent:
        start, depth = parent
        end = next((i-1 for i, level, _ in headings if i > start and level <= depth), len(lines))
    return hits, (peak, start, end)


def expand(root, index, terms, question=None, *, offset=0, limit=10, paths_only=False):
    """Union complete metadata and literal full-text results. Report their ranks separately."""
    terms = list(dict.fromkeys(nfc(t).casefold() for t in terms))
    metadata = retrieval.page_texts(index)
    indexed = (retrieval.question_rank(metadata, terms, question)[0] if question
               else retrieval.rank(metadata, terms))
    order = {("wiki/Home" if key == "Home" else key) + ".md": n
             for n, key in enumerate(indexed, 1)}
    files = retrieval.pages(root.resolve())
    if {("wiki/Home" if k == "Home" else k) + ".md" for k in metadata} != set(files):
        raise ValueError("Inventory changed. Retry after sync")
    texts = {name: nfc(p.read_text(encoding="utf-8")).casefold() for name, p in files.items()}
    bodies = retrieval.rank(texts, terms, rare_body=bool(question))
    ranked = list(dict.fromkeys(bodies + list(order)))
    end, label = retrieval.window(len(ranked), offset, limit)
    if paths_only:
        return json.dumps(ranked[offset:end], ensure_ascii=False) + "\n"
    out = [label + " · verified metadata %d · full text %d/%d pages" % (len(order), len(bodies), len(files))]
    for rel in ranked[offset:end]:
        hits, span = locations(texts[rel], terms)
        detail = "metadata only"
        if hits:
            peak, start, stop = span
            detail = "best %d · section %d-%d · lines %s" % (peak, start, stop, ",".join(map(str, hits)))
        out.append("%s · index %s · %s" % (rel, order.get(rel, "—"), detail))
    if not ranked:
        out.append("No match for these terms in wiki/. Check other spellings and languages before concluding.")
    out.append("Use read PATH --line N-M with context. Resolve identities and gaps separately.")
    return "\n".join(out) + "\n"
