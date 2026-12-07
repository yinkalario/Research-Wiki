# Task card: Standard Ingest (one source)

Detailed rules: WORKFLOW sections 3–5 and 12; page rules: SCHEMA sections 3, 5 and 6. Open them when a step below is unclear, not by default. Zotero sources also follow `zotero-batch.md`.

1. **Capture and duplicate gate.** Store Vault raw under `raw/` or resolve the Zotero attachment; hash the bytes. Search `_system/manifest.json` for the hash, DOI/arXiv ID and title before reading deeply (`rg -n "<hash or id>" _system/manifest.json`). A completed same-hash record is a duplicate; an incomplete one is a resume target.
2. **Read** per "Standard Paper Ingest". Record actual text and visual coverage.
3. **Find candidates** from the index Catalog and `rg` in both languages. Open at most 5 pages in full.
4. **Decide disposition** (`new`, `update`, `disputed`, `no_material`) and the page plan. More than 10 page changes: list them and wait for the user.
5. **Write the Source page** from `_system/templates/source.md`.
6. **Integrate in place.** Put new evidence into the matching existing section of each Concept or Entity, rewrite the affected sentences of Definition/Current understanding, and fix counts the new source makes stale. Never append a dated section or any section after `Related Wiki pages`. Keep every existing citation unless it is wrong. Run the Concept pass and the Entity pass as separate questions. Keep Concept/Entity–Source links two-way.
7. **Bookkeeping.** Manifest record; `updated` dates on semantically changed pages; `python3 _system/build_index.py`; Home only if navigation changed; append to `log.md`; STATE only if an open item changed.
8. **Validate.** `python3 _system/lint.py`: no ERROR, and no new W-APPEND, W-SIZE or W-INJECT on touched pages (report any you leave). For each substantially rewritten page: `python3 _system/lint.py --compare-evidence HEAD "<page>"`; no evidence pointer may disappear silently.
9. **Report** disposition, evidence reference, created/updated pages by type (`none` where empty), review items, reading scope, snapshots and pending stages.
