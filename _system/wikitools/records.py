"""Read-only discovery in the original manifest and append-only operation log."""
from collections import defaultdict
from datetime import date
import json
import re

from .index import nfc
from .reader import headings
from .retrieval import window
from .rules import read_file

MAPS = ("sources", "external_sources", "zotero_items")
ARXIV = re.compile(r"(?:(?:arxiv:|10\.48550/arxiv\.|https?://(?:www\.)?arxiv.org/(?:abs|pdf)/)\s*)?"
                   r"(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v\d+)?(?:\.pdf)?/?")
DOI = re.compile(r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+)")
LOG = re.compile(r"(\d{4}-\d\d-\d\d) — (.+)")


def fold(text):
    return " ".join(nfc(text).casefold().split())


def identity(text):
    """An arXiv family, DOI or byte identity is a search key only."""
    text = fold(text)
    doi = DOI.fullmatch(text)
    if doi:
        text = doi[1]
    arxiv = ARXIV.fullmatch(text.split("?")[0].split("#")[0])
    if arxiv:
        return "arxiv:" + arxiv[1]
    if doi:
        return text
    sha = re.fullmatch(r"(?:sha256:)?([a-f0-9]{64})", text)
    if sha:
        return "sha256:" + sha[1]
    return text


def unique_map(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest field or record " + key)
        result[key] = value
    return result


def identifiers(key, rec):
    yield key
    if key.startswith("zotero:"):
        yield key.split(":")[3]
    for name in ("attachment_key", "item_key", "canonical_id", "source_url",
                 "content_hash", "payload_hash", "open_uri"):
        if rec.get(name):
            yield rec[name]


def linked(key, rec):
    yield from rec.get("source_refs", [])
    for name in ("duplicate_of", "merged_into", "source_ref"):
        if rec.get(name):
            yield rec[name]
    if rec.get("item_key") and key.startswith("zotero:"):
        yield ":".join(key.split(":")[:3] + [rec["item_key"]])


def candidates(text, terms):
    """Find every direct hit, then expand by exact links, titles, hashes and identifiers."""
    if not terms or any(not s.strip() for s in terms):
        raise ValueError("Supply an identifier, title fragment or raw path")
    queries = {identity(s) for s in terms}
    fragments = {fold(s) for s in terms}
    data = json.loads(text, object_pairs_hook=unique_map)
    if not isinstance(data, dict) or "sources" not in data or data.get("version") not in (1, 2):
        raise ValueError("Expected a version 1 or 2 manifest")
    records, direct, edges = {}, set(), defaultdict(set)
    for section in MAPS:
        rows = data.get(section, {})
        if not isinstance(rows, dict) or (section not in data and data["version"] == 2):
            raise ValueError("Missing or malformed map " + section)
        for key, rec in rows.items():
            if not isinstance(rec, dict) or key in records or not key:
                raise ValueError("Bad or ambiguous manifest record " + key)
            records[key] = (section, rec)
            try:
                fields = {identity(v) for v in identifiers(key, rec)}
                labels = [fold(rec.get("title") or ""), fold(key)]
                if section == "sources":
                    labels.extend(fold(p) for p in rec.get("pages_created", []))
                if fields & queries or any(q in label for label in labels for q in fragments):
                    direct.add(key)
                refs = list(linked(key, rec))
                if not isinstance(rec.get("source_refs", []), list):
                    raise ValueError("Malformed source_refs")
                refs += [identity(rec[f]) for f in ("canonical_id", "content_hash", "title") if rec.get(f)]
                for ref in refs:
                    if not isinstance(ref, str) or not ref:
                        raise ValueError("Invalid link")
                    edges[key].add(ref)
                    edges[ref].add(key)
            except (TypeError, IndexError, AttributeError, ValueError) as exc:
                raise ValueError("Malformed record " + key) from exc
    found, queue = set(direct), list(direct)
    while queue:
        for ref in edges[queue.pop()] - found:
            queue.append(ref)
            found.add(ref)
    rows = [{"map": section, "key": key, "match": "direct" if key in direct else "related",
             "record": rec} for key, (section, rec) in records.items() if key in found]
    return sorted(rows, key=lambda r: r["match"])


def manifest(root, terms, *, offset=0, limit=10, as_json=False):
    rows = candidates(read_file(root, "_system/manifest.json"), terms)
    direct = sum(r["match"] == "direct" for r in rows)
    end, info = window(len(rows), offset, limit)
    if as_json:
        return json.dumps(dict(total=len(rows), direct=direct, next_offset=end if end < len(rows) else None,
                               records=rows[offset:end]), ensure_ascii=False) + "\n"
    out = ["_system/manifest.json · %s · %d direct · %d related" % (info, direct, len(rows)-direct)]
    if len(rows) > 1:
        out.append("Multiple candidates. Compare versions and hashes before deciding. Use --all --json for records.")
    if not rows:
        out.append("No match. Try title variants, raw path, identifiers and hash. This does not prove novelty.")
    for row in rows[offset:end]:
        rec = row["record"]
        out.append("%s %s[%s]" % (row["match"], row["map"], json.dumps(row["key"], ensure_ascii=False)))
        fields = ("title", "canonical_id", "paper_version", "content_hash", "item_key", "attachment_key",
                  "ingest_status", "disposition", "duplicate_of", "source_ref", "source_refs", "merged_into",
                  "classification_status", "inbox_status")
        out.append("  " + " · ".join(k + "=" + str(rec[k]) for k in fields if k in rec and rec[k] is not None))
        if "annotations" in rec:
            if not isinstance(rec["annotations"], dict):
                raise ValueError("Malformed annotations")
            out.append("  annotations=" + str(rec["annotations"].get("status", "?")))
    return "\n".join(out) + "\n"


def log(root, terms=(), *, operation=None, day=None, since=None, until=None, full=False, offset=0, limit=10):
    if day and (since or until):
        raise ValueError("Use --date or a range")
    lo, hi = date.fromisoformat(day or since or "0001-01-01"), date.fromisoformat(day or until or "9999-12-31")
    if lo > hi or any(not t.strip() for t in terms):
        raise ValueError("Invalid range or empty log search")
    lines = read_file(root, "_system/log.md").splitlines(keepends=True)
    entries = []
    for n, depth, title in headings(lines):
        if depth != 2:
            continue
        match = LOG.fullmatch(title)
        if not match:
            raise ValueError("Unrecognized operation heading at _system/log.md:%d" % n)
        entries.append((n, date.fromisoformat(match[1]), match[2].split("|")[0].strip()))
    hits = []
    end = len(lines)
    for n, when, op in reversed(entries):
        entry = "".join(lines[n-1:end])
        if (lo <= when <= hi and (not operation or fold(operation) == fold(op))
                and all(fold(term) in fold(entry) for term in terms)):
            hits.append("_system/log.md:%d-%d %s" % (n, end, entry.rstrip() if full else lines[n-1].strip()))
        end = n-1
    end, info = window(len(hits), offset, limit)
    return "\n".join([info + " · reverse append order"] + hits[offset:end]) + "\n"
