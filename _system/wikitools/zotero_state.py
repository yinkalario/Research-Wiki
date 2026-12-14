"""Cross-check registered Zotero state. No adapter, live lookups or writes."""
import re

from .common import valid_date
from .reader import headings, visible_lines

ITEM = re.compile(r"zotero:user:(\d+):([A-Z0-9]{8})")
KEY = re.compile(r"[A-Z0-9]{8}")
WAIVER = re.compile(r"(\d{4}-\d\d-\d\d) — Annotation waiver \| (owner approved|revoked) \| "
                    r"(zotero:user:\d+:[A-Z0-9]{8}:[a-f0-9]{64}) \| (\S.*)")
MEMBERSHIPS = ("memberships_before", "planned_add", "planned_remove", "memberships_after")


def concrete(value):
    if not isinstance(value, str):
        return False
    label = re.sub(r"<!--.*?(?:-->|\Z)", "", value, flags=re.S).strip().casefold()
    label = label.strip(" -*_\t`.")
    return bool(re.search(r"\w", label)) and label not in {"unknown", "n/a", "pending", "none", "tbd", "todo"}


def waivers(log):
    """Last explicit decision for exactly this version. Does not change failed to complete."""
    active = {}
    lines = log.splitlines()
    sections = [(n, title) for n, level, title in headings(lines) if level <= 2]
    for i, (n, label) in enumerate(sections):
        match = WAIVER.fullmatch(label)
        if match and valid_date(match[1]) and lines[n-1].startswith("## "):
            end = sections[i+1][0]-1 if i+1 < len(sections) else len(lines)
            detail = any(concrete(line) for _, line in visible_lines(lines[n:end])
                         if not line.lstrip().startswith(("#", ">")))
            if match[2] == "owner approved" and concrete(match[4]) and detail:
                active[match[3]] = match[1]
            else:
                active.pop(match[3], None)
    return active


def list_field(record, name, error, *, keys=False):
    values = record.get(name)
    if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip()
                                           or (keys and not KEY.fullmatch(v)) for v in values):
        error(name + " must be a list of " + ("collection keys" if keys else "nonempty strings"))
        return set()
    if len(set(values)) != len(values):
        error(name + " contains duplicates")
    return set(values)


