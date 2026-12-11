# Research Wiki Architecture Decisions

> Current accepted architecture and why. Rules live in `AGENTS.md`, the area files, `contracts.md` and the cards; history lives in `log.md` and Git. Section numbers are stable.

## 1. Human-authoritative compiled knowledge

**Decision.** Raw evidence and compiled Wiki knowledge are separate. Existing knowledge is updated before pages are added. The user is the final epistemic authority; an agent is a replaceable maintainer. A Concept may start from one source when its subject will keep receiving sources, and an Entity exists for a released artifact or one used by three or more Sources; their links to Sources are two-way (accepted 2026-10-22).

**Why.** Raw preserves what a source said; compiled pages stay coherent as sources accumulate. Keeping them apart makes claims auditable without turning the Wiki into a source dump. Agent memory, caches, sessions and embeddings are disposable.

## 2. Portable control plane and language

**Decision.** The vendor-neutral protocol lives in the Vault. `AGENTS.md` is the single entry for every agent; `CLAUDE.md` contains only `@AGENTS.md` (accepted 2026-11-09). Protocol prose, templates, keys, STATE and log are English; `README.md` is the English human guide and `README.zh-CN.md` its complete Chinese counterpart. Wiki body language follows the user's current prompt. Data values (titles, names, quotations, aliases, paths, index text) keep their own language.

**Why.** Any capable agent must be able to maintain the Vault from files alone. One control language is portable; prompt-directed Wiki language keeps multilingual research usable. The public starter carries protocol and a clean skeleton, never a maintainer's content.

## 3. Minimal knowledge model, plain files

**Decision.** Five page types: Source, Concept, Entity, Question, Synthesis. `wiki/Home.md` is a human dashboard; `_system/index.md` the machine catalog. Durable state is Markdown, YAML, JSON, raw paths and wikilinks; Obsidian is a viewer. Excluded until a demonstrated need and approval: further page types (Project as a knowledge type, Decision, Comparison), numeric confidence or quality scores, typed relationships, claim ledgers, controlled taxonomies, Dataview, vector or graph databases, embeddings, PPR, BM25, background watchers, scheduled or unattended ingest, staging transactions, locks and multiple writers.

**Why.** A small model in plain files is easy to search, audit, migrate and hand between agents. Infrastructure should answer an observed problem, not an anticipated one.

## 4. Three ingest depths, one standard

**Decision.** Standard is the default and token-aware; Deep (central argument and evidence chain) and Exhaustive (material completeness) need an explicit request. Equations, figures and experiments are selected by value and mode, never by quota. All modes share page format, provenance, update-before-create and the confirmation boundary; 1–10 page changes are ordinary authority.

**Why.** Tasks need different depths, but depth must not create incompatible pages or weaker evidence.

## 5. Query is read-only unless knowledge is promoted

**Decision.** Query writes no knowledge. A costly, reusable answer gets a one-line Promote proposal; explicit Promote and session-scoped Research Mode compile knowledge without saving the conversation. A Query writes nothing; a promotion log was tried and dropped on 2026-12-10 because the write left STATE stale and an uncommitted file behind.

**Why.** Most questions do not justify durable writes; separating retrieval from compilation keeps brainstorming out of authoritative pages.

## 6. Simple provenance and bookkeeping

**Decision.** Vault-owned evidence is an immutable dated raw snapshot; external evidence is a registered Zotero attachment, not copied into raw. Manifest v2 keeps v1 raw records and adds external snapshots (stable account identity, attachment key, SHA-256) and separate resumable classification records. Exact hashes are the duplicate gate. Coverage, used annotations and classification are independent.

**Why.** Reproducible provenance and duplicate detection without a database or hidden runtime. A hash verifies integrity but restores nothing; originals need backup. Revision counters and collections are not paper versions.

## 7. Single writer, separated sync, recoverable evidence

**Decision.** One canonical writer at a time. File sync moves files between devices, Git (local to one commit machine) holds text history, an independent versioned backup recovers raw and private originals. `raw/` and `inbox/` content stays in the Vault but outside Git. Scratch goes to OS temp or Git-ignored `_runtime/`. Verified Inbox cleanup (K2) is the only delete exception, for every Inbox alike.

**Why.** Sync and Git keep different state and cannot coordinate concurrent writers. Large evidence needs reliable recovery, which is not Git's job.

## 8. Curated governance, bounded state, generated files

**Decision.** Protocol files state current truth and are edited in place. DECISIONS is curated by topic; STATE is a bounded scoreboard; `log.md` is append-only operation history; Git is exact history. Archive structures, protocol splits, sharding, load-order or durable-path changes need a concrete approved proposal; no lifecycle infrastructure before a real need. One read-only standard-library lint (accepted 2026-11-09) and one build that generates the index, private boards and STATE inventory from frontmatter (accepted 2026-12-07, merged 2026-12-10) keep agents running the same checks; lint reports, never repairs, and the protocol stays executable by hand. Pages hold current knowledge and are consolidated in small gated batches; a retrieval check measures findability before any derived store is considered. Size budgets apply to Concepts and Entities; a long Source is only flagged, never compressed, because its length is equations, thresholds and setup detail (accepted 2026-12-10).

