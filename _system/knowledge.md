# Knowledge area

Traceable knowledge only. No tasks, diaries, chats or bookmarks.

## Layout and page types

- Immutable `YYYY-MM-DD-title.ext` snapshots in raw/ under papers/, web/, assets/, other/ or conversations/ (only by request). Keep URL, title and capture date for web snapshots. Save changes as new snapshots. Registered external PDFs stay in Zotero.
- `wiki/` holds sources/ (one reading note per source), concepts/ (current explanation of a mechanism, method or theory), entities/ (one named model, dataset, benchmark, simulator, tool, person or organization), questions/ (durable question, question_status open/provisional/answered/closed), syntheses/ (scoped cross-source argument) and Home.md (navigation). New types need approval.

## Frontmatter

Use the template (E-FM).

- summary: 1–2 sentences, about 200 characters maximum, reused in the index. aliases: real multilingual variants and abbreviations only. tags: a few broad labels.
- sources: Vault-relative raw or K1-registered private originals. source_refs: exact external_sources keys.
- Mark a Concept or Entity based on one independent source `evidence_basis: single-source`. Remove on a second independent source. Reviewed cases may retain it (reference/evidence-reviews.md).
- status active/archived. Only conflicts or real scientific judgments get needs_review: true and a STATE link. updated dates semantic edits only. Avoid duplicating body fields such as DOI.

## When to create, and what goes where

Create substantive pages with lasting reuse across several pages, or a synthesis costly to rebuild. Never just 1–2 sentences.

- A Concept may start with one source for a research problem or method family likely to attract others. Explain problem, routes and open questions. Often shared by Sources. A Synthesis needs its own argument.
- Entity: named artifact released for reuse, or used by at least three Sources as evaluation set, baseline, backbone, data or tool. Mentions, citations and table rows do not count. Record identity, dated facts and each use. Keep the proposing argument on the Source and method names on Concepts.
- Source: normally for papers of continuing value except duplicates, no_material or minor support. A Concept or Entity drawing on one must have a meaningful reverse link in the Source's related pages stating what it takes.
- Unique basenames throughout wiki/, matching title. On approved merge preserve unique content and sources, fix links, archive the old page pointing to the canonical one. Never delete raw.

## Provenance, inference, disagreement, freshness

Cite originals beside exact numbers, dates, benchmarks, quotes, status, key results and contested claims. Prefer footnotes with page, section, figure, table or equation, e.g. `[^p7]: [[raw/papers/x.pdf#page=7]], Table 2.` Stable paraphrase may rely on sources/source_refs. Wiki links are navigation. Keep original evidence on syntheses.

Mark agent and user conclusions **[Inference]**. Put competing claims together in Evidence and disagreement. Compare dataset, split, metric, version, population, assumptions and protocol before judging. Recency or count alone never decides. Date snapshots `as of YYYY-MM-DD` and URL pointers `last checked: YYYY-MM-DD`.

When evidence changes, keep one bounded current assessment in the lead and summary. Preserve the earlier dated judgment with its evidence, what changed and why. Separate reported findings, verbatim advisor guidance, independent checks and inference. For a demonstrable transcription error record both readings, the correction date, original version and locator. On a material unresolved conflict, keep both accounts, mark needs_review and link the open question in STATE. Ask the owner before adjudication (K5). Leave the warning visible. Check answers about the original position, current support, reason for change and remaining disagreement.

## Budgets

UTF-8 limits are 25,000 for Concept, 12,000 for Entity (20,000 with 10+ Source links), 8,000 for Home and 4,000 for STATE (W-SIZE). Each generated Catalog part has a 20,000 byte limit (W-CATALOG). Use `lookup.py search --catalog-page 1` and follow the page count, or `--catalog` for all parts. Search always covers the whole index. At 95% for Concepts/Entities propose a split (I-BUDGET). Write needed evidence even over budget, report W-SIZE and propose a split (K5). Source over 30,000 is informational (I-LONGSOURCE). Never shorten or drop evidence to fit. Patch in place, follow one hop.

## Wiki language

Follow the Language section of `AGENTS.md`. Keep the surrounding page's language when adding a passage unless the intended use calls for another. Preserve source titles and quotations verbatim. Where useful, include a common translated term as an alias for retrieval. Do not translate older pages just for consistency.

## Bookkeeping

- _system/manifest.json on capture, ingest, no_material, duplicate, annotation snapshot or classification. Each sources key under raw/ (never inbox/) records source_url, canonical_id (DOI/arXiv or null), content_hash (sha256:<hex>), captured_at, ingested_at, disposition, pages_created, pages_updated. duplicate_of iff duplicate. Other shapes in reference/manifest.md.
- Build index and STATE inventory after creation, rename, archive, summary, alias or updated changes. Refresh Home for research lines or key navigation, up to five recent highlights.
- Append to _system/log.md for ingest, Promote, lint, merge, rename, archive or schema change. Never log ordinary Query. Keep only open items, reviews and backlog in STATE, remove resolved items once recorded.
