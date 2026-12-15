# Daily checks and recovery

## Which checks to run

Start from the task card and the authorized area. Keep one writer. For routine intake use the affected records and their neighbors, then complete the normal full-hash and commit checks below. No stress run or sealed questions are needed for a routine change.

| Task | Before changing anything | During the edit | Evidence needed to finish |
| --- | --- | --- | --- |
| Add | Read the delivery, search exact and old names and hashes, then prepare `sources` or `records` and `find` | Compile at the approved owner. Keep the received bytes. Build the affected views. | Reopen all required objects and the matching originals. Verify the citation in context. |
| Revise | Pin the earlier material and the new receipt. List passages that must survive in `keep` or `protect`. | Keep drafts and replies separate. Leave unresolved and conflicting evidence visible. Run `inspect` for rewording. | Check the version, provenance, negative evidence and any decisions bound to the new text. Retrieve both the prior and current record. |
| Rename, split or merge | Obtain K5 approval. Back up the old tree with its originals. Match `protect` and `impact` routes. | Keep old aliases. Fix incoming and outgoing links, headings, blocks and dated references. | Check every former entry point, backlinks and full content. Rehearse the inverse mapping on a copy. Run the wider checks below. |
| Handover | Identify the original owner, successor, latest meeting, versions and exact feedback. Pin the old names and both profiles. | Keep originals with the owner. Update the lead and build the student views. | Query the former name and both people. Check the registered versions, lead, meeting and next step. For an application or talk separate current, confirmed and actually sent files. |
| Release | Match the earlier revision and backup, save local changes, define the permitted generic files and the comparison sample. | Rehearse on an isolated populated copy and a clean starter. Inspect exported paths, content and history separately. | Require repeatable builds, closed failure cases, old-name access, evidence recovery, semantic review and a tested rollback. Obtain separate approval before publication. |

Use `python3 -B _system/build.py --only students` for a paper-only change and repeat with `--check`. Use the full builder for mixed changes. Run `python3 -B _system/lint.py --strict --zone students` for a focused view of issues. This filter limits reporting. It does not replace full lint. Inspect the affected passages with `lookup.py read PATH --area students --line N-M`. Substitute authorized values for all placeholders. Never paste a private receipt or its review into a shared report.

For a receipt-backed change use this sequence from the Vault root. PLAN.json and RECEIPT.json stand for distinct JSON files in a private OS temporary directory outside the Vault. PIN stands for the entire last line from prepare. Replace the example filenames with the actual private paths. Read [the plan and receipt instructions](verification.md) for supplemental inputs, including fresh external bytes and independent reviews. Stop at the first failure.

```sh
python3 -B _system/verify.py prepare PLAN.json --out RECEIPT.json
# Review candidates, then perform the authorized edit and build.
python3 -B _system/verify.py check RECEIPT.json --pin PIN
python3 -B _system/verify.py check RECEIPT.json --pin PIN --full
git diff --check
# Inspect the actual changes and make the scoped local commit.
python3 -B _system/verify.py check RECEIPT.json --pin PIN --full --committed HEAD
# Resolve any eligible pending deliveries under K2 before this final check.
python3 -B _system/lint.py --strict
```

## Failure and recovery

- A nonzero result leaves the operation open. Keep the delivery, both versions, the original receipt and its pin. Run `python3 -B _system/lint.py --strict --verbose` locally for file-level details, `python3 -B _system/lint.py --codes` for explanations, and `python3 -B _system/build.py --check` for stale views. A private record name may be redacted. Match each affected plan entry locally to its registered file, version and hash. Do not resolve an identity conflict by choosing the most recent filename.
- For example, a rebuilt profile and the paper note can agree on v1 while the received manuscript is v2. Check the original bytes, the manuscript row and the separate reply rows against `paper.receipts`. Fix the note if supported, rebuild the profiles and repeat the same check. A late v1 may legitimately be history. A reported handoff needs its own evidence.
- A missing locator requires reopening the cited passage and the correct version of the original. A failed readback requires rechecking names, supported aliases, bilingual terms, full text and scope. Never add an unrelated phrase just to make a search succeed. On a missing commit, sync conflict, wrong pin, unverified original or unclear scientific meaning, preserve the competing versions and resolve the evidence gap first.
- Without the helper, compare the delivery list, original hashes, archived roles, verbatim feedback, negative evidence and rendered tables manually. Walk both directions of links from old and new names. Inspect Catalog, Summaries and the complete permitted text. Use the earlier layout and matching tools on a separate copy if necessary. Record remaining gaps. Without a verified registration commit, retain Inbox copies and defer handover.

## Wider checks

For a high-impact change or release follow the [upgrade and recovery guide](restore.md). Rebuild twice on a copy and compare bytes including protected manual regions. Check both prior and new queries. For a scoped acceptance, record the chosen sample, reuse applicable receipts, repeat only affected checks and label any gaps. Do not infer general accuracy or restart an interrupted assessment. For a full regression run the following commands, then use [private evaluation instructions](evals.md) where populated fixtures are available. An empty starter has no measured recall. Evaluate all affected workflow failures, scale and interrupted recovery where relevant. A new claim of independent performance requires a fresh, disjoint, predeclared set.

```sh
python3 -B _system/lookup.py rules --check
python3 -B _system/build.py --check
python3 -B _system/lint.py --strict
python3 -B -m unittest discover -s tests
python3 -B tests/student_workflow_smoke.py
```
