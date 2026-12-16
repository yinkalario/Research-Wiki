"""Resolve card declarations into a reproducible Markdown reading list.

Only rule files are eligible. Paths in Markdown bodies and data pages are
never interpreted as dependencies. No YAML parser or persistent cache needed.
"""
import re
from collections import defaultdict
from pathlib import Path

DIRECTIVE = re.compile(r"(Loads|On [a-z][a-z0-9-]*): (.+)")
REF = re.compile(r"((?:(?:cards|templates|reference)/)?[A-Za-z0-9_-]+\.md)(?:#([\w.,-]+))?")
TASK = re.compile(r"([a-z][a-z0-9-]*)(?::([a-z][a-z0-9,-]*))?")
AREAS = {"contracts.md", "knowledge.md", "projects.md", "students.md", "presentations.md", "outputs.md",
         "zotero.md", "zotero-collections.md", "DECISIONS.md", "STATE.md"}


def read_file(root, rel):
    base = Path(root).resolve()
    path = (base / rel).resolve()
    if not path.is_relative_to(base) or path != base / rel:
        raise ValueError("Rule paths must be ordinary files within the Vault: " + rel)
    return path.read_text(encoding="utf-8")


def directives(text, card):
    """Read only the declaration block following the title."""
    lines = text.strip().splitlines()
    if not lines or not lines[0].startswith("# "):
        raise ValueError(card + ": missing card title")
    result = {}
    end = False
    for line in lines[1:]:
        if not line.strip():
            if result:
                end = True
            continue
        if end:
            if line.startswith(("Loads:", "On ")):
                raise ValueError(card + ": put all load declarations together")
            continue
        m = DIRECTIVE.fullmatch(line)
        if not m:
            raise ValueError(card + ": invalid load declaration: " + line)
        label, tokens = m.groups()
        key = "" if label == "Loads" else label[3:]
        if key in result or key == "all":
            raise ValueError(card + ": repeated or reserved action " + label)
        result[key] = tokens.split() if tokens != "-" else []
    if not result or next(iter(result)) != "":
        raise ValueError(card + ": expected Loads first")
    return result


def bundle(root, tasks, *, entry=False, after=(), strict=False):
    """Return (text, diagnostics). Refuse partial or cyclic bundles."""
    root = Path(root)
    cache, notes = {}, []

    def read(rel):
        if rel not in cache:
            cache[rel] = read_file(root, rel)
            if not cache[rel].strip():
                raise ValueError("Empty rule file: " + rel)
        return cache[rel]

    def warn(message):
        if strict:
            raise ValueError(message)
        if message not in notes:
            notes.append(message)

    def plan(requested, previous=False):
        cards = {}
        selectors = defaultdict(set)

        def visit(name, chain):
            m = TASK.fullmatch(name)
            if not m:
                raise ValueError("Invalid task selector " + name)
            task, raw = m.groups()
            if task in chain:
                raise ValueError("Card cycle: " + " -> ".join(chain + [task]))
            rel = "_system/cards/" + task + ".md"
            text = read(rel)
            parts = directives(text, task)
            cards[rel] = text
            actions = set(raw.split(",")) if raw else set()
            unknown = actions - set(parts) - {"all"}
            if unknown:
                if previous:
                    raise ValueError("Cannot establish prior actions for " + name)
                warn(name + ": unknown action, reading all relevant rules")
                actions = {"all"}
            for action, tokens in parts.items():
                if action and action not in actions and "all" not in actions:
                    continue
                for token in tokens:
                    match = REF.fullmatch(token)
                    if not match:
                        raise ValueError("Unsafe or invalid rule reference: " + token)
                    path, heads = match.groups()
                    if path.startswith("cards/"):
                        if heads:
                            raise ValueError("Use a card name without headings: " + token)
                        visit(path[6:-3] + (":all" if "all" in actions else ""), chain + [task])
                    elif path in AREAS or path.startswith(("reference/", "templates/")):
                        selectors["_system/" + path].update(heads.split(",") if heads else [""])
                    else:
                        raise ValueError("Not a rule document: " + path)

        for task in requested:
            visit(task, [])
        chunks = {}
        if entry and not previous:
            chunks["AGENTS.md", 0] = read("AGENTS.md")
        if (root / "_system/owner.md").exists() or (root / "_system/owner.md").is_symlink():
            chunks["_system/owner.md", 0] = read("_system/owner.md")
        for path, body in cards.items():
            chunks[path, 0] = body
        for path, heads in selectors.items():
            blocks = re.split(r"(?m)(?=^## )", read(path))
            chosen = {0}
            if "" in heads:
                chosen.update(range(len(blocks)))
            for h in sorted(heads - {""}):
                matches = [i for i, s in enumerate(blocks) if s.startswith("## " + h)]
                if len(matches) != 1:
                    message = path + "#" + h + ": missing or ambiguous heading"
                    if previous:
                        raise ValueError(message)
                    warn(message + ", reading full file")
                    chosen.update(range(len(blocks)))
                else:
                    chosen.add(matches[0])
            for i in sorted(chosen):
                chunks[path, i] = blocks[i]
        return chunks

    before = plan(after, previous=True) if after else {}
    selected = plan(tasks)
    return "\n\n".join(value.strip() for key, value in selected.items() if key not in before) + "\n", notes


def check_cards(root):
    cards = sorted((root / "_system/cards").glob("*.md"))
    entry = read_file(root, "AGENTS.md").split("## Invariants")[0]
    named = re.findall(r"(?m)^\| [^|]+ \| ([a-z][a-z-]*) \|$", entry)
    if not named or sorted(named) != [path.stem for path in cards]:
        raise ValueError("AGENTS.md and available task cards disagree")
    for path in cards:
        if path.stat().st_size > 2500:
            raise ValueError(path.name + ": exceeds 2500 bytes")
        bundle(root, [path.stem + ":all"], entry=True, strict=True)
    return len(cards)
