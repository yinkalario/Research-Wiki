# Reference: v3 section map

Protocol v4.0.0 replaced `SCHEMA.md` and `WORKFLOW.md`. Use this map to resolve old references in `log.md`, the manifest and Git history. DECISIONS keeps its section numbers.

| v3 | v4 |
|---|---|
| SCHEMA 1 System boundary | `knowledge.md` Layout; private areas in their files |
| SCHEMA 2–3 Page types, frontmatter | `knowledge.md` Layout, Frontmatter; templates; lint E-FM |
| SCHEMA 4 Language, naming, links | `AGENTS.md` Language; `knowledge.md` Wiki language, When to create; K5 |
| SCHEMA 5 Create and update | `knowledge.md` When to create; paper coverage in `templates/source.md` |
| SCHEMA 6–7 Provenance, inference, freshness | `knowledge.md` Provenance |
| SCHEMA 8 Lifecycle | `knowledge.md` (merge); K5 |
| SCHEMA 9 Token invariants, budgets | `knowledge.md` Budgets; cards |
| SCHEMA 10 Excluded | `DECISIONS.md` section 3 |
| SCHEMA 11 Manifest, Zotero evidence | `zotero.md`; `reference/manifest.md`; tombstones in `reference/zotero-maintenance.md` |
| SCHEMA 12 Students | `students.md`; evidence contract K1; privacy K4 |
| SCHEMA 13 Projects | `projects.md`; K1–K4 |
| SCHEMA 14 Presentations | `presentations.md` |
| WORKFLOW 1, 14 General rules, failure | `AGENTS.md` invariants |
| WORKFLOW 2 Orientation | `AGENTS.md` What to load; card load lines |
| WORKFLOW 3 Capture, inbox cleanup | `cards/ingest-standard.md` step 1; K2 |
| WORKFLOW 4–5 Duplicate gate, Standard ingest, write scope | `cards/ingest-standard.md`; K5 |
| WORKFLOW 6–8 Deep, Exhaustive, long sources | `reference/ingest-depth.md` |
| WORKFLOW 9–10 Query, Promote, Research Mode | `cards/query.md`; `AGENTS.md` K5 |
| WORKFLOW 11 Lint, consolidation, checks | `cards/maintenance.md`, `cards/consolidate.md`, `lint.py --codes`, `reference/evals.md`, `reference/evidence-reviews.md` |
| WORKFLOW 12 Bookkeeping, lifecycle | `knowledge.md` Bookkeeping; `reference/manifest.md`; `cards/maintenance.md` |
| WORKFLOW 13 Git and sync | K6; `reference/restore.md` |
| WORKFLOW 15–16 Zotero ingest, classification | `zotero.md`; `cards/zotero-batch.md` |
| WORKFLOW 17–18 Collection migration, duplicate items | `reference/zotero-maintenance.md` |
| WORKFLOW 19–20 Students | `students.md`; K1, K2, K4; Zotero additions in `zotero.md` |
| WORKFLOW 21 Projects | `projects.md`; K2, K3 |
| WORKFLOW 22 Presentations | `presentations.md` |
| `build_index.py`, `build_projects.py` | `build.py` (aliases until v4.1.0) |
| `student_lint.py`, `project_lint.py` | `lint.py --zone` (aliases until v4.1.0) |
