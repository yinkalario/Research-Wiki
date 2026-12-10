# Research Wiki Architecture Decisions

> This file is a curated statement of the current accepted architecture and its rationale. It is not a patch log or discussion transcript. Normative rules live in `SCHEMA.md` and `WORKFLOW.md`; operational history lives in `log.md`, and exact change history lives in Git.

## 1. Human-authoritative compiled knowledge

**Decision**

- Separate raw evidence from compiled Wiki knowledge.
- Prefer updating existing knowledge over creating additional pages.
- Treat the user as the final epistemic authority and the LLM agent as a replaceable maintainer.

**Rationale**

Raw evidence preserves what a source said, while compiled knowledge should remain coherent as new sources arrive. Separating the two makes claims auditable without turning the Wiki into a source dump.

**Consequences**

- Material claims remain traceable to Vault raw or a hash-verified registered Zotero attachment.
- Source pages compile understanding but do not replace raw evidence.
- A Concept may be built from a single source when its subject is expected to keep receiving sources; several Sources commonly share one Concept, and Concept–Source links are kept two-way (accepted 2026-10-22).
- An Entity is created for a named artifact that a Source releases for reuse, or for an artifact that three or more Sources use as evaluation set, baseline, backbone, data, or tool; Entity–Source links are kept two-way (accepted 2026-10-22).
- Agent memory, cache, session history, and embeddings are disposable.

## 2. Portable control plane and language

**Decision**

- Keep the vendor-neutral protocol inside the Vault.
- Use `_system/SCHEMA.md` and `_system/WORKFLOW.md` as the authoritative control plane; keep `AGENTS.md` as the single thin agent entrypoint, with `CLAUDE.md` containing only the import line `@AGENTS.md` (accepted 2026-11-09), so one file serves Codex, Claude Code, and other agents.
- Use English for system protocol and operational prose.
- Let the current user prompt determine Wiki body language: a prompt containing Chinese uses Chinese, while an English-only prompt uses English, unless the user explicitly requests another language.
- Preserve canonical English technical terms, identifiers, paper titles, model names, dataset names, and genuine multilingual aliases.

**Rationale**

Any capable agent should be able to maintain the Vault from files alone, without vendor-specific memory or conversation context. English provides one portable control language, while prompt-directed Wiki language preserves usability for multilingual research.

**Consequences**

- `README.md` is the canonical English human guide, with `README.zh-CN.md` as the complete Chinese counterpart.
- System structure and keys remain English; original titles, names, paths, quotations, and knowledge-derived index data may retain their canonical language.
- A public starter contains generic protocol and a clean skeleton, not a maintainer's personal raw, Wiki, state, manifest records, log history, or conversations.

## 3. Minimal knowledge model and viewer-independent format

**Decision**

- Keep the five-type page model to Source, Concept, Entity, Question, and Synthesis.
- Treat `wiki/Home.md` as a human dashboard and `_system/index.md` as the compact machine candidate catalog.
- Use portable Markdown, YAML, raw paths, and wikilinks as durable representation.
- Treat Obsidian as a viewer rather than an authoritative runtime.

**Rationale**

A small page model and plain files are easier to search, audit, migrate, and maintain across agents. Additional ontology or runtime infrastructure should solve an observed problem rather than an anticipated one.

**Consequences**

- Project (as a compiled knowledge type), Decision, Comparison, numeric confidence, typed relationships, claim ledgers, and complex taxonomy remain deferred. Private operating areas (`students/`, `projects/`) have their own records outside the five types; see sections 10 and 12.
- Dataview, vector databases, graph databases, embeddings, PPR, BM25, background watchers, and multi-writer coordination are not required by v2.
- New page types or infrastructure require a demonstrated need and explicit approval.

## 4. Three ingest modes with shared epistemic standards

**Decision**

- Standard Ingest is the default and remains token-aware while producing research-usable notes.
- Deep Ingest requires an explicit request and targets deep understanding of the central argument and evidence chain with selective durable compilation.
- Exhaustive Ingest requires an explicit request and targets material-complete coverage for reproduction, peer review, or section-by-section technical analysis.
- Equations, derivations, figures, tables, and experiments are selected by material value and ingest mode, not fixed quotas.

