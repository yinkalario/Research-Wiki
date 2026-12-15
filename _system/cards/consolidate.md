# Card: consolidate or split a page

Loads: knowledge.md reference/evals.md contracts.md#K6

Use when lint reports W-APPEND, W-SIZE or I-BUDGET, or the user asks; never for I-LONGSOURCE. More than 10 pages, a split into new pages or a merge needs the user's approval of the page list (K5). Runs in maintenance, never once per ingested paper.

1. Batches of at most 5 pages. Commit first so `HEAD` holds the old text. Add answer-check questions for the pages to `_system/evals/answers.json` and score `python3 _system/evals/answers_eval.py --rev HEAD`. Pin exact passages, conditions and planned rewrites (reference/verification.md, Protecting existing work).
2. Near or over budget (I-BUDGET, W-SIZE): first choice is a split, a Synthesis when the material has its own argument, otherwise narrower Concepts, or per-source detail moved back to Source pages. Compressing a Concept is the last resort; a Source is never compressed for size.
3. Move each appended or dated section into the matching body section; rewrite Definition and Current understanding to the current view; update stale counts; keep disagreements side by side. Keep numbers, conditions, locators and disagreements; never shorten claims into generic summaries.
4. Keep identity frontmatter (`title`, `type`, `aliases`, `sources`, `source_refs`, `created`) and provenance blocks unless correcting an error. Keep `updated` unless the compiled view changed.
5. Gate each page: `python3 _system/lint.py --compare-evidence HEAD "<page>"` reports no removed pointer (or each removal is justified in the log), and lint shows no W-APPEND there.
6. Score `answers_eval.py` on the working tree. Check the protection plan and obtain independent contextual review of changed wording. Report any uncertainty to the user.
7. `python3 _system/build.py`; log every page with gate and answer-check results; commit the batch.
