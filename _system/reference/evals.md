# Reference: retrieval and answer checks

Both runners are offline and read-only. Run from the Vault root. --root selects a copy and --cases selects another fixture. --json writes machine-readable results to stdout. Keep results private. A starter with no cases has no measured baseline. Default reporting returns 0 even for a failed check. --strict returns 1 on failure or an empty selection. Invalid inputs return 2.

## Retrieval

`_system/evals/retrieval.json` contains questions, literal terms and expected pages. Run `python3 -B _system/evals/retrieval_eval.py --strict --verbose` for dev. Filtering precedes page checks. --split holdout or --split all is an explicit final comparison only. Do not tune on held-out results. After using them to change pages or search, replace the holdout for a future evaluation.

Save a dev --json result to an OS temporary file, then run `python3 -B _system/evals/retrieval_eval.py --strict --baseline FILE`. Alternatively use --compare-root OLD to apply exactly the selected questions to both snapshots in one run. Compare the selection, expected pages and, for new reports, question digests. Both indexes need current builds. Strict fails on missing disk or index pages, missing hits, any worsened expected rank or lower hit@5, mean per-question recall@10 or mean reciprocal rank. Compare integer positions and exact fractions before display rounding. Review changes to other top-ten candidates.

First-pass bytes count all UTF-8 text before the Summaries heading, including the preamble and final line ending. This matches `lookup.py search --catalog` and lint. Ranked result payloads and model input tokens are different quantities. Index scores test findability with supplied terms. Check natural questions, bilingual expansions, body fallback and answer quality separately.

## Answers

`_system/evals/answers.json` holds page paths, facts, stale substrings and optional lead requirements. Use immutable batch and question IDs together. Before consolidation add questions from committed text, run `python3 -B _system/evals/answers_eval.py --rev HEAD --verbose`, and run `python3 -B _system/evals/answers_eval.py --strict` after edits. --batch and --exclude-batch (repeatable) separate new cases from the historical set. --compare-root OLD scores the same fixture against the old pages. --baseline FILE accepts a prior --json result.

Strict fails for a missing page, missing fact, a stale statement or a required fact absent before Mechanism or structure, Relationships or Evidence and disagreement. Substring tests do not prove meaning, attribution, scope or correct version. Review original locators and cross-area boundaries independently. Search engines, embeddings and other derived stores stay out until a documented failure warrants them.
