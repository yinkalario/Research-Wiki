"""Check an intake against pre-write intent and immutable inputs, not just current metadata."""
import re

from . import records, retrieval
from .integrity import canonical, checked_digest, content, fields, local, page, parse, require, sha, strings
from .rules import read_file
from .reader import narrative

MANIFEST = "_system/manifest.json"
ACTIVE = {"new", "update", "disputed"}


def entries(root):
    text = read_file(root, MANIFEST)
    m = parse(text)
    merged = dict(m["sources"])
    require(not set(merged).intersection(m.get("external_sources", {})), "ambiguous source identity")
    merged.update(m.get("external_sources", {}))
    return text, merged, m.get("zotero_items", {})


def plan(root, spec):
    fields(spec, {"ref", "hash", "terms", "outcome", "pages"}, {"external", "duplicate_of", "canonical_id"})
    ref, wanted = spec["ref"], checked_digest(spec["hash"])
    external = ref.startswith("zotero:")
    require(external == ("external" in spec), "external state expectations required only for Zotero")
    if external:
        fields(spec["external"], {"parent", "annotations", "classification"})
        require(re.fullmatch(r"zotero:user:\d+:[A-Z0-9]{8}:" + wanted[7:], ref),
                "attachment identity must include the received hash")
    else:
        existing = local(root, ref, {"raw"}, exists=False)
        require(not existing.exists() or content(existing) == wanted, "raw collision, keep both versions")
    strings(spec["terms"])
    outcome = spec["outcome"]
    require(outcome in ACTIVE | {"reuse", "no_material", "duplicate"} and
            (outcome == "duplicate") == ("duplicate_of" in spec), "select a valid disposition or reuse")
    docs = spec["pages"]
    require(isinstance(docs, dict) and bool(docs) == (outcome in ACTIVE),
            "compilation needs target pages, duplicate/reuse/no_material must not compile")
    old = {}
    for rel, target in docs.items():
        fields(target, {"change", "locator"}, {"aliases", "links", "keep"})
        require(target["change"] in ("new", "update") and rel.endswith(".md"), "expected new or update page")
        strings([target["locator"]])
        path = local(root, rel, {"wiki"}, exists=False)
        require(path.exists() == (target["change"] == "update"), "check existing target " + rel)
        for key in ("aliases", "links", "keep"):
            strings(target.get(key, []), empty=True)
        if path.exists():
            old[rel] = content(path)
            body = narrative(path.read_text(encoding="utf-8"))
            for quote in target.get("keep", []):
                require(quote in body, rel + " missing pre-change text")
    text, sources, _ = entries(root)
    recorded = sources.get(ref)
    require(not recorded or recorded["content_hash"] == wanted, "cannot replace an existing identity")
    complete = {key for key, item in sources.items() if item.get("content_hash") == wanted and
                item.get("ingest_status", "complete") == "complete"}
    if outcome == "reuse":
        require(ref in complete, "reuse needs an existing completed byte match")
    elif outcome == "duplicate":
        require(spec["duplicate_of"] in complete - {ref}, "duplicate needs another completed byte match")
    else:
        require(not complete, "already compiled or resolved bytes, reuse or register a duplicate")
    terms = spec["terms"] + [wanted] + ([spec["canonical_id"]] if spec.get("canonical_id") else [])
    found = records.candidates(text, terms)
    index, warning = retrieval.current_index(root, verify=True)
    require(not warning, "reconcile the index before intake")
    pages = retrieval.rank(retrieval.page_texts(index), terms)
    return dict(prior=old, exact=sorted(complete), possible_records=[r["key"] for r in found],
                possible_pages=pages, previous={k: v["content_hash"] for k, v in sources.items()},
                reused=sha(canonical(recorded)) if outcome == "reuse" else None)


def check(root, spec, before, observed=None):
    """Observed hashes come from a fresh adapter read, never from stored metadata."""
    _, sources, items = entries(root)
    ref, want, outcome = spec["ref"], spec["hash"], spec["outcome"]
    for key, previous in before["previous"].items():
        require(sources.get(key, {}).get("content_hash") == previous, "lost or replaced earlier source " + key)
    same = {key for key, row in sources.items() if row.get("content_hash") == want}
    allowed = {k for k, h in before["previous"].items() if h == want} | {ref}
    require(same == allowed, "missing, changed or unexpectedly duplicated evidence " + ref)
    record = sources[ref]
    result = {"ref": ref, "registered": True, "disposition": outcome}
    if ref.startswith("raw/"):
        require(content(local(root, ref, {"raw"})) == want, "original bytes differ " + ref)
        field = "sources"
    else:
        field = "source_refs"
        require((observed or {}).get(ref) == want, "fresh attachment unavailable or digest differs " + ref)
        state = spec["external"]
        parent = ":".join(ref.split(":")[:3] + [record["item_key"]])
        item = items.get(parent, {})
        require(parent == state["parent"] and ref in item.get("source_refs", []), "wrong selected version or parent")
        require(record.get("ingest_status") == "complete", "external compilation incomplete")
        require(record["annotations"]["status"] == state["annotations"], "annotation state mismatch")
        require(item.get("classification_status") == state["classification"], "classification state mismatch")
        result.update(observed=True, compilation="complete", annotations=state["annotations"],
                      classification=state["classification"], live_membership="not checked")
    if "canonical_id" in spec:
        require(record.get("canonical_id") == spec["canonical_id"], "wrong canonical identifier")
    if outcome == "reuse":
        require(sha(canonical(record)) == before["reused"], "re-delivery changed the original record")
        return result
    require(record.get("disposition") == outcome, "wrong disposition")
    if outcome == "duplicate":
        require(record["duplicate_of"] == spec["duplicate_of"], "wrong duplicate target")
    for action, key in (("new", "pages_created"), ("update", "pages_updated")):
        expected = sorted(p for p, target in spec["pages"].items() if target["change"] == action)
        require(sorted(record.get(key, [])) == expected, "unexpected compilation scope " + key)
    if spec["pages"]:
        index, warning = retrieval.current_index(root, verify=True)
        require(not warning, "stale index, rebuild and inspect")
        rows = retrieval.page_texts(index)
    for rel, target in spec["pages"].items():
        fm, body = page(root, rel, "wiki")
        body = narrative(body)
        require(content(root / rel) != before["prior"].get(rel), "unchanged target " + rel)
        require(ref in (fm.get(field) or []) and target["locator"] in body, rel + " wrong source or locator")
        row = rows.get(rel.removesuffix(".md"), "")
        require(row and all(a in (fm.get("aliases") or []) and a.lower() in row
                            for a in target.get("aliases", [])), rel + " unindexed page or alias")
        for line in target.get("keep", []):
            require(line in body, rel + " protected passage changed")
        for dest in target.get("links", []):
            local(root, dest, {"wiki"})
            mark = dest.removesuffix(".md")
            pattern = r"\[\[(?:" + re.escape(mark) + "|" + re.escape(mark.split("/")[-1]) + r")(?:\.md)?(?:[#|\]])"
            require(re.search(pattern, body), rel + " missing link to " + dest)
    return result
