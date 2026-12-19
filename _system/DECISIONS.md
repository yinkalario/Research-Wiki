# Research Wiki Architecture Decisions

> Current accepted architecture and why. Rules live in `AGENTS.md`, the area files, `contracts.md` and the cards; history lives in `log.md` and Git. Section numbers are stable.

## 1. Human-authoritative compiled knowledge

**Decision.** Raw evidence and compiled Wiki knowledge are separate. Existing knowledge is updated before pages are added. The user is the final epistemic authority; an agent is a replaceable maintainer. A Concept may start from one source when its subject will keep receiving sources, and an Entity exists for a released artifact or one used by three or more Sources; their links to Sources are two-way (accepted 2026-10-22).

**Why.** Raw preserves what a source said; compiled pages stay coherent as sources accumulate. Keeping them apart makes claims auditable without turning the Wiki into a source dump. Agent memory, caches, sessions and embeddings are disposable.

## 2. Portable control plane and language

**Decision.** `AGENTS.md` is the shared entry for all agents. `CLAUDE.md` only imports it. Use English for the protocol, templates, tools, metadata keys, STATE and new log entries. Maintain the English and Chinese READMEs together. The language of each reply and each document is chosen independently under the Language section of `AGENTS.md`. Keep owner preferences private.

**Why.** A shared protocol keeps tools and templates compatible across clients. A conversation, a source and the document being prepared can have different audiences. For example, discussing an English paper in Chinese need not change the language of an existing English note.

**Revised 2026-12-19.** Apply this rule to new work. Preserve existing pages, parsed fields and historical entries. No language migration is required.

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

**Why.** Each file answers one question without duplicated history. Hand-kept indexes, boards and counts drift as the Vault grows. The read-only helper searches complete metadata locally, returns a bounded first page and keeps exact full reads available. Comparing each expected rank avoids hiding losses behind an aggregate score.

## 9. Optional Zotero with bounded collection writes

**Decision.** The Vault-only route stays complete; Zotero is an optional provider behind a replaceable adapter. Default scope is the configured Inbox; whole-library discovery is not reclassification. Automatic filing only within Topics and Methods; Projects are user-managed and Archive is protected. Restructuring needs an approved plan and review of all affected items. Compile, annotations, classification and Inbox removal are separate recoverable stages. Duplicate items are merged only from a user-approved list, through the recoverable Zotero Trash.

**Why.** One PDF owner avoids duplication while identity, hash and locators preserve provenance. Independent stages make partial external failures recoverable without pretending to cross-system transactions. Project intent cannot be inferred from category names. A completed selection can coexist with historical attachments. An unavailable new attachment cannot inherit that completion.

## 10. The advisor's private student workspace

**Decision.** Research Wiki (formerly Knowledge Wiki) serves literature and supervision in one Vault: a private `students/` area of profiles, dated meetings with registered originals, and notes, beside the unchanged literature system. Status and queries read; prep files new deliveries before briefing. Saved research questions default to `wiki/questions/` pages; inside this private Vault they and other compiled pages may cite registered student originals with attribution, and they stay out of public exports and the starter (v3 decision, restored 2026-12-10). Each student's originals sit once in `Materials/`, by type and dated filename, and records register and link them (owner, 2026-12-11), so talks and applications reuse decks and papers by one stable path. From v4.3.0 a stable note and a single manuscript subfolder group drafts, reviews and responses. Keep the original registration as the lead changes. Derive updates to the directory and profiles in guarded regions.

**Why.** A weekly report records one person's work at one time; it can motivate reading, experiments or a reusable question while keeping its context and attribution, with no chat service or plugin. A manuscript can span many meetings, titles and people. A shared record keeps the evidence together without new copies or lost feedback.

**Receipt check (2026-12-15).** A profile generated from an obsolete paper_version repeats the same mistake. For new and updated paper files bind each independently identified version to its received bytes. Keep roles explicit so backfills, separate response rounds and online edits cannot silently advance a draft. Old records remain readable.

## 11. Protocol versioning

**Decision.** Use `MAJOR.MINOR.PATCH` for the protocol, including the knowledge model, page format, write rules and `_system/` tools. Content edits keep the current version.

**One improvement round can advance the minor version at most once.** Start from the last release before the round. Track implementation phases, milestones and tests by name or commit. They never trigger separate minor bumps. For a round starting at `4.4.0`, small revisions may use `4.4.1`, `4.4.2` and so on. The highest version for the whole round is `4.5.0`. Do not invent intermediate releases after the fact.

- Use a patch for small fixes or wording changes.
- Use one minor release for compatible additions to rules, tools or checks. A private-area layout change can qualify if the release notes cover migration and lint checks it.
- A major release requires prior owner approval and a separate migration decision when a knowledge model or page format change requires existing Vaults to migrate.

