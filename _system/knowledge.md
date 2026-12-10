# Knowledge area

Durable, reusable, traceable knowledge; not tasks, diaries, chats or bookmarks.

## Layout and page types

- `raw/`: Vault-owned original evidence (`papers/`, `web/`, `conversations/` only on request, `assets/`, `other/`), named `YYYY-MM-DD-title.ext`. Never overwrite registered raw; save a new dated snapshot; web snapshots keep URL, title and capture date. Registered Zotero PDFs are evidence too and stay in Zotero (`zotero.md`).
- `wiki/`: compiled pages in `sources/`, `concepts/`, `entities/`, `questions/`, `syntheses/`; `wiki/Home.md` is navigation. New types need approval.
- Source: reading note for one source, not evidence itself. Concept: best current explanation of a mechanism, method or theory. Entity: one named model, dataset, benchmark, simulator, tool, person or organization. Question: a durable research question (`question_status: open | provisional | answered | closed`). Synthesis: a cross-source argument with a clear question and scope.

## Frontmatter

Templates carry every field; lint (E-FM) checks them. Fields needing judgment:

- `summary`: one or two sentences, at most about 200 characters; the index repeats it.
- `aliases`: real names, abbreviations and variants in any language; never invented.
- `tags`: a few broad labels. `sources`: Vault-relative raw paths (or a K1-registered private original). `source_refs`: exact manifest `external_sources` keys for external evidence.
- `evidence_basis: single-source` on a Concept or Entity compiled from one independent source; remove it when a second arrives. A reviewed page may keep it (`reference/evidence-reviews.md`).
- `status: active | archived`. `needs_review: true` only for a real conflict or a question needing human scientific judgment; link it from STATE.
- `updated` is the last semantic edit, not a reverification date. Extra fields (a DOI) never duplicate the body.

## When to create, and what goes where

Create a page only when it is durable, reusable and likely linked from several pages, or a synthesis costly to rebuild; never one of one or two sentences.

- **Concept** from a single source when its subject is a research problem or method family expected to receive more sources; state the problem, routes and open questions. Several Sources usually share one Concept; a Synthesis needs its own argument.
- **Entity** when a Source releases a named artifact for reuse, or when three or more Sources use the artifact as evaluation set, baseline, backbone, data or tool. A mention, citation or table row is not use; a method's name is a Concept. The Entity holds identity, dated facts and what each Source used it for, not the proposing paper's argument.
- **Source**: a paper with continuing research value usually gets one, except duplicates, `no_material` or minor support.
- **Two-way links**: a Concept or Entity citing a Source gets a link back from that Source's related pages saying what it takes. Never manufacture links.
- Keep basenames unique across `wiki/` and filenames aligned with `title`. Merge: move unique content and sources into the canonical page, repair links, archive the old page pointing to it (K5). Raw is never deleted for a merge.

## Provenance, inference, disagreement, freshness

- Cite original evidence next to exact numbers, dates, benchmarks, quotations, current status claims, key results and contested claims; prefer footnotes such as `[^p7]: [[raw/papers/x.pdf#page=7]], Table 2.` with page, section, figure, table or equation locators. Stable paraphrase may rely on `sources`/`source_refs`.
- Wiki-to-Wiki links are navigation, never evidence. Written-back synthesis keeps its underlying originals.
- Mark agent or user conclusions `**[Inference]**`.
- Put competing claims side by side in `Evidence and disagreement`; newer or more numerous is not automatically right. Check dataset, split, metric, version, population, assumptions and protocol first.
- Freshness: snapshots say `as of YYYY-MM-DD`; pointers keep the URL and `last checked: YYYY-MM-DD`.

## Budgets

UTF-8 bytes: Concept 25,000; Entity 12,000; hub Entity (links 10+ Sources) 20,000; `wiki/Home.md` 8,000; `_system/STATE.md` 4,000; the `## Catalog` of `_system/index.md` 20,000 (W-CATALOG). Over budget is W-SIZE; a Concept or Entity at 95% is I-BUDGET: propose a split before compressing. A Source over 30,000 is I-LONGSOURCE, a reminder only: never compress a Source for size. When new evidence would push a page over budget, write it anyway and report the W-SIZE with a split proposal (K5). Never compress text or delete evidence to fit. Patch rather than rewrite; follow one-hop links only.

## Wiki language

The user's explicit request wins; otherwise any Chinese character in the prompt means Chinese body text, else English. Mixed pages are fine; never rewrite text only for language. Keep technical terms, titles, model and dataset names, equations, code and quotations in their original form.

## Bookkeeping

| File | Update when |
|---|---|
| `_system/manifest.json` | capture, ingest, no material, duplicate association, annotation snapshot, Zotero classification. A `sources` record (key: raw path) has `source_url`, `canonical_id` (DOI or arXiv, else null), `content_hash` (`sha256:<hex>`), `captured_at`, `ingested_at`, `disposition`, `pages_created`, `pages_updated`, and `duplicate_of` only with disposition `duplicate`; the key lies under `raw/`, never `inbox/`; other shapes: `reference/manifest.md` |
| `_system/index.md`, STATE inventory | `python3 _system/build.py` after any page creation, rename, archive, or change of summary, aliases or `updated` |
| `wiki/Home.md` | research lines or key navigation change; at most five recent highlights |
| `_system/log.md` | ingest, promote, lint, merge, rename, archive, schema change; never ordinary Query |
| `_system/STATE.md` | an open item, pending review or backlog changes; remove items once their outcome is recorded |
