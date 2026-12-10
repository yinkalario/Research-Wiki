"""Read-only, page-scoped review of the single-source/multiple-record warning."""

import json
import re
import unicodedata
from datetime import date

LEDGER = "_system/evidence-reviews.json"
HASH = re.compile(r"sha256:[0-9a-f]{64}")


def unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("duplicate JSON key %r" % key)
        values[key] = value
    return values


def valid_snapshot(snapshot):
    if not isinstance(snapshot, dict) or set(snapshot) != {"cited", "related"}:
        return False
    for sources in snapshot.values():
        if not isinstance(sources, dict):
            return False
        if any(not key or not isinstance(value, str) or not HASH.fullmatch(value)
               for key, value in sources.items()):
            return False
    return len(snapshot["cited"]) > 1 and snapshot["cited"].keys().isdisjoint(snapshot["related"])


def read_reviews(lint):
    if LEDGER not in lint.files:
        return {}
    try:
        ledger = json.loads(lint.read(LEDGER), object_pairs_hook=unique_keys)
        if (not isinstance(ledger, dict) or type(ledger.get("version")) is not int
                or ledger["version"] != 1 or not isinstance(ledger.get("reviews"), dict)):
            raise ValueError("expected version 1 and a reviews object")
    except ValueError as err:
        lint.add("E-EVIDENCE-REVIEW", LEDGER, str(err))
        return {}

    reviews = {}
    for page, entry in ledger["reviews"].items():
        try:
            if not isinstance(entry, dict) or not isinstance(entry.get("reviewed_on"), str):
                raise ValueError("expected a dated review record")
            when = entry["reviewed_on"]
            if date.fromisoformat(when).isoformat() != when:
                raise ValueError("expected YYYY-MM-DD")
            if not isinstance(entry.get("reason"), str) or not entry["reason"].strip():
                raise ValueError("missing review rationale")
            if not valid_snapshot(entry.get("evidence")):
                raise ValueError("expected at least two cited identities and valid SHA-256 digests")
        except ValueError as err:
            lint.add("E-EVIDENCE-REVIEW", LEDGER, "%s: %s" % (page, err))
            continue
        if page not in lint.pages:
            lint.add("W-EVIDENCE", page, "reviewed page is missing; reconcile its review record")
            continue
        reviews[page] = entry["evidence"]
    return reviews


def pointers(lint, page):
    local = {unicodedata.normalize("NFC", key) if key.startswith("students/") else key
             for key in lint.lst(page, "sources")}
    return local | set(lint.lst(page, "source_refs"))


def snapshot(lint, page):
    cited = pointers(lint, page)
    related = set()
    for neighbor in lint.inn[page] | lint.out[page]:
        if lint.meta.get(neighbor, {}).get("type") == "source":
            related.update(pointers(lint, neighbor))
    for registry in (lint.S, lint.E):
        for key, record in registry.items():
            if page in (record.get("pages_created") or []) or page in (record.get("pages_updated") or []):
                related.add(key)

    # Keep prior snapshots visible when the same attachment or parent item is re-ingested.
    parents = set()
    attachments = set()
    for key in cited | related:
        if key in lint.E:
            record = lint.E[key]
            library = str((record.get("library") or {}).get("id"))
            if record.get("item_key"):
                parents.add((library, record["item_key"]))
            attachments.add((library, record.get("attachment_key")))
    for key, record in lint.E.items():
        library = str((record.get("library") or {}).get("id"))
        if ((library, record.get("item_key")) in parents
                or (library, record.get("attachment_key")) in attachments):
            related.add(key)

    external = (cited | related) & lint.E.keys()
    for key in external:
        annotations = lint.E[key].get("annotations") or {}
        related.update(annotations.get("snapshot_paths") or [])
    for key, record in lint.S.items():
        if record.get("source_ref") in external:
            related.add(key)

    def hashes(keys):
        return {key: lint.evidence_hashes.get(key, lint.student.available.get(key)) for key in sorted(keys)}

    return {"cited": hashes(cited), "related": hashes(related - cited)}


def eligible(lint, page):
    meta = lint.meta.get(page, {})
    return meta.get("type") in ("concept", "entity") and meta.get("evidence_basis") == "single-source"


def changes(previous, current):
    details = []
    for group in ("cited", "related"):
        before, after = previous[group], current[group]
        for label, keys in (("added", after.keys() - before.keys()), ("removed", before.keys() - after.keys()),
                            ("changed or unavailable", {k for k in before.keys() & after.keys() if before[k] != after[k]})):
            if keys:
                details.append("%s %s: %s" % (group, label, ", ".join(sorted(keys))))
    return "; ".join(details)
