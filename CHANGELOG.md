# Changelog

Versions number the Research Wiki protocol: the knowledge model, page format, write rules and the tools in `_system/`. Knowledge content is not versioned; `_system/log.md` and Git record every ingest and edit. The current version is also stated at the top of `_system/SCHEMA.md`; the rule is in `_system/DECISIONS.md` section 11.

- **Major:** the knowledge model or layout changes and an existing Vault must migrate.
- **Minor:** new rules, tools, checks or page uses that existing pages satisfy without migration.
- **Patch:** script fixes or wording that leave behavior unchanged.

Each release gets an annotated Git tag `vX.Y.Z`. The branch for each major version (`v1`, `v2`, `v3`) points to that major version's latest release.

## v3.6.0 — 2026-12-10

Private presentation workspace. No migration.

Added
- SCHEMA section 14, WORKFLOW section 22, DECISIONS section 13: `presentations/` for informal talks, one folder `YYYY-MM-DD_<short>` per delivery with a record, `资料/`, `版本稿/`, `素材/` and a single `presentations/Inbox/`. Versions, hashes, intake and privacy follow the project workspace; version 1 copies the file the owner names. Reuse and Follow-ups tables; after-talk debrief. `presentations/Library/` holds the owner's slide rules `PPT制作规范.md` and templates in `模板/`; a record's `template` field names its template, and the board shows as default the template of the talk whose first registered draft is newest. Reuse rows drawing on unpublished student results or `projects/` content start as `ask` for the owner's per-item decision. The record keeps an Export check.
- `tests/student_workflow_smoke.py` copies `project_lint.py` again (broken since v3.3.0).
- `_system/cards/presentation.md`, `_system/templates/presentation.md`, `tests/test_presentation_lint.py`.
- `project_lint.py` checks presentation records (E-PROJECT, E-PROJFILE, E-PRIVATE now cover `presentations/`); `build_projects.py` also writes `presentations/报告.md`.
- `.gitignore`: Git tracks only Markdown under `presentations/`.

## v3.5.0 — 2026-12-10

The owner manages the project-file archive by hand. No migration.

Changed
- SCHEMA section 13 (new Intake paragraph), WORKFLOW section 21, DECISIONS section 12, the project-apply card and the application template: agents never read, scan, watch or mirror the owner's archive of project files outside the Vault. Project work starts when the owner names what to apply for; files enter only through the project `Inbox/` or a path the owner gives for that task. Application folders are named as the owner names the matter.
- Both READMEs: official blanks go into the project Inbox.

## v3.4.1 — 2026-12-10

Wording clarifications from the acceptance re-test. No behavior change for existing records.

Changed
- WORKFLOW section 21 and the project-apply card: an instruction may name an earlier base version, recorded in Based on; the clipped-text check matches each paragraph in order and tolerates labels a renderer interleaves when a table cell continues onto the next page.

## v3.4.0 — 2026-12-10

Fixes from the project-workspace acceptance drill. No migration.

Changed
- WORKFLOW section 21 and the project-apply card: a layout adjustment needed to keep named content visible (row height, line spacing, keep-together, symbol font) is allowed but named, registered and, when it changes the rest of the form, confirmed. The Versions table records every content and layout change so a draft can be reproduced from its base; a change no feedback asked for goes to Open questions.
- Delivery check adds a clipped-text check (every paragraph fully visible in the rendered pages; fixed-height rows clip without changing page count) and a row-property comparison, prefers the owner's own renderer, and is recorded in the record.
- Prefer replacing only the edited package part; a library that rewrites every part needs a check that the other parts are unchanged.
- Owner-edited drafts are identified by text, not filename; a ready draft keeps its mark until the new draft passes its own delivery check.
- Application records keep application-specific text verbatim, cite personal fields by professional identifier, use one consolidated Open questions list, and allow field status `owner-edited`. SCHEMA section 13 and the application template follow.

## v3.3.0 — 2026-12-10

Private project and application workspace. No migration: existing pages, student records and manifest records are unchanged.

