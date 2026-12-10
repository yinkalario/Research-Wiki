# Research Wiki Schema v3

Protocol version: 3.6.0 (2026-12-10). Release notes are in `CHANGELOG.md`; the numbering rule is in `DECISIONS.md` section 11.

> This file is the authoritative knowledge model for Research Wiki. If a README, agent adapter, or historical design document conflicts with this file, this file and `WORKFLOW.md` take precedence.

## 1. System boundary

Research Wiki stores durable, reusable, and traceable knowledge. It is not a task manager, diary, chat archive, bookmark pile, or PDF filing cabinet.

The Vault contains the following durable assets:

- `raw/`: original evidence that must not be silently overwritten. It establishes what a source said at a particular time; it does not by itself establish truth.
- `wiki/`: current knowledge compiled and continuously maintained by an agent.
- `_system/`: vendor-neutral protocol, state, and bookkeeping.
- `students/`: private supervision records and their original materials (section 12).
- `projects/`: private research projects, their proposal master text, and the applications written for them, with official files and Office version drafts (section 13).
- `presentations/`: private informal talks with their slide version drafts (section 14).

Registered Zotero PDF attachments are an additional evidence location. They stay in Zotero and are not copied into raw by default. The Vault owns portable protocol, source identities, hashes, coverage, and compiled knowledge; it does not own the external bytes. Machine-local paths, agent history, caches, hidden memory, embeddings, and derived indexes are not authoritative state.

## 2. Page types

Research Wiki retains five ordinary compiled knowledge page types.

| Type | Directory | Purpose |
|---|---|---|
| `source` | `wiki/sources/` | A reusable reading note for one source; it is not raw evidence |
| `concept` | `wiki/concepts/` | A definition, mechanism, method, or theory accumulated across sources |
| `entity` | `wiki/entities/` | A persistently important model, dataset, tool, person, or organization |
| `question` | `wiki/questions/` | A durable research question worth accumulating evidence around |
| `synthesis` | `wiki/syntheses/` | Cross-source comparison, overall judgment, or higher-level understanding |

`wiki/Home.md` is a reserved semantic navigation page, not a sixth knowledge type. The records in `students/`, `projects/` and `presentations/` are private operating records with their own frontmatter, not knowledge pages; they stay out of `_system/index.md`. Separate Project (as a compiled knowledge type), Decision, Comparison, or other page types remain deferred until real usage justifies them.

## 3. Required frontmatter

Every ordinary Wiki page must contain:

