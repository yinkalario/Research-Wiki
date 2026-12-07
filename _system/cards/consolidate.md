# Task card: consolidate a page

Use when lint reports W-APPEND or W-SIZE, or the user asks to tidy a page. Rules: WORKFLOW section 11 "Consolidation". Consolidation of more than 10 pages, a split into new pages, or a merge needs the user's confirmation of the page list.

1. Work in batches of at most 5 pages. Make sure the pages are committed before editing, so the old text is the `HEAD` version. Add answer-check questions for the pages to `_system/evals/answers.json` and score `python3 _system/evals/answers_eval.py --rev HEAD`.
2. Move each appended or dated section into the matching body section. Rewrite Definition/Current understanding so it states the current view, update stale counts, and keep `Evidence and disagreement` side by side. Do not shorten claims into generic summaries: keep numbers, conditions, locators and disagreements.
3. Over the size budget after integration: propose a split into narrower Concepts (or move per-source detail back to Source pages) instead of deleting material.
4. Keep frontmatter identity fields (`title`, `type`, `aliases`, `sources`, `source_refs`, `created`) and Source provenance blocks unchanged unless correcting an error. Consolidation is not a semantic update: keep `updated` unless the compiled view changed.
5. Gate each page: `python3 _system/lint.py --compare-evidence HEAD "<page>"` reports no removed pointer (or each removal is justified in the log), then `python3 _system/lint.py` shows no W-APPEND on the page.
6. Score `python3 _system/evals/answers_eval.py` on the working tree, and list for the user the rewritten sentences whose meaning could have shifted.
7. `python3 _system/build_index.py`, log entry naming every page, the gate and answer-check results, commit the batch.
