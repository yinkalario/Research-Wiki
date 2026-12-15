"""Read-only index search. Share the exact evaluation ranking with the CLI."""
from math import log
import os
from pathlib import Path
import re
from collections import Counter, defaultdict
import unicodedata

from .index import INDEX, nfc, private_locator
from .rules import read_file

LINK = re.compile(r"^- \[\[([^\]|#]+)")
# Plain ASCII and CJK ideographs cannot hide a directory separator without
# punctuation or an escape. Defer all other Unicode and encodings to K4.
CHECK_LOCATOR = re.compile(r"[/\\%&]|[^\x00-\x7f\u3400-\u9fff]")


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


def rank(texts, terms, *, rare_body=False):
    """Keep v4.2.2 substring ranking by default. Optionally diversify the full-text tail."""
    terms = [nfc(t).lower() for t in terms]
    if not terms or any(not t.strip() for t in terms):
        raise ValueError("Supply non-empty search terms")
    scores, counts, matched = [], Counter(), {}
    for rel, text in texts.items():
        hits = [term for term in terms if term in text]
        if hits:
            scores.append((-len(hits), -sum(text.count(h) for h in hits), rel))
            if rare_body:
                counts.update(hits)
                matched[rel] = hits
    order = [rel for _, _, rel in sorted(scores)]
    if rare_body and len(order) > 7:
        order[7:] = sorted(order[7:], key=lambda path: -sum(1/counts[t] for t in matched[path]))
    return order


def question_terms(question):
    """Literal terms and overlapping CJK pairs. Never invent a translation."""
    words = re.findall(r"[\u3400-\u9fff]+|[a-zA-Z0-9À-ž][a-zA-Z0-9À-ž.+_-]*",
                       unicodedata.normalize("NFKC", question))
    terms = []
    skip = {"an", "and", "are", "how", "the", "this", "which", "what", "with", "from", "does",
            "that", "have", "paper", "papers", "work", "for", "can", "was", "did", "has", "you"}
    for word in words:
        if "\u3400" <= word[0] <= "\u9fff":
            if len(word) > 1:
                terms.extend(word[i:i+2] for i in range(len(word) - 1))
        elif len(word) > 1 and word.lower() not in skip:
            terms.append(word.rstrip("."))
    return list(dict.fromkeys(t for t in terms if t)) or [nfc(question).strip()]


def identifier_key(text):
    return re.sub(r"[-_ .‐‑–−]+", "", text.casefold())


def identifier_patterns(question, terms):
    """Whole Latin identifiers, accepting separator variants in either direction."""
    parts = list(terms)
    question = unicodedata.normalize("NFKC", question)
    pairs = r"(?<![A-Za-z0-9])(?=([A-Za-z0-9]+)[ _‐‑–−-]+([A-Za-z0-9]+))"
    for left, right in re.findall(pairs, question):
        if len(left) == 1 or any(c.isupper() or c.isdigit() for c in (left + right)[1:]):
            parts.append(left + right)
    keys = {identifier_key(t) for t in parts}
    sep = r"[-_ .‐‑–−]*"
    return {key: re.compile(r"(?<![a-z0-9à-ž])" + sep.join(map(re.escape, key)) + r"(?![a-z0-9à-ž])")
            for key in sorted(keys) if re.fullmatch(r"[a-z0-9à-ž]{2,80}", key)}


def question_rank(texts, terms, question):
    """Keep the leading literal results and reserve space for rare whole identifiers.

    The complete order is independent of pagination. A spelling variant never
    changes the page identity. Ties keep the literal order, then the path.
    """
    literal = rank(texts, terms)
    weights = defaultdict(float)
    matches = defaultdict(list)
    patterns = identifier_patterns(question, terms)
    if not patterns:
        return literal, matches
    found_by_token = {token: [] for token in patterns}
    for key, text in texts.items():
        folded = unicodedata.normalize("NFKC", text).casefold()
        # An identifier cannot match if it is absent even with all allowed
        # separators removed. Keep the original boundary check for every survivor.
        compact = folded
        for sep in "-_ .‐‑–−":
            compact = compact.replace(sep, "")
        for token, pattern in patterns.items():
            if token in compact and pattern.search(folded):
                found_by_token[token].append(key)
    for token, found in found_by_token.items():
        for key in found:
            weights[key] += 1 / len(found)
            matches[key].append(token)
    union = list(dict.fromkeys(literal + sorted(weights)))
    by_rare = sorted(union, key=lambda key: -weights[key])
    return list(dict.fromkeys(literal[:7] + by_rare)), matches


def page_name(key):
    """For a paper also recognize its name without the trailing author-year citation."""
    stem = unicodedata.normalize("NFKC", key.rsplit("/", 1)[-1])
    return re.sub(r" \([^()]*\b\d{4}[a-z]?\)$", "", stem)