**Rationale**

Research tasks need different reading depths, but depth should not create incompatible page types or weaken evidence standards. A three-level model separates ordinary efficiency, central-depth analysis, and material completeness.

**Consequences**

- All modes share the same page schema, provenance, update-before-create rule, and confirmation boundaries.
- Standard opens no more than 5 candidate pages in full during the first pass; this is a reading bound, not a hard cap on legitimate updates.
- 1–10 material page changes are within ordinary ingest authority; more than 10 require a proposed change list and user confirmation.
- Long Exhaustive work may be batched, with coverage and remaining work recorded in portable STATE until completion.

## 5. Query is read-only unless knowledge is promoted

**Decision**

- Keep ordinary Query read-only.
- Propose Promotion when an answer produces durable, reusable knowledge that would be costly to reconstruct.
- Allow explicit Promote and session-scoped Research Mode without automatically preserving the full conversation.

**Rationale**

Most questions do not justify durable writes. Separating retrieval from compilation prevents temporary answers and brainstorming from accumulating as authoritative knowledge.

**Consequences**

- Query does not modify Wiki, index, manifest, STATE, log, or Zotero, and does not preserve snapshots without Promotion.
- Promoted claims return to raw evidence, preserve provenance, and mark inference.
- Research Mode never becomes a hidden persistent preference and retains high-risk confirmation boundaries.

## 6. Simple provenance and bookkeeping

**Decision**

- Use immutable dated raw snapshots for Vault-owned evidence and registered Zotero PDF attachments for external evidence. Zotero PDFs are not copied into raw by default.
- Keep v1 raw-path records in manifest v2, add immutable external snapshot references and separate resumable item-classification records. Optional `source_refs` extends existing page metadata without rewriting legacy pages.
- Use exact hashes as the duplicate gate.
- External snapshot identity includes stable account identity, attachment key and SHA-256. Keep coverage, used annotation snapshots and classification independent; defer additional databases and global event ledgers.

**Rationale**

The system needs reproducible provenance and duplicate detection without introducing a database or hidden runtime dependency.

**Consequences**

- Identical hashes do not produce duplicate Wiki knowledge.
- Changed bytes at the same URL, DOI or attachment become a new snapshot; Zotero revision counters and collection changes are not paper versions.
- A hash verifies integrity but cannot recover missing evidence. Zotero originals need independent backup; source links open current attachments and do not validate bytes.
- Load-bearing numbers, quotations, current claims, and experimental results cite exact original evidence near the claim. Annotation snapshots preserve used content and never replace a PDF.

## 7. Single writer, separated synchronization, and recoverable evidence

**Decision**

- Allow only one canonical writer at a time.
- Use file synchronization to move ordinary Vault files across devices, Git for text diff, audit, and rollback, and an independent versioned backup for raw disaster recovery.
- Keep `.git/` local to the designated commit machine and never copy it through the file-sync service.
- Keep actual `raw/` and `inbox/` content in the Vault but outside Git; track their directory markers and keep `_system/manifest.json` in Git.
- Prefer OS temporary storage for intermediate processing; use Git-ignored `_runtime/` only when workspace-local scratch is required. Runtime artifacts are never authoritative.

**Rationale**

File synchronization and Git maintain different state and cannot safely coordinate concurrent writers. Raw evidence may grow large and needs reliable recovery, but Git is not the appropriate recovery layer for it.

**Consequences**

- A device without `.git/` may ingest and lint, but retains inbox delivery copies and reports exact pending changes. The commit machine rechecks synchronization, diff, manifest-to-raw consistency, and lint before committing.
- Switching devices or agents requires waiting for file synchronization and preserving the single-writer boundary.
- Verified inbox cleanup is the only narrow delete exception: it occurs only after canonical raw, matching SHA-256, manifest, bookkeeping, lint, attachments, and commit state are all verified.
- Runtime scratch must never be the only copy of durable evidence or knowledge.

## 8. Curated governance and bounded operational state

**Decision**

