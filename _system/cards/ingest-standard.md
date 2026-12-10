# Card: Standard Ingest or Promote (one source)

Loads: `_system/knowledge.md`, `_system/templates/source.md`; K2, K6 in `contracts.md`. Zotero: also `zotero-batch.md`. Deep or Exhaustive (user's request only): `reference/ingest-depth.md`.

1. **Hash** the delivered file mechanically, never fabricate one.
2. **Duplicate gate.** `rg` the hash, DOI or arXiv ID and title in `_system/manifest.json`; capture new Vault material in `raw/` only after it passes. Same hash, complete record: register this location with `duplicate_of` and skip reading (annotations, classification or a requested deeper reading still run). Same hash, incomplete: resume it. Same identifier, new hash: a new snapshot; keep both, check if the science changed.
3. **Read once**, covering the template; appendices only when needed. Trace each key claim to its locator and evidence; render pages only where layout matters or extraction fails. Incomplete extraction: stop and report.
4. **Plan.** Candidates from the Catalog and `rg` in both languages; at most 5 pages in full, others by summary. Disposition `new`, `update`, `disputed` or `no_material`. Each changed page must gain, correct or challenge something; over 10: list and wait (K5). `no_material`: keep evidence and manifest record, log it, change no page.
5. **Write** the Source page. Then ask separately: does it compile into a research problem or method family (Concept); does it release or use a named artifact meeting the Entity threshold?
6. **Integrate in place.** Put evidence into the matching section of each Concept or Entity, rewrite affected Current understanding, fix stale counts, keep valid citations and two-way links. Never add a dated section or one after `Related Wiki pages`.
7. **Bookkeeping.** Manifest record; `updated` on semantically changed pages; `python3 _system/build.py`; Home if navigation changed; log; STATE if an open item changed.
8. **Validate.** `python3 _system/lint.py`: no ERROR, no new W-APPEND or W-INJECT on touched pages; a new W-SIZE is reported with a split proposal (`knowledge.md`, Budgets). For each substantially rewritten page, `lint.py --compare-evidence HEAD "<page>"`: no pointer may vanish unexplained. Commit (K6), then clear a Vault inbox copy under K2.
9. **Report** disposition, evidence reference, pages by type (`none` where empty), review items, reading scope, pending stages; a strong match to a student's current problem: one private line (`students.md`, Reading suggestions), never on the Wiki.