```yaml
---
title: Canonical Page Title
type: source | concept | entity | question | synthesis
summary: One or two sentences that establish relevance without opening the body.
aliases: []
tags: []
sources: []
status: active | archived
needs_review: false
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

Field semantics:

- `title`: the most common canonical term in the domain.
- `summary`: supports low-token candidate selection; it is not a duplicate of the body abstract. Aim for at most 200 characters: the generated index repeats it verbatim.
- `aliases`: only real names, abbreviations, and common variants in English, Chinese, or another relevant language. Never invent aliases to fill the field.
- `tags`: a small number of broad topic labels. Wiki tags have no controlled taxonomy; Zotero collection rules are separate.
- `sources`: Vault-relative raw paths such as `raw/papers/example.pdf`, including preserved annotation snapshots, or an original registered under the private student-evidence contract in section 12. This supports discovery but does not replace claim-level citations.
- Optional `source_refs`: a list of exact keys in the manifest `external_sources` map. Use it on any page whose claims depend on external evidence, including Concepts and Syntheses. An absent field means an empty list; legacy pages remain valid.
- Optional `evidence_basis`: `single-source` on a Concept or Entity compiled from one source. Remove it once a second independent source is compiled into the page. A reviewed Concept or Entity with additional comparison or follow-up references may retain this label. WORKFLOW section 11 describes how to record the judgment against the exact evidence.
- `status`: ordinary pages are `active`; pages that have been merged or no longer participate in current navigation are `archived`.
- `needs_review`: set to `true` only for a genuine conflict, material uncertainty, or issue requiring human scientific judgment.
- `created` / `updated`: creation date and most recent semantic edit date. `updated` does not mean that all facts were reverified.

Type-specific optional fields are allowed, such as a DOI on a Source page or `question_status` on a Question page. Do not duplicate in frontmatter information that is better expressed in the body.

## 4. Language, naming, and links

### Control-plane language

- Authoritative protocol and operational prose use English. This includes `SCHEMA.md`, `WORKFLOW.md`, `DECISIONS.md`, agent adapters, templates, `STATE.md`, and new `log.md` entries.
- `README.md` is the canonical English human guide. `README.zh-CN.md` is the complete Chinese counterpart.
- System framing, headings, comments, and machine-readable keys use English. Data values such as original titles, names, quotations, aliases, URLs, and paths remain in their canonical or source language.
- `_system/index.md` may retain the language of a page title or summary because those entries are knowledge-derived retrieval data rather than protocol prose.

### Wiki language

- An explicit user language request takes precedence.
- Otherwise, determine the language of body text created or modified in the current operation only from the current user prompt: if the prompt contains any Chinese Han character, write in Chinese; if the prompt is entirely English, write in English.
- This rule applies to both page creation and page updates. It does not require preserving the existing page language. Mixed English and Chinese within one page is allowed, and unrelated content must not be rewritten merely for language consistency.
- Regardless of body language, preserve canonical English technical terms, paper titles, model names, dataset names, equations, code identifiers, and necessary quotations in their original form.
- `aliases` should continue to capture real English and Chinese names and common variants for cross-language retrieval. Do not invent aliases merely to create bilingual symmetry.

### Naming and links

- Keep the filename and `title` aligned where practical, and keep basenames unique across `wiki/`.
- Use Obsidian `[[wikilinks]]` only when a connection materially helps understanding or navigation.
- There is no required link count. A legitimate orphan is better than a fabricated relationship.
- Do not create pages that contain only one or two sentences and cannot be reused independently.
- Rename, merge, and delete require user confirmation and corresponding updates to links, index, manifest, and log. The only exception is verified inbox cleanup as defined in `WORKFLOW.md`; it removes only a verified, Git-untracked delivery copy.

## 5. Create, update, and page boundaries

### Update before create

Before creating a page, search titles, aliases, key terms, and synonyms. If an appropriate page already exists, merge the material knowledge into it.

A new page must satisfy at least one of these conditions:

- It represents a durable and reusable concept, entity, or research question.
- It is likely to be referenced from multiple pages.
- It has enough independent content that separation clearly improves navigation or reasoning.
- It is a genuine cross-source synthesis that would be costly to reconstruct later.

Do not split every paragraph into a page. Entity thresholds are in the Entities subsection below.

### Single-source Concepts and two-way links

- A Concept does not require two or more sources. Create a Concept from a single source when its subject is a durable research problem or method family that is expected to keep receiving sources, and the page states the compiled problem, routes, and open questions rather than restating one paper. Do not defer such a page until a second or third source arrives.
- Mark a Concept whose evidence comes from one source with the optional frontmatter field `evidence_basis: single-source`, and remove the field when a second independent source is compiled into it.
- Not every Source needs its own Concept. Several Sources commonly share one Concept; a Source whose subject already has a Concept joins that Concept instead of creating a parallel one.
- Links between a Concept and the Sources it compiles or cites are two-way: when a Concept links to a Source, add a link back from that Source's related-pages section stating what the Concept takes from it. A Source that no Concept compiles is a legitimate orphan and may say so in a comment.

### Entities

- An Entity page describes one concrete named object: a model family or checkpoint, dataset, benchmark, simulator, tool, software, person, or organization. It holds identity (aliases, canonical URL, proposing paper, release date), dated key facts, and the relationships and evidence that accumulate across Sources. It does not restate the proposing paper's argument; that stays in the Source page. A method's name alone is not an Entity; a method is compiled into a Concept.
- Create an Entity when a Source releases or establishes a named artifact for reuse by later work (a benchmark, dataset, model, simulator, tool, or library), even when that Source is the only evidence so far. Mark it `evidence_basis: single-source` and remove the field when a second independent Source is compiled into it.
- Also create an Entity when a named artifact is used as an evaluation set, baseline, backbone, data source, or tool by three or more Source pages, even if no Source is about it. Compile it from the existing Source pages: the Entity records what each Source used it for, what it found, and where Sources disagree.
- Being mentioned, cited in related work, or listed in a comparison table is not use. Do not create an Entity merely because a source mentions a noun.
- Entity–Source links are two-way under the same rule as Concepts: when an Entity cites a Source, that Source's related-pages section links back and states what the Entity takes from it. When a new Source uses an artifact that already has an Entity, update that Entity before creating any new page.

### Source and Raw

- Raw stores Vault-owned evidence; a registered Zotero attachment supplies external original evidence.
- A Source page stores the compiled understanding of one source.
- Not every registered source needs a Source page. Do not create empty pages just to represent a link.
- A Source page is not final evidence for other pages; material claims must remain traceable to the registered original evidence.

### Academic or research paper Source page

A paper with continuing research value should usually receive its own Source page. Exact duplicates, `no_material` sources, or papers that add only minor support to an existing conclusion are exceptions. A paper Source page is a reusable research reading note, not a rewritten abstract. Coverage depth is determined by Standard, Deep, or Exhaustive Ingest, but every mode should address the following when the paper contains material information about them:

- research question, context, contribution, and scope;
- core definitions, assumptions, method or architecture, and key design choices;
- datasets, splits, preprocessing, baselines, metrics, and experimental setup;
- key results, ablations, sensitivity, negative results, and threats to validity;
- author-stated limitations, reproducibility information, open questions, and relationships to existing Wiki knowledge.

There is no fixed equation quota. Standard and Deep retain enough equations and derivations to understand the central contribution, interpret experiments, compare methods, and assess reproduction requirements. Exhaustive covers every equation and derivation with material value. Every mode omits textbook, decorative, or repetitive equations that add no practical understanding. For every retained equation, record:

- readable LaTeX;
- symbols, inputs, outputs, and units where applicable;
- assumptions, the equation's role in the method, and necessary derivation logic;
- an equation, section, or page locator.

Apply the same principle to figures and tables. Standard and Deep selectively compile visual evidence that carries a central claim, experimental comparison, failure mode, or method structure. Exhaustive covers all material visual evidence. Do not truncate at a fixed count or mechanically copy decorative material.

The ingest mode changes reading coverage and compilation granularity, not page type, frontmatter, or provenance requirements. Details not compiled into a Source page remain locatable in registered original evidence through locators, subject to its availability. Never present "recoverable on demand" as if it had already been verified.

### Concept and Synthesis

- A Concept is the best current explanation of a topic and is updated as sources accumulate.
- A Synthesis is a cross-source analysis with a clear question, comparison dimension, scope, or conclusion.
- If the content merely explains a topic, update the Concept. Create a Synthesis only when there is an independent argument or comparison.

### Question

Use Question pages only for durable research questions, not one-off queries. The recommended optional field is:

```yaml
question_status: open | provisional | answered | closed
```

## 6. Provenance

The following require a nearby original-evidence citation:

- exact numbers, dates, and benchmarks;
- direct quotations;
- current product, software, organization, or policy status;
- key experimental results;
- contested conclusions or claims that are easy to misinterpret.

Prefer Markdown footnotes that point to Vault-relative raw paths:

```markdown
The experiment reports a score of 12.3 on Dataset X.[^paper-p7]