- Keep `SCHEMA.md` and `WORKFLOW.md` as current truth and edit superseded rules in place.
- Keep `DECISIONS.md` curated by architectural topic rather than appending every patch.
- Keep `STATE.md` bounded to current focus, pending human review, maintenance backlog, and handoff needs.
- Keep `log.md` as append-only semantic operation history and Git as exact file history.

**Rationale**

Each file should answer one question without duplicating the same history. Current rules must remain easy to locate, while operational and exact change history remain recoverable at the appropriate layer.

**Consequences**

- Maintenance outcomes and one-time migrations belong in `log.md` or Git, not in architecture decisions.
- Completed STATE items may be compressed after their durable outcomes are captured.
- Merge, rename, delete, major epistemic conflict, schema change, and more than 10 planned page changes require user confirmation, except verified inbox cleanup.
- Archive structures, protocol splits, index or manifest sharding, adapter read-order changes, and durable path changes require a concrete proposal and prior approval.
- No archive or lifecycle infrastructure is introduced before a real need appears.
- Offline lint is one tracked, read-only, standard-library script, `_system/lint.py` (accepted 2026-11-09), so every agent runs the same checks instead of rewriting them per session. It reports and never repairs, and the protocol stays executable by hand without it.
- Accepted 2026-12-07 because a hand-kept index, Home and STATE drift from their pages as a Vault grows: `_system/index.md` is generated from page frontmatter by `_system/build_index.py`; lint carries size, accretion, injection and near-duplicate signals plus an evidence-preservation comparison for rewritten pages; one-page task cards in `_system/cards/` sequence the routes without overriding SCHEMA or WORKFLOW; `_system/evals/` holds a small retrieval check that measures findability and first-read cost before and after changes. Pages hold current knowledge and are consolidated in place in small, gated batches. Search engines, embeddings and other derived stores remain excluded until the retrieval check shows a failure the index cannot fix.

## 9. Optional Zotero workflow and bounded collection writes

**Decision**

- Preserve the complete Vault-only ingest route; add local Zotero as an optional source provider through replaceable MCP/CLI/API capabilities.
- Default Zotero ingest to the configured Inbox, with explicit collection/item/full-library discovery supported. Whole-library discovery is not mass reclassification.
- Automatically file only within Topics and Methods, and create clear reusable categories within those axes when necessary. Projects are entirely user-managed; Archive is protected.
- Existing category restructuring requires a concrete approved plan and review of all affected old items, including descendants and broader candidate branches for splits.
- Compile, inspect annotations, classify, and remove Inbox membership as separately recoverable stages. Duplicate PDF detection skips redundant compilation, not unfinished filing or used annotation changes.
- Check for duplicate Zotero items at discovery and merge exact duplicates (same PDF bytes) only from a user-approved list, through the recoverable Zotero Trash. The hash gate alone keeps the Wiki free of duplicate knowledge but leaves duplicate items in the library.

**Rationale**

One PDF owner avoids duplication while stable identity/hash/locators preserve provenance. Independent stages make partial external failures recoverable without claiming cross-system transactions. Human project intent cannot be inferred safely from category names.

**Consequences**

- Local file paths and secrets stay outside durable Vault state; each desktop resolves its synchronized Zotero attachments.
- Keep the compact per-Vault collection rules separate from shared protocol. The public starter contains no personal account, keys, taxonomy or migration history.
- Incremental membership changes preserve manual relationships. Query is read-only; ordinary ingest never deletes/reparents items or edits annotations.
- User-triggered review detects managed-tree changes; no background agent, vector store or automatic full-library rewrite is introduced.

## 10. Research Wiki and the advisor's private student workspace

**Decision.** Research Wiki (formerly Knowledge Wiki) serves two workflows in one Vault. Keep the established literature system, including its five knowledge page types, provenance, ingest depths and optional Zotero integration. Add a private student workspace beside it. Directory names, existing paper identities and existing links retain their meaning across the product rename. The public starter distributes the protocol and empty structure. Actual people, files, decisions, feedback and operational history belong to the private copy.

