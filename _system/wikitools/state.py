"""Keep the generated inventory line of `_system/STATE.md` current.

The line starts with `- Inventory (generated):` and is replaced in place; the rest of STATE is
written by hand. A STATE without that line is left alone. Output is deterministic.
"""
import json

STATE = "_system/STATE.md"
PREFIX = "- Inventory (generated):"
TYPES = [("source", "Sources"), ("concept", "Concepts"), ("entity", "Entities"),
         ("question", "Questions"), ("synthesis", "Syntheses")]


def inventory(lint, root):
    counts = {t: 0 for t, _ in TYPES}
    for rel in lint.pages:
        counts[lint.meta[rel].get("type")] = counts.get(lint.meta[rel].get("type"), 0) + 1
    parts = ", ".join("%d %s" % (counts.get(t, 0), label) for t, label in TYPES)
    line = "%s %d knowledge pages (%s)" % (PREFIX, len(lint.pages), parts)
    manifest = root / "_system/manifest.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            line += ", %d Vault raw records, %d Zotero attachment records" % (
                len(data.get("sources") or {}), len(data.get("external_sources") or {}))
        except ValueError:
            pass
    return line + "."


def build(lint, root):
    """Return the new STATE text, or None when STATE has no generated line."""
    path = root / STATE
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    hits = [i for i, l in enumerate(lines) if l.startswith(PREFIX)]
    if not hits:
        return None
    lines[hits[0]] = inventory(lint, root)
    return "\n".join(lines)