[^paper-p7]: [[raw/papers/example.pdf#page=7]], Table 2.
```

Web snapshots may link to headings. For papers, retain page, section, figure, table, or equation locators when readily available. Ordinary stable paraphrases may rely on the page-level `sources` or `source_refs` fields and do not require a footnote on every sentence.

Links between Wiki pages support navigation and explanation; they do not create circular evidence. When derived synthesis is written back to the Wiki, retain the underlying raw sources, registered private student originals where applicable, or exact external source references.

## 7. Inference, disagreement, and freshness

### Inference

Mark conclusions not directly stated by a source and derived by an agent or user:

```markdown
**[Inference]** This result may imply...
```

### Disagreement

- Present competing claims, scopes, and sources side by side in the relevant page's `Evidence and disagreement` section.
- Do not assume that a newer source or a larger number of sources is necessarily correct.
- First check for differences in dataset, split, metric, version, population, assumption, and evaluation protocol.
- When human judgment is required, set `needs_review: true` and add a link in `_system/STATE.md`.

### Freshness

- Timeless: no freshness metadata is required.
- Snapshot: use `as of YYYY-MM-DD` in the body.
- Pointer: retain the authoritative URL and add `last checked: YYYY-MM-DD`.
- Do not apply a universal rule such as "90 days without an update means stale."

## 8. Lifecycle and structural changes

- An agent may create and update `active` pages.
- Ordinary additive ingest does not require review of every edit.
- When merging pages, move unique content and sources into the canonical page, repair links, mark the old page `archived`, and point it clearly to the canonical page.
- Raw evidence is never deleted because a Wiki page is merged or archived.
- Schema changes require user confirmation and a `log.md` entry. Update `DECISIONS.md` only when the accepted architecture or its rationale changes.

## 9. Token-aware invariants

- Use the index, summaries, aliases, and targeted search to filter candidates before reading full pages.
- In the first Standard Ingest pass, open no more than 5 candidate pages in full. For later candidates, prefer frontmatter, summaries, or matching sections.
- Prefer targeted patches over full-page rewrites.
- A page states current knowledge, not a history of additions. New evidence goes into the section it belongs to, and the page's current understanding is revised to match; dated sections or sections after `Related Wiki pages` are accretion to consolidate.
- Size budgets (UTF-8 bytes): Concept 25,000; Entity 12,000; hub Entity 20,000; `wiki/Home.md` 8,000; `_system/STATE.md` 4,000. A hub Entity is one that links at least 10 distinct Source pages, such as a shared model family or dataset; lint counts the links, so no page declares itself a hub. A budget is a signal for consolidation or a split proposal, never a reason to delete evidence.
- Page count is a risk signal, not a hard limit on legitimate knowledge updates.
- Do not expand the cascade on weak relationships or traverse the entire Wiki graph.

## 10. Explicitly excluded from v2

- Numeric confidence or source-quality scoring;
- typed relationship ontology;
- claim ledger or contradiction database;
- Project as a compiled knowledge page type (the private project workspace of section 13 is an operating area);
- vector DB, graph DB, embeddings, PPR, or BM25;
- background watcher, scheduled ingest, or unattended reconciliation;
- staging transactions, locks, or multiple writers.

## 11. External evidence and backward-compatible manifest v2

The root object has `version: 2`, `last_updated`, `sources`, `external_sources`, and `zotero_items`. Keep all v1 `sources` records and raw-path keys intact. Missing v2 maps in a v1 manifest are read as empty; upgrade the root before writing external records. Never invent historical coverage for legacy records.

- `sources` keeps Vault-relative raw keys and the existing fields from WORKFLOW section 12. Optional `duplicate_of` points to an already registered raw key or external reference with the same hash. Annotation snapshot records also carry `snapshot_kind: zotero_annotations`, `source_ref`, and `payload_hash`.
- `external_sources` is keyed by `zotero:user:<user-id>:<attachment-key>:<sha256-hex>` (the last component is the full 64-character digest without the `sha256:` prefix). Personal libraries only in v2; other libraries require an explicit scope extension. The stable Zotero account user ID is not a local SQLite libraryID (often 1) or an API alias (often 0). Resolve and verify it without saving credentials. If identity cannot be established, report the blocker rather than register a guessed identity.
- `zotero_items` is keyed by `zotero:user:<user-id>:<item-key>`. It holds resumable classification state for a parent item, or the attachment itself for a standalone PDF. This state is separate from file snapshots.

External record fields:

```json
{
  "provider": "zotero",
  "library": {"type": "user", "id": "<stable-account-user-id>"},
  "item_key": "<parent-or-standalone-key>",
  "attachment_key": "<attachment-key>",
  "title": "<source title>",
  "canonical_id": null,
  "source_url": null,
  "paper_version": null,
  "content_hash": "sha256:<64-hex>",
  "open_uri": "zotero://open-pdf/library/items/<attachment-key>",
  "captured_at": "YYYY-MM-DD",
  "ingested_at": null,
  "ingest_status": "incomplete",
  "disposition": null,
  "duplicate_of": null,
  "pages_created": [],
  "pages_updated": [],
  "coverage": {
    "mode": "standard",
    "text_pages": [],
    "visual_pages": [],
    "sections": [],
    "deferred": []
  },
  "annotations": {"status": "not_checked", "checked_at": null, "snapshot_paths": []}
}
```

`ingest_status` is `incomplete|complete`; set `ingested_at` only after durable compilation or a verified duplicate/no-material outcome. `disposition` is `new|update|disputed|no_material|duplicate`, or null while incomplete. Coverage mode is `standard|deep|exhaustive`; page arrays contain actual 1-based physical PDF pages. Duplicate registration may have empty new coverage and inherit evidence only through the verified `duplicate_of` record. `annotations.status` is `not_checked|complete|failed`; complete with no snapshots is valid when nothing was used. A failed annotation read is not an empty annotation set and prevents finishing the combined Inbox workflow unless the user explicitly waives it. A waiver must name the failed/unavailable scope and user decision in the log; retain the failed annotation status rather than marking unread content complete.

Item classification record fields:

```json
{
  "source_refs": [],
  "classification_status": "pending",
  "rules_revision": null,
  "memberships_before": [],
  "planned_add": [],
  "planned_remove": [],
  "memberships_after": [],
  "inbox_status": "present",
  "reason": "",
  "updated_at": "YYYY-MM-DD"
}
```

Classification status is `pending|complete|needs_review|failed`; Inbox status is `present|removed|not_applicable`. Membership values are collection keys. Persist the intended delta and pre-write membership before external changes; append completed before/after deltas to the log before replacing a record for a later operation. `source_refs` names the explicitly selected attachment scope, not every historical attachment under a paper.

A merged item keeps its record as a tombstone. The optional field `merged_into` holds the `zotero_items` key of the keeper, which must be a registered record that is not itself merged. A tombstone has `classification_status: complete`, `inbox_status: not_applicable`, empty `planned_add`, `planned_remove` and `memberships_after`, its last verified memberships in `memberships_before`, and the merge date and outcome in `reason`. Never plan membership writes for a tombstone. An external record whose attachment was re-parented by the merge takes the keeper's `item_key` and moves from the tombstone's `source_refs` to the keeper's; a record whose attachment went to the Trash with its item keeps its `item_key` and stays in the tombstone's `source_refs`. A redundant copy later moved to the Trash under WORKFLOW section 18 step 6 keeps its external record, leaves the keeper's `source_refs`, and states the move in `coverage.deferred`. External keys, hashes and `duplicate_of` never change in a merge. See WORKFLOW section 18.

STATE holds unfinished multi-item migrations, selected item keys, and remaining work; it is not a second manifest.

### Version, citation, and graph semantics

- SHA-256 hashes the actual PDF bytes mechanically. Collection names, hierarchy, membership, metadata, and Zotero record revision counters do not define a PDF hash or a paper version.
- Different bytes create a separate immutable source identity even for the same attachment key. Do not assume that byte differences imply a scientific revision. Preserve previous records and flag unavailable historic bytes; a hash cannot restore them.
- Keep used old attachments in Zotero. Never overwrite, delete, merge, or reparent them as an ingest side effect. When versions are materially different, retain claim-to-version distinctions within the existing Source note unless a separate note has independent value.
- Provide two human-readable Zotero links in the Source page provenance block, each with descriptive link text rather than a bare key: a locate link for the parent item, `[Locate item ITEM](zotero://select/library/items/ITEM)`, and an open link for the registered attachment, `[Open PDF ATTACHMENT](zotero://open-pdf/library/items/ATTACHMENT)`. Nearby claim citations use the attachment link with a page locator, e.g. `[PDF p.7](zotero://open-pdf/library/items/ATTACHMENT?page=7)`, together with the exact source reference and section/figure/equation locator. Printed page labels may supplement, never replace, physical page numbers. The external reference `zotero:user:...` is a manifest key, not a URI: label it as such in the page and never present it as a link. It can be defined once in a named provenance block and referenced by footnotes.
- The URI opens the current attachment; it does not verify historical bytes. An agent must resolve and hash the attachment before attributing new answers to the registered snapshot. Changed or unavailable bytes must be reported.
- Obsidian graph relationships use meaningful Wiki-to-Wiki links. External Zotero URIs are not Wiki graph nodes. Classification changes alone do not change a page's semantic `updated` date or compiled content.

### Annotation evidence

Read annotations for the selected attachment, filter any parent-wide result by attachment, and distinguish author text, user comments, and agent inference. Preserve only annotations/notes actually used in compilation, as immutable Markdown under `raw/other/`; put necessary image evidence under `raw/assets/`. Do not copy the PDF or mechanically mirror all Zotero notes.

A snapshot records the exact source reference and PDF hash, capture time, annotation/note keys, text, comment, color when present, physical page and original position/page label when available, and any preserved assets. Missing fields remain unknown. Imported notes without a page are labeled as such. They cannot establish paper facts without checking the PDF.

For deduplication, compute `payload_hash` from UTF-8 JSON with sorted object keys, compact separators, and records sorted by stable key. Include the source reference, actual selected content, positions, and asset content hashes; exclude capture time and volatile sync counters. Preserve the actual normalized payload in the snapshot for recomputation. The raw file gets its own `content_hash` over its complete bytes. Unchanged payload reuses the existing snapshot; changed content creates a new file. Query never persists snapshots unless explicitly promoted.

## 12. Advisor-owned student workspace

`students/` is the advisor's private, portable workspace for supervision across meetings. It resolves meeting materials and private ideas by student and date. A student operating record has its own frontmatter, outside the five compiled `wiki/` types and their index. The advisor remains the audience for recommendations and meeting outputs unless they request a specific shareable draft. No student account or messaging integration is required. Use ordinary Markdown and Vault-relative links; preserve existing meaningful basenames and aliases.

| Location | Durable content |
|---|---|
| `students/<year_name>/<name>.md` | One student profile with `type: student`, `entry_year`, `name` and `status: active / graduated / left`. Preserve existing names, aliases and useful optional fields. Keep the current direction, evidence for progress, blockers, meeting links, next action and feedback on reading suggestions here. |
| `students/<year_name>/Inbox/` | Private incoming reports and supplementary files awaiting routing or disambiguation. |
| `students/<year_name>/Meetings/YYYY-MM-DD/` | One note per meeting, conventionally `YYYY-MM-DD Name.md`, with its original basename preserved on migration. For two meetings on the same date, give the other note a documented time or session suffix, preserve the first basename and keep a separate evidence list for each. The sibling `materials/` holds originals for that date. |
| `students/<year_name>/Notes/` | Independent student/advisor notes, informal feedback, undated material and work explicitly saved as a standalone note. Saving a research question or hypothesis defaults to a private Question in `wiki/questions/`. A note may link to any relevant meeting without implying that it occurred there. Register a note's companion originals in `Notes/materials/`, using separate filenames or subdirectories there when needed. |
| `students/Library/` | In migrated private Vaults, `Papers/`, `Topics/`, `Concepts/`, `Ideas/` and `History/` retain existing cross-student records and migration evidence. These archives can be searched when relevant. Reusable literature belongs in the existing `wiki/` model through its normal ingest or promotion workflow. |

**Evidence contract.** A meeting has `type: meeting`, `student` (a resolvable link to its profile), `date` (ISO calendar date matching its directory), `materials`, `material_hashes` and `missing_materials`. An independent note has `type: student_note` and the same student and material fields. Its date may be omitted if unknown. Use quotes for wiki links in YAML. Write file paths relative to the Vault root. For every verified original in `materials`, put `sha256:<64 lowercase hex digits>` at the same position in `material_hashes`. Each path must resolve to the bytes with that hash. Empty lists are valid for a discussion without attachments. Record a known but unavailable legacy filename, relative path or locator in `missing_materials` without assigning it a digest. Missing, unreadable and verified carry different evidentiary weight. Use prose for the role of each material, page/slide/figure/section locators and version relationships. A compiled student note can document what the student reported; still address the supporting artifact when making an independent technical claim.

Student evidence does not enter the paper manifest merely by being deposited. On a private compiled page, a verified student original may be listed in `sources` using its Vault-relative path when the original is registered and hash-checked on its owning meeting or note. Cite a precise page, slide or section when available. A student profile, meeting summary, Inbox copy or missing-material placeholder does not establish original-evidence provenance. Keep these private pages and their links out of the public starter. A referenced published paper can use its existing wiki/Zotero identity. The same literature compilation rules apply to any generally reusable page. Private notes may record multiple source perspectives, but student-reported, advisor-proposed and agent-inferred claims must remain attributable. Track proposed ideas as hypotheses until empirical evidence warrants a stronger label. A public starter carries no identifiable profile, private meeting, attachment, recommendation history or private index entry.

## 13. Private project and application workspace

`projects/` is the owner's private workspace for research projects and the applications written for them: proposals, quota or resource requests, renewals, midterm and final reports. It is an operating area beside `students/`, not a compiled knowledge type. Research-type applications live here. Talent, honour and nomination applications, and the owner's achievement records, stay in the owner's separate professional records. Cite a professional record read-only by its stable identifier (for example `PRJ-0001` or `SRC-0066 P0343`) and the field it supplies. Never copy or edit it from here.

**Three layers.** Each kind of content has one owner.

| Layer | Location | Owns |
|---|---|---|
| Knowledge | `wiki/` and Zotero | Reusable literature knowledge. Literature bytes and metadata stay in Zotero. |
| Project master | `projects/<YYYY_short>/母本/` | The most complete accepted Markdown text of the project's research narrative, organized by the proposal outline. Applications draw on it; it never regenerates an Office file. |
| Application | `projects/<YYYY_short>/applications/<call>/` | One submission event: official files, Office version drafts, the record of field sources, decisions, versions and the submitted package. |

| Location | Durable content |
|---|---|
| `projects/项目申请.md` | Generated board (`python3 _system/build_projects.py`). Never edit it by hand. |
| `projects/Library/` | Cross-project material: `提纲/` holds outlines (`type: outline`), plus `团队与平台.md` and `研究积累.md`. Links must resolve. |
| `projects/<YYYY_short>/<short>.md` | Project home, `type: project`. `YYYY` is the start year, or the application year for an unfunded application. An application without a host project still gets a project folder with `status: applying`. |
| `projects/<YYYY_short>/母本/` | Master modules (`type: project_module`), one per outline part by default; `参考文献.md` (`type: project_references`); `figures/` for figure sources and exports. Split a module above 25,000 bytes. |
| `projects/<YYYY_short>/内部资料/` | Internal originals such as the task book, budget book and defence slides, registered on the project home. |
| `projects/<YYYY_short>/Inbox/` | The intake for project files: official blanks and notices, internal originals and Office files the owner edited, placed by the owner and awaiting routing. |
| `.../applications/<call>/<call>.md` | Application record, `type: application`. `<call>` is `YYYY_<事项>`, named as the owner names the matter. |
| `.../applications/<call>/官方资料/` | Official blank templates, notices and platform instructions, registered on the application record. Read-only. |
| `.../applications/<call>/版本稿/` | Office version drafts, `<file>_vN.<ext>`, registered in the record's Versions table. Append-only. |

When one application relies on several projects, its folder sits under the primary project and `projects` lists all of them. `applications/` also holds midterm and final reports, distinguished by `kind`.

**Frontmatter.** Use quotes for wikilinks in YAML and full Vault-relative link targets inside `projects/`: basenames repeat across projects, so short links do not resolve here, and a page outside `projects/` reaches a project page only by its full path.

```yaml
# Project home
type: project
title: ""                    # short name, matches the folder
task_title: ""               # official title on the task book or contract
funder: ""
period: ""                   # project execution period, e.g. 2026-10 – 2029-10
status: applying | active | completed | declined
role: ""
professional_refs: []        # e.g. PRJ-0001
outline: "[[projects/Library/提纲/NSFC面上提纲]]"
materials: []                # files under this project's 内部资料/
material_hashes: []
missing_materials: []
created: YYYY-MM-DD
updated: YYYY-MM-DD

# Master module
type: project_module         # or project_references for 参考文献.md
project: "[[projects/<YYYY_short>/<short>]]"
outline: ""                  # outline parts covered, e.g. 二 2.1–2.2
updated: YYYY-MM-DD

# Application record
type: application
title: ""
project: "[[projects/<YYYY_short>/<short>]]"   # the home of the folder that holds it
projects: []                 # every supporting project home, primary first
kind: proposal | midterm | final | renewal | other
call: ""                     # official call or notice name
funder: ""
host_org: ""                 # host organization named on the form
deadline: ""                 # ISO date or empty
stage: preparing | ready | submitted | approved | declined | withdrawn
materials: []                # files under this application's 官方资料/
material_hashes: []
missing_materials: []
created: YYYY-MM-DD
updated: YYYY-MM-DD
```

`materials` and `material_hashes` follow the paired-list evidence contract of section 12. A project home registers files in its `内部资料/`; an application registers files in its `官方资料/`. Every file in those two directories and in `版本稿/` is registered. Inbox files and figure files are not.

**Application record tables.** Lint reads these level-2 sections; each holds one table whose first columns are fixed. Further columns and sections are free.

| Section | Leading columns | Rule |
|---|---|---|
| `## Files` | File, Template, Current, Required, Status | One row per deliverable file. File is the logical name and the stem of its drafts. Template names a registered file in `官方资料/` or `—`. Current is the latest registered draft of that file. |
| `## Versions` | File, Version, Date, SHA-256, Changes, Based on, Feedback, Master commit, Stage | One row per draft in creation order. Version is the exact filename `<File>_vN.<ext>`; N rises within each file. The hash covers the bytes in `版本稿/`. Changes lists content and layout changes in enough detail to reproduce the draft from its base. Stage marks a reviewable, submitted, signed or approved draft without renaming it. |
| `## Mapping` | Form section, Master, Note | Which master paragraph each form section draws on, as a link with a block anchor (`#^rc1`) or heading. |
| `## Submissions` | Date, Files, Channel, Receipt | Which draft of each file was submitted together, separated by `;` or `+`. |

The record also keeps a field-check table (field, value, source and location, status: confirmed, pending or owner-edited), the owner's decisions, one consolidated list of open questions, the verbatim text written only for this application, the budget or quota calculation, a cross-file consistency check, an AI-use log for the disclosure item, and the delivery check. Stage is a property of the application and does not follow the version number.

**Office files are final.** The submitted layout lives only in the Office file. The master holds reusable text and never regenerates a form. Version 1 starts as a copy of the official blank. Every later version copies the previous version and changes only the named content in place, plus any recorded layout adjustment needed to keep that content visible. A registered draft is never modified; a correction becomes the next version. Several deliverables in one application keep separate version lines in the same `版本稿/`. Binary files stay out of Git (local or remote). The hash registered in tracked Markdown and the owner's versioned file backup together establish and restore each version.

**Master and evidence.** A master paragraph carries a block anchor and a one-line status: draft or accepted, the application version it came from, and its basis (Zotero key, wiki page, registered student original, internal original, or professional identifier). Only text the owner accepted in a version, or confirmed directly, becomes accepted. A form-length compression stays a variant in the application and does not replace the master text. Literature stays in Zotero: `参考文献.md` lists citation key, title, `zotero://select` link, the wiki Source page when one exists, and the paragraphs that use it. Unpublished student results cited for preliminary work name the registered original and whether the result is student-reported or verified.

**Links and privacy.** Project pages may link to `wiki/` pages and to student records; student records may link back by full path. A `wiki/` page never links into `projects/` and does not name an unpublished project. Project names, master text and application content stay out of the public starter, public exports and external searches; an external search uses public topic terms. The public starter carries the protocol, empty templates, the generic outline and synthetic fixtures only.

**Intake.** The owner manages any archive of project files outside the Vault by hand. Agents never read, scan, watch or mirror it. Project work starts when the owner names what to apply for; files enter only through the project `Inbox/` or a path the owner gives for that task, and are then copied and registered.

## 14. Private presentation workspace

`presentations/` holds the owner's informal talks (invited talks, keynotes, seminars, workshops, lectures, internal talks). It is an operating area beside `projects/` under the same link and privacy rules (section 13). A reviewed report for a funded project stays in its `applications/`; a student's own talk stays in the student's records.

| Location | Content |
|---|---|
| `presentations/报告.md` | Generated board (`python3 _system/build_projects.py`): default template, upcoming talks, open follow-ups. |
| `presentations/Inbox/` | The single intake. |
| `presentations/Library/` | `PPT制作规范.md` (the owner's slide rules) and `模板/` (slide templates, not registered). |
| `presentations/<YYYY-MM-DD_short>/<folder>.md` | Record, `type: presentation`, one folder per delivery. |
| `.../资料/` | Invitations and programmes, registered in `materials`/`material_hashes`. |
| `.../版本稿/` | Slide drafts `<File>_vN.<ext>`, registered in Versions. Append-only. |
| `.../素材/` | Demos and figure sources, not registered. |

**Frontmatter.** Required: `title`, `event`, `event_type` (invited, keynote, seminar, workshop, lecture, internal), `date`, `status` (invited, preparing, ready, delivered, cancelled), `duration` (talk+Q&A minutes, `25+5`). `template` names the file in `Library/模板/` the deck uses; a deck based on an earlier talk repeats that talk's `template`. The talk with the latest registered version 1 supplies the default template. Other fields are in the template.

**Tables.** `## Files` and `## Versions` follow section 13, with Template `—` and the template's seven Versions columns (feedback goes in Changes; stage draft, shared or delivered); the Office-files-are-final rule applies. `## Reuse` (Slides, Source, Basis, Public, Note) maps slides to master anchors, wiki pages, Zotero keys, student originals or professional identifiers; Basis is published, verified or student-reported; a row drawing on unpublished student results or on `projects/` content starts as `ask`, and no Public cell may stay `ask` once status is ready. Slide text never replaces master or wiki text. `## Follow-ups` (Person, Affiliation, Topic, Next step, Due, Status open or done) feeds the board.