**Rationale.** A weekly report describes one person's work at one point in time. It can motivate reading, an experiment or a reusable question while retaining its context and attribution. A profile, dated meetings with originals, and standalone notes support that chain without imposing a separate chat service, plugin or network dependency.

**Consequences.** The advisor can work with literature alone, student records alone, or both together. Ordinary queries and status stay read-only. Prep ingests newly delivered student material before briefing and stays read-only when no new material exists. Student-mode Zotero additions require a library-wide absence check and use only `00 Inbox`; existing memberships remain intact. On explicit save, research questions go to private `wiki/questions/` by default. The advisor can explicitly request an independent student note in `Notes/`. Private references stay on the private side of that boundary. Plain Markdown, relative links and a single canonical writer support handoff and offline operation. Applying access restrictions requires private storage and appropriate sharing settings.

## 11. Protocol versioning

**Decision.** Version numbers apply to the protocol: the knowledge model, page format, write rules and `_system/` tools. Knowledge content is not versioned. A version is `MAJOR.MINOR.PATCH`. Major means an existing Vault must migrate (v1 → v2 Zotero, v2 → v3 student workspace). Minor means new rules, tools, checks or page uses that existing pages satisfy without migration. Patch means a script fix or wording that leaves behavior unchanged. Ingest, consolidation and other content work never bump a version.

**Recording.** The current version is stated at the top of `SCHEMA.md`. Release notes go in the root `CHANGELOG.md`. Each release gets an annotated Git tag `vX.Y.Z`. The branch for each major version (`v1`, `v2`, `v3`) points to that major version's latest release; minor and patch releases get tags, not branches. Pages carry no version field; `updated` dates serve that purpose.

**Rationale.** Content changes daily and is already dated in the log and in Git, so numbering it would carry no information. Protocol changes arrive in discrete releases and decide whether an agent's instructions match the Vault. Agents may run without Git metadata, so the version is also stated inside the Vault.

## 12. Private project and application workspace

**Decision.** Add a private `projects/` workspace beside `students/` for research projects and their applications. Content has three owners: the knowledge layer (`wiki/` and Zotero), a per-project Markdown master organized by the full proposal outline, and one folder per application holding official files, Office version drafts and a record. The Office file is the final deliverable; each version copies the previous one and changes only named content. Binary files stay in the local Vault and its versioned file backup, outside Git, with hashes in tracked Markdown. Research-type applications live here; talent and honour applications and achievement records stay in the separate professional records, cited read-only by identifier. Literature stays in Zotero. A generated board is the entry point.

**Rationale.** Proposal writing draws on the same reading, student work and research questions as the rest of the Vault, but its deliverable is a form whose layout matters more than its source text. Keeping the reusable narrative in Markdown and the layout in the Office file lets one master serve many applications while each submission stays reproducible. Office files do not diff in Git and project folders can reach gigabytes, so hashes plus file backup give integrity without enlarging the repository. Separate professional records keep each session's protocol small. An operating area with its own records avoids adding a Project knowledge type before one is needed.

**Consequences.** Lint verifies registered originals and drafts, version order, current versions, stages and master anchors, and forbids links from `wiki/` into `projects/`. Agents write the master back from an owner-edited draft only after the owner confirms. Signing, sealing and submitting stay with the owner. The owner keeps any archive of project files outside the Vault by hand; agents take project files only from the project Inbox or a path the owner gives, and never read or mirror that archive (accepted 2026-12-10). The public starter carries the protocol, templates, a generic outline and synthetic fixtures only. Whether to merge the professional records into this Vault is left for review after use.

## 13. Private presentation workspace

**Decision.** Add `presentations/` beside `projects/` for informal talks, one folder per delivery, reusing the project workspace's version, hash, intake and privacy rules by reference (accepted 2026-12-10).

**Rationale.** A talk draws on several projects, students and wiki pages at once and has no submission, so it fits neither a project folder nor an application. Its slides need the same append-only versions; what it adds is reuse tracking and the after-talk return of questions, feedback and contacts.

**Consequences.** Lint covers both workspaces with one checker and one board builder. The owner names each version-1 base, approves public use of unpublished student results item by item, and enters achievements in the professional records; agents only prepare the entry.