**Why.** Each file answers one question without duplicated history. Hand-kept index, boards and counts drift as the Vault grows.

## 9. Optional Zotero with bounded collection writes

**Decision.** The Vault-only route stays complete; Zotero is an optional provider behind a replaceable adapter. Default scope is the configured Inbox; whole-library discovery is not reclassification. Automatic filing only within Topics and Methods; Projects are user-managed and Archive is protected. Restructuring needs an approved plan and review of all affected items. Compile, annotations, classification and Inbox removal are separate recoverable stages. Duplicate items are merged only from a user-approved list, through the recoverable Zotero Trash.

**Why.** One PDF owner avoids duplication while identity, hash and locators preserve provenance. Independent stages make partial external failures recoverable without pretending to cross-system transactions. Project intent cannot be inferred from category names.

## 10. The advisor's private student workspace

**Decision.** Research Wiki (formerly Knowledge Wiki) serves literature and supervision in one Vault: a private `students/` area of profiles, dated meetings with registered originals, and notes, beside the unchanged literature system. Status and queries read; prep files new deliveries before briefing. Saved research questions default to `wiki/questions/` pages; inside this private Vault they and other compiled pages may cite registered student originals with attribution, and they stay out of public exports and the starter (v3 decision, restored 2026-12-10). Each student's originals sit once in `Materials/`, by type and dated filename, and records register and link them (owner, 2026-12-11), so talks and applications reuse decks and papers by one stable path.

**Why.** A weekly report records one person's work at one time; it can motivate reading, experiments or a reusable question while keeping its context and attribution, with no chat service or plugin.

## 11. Protocol versioning

**Decision.** Versions number the protocol (knowledge model, page format, write rules, `_system/` tools), never content. `MAJOR.MINOR.PATCH`: major means the knowledge model or Wiki page format changes and an existing Vault must migrate (v1→v2 Zotero, v2→v3 students, v3→v4 protocol layout); a private-area layout change whose migration is in the release notes and checked by lint is minor (owner, 2026-12-11: spend numbers sparingly; a major release needs the owner's approval first); minor adds rules, tools or checks existing pages satisfy; patch fixes scripts or wording without changing behavior. The current version is stated at the top of `AGENTS.md`; notes go in `CHANGELOG.md`; each release gets an annotated tag `vX.Y.Z`; branch `vN` points to the latest release of major N.

**Why.** Content is already dated by log and Git; protocol releases decide whether an agent's instructions match the Vault, so the version also lives inside it.

## 12. Private project and application workspace

**Decision.** `projects/` holds research projects and their applications with three owners: knowledge (`wiki/`, Zotero), a per-project Markdown master by proposal outline, and one folder per application with official files, append-only Office drafts and a record. Binary files stay outside Git, verified by tracked hashes. Talent, honour and achievement records stay in separate professional records, cited by identifier. Agents take project files only from the project Inbox or a path the owner gives, never from the owner's own archive (accepted 2026-12-10). Signing and submitting stay with the owner. Merging the professional records into this Vault is left for review.

**Why.** Proposal writing reuses the Vault's reading, students and questions, but its deliverable is a form whose layout matters most. Markdown for reusable text and the Office file for layout lets one master serve many submissions, each reproducible.

## 13. Private presentation workspace

**Decision.** `presentations/` holds informal talks beside `projects/`, one folder per delivery, reusing the version, hash, intake and privacy rules (accepted 2026-12-10). The owner names each version-1 base (else the last-used template) and approves public use of unpublished student results and project content item by item. Inbox material supplied for a talk is filed into its `资料/` and registered once version 1 exists (owner, 2026-12-10), so the Inbox holds only what still waits for a talk.

**Why.** A talk draws on several projects, students and pages and has no submission; what it adds is reuse tracking and the return of questions, feedback and contacts.

## 14. Protocol by area, cards as procedure (v4)

**Decision.** `AGENTS.md` is the resident entry with invariants and the confirmation boundary. Rules are split by area (`knowledge`, `zotero`, `students`, `projects`, `presentations`), with rules shared by the private areas written once in `contracts.md` (K1–K6). A task card is the only statement of its task's steps and names what the task loads; rarely used procedures live in `reference/` (accepted 2026-12-10, M5).

**Why.** v3 grew linearly with each area: every task picked sections from two large files, shared rules were restated up to 14 times and had begun to contradict each other. Loading per task keeps context small, and a new area adds one file and one card.
