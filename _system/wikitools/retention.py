"""Predeclared preservation checks. Human judgements bind both versions and their context."""
from collections import Counter
from pathlib import Path
import re

from .integrity import canonical, content, fields, local, require, sha, strings
from .reader import evidence_lines, page_text, ZONES
from .zones import section_table, plain

ANCHOR = re.compile(r"(?:^|\s)\^([A-Za-z0-9-]+)\s*$")


def read(root, path, area):
    local(root, path, {area})
    return page_text(root, path, area)


def body_lines(text):
    return dict(evidence_lines(text.splitlines()))


def identity(text):
    """Track names, registered identities, version bytes and evidence destinations."""
    from lint import Lint, evidence_tokens
    parser = Lint(Path("."))
    fm, body, problems = parser.parse_frontmatter(text)
    require(not problems or not text.startswith("---"), "invalid protected frontmatter")
    fm = fm or {}
    names = [fm.get("title")] + list(fm.get("aliases") or [])
    tokens = {"name " + value for value in names if value}
    header = text[:-len(body)] if body else text
    visible = "\n".join(body_lines(text).values())
    tokens.update("source " + s for s in evidence_tokens(parser, header + visible))
    tokens.update("material " + v for v in fm.get("material_hashes") or [])
    tokens.update("registered " + v for v in fm.get("materials") or [])
    for line in body_lines(text).values():
        m = ANCHOR.search(line)
        if m:
            tokens.add("anchor ^" + m[1])
    for name in ("Versions", "Archived versions"):
        table = section_table(body, name)
        if not table:
            continue
        for row in table[1:]:
            if name == "Versions" and len(row) >= 4:
                tokens.add("draft " + plain(row[1]) + " " + plain(row[3]))
            elif name == "Archived versions" and len(row) == 4:
                tokens.add("receipt " + " | ".join(plain(c) for c in row[:3]))
    return sorted(tokens)


def context(name, text, fragment):
    lines = body_lines(text)
    hits = [n for n, line in lines.items() if fragment in line]
    require(len(hits) == 1 and lines[hits[0]].count(fragment) == 1,
            name + " missing or ambiguous review passage. Compare the planned excerpts and visible text")
    n = hits[0]
    return dict(page=name, line=n, passage=fragment, context="\n".join(text.splitlines()[max(0, n-3):n+2]),
                document=sha(text.encode()))


def plan(root, spec):
    fields(spec, {"page", "into", "exact"}, {"review", "move"})
    name, targets, exact = spec["page"], spec["into"], spec["exact"]
    area = name.partition("/")[0]
    require(area in ZONES, "choose a compiled area")
    strings(targets)
    strings(exact, empty=True)
    require(exact or spec.get("review"), "protect explicit evidence")
    text = read(root, name, area)
    lines = body_lines(text)
    located = {}
    for phrase in exact:
        hits = [i for i, line in lines.items() if line == phrase]
        require(hits and phrase.strip(), name + " exact protection needs a complete existing line")
        located[phrase] = hits
    for target in targets:
        local(root, target, {area}, exists=False)
        require(target.endswith(".md"), "require a named destination page")
    reviews = []
    for item in spec.get("review", []):
        fields(item, {"from", "to", "target", "reason"}, {"history"})
        require(item["target"] in targets, "review destination must be in scope")
        strings([item["from"]])
        strings([item["to"]])
        strings([item["reason"]])
        if "history" in item:
            strings([item["history"]])
        reviews.append(context(name, text, item["from"]))
    moves = {}
    for old, new in spec.get("move", {}).items():
        origin = old.partition("/")[0]
        require(origin == "raw" or origin == area != "wiki", "only same-area evidence moves")
        require(old != new and old in text, "old evidence path missing")
        local(root, new, {origin}, exists=False)
        moves[old] = content(local(root, old, {origin}))
    return dict(positions=located, identity=identity(text), reviews=reviews, moved=moves,
                original=sha(text.encode()))


def compare(root, spec, before):
    area = spec["page"].partition("/")[0]
    after = {p: read(root, p, area) for p in spec["into"]}
    counts = Counter(line for text in after.values() for line in body_lines(text).values())
    names = set().union(*(identity(text) for text in after.values()))
    expected = set(before["identity"])
    for old, digest in before["moved"].items():
        new = spec["move"][old]
        require(content(local(root, new, {old.partition("/")[0]})) == digest and
                any(new in text for text in after.values()), "unverified evidence move " + new)
        expected = {token.replace(old, new) if token.startswith(("source ", "registered ")) else token
                    for token in expected}
    absent = sorted(expected-names)
    require(not absent, "%s missing protected identity. Check %d names, links, anchors or receipts against the plan"
            % (spec["page"], len(absent)))
    for phrase, positions in before["positions"].items():
        require(counts[phrase] >= len(positions),
                "%s lines %s lost or altered. Compare the original with the destination" % (spec["page"], positions))
    review = {}
    for old, row in zip(before["reviews"], spec.get("review", [])):
        target = row["target"]
        current = context(target, after[target], row["to"])
        if "history" in row:
            require(any(row["history"] in line for text in after.values() for line in body_lines(text).values()),
                    "missing correction history " + target)
        change = dict(before=old, after=current, reason=row["reason"], history=row.get("history"))
        review[sha(canonical(change))] = change
    require(len(review) == len(before["reviews"]), "repeated review mapping")
    return review


def check(root, spec, before, decisions=None):
    pending = compare(root, spec, before)
    for key, change in pending.items():
        decision = (decisions or {}).get(key, {})
        require(decision.get("approved") is True and isinstance(decision.get("reviewer"), str)
                and decision["reviewer"].strip() and isinstance(decision.get("basis"), str)
                and len(decision["basis"].strip()) >= 8,
                "review needed for %s line %d. Run verify.py inspect and compare both contexts" %
                (change["after"]["page"], change["after"]["line"]))
    return dict(page=spec["page"], verbatim=len(before["positions"]),
                identities=len(before["identity"]), reviewed=len(pending))
