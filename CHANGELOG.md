# Changelog

Versions number the Research Wiki protocol: the knowledge model, page format, write rules and the tools in `_system/`. Knowledge content is not versioned; `_system/log.md` and Git record every ingest and edit. The current version is also stated at the top of `AGENTS.md`; the rule is in `_system/DECISIONS.md` section 11.

- **Major:** the knowledge model or Wiki page format changes and an existing Vault must migrate.
- **Minor:** new rules, tools, checks or page uses that existing pages satisfy without migration, and layout changes in a private area (`students/`, `projects/`, `presentations/`) whose migration is given in the release notes and checked by lint.
- **Patch:** script fixes or wording that leave behavior unchanged.

Each release gets an annotated Git tag `vX.Y.Z`. At publication the corresponding major branch (`v1`, `v2`, `v3`, `v4`) advances to the approved release.

## v4.5.4 — 2026-12-19

- **Language selection.** A request to change the conversation language affects replies. Choose each record or deliverable by its own instructions, audience, existing context and source. Mixed-language notes and original terminology are supported.
- **Compatibility.** The shared protocol, templates, tools and new system log entries use English. Personal defaults stay private. No change to parsed headings, field names, existing records or sharing permissions. No migration is required.

## v4.5.3 — 2026-12-16

No migration is needed. Existing records, evidence numbering, exchange schema 1 and sharing permissions stay unchanged.