def check_items(items, external, cfg, waived, report):
    """Validate the selected scope only. A retained older snapshot need not be selected."""
    candidates = cfg["inbox"] if cfg else set()
    inbox = candidates if len(candidates) == 1 else set()
    account = cfg.get("account") if cfg else None
    for key, row in items.items():
        def error(message):
            report("E-MANIFEST", key, message)

        match = ITEM.fullmatch(key)
        if not match:
            error("key is not zotero:user:<id>:<item>")
        elif account and match[1] != account:
            error("item account differs from the configured personal account")
        refs = list_field(row, "source_refs", error)
        before, add, remove, after = [list_field(row, name, error, keys=True) for name in MEMBERSHIPS]
        status, state = row.get("classification_status"), row.get("inbox_status")
        target = row.get("merged_into")
        updated = row.get("updated_at")
        if not valid_date(updated):
            error("updated_at must be an ISO date")
        if status not in ("pending", "complete", "needs_review", "failed"):
            error("undefined classification_status")
        elif status != "complete":
            report("W-PENDING", key, "classification " + status)
        if state not in ("present", "removed", "not_applicable"):
            error("undefined inbox_status")
        if add & remove:
            error("same membership in planned_add and planned_remove")
        if target is not None:
            if not isinstance(target, str) or not ITEM.fullmatch(target) or target == key or target not in items:
                error("merged_into is not another registered zotero_items key")
            elif items[target].get("merged_into") is not None or (match and ITEM.fullmatch(target)[1] != match[1]):
                error("merged_into must name an unmerged keeper in the same account")
            if status != "complete" or state != "not_applicable" or add or remove or after:
                error("merged item is not a tombstone (complete, not_applicable, no planned or current memberships)")
        elif status == "complete":
            if not refs:
                error("complete classification lacks selected source_refs")
            if not concrete(row.get("rules_revision")) or not concrete(row.get("reason")):
                error("complete classification lacks rules_revision or reason")
            if add - after:
                error("complete but planned_add not in memberships_after: %s" % sorted(add - after))
            # Before a separate Inbox removal, its planned delta need not have happened yet.
            expected = (before | add) - remove
            if state == "present":
                expected |= inbox
            if state in ("removed", "not_applicable") or (state == "present" and inbox):
                unresolved = candidates if len(candidates) > 1 else set()
                if expected - unresolved != after - unresolved:
                    error("completed classification requires readback matching the intended delta")
        if state == "removed" and status != "complete":
            error("Inbox removed before classification completed")
        if (state == "removed" and not inbox) or (state == "present" and len(candidates) > 1):
            report("W-SCOPE", key, "cannot verify membership without a unique configured Inbox")
        if state in ("removed", "not_applicable") and after & inbox:
            error("Inbox state contradicts memberships_after")
        if state == "present" and (after or status == "complete") and inbox and not after & inbox:
            error("present Inbox absent from membership readback")
        if state == "not_applicable" and target is None and (before | add | remove) & inbox:
            error("Inbox marked not_applicable but included in the operation")
        if cfg:
            if (add | remove) & cfg["protected"]:
                error("planned change touches a protected collection root or a recorded descendant")
            if add - cfg["managed"]:
                report("W-SCOPE", key, "planned_add outside the managed tree: %s" % sorted(add - cfg["managed"]))
            if remove - cfg["managed"] - candidates:
                report("W-SCOPE", key, "planned_remove outside Inbox/managed tree: %s" %
                       sorted(remove - cfg["managed"] - candidates))

        for ref in sorted(refs):
            rec = external.get(ref)
            if rec is None:
                error("source_refs entry is not a registered external source")
                continue
            if match and (not ref.startswith("zotero:user:" + match[1] + ":") or rec.get("item_key") != match[2]):
                error("source_refs account or parent mismatch: " + ref)
            if state != "removed":
                continue
            ann = rec.get("annotations")
            ann = ann if isinstance(ann, dict) else {}
            if rec.get("ingest_status") != "complete" or not valid_date(rec.get("ingested_at")):
                error("Inbox removed before compilation: " + ref)
            elif valid_date(updated) and rec["ingested_at"] > updated:
                error("selected compilation is later than the recorded removal state: " + ref)
            elif rec.get("disposition") in ("new", "update", "disputed") and not any(
                    isinstance(p, str) and p.startswith("wiki/") and p != "wiki/Home.md"
                    for name in ("pages_created", "pages_updated") if isinstance(rec.get(name), list) for p in rec[name]):
                error("Inbox removed without recorded compilation pages: " + ref)
            if ann.get("status") != "complete":
                if ann.get("status") != "failed" or ref not in waived or (valid_date(updated) and waived[ref] > updated):
                    error("Inbox removed before annotation completion or scoped waiver: " + ref)
            elif not valid_date(ann.get("checked_at")):
                error("Inbox removed without a dated annotation check: " + ref)
            elif valid_date(updated) and ann["checked_at"] > updated:
                report("W-PENDING", key, "later annotation check, verify the original removal in the log: " + ref)

    for ref, rec in external.items():
        parts = ref.split(":")
        if len(parts) != 5:
            continue
        if account and parts[2] != account:
            report("E-MANIFEST", ref, "attachment account differs from the configured personal account")
        parent = rec.get("item_key")
        if not isinstance(parent, str) or not KEY.fullmatch(parent):
            report("E-MANIFEST", ref, "invalid item_key")
        elif ":".join(parts[:3] + [parent]) not in items:
            report("W-PENDING", ref, "no zotero_items record for this account and item " + parent)
