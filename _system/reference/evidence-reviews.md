# Reference: remembering a reviewed single-source warning

A Concept or Entity can cite several records while drawing its central claim from one independent source. After checking the originals, keep `evidence_basis: single-source` and record why the other materials are comparisons, background or follow-up, in `_system/evidence-reviews.json` under the exact page path. Each entry covers that page and this warning only.

1. `python3 _system/lint.py --review-snapshot "wiki/concepts/Example.md"` prints the current evidence as JSON.
2. Under `reviews`, create or update the page's entry: `reviewed_on` (YYYY-MM-DD), `reason` (the judgment and its evidence), `evidence` (the printed object). Keep `version` 1. Recheck changed originals before replacing a snapshot.
3. `python3 _system/lint.py --strict`: a matching review counts as unchanged; everything else is checked as usual.

The snapshot records identities and SHA-256 digests of the page's own `sources` and `source_refs` (`cited`) and of related evidence (`related`): originals on linked Source pages in either direction, manifest records associated with the page, other registered versions of the same attachment or parent item, and their annotation snapshots. New, removed, replaced or unverifiable evidence reopens the warning, including a drop to one citation; reordering and unrelated catalog edits do not. Full lint checks local bytes; Zotero uses registered versions; `--no-hash` uses registered hashes for local material. A changed label or moved page leaves a stale entry to retire; an invalid entry is reported and silences nothing. Older Vaults may omit the ledger.