Before tagging, compare the proposed number with the starting version for the round. Match `AGENTS.md`, `CHANGELOG.md` and the user-facing documentation. Each release gets an annotated `vX.Y.Z` tag. Only an explicitly approved publication advances the corresponding `vN` branch and pushes the agreed refs.

**Why.** Content is already dated by log and Git; protocol releases decide whether an agent's instructions match the Vault, so the version also lives inside it.

## 12. Private project and application workspace

**Decision (extended 2026-12-16).** Keep a stable research identity, one home and a selective timeline. Preserve existing home and application paths. Research, grant administration and individual calls have independent states. Use optional application, implementation, reporting and output areas. Leave implementation unexamined. Manage formal reports as applications with immutable draft versions and dated events. A separate master is optional. Accept originals only from the project Inbox or a supplied path. The owner signs and submits. Personal work and formal personal evidence remain in the separate professional records.

**Scope.** One group result can support multiple research goals. Each project owns its contribution, acknowledgment and dated eligibility reviews. Derive the reverse list and actual reporting from the appropriate records. A later change in interpretation flags earlier reports while preserving their exact delivered versions. A research question may precede funding and outlive a grant.

**Why.** Proposal writing reuses the Vault's reading, students and questions, but its deliverable is a form whose layout matters most. Markdown for reusable text and the Office file for layout lets one master serve many submissions, each reproducible. A later edit may never have been submitted. Dated confirmations and submissions belong to the files named in each event.

## 13. Private presentation workspace

**Decision.** `presentations/` holds informal talks beside `projects/`, one folder per delivery, reusing the version, hash, intake and privacy rules (accepted 2026-12-10). The owner names each version-1 base (else the last-used template) and approves public use of unpublished student results and project content item by item. Inbox material supplied for a talk is filed into its `资料/` and registered once version 1 exists (owner, 2026-12-10), so the Inbox holds only what still waits for a talk. Making a deck and presenting it are separate facts. Only a confirmed presenter can claim the talk (owner, 2026-12-16).

**Why.** A talk draws on several projects, students and pages and has no submission; what it adds is reuse tracking and the return of questions, feedback and contacts. A ready deck may never be delivered. Dated records distinguish adoption, delivery and permission to use an item for this audience. A table check alone cannot grant a license.

## 14. Protocol by area, cards as procedure (v4)

**Decision.** `AGENTS.md` is the resident entry with invariants and the confirmation boundary. Rules are split by area (`knowledge`, `zotero`, `students`, `outputs`, `projects`, `presentations`), with rules shared by the private areas written once in `contracts.md` (K1–K6). A card owns its steps and names the mandatory files and conditional sections. Read all relevant cards, include their dependencies once and load additional rules before escalating scope. Optional read-only tools must reproduce the Markdown route, including full-file fallback. Rare procedures live in `reference/` (refined 2026-12-14).

**Why.** v3 grew linearly with each area: every task picked sections from two large files, shared rules were restated up to 14 times and had begun to contradict each other. Routing by operation keeps editing and cleanup rules off read-only paths. A plain Markdown declaration works across clients, including without Python. Reusing existing area paths protects links.

## 15. Group research outputs (2026-12-16)

**Decision.** Use one permanent OUT identity per independently evidenced group result. Keep the scientific account in wiki/, the manuscript history with its original student, and any otherwise unowned originals with the output. A private view derives event counts and reverse relationships. Formal personal credit, project acceptance and cross-library exchange require their own decisions.

**Why.** A single work can be submitted under several titles, support an award and be relevant to more than one project. Duplicating a file or updating a public knowledge page would obscure ownership and inflate totals. Separate dated events and role evidence keep these questions independently answerable.

## 16. Scoped discovery between independent libraries (2026-12-16)

**Decision.** Keep each library authoritative for its own facts and files. Only explicit, versioned projections are discoverable by the other library. A private per-user channel outside the synced vaults separates active disclosures from provenance, mapping and receipt history. The receiving side can always decline or defer an item.

**Why.** A publication may establish a group result while supporting a separate professional claim under a different rule. Local verification and reversible disclosure preserve that distinction. A query can find new information without creating an output, exposing drafts, or altering a historical submission.

**Project folders (2026-12-16).** Research works on its own. The host's currently attached project folders determine whether the agent can offer the separate professional reference and exchange routes. The agent passes an explicitly attached root only for that operation. Keep a single entry protocol for all clients. Never store a location or client-specific switch in the Vault. The existing per-user transport and previous authorizations cannot establish current project membership. This lets two clients use the same research records with different project boundaries on the same machine.