def direct_name(name, key, text):
    """Only complete catalog names count. A summary phrase is not an alias."""
    text = unicodedata.normalize("NFKC", text).casefold()
    if name not in text:
        return False
    if name in (page_name(key).casefold(), unicodedata.normalize("NFKC", key.rsplit("/", 1)[-1]).casefold()):
        return True
    if key == "Home":
        return False
    for row in text.splitlines():
        if "]] — " in row:
            aliases = row.partition(" · aliases: ")[2].rpartition(" · updated ")[0]
        else:
            aliases = row.partition("]] · ")[2]
        if aliases and name in aliases.split("; "):
            return True
    return False


def evidence_order(files, texts, terms, ranked, identifiers, *, question=None):
    """Supplement longer questions with visible prose. Return keys and matched terms only.

    The input is the checked wiki/ inventory. Use a single page of working text,
    keep the two strongest index entries, and retain the relative order of
    surviving first-page entries. Offset and limit never affect selection.
    """
    from .reader import evidence_lines

    words = list(dict.fromkeys(nfc(t).casefold() for t in terms))
    if question and terms == question_terms(question):
        name = unicodedata.normalize("NFKC", question).strip().rstrip("?").strip().casefold()
        direct = [k for k in ranked if direct_name(name, k, texts[k])]
        if direct:
            return list(dict.fromkeys(direct + ranked)), {}
    if len(words) < 4 or not texts:
        return ranked, {}
    paths = {k: ("wiki/Home" if k == "Home" else k) + ".md" for k in texts}
    if set(paths.values()) != set(files):
        raise ValueError("Inventory changed. Retry after sync")
    lengths, body, metadata = {}, {}, {}
    prose_df, index_df = Counter(), Counter()
    for key, name in paths.items():
        lines = files[name].read_text(encoding="utf-8").splitlines()
        visible = (v for _, v in evidence_lines(lines) if not CHECK_LOCATOR.search(v) or not private_locator(v))
        prose = nfc("\n".join(visible)).casefold()
        lengths[key] = len(prose)
        hits = {w: count for w in words if (count := prose.count(w))}
        if hits:
            body[key] = hits
            prose_df.update(hits.keys())
        row = texts[key].casefold()
        metadata[key] = [w for w in words if w in row]
        index_df.update(metadata[key])

    size = len(texts)
    average = sum(lengths.values()) / size or 1
    whole_df = Counter(t for tokens in identifiers.values() for t in tokens)

    def idf(count):
        return log((size + 1) / (count + 0.5))

    def score(key):
        # Saturate repeated mentions and normalize for unequal article lengths.
        norm = 1.5 * (0.25 + 0.75 * lengths[key] / average)
        prose = sum(idf(prose_df[t]) * n / (n + norm) for t, n in body.get(key, {}).items())
        index = sum(idf(index_df[t]) for t in metadata[key])
        tokens = identifiers.get(key, ())
        names = sum(idf(whole_df[t]) + log(size) / whole_df[t] for t in tokens)
        if tokens:
            # A dedicated entry and its paper can share an identifier. A
            # mention in an unrelated summary should not eclipse either one.
            if identifier_key(page_name(key)) in tokens:
                names += log(size)
        return prose + 0.25 * index + names

    mixed = sorted(set(ranked).union(body), key=lambda k: (-score(k), k))
    chosen = list(dict.fromkeys(ranked[:2] + mixed))[:10]
    earlier = [k for k in ranked[:10] if k in chosen]
    return list(dict.fromkeys(earlier + chosen + ranked + mixed)), body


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


def current_index(root, verify=False, *, inventory_out=None):
    """Check coverage on every lookup. Rebuild in memory when suspect or requested."""
    root = root.resolve()
    path = root / INDEX
    text = read_file(root, INDEX) if path.is_file() else ""
    verify = verify or private_locator(text)
    files, newer = inventory(root, path.stat().st_mtime_ns if text and not verify else None)
    if inventory_out is not None:
        inventory_out.update(files)
    rows = {} if verify else page_lines(text)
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


def search(index_text, terms, *, limit=10, offset=0, question=None, explain=False, files=None):
    """Return original rows, full coverage information and a manual fallback."""
    rows = page_lines(index_text)
    texts = {r: "\n".join(lines).lower() for r, lines in rows.items()}
    ranked, matches = question_rank(texts, terms, question) if question else (rank(texts, terms), {})
    evidence = {}
    if question and files is not None:
        ranked, evidence = evidence_order(files, texts, terms, ranked, matches, question=question)
    end, label = window(len(ranked), offset, limit)
    out = [label]
    if not ranked:
        out.append("Check aliases and bilingual terms in the full Catalog, Summaries and wiki/ text.")
    for key in ranked[offset:end]:
        out.extend(rows[key])
        if explain:
            why = [t for t in terms if nfc(t).lower() in texts[key]]
            out.append("  Literal: %s · whole identifiers: %s" %
                       (", ".join(why) or "—", ", ".join(matches.get(key, ())) or "—"))
            if key in evidence:
                out.append("  Visible body terms: " + ", ".join(evidence[key]))
    return "\n".join(out) + "\n"
