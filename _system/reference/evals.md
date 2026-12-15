# Reference: retrieval and answer checks

Both runners are offline and read-only. Run from the Vault root. --root selects a copy and --cases selects another fixture. --json writes machine-readable results to stdout. Keep results private. A starter with no cases has no measured baseline. Default reporting returns 0 even for a failed check. --strict returns 1 on failure or an empty selection. Invalid inputs return 2.

## Retrieval

`lookup.py search --question '…' --explain` searches titles, known aliases and summaries. The metadata order starts with seven literal matches, then favors rare whole identifiers. Variants in case, spacing, underscores or hyphens can point to distinct objects. Keep every candidate until checked against the record.

When the whole question is a catalog name or alias and there are no other terms, matching entries in the metadata results move to the front together. Check for ambiguity. Other questions with four or more distinct case-folded terms also search the visible prose of each wiki/ page. The prose pass excludes frontmatter, fenced blocks, comments and lines with private locators. Length-normalized term frequency, rarity, metadata and whole identifiers determine first-page membership, protecting the first two metadata results. An identifier naming a page or a paper with an author-year suffix receives extra weight. Retained top-ten entries stay in order. Other metadata hits and body matches remain available. This costs an extra read of each page, with no saved full-text index. Output uses catalog rows. An explanation adds matching terms only. A hit does not establish relevance.

`--offset N` and `--all` use the same complete order. Literal terms without a question retain the original ranking. Short questions initially use metadata only. For uncertain, incomplete or multi-object results keep earlier hits and use `--expand` for an independent full-text order, verified index and line locations. Try both languages. Inspect the passages in context.

`_system/evals/retrieval.json` contains questions, literal terms and expected pages. Run `python3 -B _system/evals/retrieval_eval.py --strict --verbose` for dev. Filtering precedes page checks. --split holdout or --split all is an explicit final comparison only. Do not tune on held-out results. After using them to change pages or search, replace the holdout for a future evaluation.

Save a dev --json result to an OS temporary file, then run `python3 -B _system/evals/retrieval_eval.py --strict --baseline FILE`. Alternatively use --compare-root OLD to apply exactly the selected questions to both snapshots in one run. Compare the selection, expected pages and, for new reports, question digests. Both indexes need current builds. Strict fails on missing disk or index pages, missing hits, any worsened expected rank or lower hit@5, mean per-question recall@10 or mean reciprocal rank. Compare integer positions and exact fractions before display rounding. Review changes to other top-ten candidates.

For historical comparisons, first-pass bytes count all UTF-8 text before the Summaries heading, including the preamble and final line ending. This matches `lookup.py search --catalog`. Large Catalogs have numbered continuations. Lint checks the budget on each part returned by `search --catalog-page N`. Concatenating them recovers the full Catalog. Ranked result payloads and model input tokens are different quantities. Index scores test findability with supplied terms. Check natural questions, bilingual expansions, body fallback and answer quality separately.

## Answers

`_system/evals/answers.json` holds page paths, facts, stale substrings and optional lead requirements. Use immutable batch and question IDs together. Before consolidation add questions from committed text, run `python3 -B _system/evals/answers_eval.py --rev HEAD --verbose`, and run `python3 -B _system/evals/answers_eval.py --strict` after edits. --batch and --exclude-batch (repeatable) separate new cases from the historical set. --compare-root OLD scores the same fixture against the old pages. --baseline FILE accepts a prior --json result.

Strict fails for a missing page, missing fact, a stale statement or a required fact absent before Mechanism or structure, Relationships or Evidence and disagreement. Substring tests do not prove meaning, attribution, scope or correct version. Review original locators and cross-area boundaries independently. Search engines, embeddings and other derived stores stay out until a documented failure warrants them.