- **Moved folders.** `rebind` can proceed with unresolved receipt fields once identity, mappings and proof pass verification. The receipt stays intact and `check` continues to report the conflict until it is resolved.
- **Earlier events.** The [recovery guide](_system/reference/exchange.md#earlier-event-added) explains how to verify a received record again when its evidence row moves. Publishing a revised reference requires a fresh preview and explicit approval.
- **Presentations.** New records start with `Presenter: unknown`. Only a confirmed presenter gets personal credit. Filing and reuse rules also apply to slides prepared for someone else.

## v4.5.2 — 2026-12-16

Two corrections to the optional local exchange. Existing records, exchange schema 1 and sharing permissions stay unchanged. No migration is needed from v4.5.0 or v4.5.1.

- **Moved folders.** Before changing the local binding, `rebind` checks the destination against existing records, mappings and proof. Missing or inconsistent evidence leaves the binding intact. See [recovery](_system/reference/exchange.md#moved-folder).
- **Conflicts.** `check` reports unresolved fields on current receipts and exits with an error even when the attachment is verified. Retrying the same revision preserves a conflict until it can be reconciled.

## v4.5.1 — 2026-12-16

Fixes to the optional private exchange. No record, data format or permission changes. Upgrade from v4.4.0 with the v4.5.0 steps.

- **Moved folders.** Local status, verification and recovery copies stay available after either library moves. The new explicit `rebind --from OLD_FOLDER` reconnects the Research store once the former path is gone. Discovery and intake still stop on any mismatch. See [private exchange](_system/reference/exchange.md#moved-folder).
- **Verified receipts.** Later edits to an OUT card no longer fail `check`. The original file, its registration and every verified field must still match.
- **Checkpoints.** An interrupted checkpoint or restore leaves no partial directory, so its name can be used again. A name already in use is reported clearly.

## v4.5.0 — 2026-12-16

This minor release brings project tracking, research outputs and optional cooperation with a separate professional library together. Existing knowledge pages, student records and project folders need no migration.

**Version correction.** The earlier tag `v4.8.0` for this same release was issued in error. Use `v4.5.0` for the upgrade from `v4.4.0`. Both revisions contain the same features and data formats.

- **Projects.** Use a home and a timeline to record the research question, decisions, evidence and next step. An unfunded project needs no application. Applications, reports and output assessments stay separate. Existing homes and `applications/` keep their paths. Ordinary tools skip `02_项目实施/`. Check separately for previously tracked files and back up that workspace independently.
- **Group outputs.** Track versions under one OUT number and refer to originals at their current owner. A paper can support multiple projects or awards. Assess credit, funding and reporting eligibility independently. The [output register](_system/outputs.md) is optional and private. In a working Vault with no `outputs/` folder, create it locally when needed and run `python3 -B _system/build.py` to generate the empty overview.
- **Project folders.** Research runs on its own. Only a unique Professional Wiki explicitly attached to the current project can be used for approved cross-library checks. The agent supplies its root for that invocation. No saved peer path, default disclosure, scheduled job or automatic receipt. Existing peer access must be checked again. See [private exchange](_system/reference/exchange.md).
- **Upgrade and recovery.** Follow [these steps](_system/reference/restore.md) on an isolated copy. Rebuild the project overview and any enabled private boards. Retain corresponding originals, pending deliveries and any separate exchange checkpoints. Restore an earlier version on a separate copy, preserve later edits and recheck authority before reconnecting any library.

## v4.4.0 — 2026-12-15

This minor release keeps the five knowledge types and page format. Existing pages need no bulk migration.

- Ask a natural question, inspect ranking, widen to the full text or follow records within a permitted area. Check each claim against the cited lines and their conditions.
- Use a pinned intake receipt to check original bytes, destinations, version roles, affected links and retrieval after writing. Review scientific meaning separately. The verifier does not remove deliveries.
- For new or revised paper notes, follow the updated template. Add the archive marker and version rows only from verified registrations. Earlier notes remain readable. A late arrival need not supersede a newer draft.
- Follow [daily checks](_system/reference/checks.md) and [upgrade and recovery](_system/reference/restore.md) on a separate copy. Retain local settings, original evidence, older notes, replies and manual sections.

## v4.3.0 — 2026-12-14

This minor release keeps the five knowledge types and existing Wiki page format. It adds read tools, checks and an optional manuscript layout in the private student area.

- Cards declare required files and action-specific sections. `_system/lookup.py` combines rule loads, searches the full Catalog and Summaries, locates body lines and reads exact sections, registers and logs. It uses the standard library and has no persistent cache. Keep the manual fallback.
- Use one stable note and one `Materials/论文/<key>/` directory per manuscript. Earlier flat files and dated notes remain valid. Preserve the original registration when a new student takes the lead. The directory and participating profiles gain protected generated sections.
- Project and presentation boards show the current, confirmed and submitted or delivered versions by file. Record events with dated evidence. Unresolved public reuse decisions block readiness. Offline Zotero checks distinguish older snapshots, pending evidence, completed classification and verified Inbox removal.
- The generator writes deterministic UTF-8 with LF on Python 3.9 and later. Strict evaluation checks individual ranks and facts. The starter has no private scoring data.
- To upgrade, review the [migration and recovery steps](_system/reference/restore.md) on an isolated copy first. Keep local settings, evidence, boards' source records and historical logs. Add missing decision evidence only from records. Rebuild, run full lint and verify the diff. Moving manuscripts needs a separate approved mapping, backup, rehearsal and hash verification. Roll back the protocol, Markdown and any moved originals together.

## v4.2.2 — 2026-12-11

- Owner notes: every agent also reads `_system/owner.md` when it exists, for the owner's standing preferences and local facts (reply style, Git policy, remotes, work tracking, read-only reference folders). It is private and never copied to the starter; a new owner may add one (`AGENTS.md`, both READMEs).
- K2: the archive ban's one exception is a read-only reference folder named in `owner.md`; `projects.md` looks up professional records there before asking the owner.
- DECISIONS section 11: a major release needs the owner's approval first.

## v4.2.1 — 2026-12-11

- Students: a new student starts with all five `Materials/` category folders, each holding a `.gitkeep`; `.gitignore` keeps those markers while originals stay out of Git (`students.md`). Existing Vaults add the folders once. The shelf test covers an empty category folder.

## v4.2.0 — 2026-12-11

Minor: a private-area layout change; an existing Vault moves its student originals as below. First tagged locally as v5.0.0 and renumbered before publication (numbering rule, DECISIONS section 11).

- Students: every original of a student is kept once in `students/<year_name>/Materials/<category>/` as `YYYY-MM-DD_<original name>` (`undated_` when the date is unknown). Categories: 组会汇报, 外部报告, 学位汇报, 论文, 其他. Meetings become flat files `Meetings/YYYY-MM-DD Name.md`; per-date folders and `materials/` subfolders are gone. Meetings are advisor and group meetings only; external talks and degree milestones are dated Notes. A `论文` original takes the day the advisor first received it, or its publication date once published. Records keep the K1 lists, now pointing into `Materials/`, and link originals with wikilinks; several records of one student may register the same original (`students.md`, K1, DECISIONS section 10, `.gitignore`, both READMEs).
- Lint: a student original must sit at `Materials/<category>/<date|undated>_<name>` with a real calendar date; any other non-Markdown file in a student folder outside `Inbox/` is E-MATERIAL; meeting dates come from the filename. Symbolic links stay E-STUDENT. One new test; the student smoke walkthrough uses the new layout.
- Migration: move each registered original to its category with the date prefix, verify SHA-256, rewrite every reference outside `_system/log.md`, move meeting notes up one level, then lint.

## v4.1.0 — 2026-12-10

- Presentations: once version 1 is registered, every other Inbox file the owner supplied for the talk (earlier decks, papers) is copied into the talk's `资料/`, registered with its role in Brief, and its Inbox copy cleared under K2 after the commit (`presentations.md`, presentation card, DECISIONS section 13, both READMEs). Found in the first real talk, where only the template had a filing rule.
- Lint: W-PROJECT warns while a file in `presentations/Inbox/` has the same SHA-256 as a registered material, draft or `Library/模板/` template. One new test.

## v4.0.0 — 2026-12-10

README
----

- `README.md` and `README.zh-CN.md` rewritten for people (about 12 KB each, from 64 KB and 59 KB): what each area does, quick start, everyday requests, layout, how the agent works, privacy. Protocol detail is no longer restated there. Installation moves to the public starter's `docs/setup.md` and `docs/setup.zh-CN.md`. A test keeps both under 20 KB with the same sections.

Protocol layout (RES-23). Major: agents must read the new files; Vault content needs no migration.
----

- `_system/SCHEMA.md` and `_system/WORKFLOW.md` are replaced by area files: `knowledge.md`, `zotero.md`, `students.md`, `projects.md`, `presentations.md`, and `contracts.md` (K1 evidence registration, K2 Inbox intake and cleanup, K3 Office versions, K4 private areas, K6 Git), each shared rule written once. Old section references resolve through `_system/reference/v3-section-map.md`.
- `AGENTS.md` carries the version, the per-task load table, invariants I1–I12 and the confirmation boundary (K5). Task cards are now the only statement of their steps and list what the task loads; new card `maintenance.md`.
- Rarely used procedures moved to `_system/reference/` (Deep and Exhaustive ingest, Zotero duplicates and collection migration, manifest fields, evals, evidence reviews, restore). DECISIONS keeps decisions and reasons only; new section 14.
- The paper coverage checklist moved into `templates/source.md`.
- Rules every run needs sit in the loaded files: Zotero duplicate-item criteria, collection-tree comparison and required manifest fields in `zotero.md`; `sources` record fields in `knowledge.md`; ingest loads K2 before inbox cleanup; student reading suggestions search the Wiki as Query does; a task spanning two rows reads both cards. When new evidence would push a Concept or Entity over budget, ingest writes it and reports W-SIZE with a split proposal instead of compressing. `zotero-collections.md` keeps history in the log.
- Always-read protocol: 147.7 KB (v3.6.0) to about 64 KB. Per task, counting every file a run needs (K2 and K6 included where loaded): Query 10.1 to 6.8 KB, Standard ingest 31.9 to 18.1, Zotero batch 62.7 to 32.9 (37.2 when annotation snapshots are saved), student 24.8 to 19.9, project 28.0 to 21.7, presentation 31.7 to 17.4, consolidate 15.1 to 13.9.

Fixes from the full v4 review (before release)
----

- Student evidence in `wiki/` keeps its v3 meaning, which the first v4 draft had narrowed by accident: inside the private Vault a `wiki/` page may cite a K1-registered student original and name the student whose work it draws on; such pages stay out of public exports, the starter and external searches. `wiki/` still never links into `projects/` or `presentations/` (I12, K1, K4, `students.md`, DECISIONS section 10). No page changes.
- Zotero batch: after classification and Inbox removal the card logs, lints and commits, so no manifest or log change is left uncommitted.
- Duplicate gate: an exact Vault re-delivery adds no manifest record and is cleared under K2; a new Zotero attachment gets a `duplicate` record. Manifest `sources` keys lie under `raw/`; `duplicate_of` and disposition `duplicate` appear together (`reference/manifest.md`, `knowledge.md`; lint E-MANIFEST).
- Loads: Query names `zotero.md` for rechecking a Zotero original; Zotero batch names `reference/manifest.md` for annotation snapshots; creating a page loads its template, saving a research question loads `knowledge.md` and the Question template.
- Student filing commits before K2 cleanup; K4 points to the user-dictated Projects exception in `zotero.md`; `knowledge.md` states the Catalog budget; `projects.md` says which tables lint reads, the version-1 base without a blank and the build order; Query names each type's lead sections.
- Lint: presentation Files Template must be `—` (E-PROJECT); machine-local paths in student pages (E-LOCALPATH); the manifest checks above. Four new tests.

Tools (RES-24)
----

- One lint and one build: `python3 _system/lint.py` is the only check entry; `python3 _system/build.py` regenerates the index, the private boards and the STATE inventory line (`--only index|boards|state`, `--check`, `--stdout`). The shared code lives in `_system/wikitools/` (common, students, zones, boards, index, state, evidence_reviews); `markdown_tables.py` and the top-level `evidence_reviews.py` are gone.
- `lint.py --codes` lists every finding code; `lint.py --zone knowledge|students|projects|presentations` reports one area. Error codes are unchanged.
- New checks: Sources over 30,000 bytes get I-LONGSOURCE, a reminder only (Sources are never compressed for size); Concepts and Entities at 95% of their budget get I-BUDGET (propose a split or a Synthesis before compressing); a Catalog over 20,000 bytes gets W-CATALOG.
- Index Catalog: basename links; Sources by title only; at most three aliases per page. Every other alias stays in `## Summaries`. Retrieval and answer checks unchanged (dev 1.00/0.84, holdout 0.94/0.92, answers 75/75).
- STATE: the `- Inventory (generated):` line is written by `build.py`.
- Deprecated aliases until v4.1.0: `build_index.py`, `build_projects.py`, `student_lint.py` (runs `--zone students`), `project_lint.py` (runs `--zone projects`).
- `migrate_students.py` and its state file moved to `_system/migrations/archive/`.

## v3.6.1 — 2026-12-10

- Wording: the delete-confirmation exception now names every verified Inbox cleanup (literature inbox, student, project and presentation Inboxes) consistently in SCHEMA section 4, WORKFLOW section 5 and DECISIONS section 7; previously three places called the literature inbox cleanup the only exception.
- WORKFLOW section 19 step 7 gates on `python3 _system/lint.py`, which already runs the student checks. `python3 _system/student_lint.py` now runs the full lint instead of exiting without checking anything.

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