Added
- SCHEMA section 13 and WORKFLOW section 21: `projects/` beside `students/`, with three layers (knowledge in `wiki/` and Zotero, a per-project Markdown master by proposal outline, one folder per application with official files, Office version drafts and a record). Office files are final: version 1 copies the official blank, each later version copies the previous one and changes only named content, drafts are append-only and hash-registered. Owner-edited drafts are registered from the project Inbox; master text is written back only after the owner confirms.
- DECISIONS section 12 records the design and the split with the separate professional records.
- `_system/project_lint.py`, run by `lint.py`: registered originals and drafts with SHA-256, version order and naming, current versions, stage and kind values, master block anchors, and new codes `E-PROJECT`, `E-PROJFILE`, `E-PRIVATE` (a wiki page links into `projects/`), `W-PROJECT`.
- `_system/build_projects.py` generates the board `projects/项目申请.md` (`--check` writes nothing).
- Templates `project.md`, `project_module.md`, `project_references.md`, `application.md`, `outline.md`; task card `project-apply.md`; `projects/Library/提纲/NSFC面上提纲.md`.
- Tests `tests/test_project_lint.py`.

Changed
- `.gitignore`: Git tracks only Markdown records under `projects/`; Inbox, internal and official originals, drafts and figures use the file backup.
- Links from outside `projects/` reach a project page only by full path; basenames under `projects/` no longer take part in short-link resolution.
- `AGENTS.md` adds the project route, the card and a third delete exception (registered project Inbox copies). Both READMEs describe the workspace.

## v3.2.0 — 2026-12-08

Student Inboxes are cleared after filing. No migration.

Changed
- WORKFLOW section 19 step 7: once a student delivery is filed and its hash is registered, lint and student lint pass and the record is committed, the agent removes the Inbox copy without asking (moved to the system trash where available). Unresolved, unreadable or deferred files stay and are reported. Previously the Inbox copy was retained unless the advisor authorized removal.
- `AGENTS.md` and the student-prep card name this as the second delete exception.

## v3.1.0 — 2026-12-07

Lower reading cost and less hand bookkeeping. Pages are now maintained as current state, not appended to. No migration: existing pages, directories, manifest records and Zotero identities keep their meaning.

Added
- `_system/build_index.py` generates `_system/index.md` from page frontmatter. A compact `## Catalog` comes first and is read before the full entries. `--check` compares the file with a fresh build without writing.
- New lint checks:
  - `W-SIZE` for size budgets;
  - `W-APPEND` for dated sections or sections after `Related Wiki pages`;
  - `W-INJECT` for agent-directed instructions inside pages;
  - `I-NEARDUP` for shared titles or aliases;
  - `I-SUMMARY` for summaries over 200 characters;
  - `--compare-evidence <rev> <page>`, which lists any evidence pointer a rewrite removed.
- Size budgets in SCHEMA section 9: Concept 25,000 bytes, Entity 12,000, hub Entity (10 or more distinct Source links) 20,000, Home 8,000, STATE 4,000.
- One-page task cards in `_system/cards/`: query, ingest-standard, zotero-batch, student-prep, consolidate.
- Evaluation sets in `_system/evals/`:
  - a retrieval check over the index, with dev and holdout splits;
  - an answer-level check that key facts survive consolidation.
- Unit tests for the index builder and the lint hygiene checks.

Changed
- Ingest and Promote integrate new evidence into the matching section and rewrite stale statements. They no longer append dated sections (WORKFLOW section 5).
- The index is regenerated by script after every change, never edited by hand.
- A Query that compiles durable cross-source knowledge closes with a one-line Promote proposal.
- `_system/STATE.md` is a bounded scoreboard updated in place; completed history lives in the log.
- `wiki/Home.md` is a topic map with at most five recent updates.
- `AGENTS.md` points each task to one card first.
- `BOOTSTRAP.md` moved to `_system/migrations/` as historical input.

## v3.0.0 — 2026-11-28

Added the advisor's private student workspace beside the literature system: student profiles, dated meetings with originals, Notes, per-student Inbox, and private research Questions. Student-mode Zotero additions go only to `00 Inbox` after a library-wide absence check. Research Wiki replaces the name Knowledge Wiki.

## v2.0.0 — 2026-09-30

Optional Zotero integration. Zotero attachments are registered as external evidence by stable identity and SHA-256, with no second PDF in the Vault. Collection writes are limited to automatic Topics and Methods classification.

## v1.0.0 — 2026-08-20

Initial vendor-neutral protocol: schema, workflow, provenance rules, bookkeeping files, templates, and Codex and Claude Code adapters.
