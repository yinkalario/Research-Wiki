# Reference: manifest v2 fields

`_system/manifest.json` has `version: 2`, `last_updated`, `sources`, `external_sources` and `zotero_items`. Keep every v1 `sources` record and key intact; a v1 manifest reads missing maps as empty, and its root is upgraded before external records are written. Never invent historical coverage. STATE holds unfinished multi-item work, not a second manifest. Lint (E-MANIFEST) checks shapes and enumerations.

## `sources` (Vault raw)

Key: the Vault-relative raw path.

```json
{"source_url": null, "canonical_id": null, "content_hash": "sha256:<hex>",
 "captured_at": "YYYY-MM-DD", "ingested_at": "YYYY-MM-DD",
 "disposition": "new|update|disputed|no_material|duplicate", "pages_created": [], "pages_updated": []}
```

The key must lie under `raw/`; an Inbox copy is never registered (K2 clears an exact re-delivery). `canonical_id` holds a DOI, arXiv ID or similar, else null. `duplicate_of` (with disposition `duplicate`, never one without the other) names a registered raw key or external reference with the same hash, for a second raw file kept on purpose. Annotation snapshots add `snapshot_kind: zotero_annotations`, `source_ref` and `payload_hash`.

## `external_sources` (Zotero attachments)

Key: `zotero:user:<user-id>:<attachment-key>:<sha256-hex>` (full 64-character digest, no prefix).

```json
{"provider": "zotero", "library": {"type": "user", "id": "<stable-account-user-id>"},
 "item_key": "<parent-or-standalone-key>", "attachment_key": "<key>", "title": "",
 "canonical_id": null, "source_url": null, "paper_version": null,
 "content_hash": "sha256:<64-hex>", "open_uri": "zotero://open-pdf/library/items/<key>",
 "captured_at": "YYYY-MM-DD", "ingested_at": null, "ingest_status": "incomplete",
 "disposition": null, "duplicate_of": null, "pages_created": [], "pages_updated": [],
 "coverage": {"mode": "standard", "text_pages": [], "visual_pages": [], "sections": [], "deferred": []},
 "annotations": {"status": "not_checked", "checked_at": null, "snapshot_paths": []}}
```

- `ingest_status`: `incomplete|complete`; set `ingested_at` only after durable compilation or a verified duplicate or no-material outcome. `disposition`: `new|update|disputed|no_material|duplicate`, null while incomplete.
- Coverage `mode`: `standard|deep|exhaustive`; page arrays hold actual 1-based physical PDF pages. A duplicate may have empty coverage and inherit evidence only through its verified `duplicate_of`, which must reach a complete record with the same hash, without self-reference or cycles.
- `annotations.status`: `not_checked|complete|failed`. Complete with no snapshots is valid when nothing was used. A waiver of a failed read names the scope and the user's decision in the log and keeps `failed`.

## `zotero_items` (classification state)

Key: `zotero:user:<user-id>:<item-key>`, the parent item, or the attachment for a standalone PDF.

```json
{"source_refs": [], "classification_status": "pending", "rules_revision": null,
 "memberships_before": [], "planned_add": [], "planned_remove": [], "memberships_after": [],
 "inbox_status": "present", "reason": "", "updated_at": "YYYY-MM-DD"}
```

Status `pending|complete|needs_review|failed`; Inbox `present|removed|not_applicable`; memberships are collection keys. Persist the intended delta and pre-write memberships before external writes; append completed before/after deltas to the log before replacing a record for a later operation. `source_refs` names the selected attachment scope only. Tombstones (`merged_into`): `reference/zotero-maintenance.md`.

## Annotation snapshots

An immutable Markdown file under `raw/other/` records the exact source reference and PDF hash, capture time, annotation and note keys, text, comment, color, physical page and original position or page label when available, and preserved assets; missing fields stay unknown, and notes without a page are labelled. `payload_hash` is computed over UTF-8 JSON with sorted keys, compact separators and records sorted by stable key, covering the source reference, selected content, positions and asset hashes but not capture time or sync counters; the normalized payload is kept in the snapshot for recomputation. The file also gets its own `content_hash`. An unchanged payload reuses its snapshot; a change makes a new file.
