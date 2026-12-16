# Local evidence checks

See [Daily checks and recovery](checks.md) for the task checklist, command sequence and failure examples.

## Before and after intake

Write a small JSON plan from the supplied materials and the existing records **before** changing them. Keep the plan and receipt in private OS scratch. Use only Vault-relative record names and stable external references inside them. Pin the actual received bytes. Never build an expectation by reading back the proposed result.

1. `python3 -B _system/verify.py prepare PLAN.json --out RECEIPT.json` refuses to replace a receipt. Keep the last output line separately as PIN. Inspect duplicate candidates, especially changed bytes under a similar name, and confirm the intended destination before writing. Use full-text search as well. A match is a reason to inspect a record.
2. After editing run the applicable `python3 -B _system/build.py`. For quick feedback use `python3 -B _system/verify.py check RECEIPT.json --pin PIN`. For completion add `--full` to check the build and run strict lint before readback. A missing input, redirected path, altered receipt or failed expectation blocks completion. Keep the delivery, inspect the failing record and repeat on the same receipt. If intent genuinely changes, document why and reconcile the original pre-change state before preparing another plan.
3. Review meaning, rights and actual external operations separately. Inspect the diff and commit only the intended files locally. Before cleanup or handover repeat the check with `--committed HEAD`. It reopens the evidence, checks the committed records and generated views, and rejects tracked incoming originals. A local check grants no authority to classify, clear an Inbox, send a draft or claim submission. Follow K2, K5 and K6. Dispose only of your own temporary plans after recording durable results.

During intake only, `--full` uses `lint.py --strict --pre-cleanup` with hashes. A presentation Inbox copy identical to a verified registration is expected until the registration commit. The command reports each twin as I-INTAKE and prints the pending count. All other strict findings still block. Inspect each twin locally with `python3 -B _system/lint.py --strict --verbose`. Recheck the receipt with `--full --committed HEAD`. Follow K2 for each copy separately, then run normal strict lint without `--pre-cleanup`. An unresolved copy stays pending and visible as W-PROJECT. The verifier never touches the Inbox.

## Retrieval after writing

Include a top-level `find` array for affected compiled records. Give each entry a natural question, one authorized area and all expected paths. Include old aliases, earlier versions and successor profiles as applicable. The search subprocess gets the question and area alone. The checker compares results and reopens the discovered records. A question with no matching target fails. A hit can still be irrelevant, so inspect the cited passages. If retrieval misses a target, investigate the entry point, language or record. Do not supply the answer path as a query. A duplicate-only or no-material operation with no compiled changes needs no retrieval question.

For wiki/ the first check uses the ordinary question order with verified metadata. At four distinct terms it also considers visible prose unless the query is a direct name or alias lookup. On a miss, the checker requests all full-text locations by path (`search --expand --all --paths-only`) or all same-area records. Inspect `expanded_positions`, especially any past ten. These show discoverability anywhere, not first-page recall. Expanded question search keeps the first seven literal full-text hits, then favors terms found in fewer documents. Explicit keyword searches keep their original order. Reported subprocess bytes include the reopened records. They are not model usage.

## Knowledge sources

Each source has an identity, received hash, duplicate search terms, expected disposition and affected pages. The example is synthetic. Replace the digest and locator with observed values.

```json
{"find":[{"area":"wiki","question":"What did the field trial report about folding?",
 "targets":["wiki/sources/Field trial.md","wiki/concepts/Folding.md"]},
 {"area":"wiki","question":"Fold cue","targets":["wiki/concepts/Folding.md"]}],
 "sources":[{"ref":"raw/web/2030-01-02-example.md",
 "hash":"sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
 "terms":["Field trial","Fold cue"], "canonical_id":"10.1234/fixture",
 "outcome":"new", "pages":{
  "wiki/sources/Field trial.md":{"change":"new","locator":"Table 2","aliases":["Test alias"],"links":["wiki/concepts/Folding.md"]},
  "wiki/concepts/Folding.md":{"change":"update","locator":"Figure 1","keep":["Prior limit"],"links":["wiki/sources/Field trial.md"]}}}]}
```

- Use `new`, `update` or `disputed` for the overall disposition. A page change is `new` or `update`. Each listed page must cite the exact source and include the expected locator. Use distinctive, version-specific text. List both directions for a required reciprocal link. `keep` protects literal passages. Names, raw hash matches and locators alone cannot settle authorship or validate a conclusion.
- For `reuse` name the existing completed reference. For intentional `duplicate` add `duplicate_of` pointing to the earlier completed identical content. For `no_material` keep the original and log the decision. These three use an empty `pages` object. A new byte sequence requires a new reference.
- For an attachment use the full registered reference including the digest, and add e.g. `"external":{"parent":"zotero:user:1:AAAAAAAA","annotations":"not_checked","classification":"pending"}`. Use the real expected states. At check time pass `--attachment REF FRESH_FILE` for each selected attachment only when the adapter has independently resolved its current identity and bytes. Never infer it from a cached name. Unavailable means unverified. Pending classification or annotations remain pending. Offline verification cannot certify live membership, sync or delivery.

## Private records

For project homes, timelines, summaries, relationships and indicators pin the intended visible passages with `expect` and any incoming `materials`. Use the home for internal evidence and the relationship page for project-only proof. The receipt protects prior identifiers, names, timeline rows, criteria, decisions and dated delivery evidence. Reopen the project overview and affected output links after a full build. For formal reports use the same version plan as an application. Never include workspace files in a receipt.

Each entry in the `records` list names a `page` and a `materials` object mapping **incoming** K1 paths to received `sha256:…` values. Use `{}` for no new originals. The check also reopens all originals already registered on the affected record. Give `keep` for verbatim passages that must survive, `expect` for new passages and `aliases` for exact names. These optional arrays contain strings. Read consent is per area (K4).

For a manuscript add a `paper` object. Use full profile paths for `owner` and `lead` (null if explicitly unresolved), exact `stage` and `version`, and `receipts` mapping **all** registered digests to triples such as `["response","r2","parallel"]`. Specify receipt roles from the delivery and record history, independently of the proposed summary. Check old notes and both profiles after a handover. A paper-only operation preserves the meeting list and hand-written profile text. Separate any planned meeting or profile edits.

For a paper, use `expect` to pin the title and any exact feedback or key attribution supported by the delivery. Check the first heading against the original title even if the key matches. Follow the feedback link to the exact registered bytes. If the same file arrived more than once, verify the underlying observation only once. A matching line on another version or another part of the page cannot support a claim by proximity. Record the limits when a role or result is unknown.

Papers with existing or incoming paper fields and new stable paper folders require that object even for partial updates. Legacy records are still readable. Keep protected statements in the visible body, outside comments, examples in fences and metadata. A quotation inside a blockquote is valid. Verify attribution and scope manually.

For an application or talk add `drafts` mapping new version basenames to digests and `files` covering every logical file. The example below describes one file inside `files`.

```json
{"Form":{"current":"Form_v3.docx",
 "confirmed":["2030-05-08","Form_v2.docx","owner note"],
 "actual":["2030-05-02","Form_v1.docx","email","reported, receipt pending"]}}
```

Use the explicit event date, basename and evidence text. A submission takes both channel and receipt text. A delivery takes one evidence string, as does confirmation. Use null for an unrecorded event or missing current file. A reported submission with an outstanding receipt stays qualified. An export check, a template or a stage label cannot supply a missing delivery event. Strict lint and the separate version check reopen registered slide bases. Keep unconverted history visible and explain unresolved bases.

For a project home with internal material use `page` and `materials` only, plus passages or aliases when appropriate. Use empty `files` and `drafts` objects for a new invitation or application with empty tables. Never invent a draft. Older versions on a record still require a complete deliverable list. A bare slash expression starting with a private area name in an index field is treated conservatively as a local path. Spell out alternatives in prose. A public topic URL such as https://example.org/projects/asr is acceptable.

## Protecting existing work

Before a substantial edit, list protected lines and changes of wording. One entry per old record goes in the `protect` array. Include `find` questions for every destination. K5 approval for a move, split or merge is separate. A protection plan never authorizes the edit.

```json
{"page":"wiki/concepts/Folding.md","into":["wiki/concepts/Folding.md"],
 "exact":["No improvement on real recordings.","| Room A | clean | 0.73 |"],
 "review":[{"from":"In Room B, F1 was 0.51 on noisy clips.",
 "to":"On noisy clips from Room B the F1 was 0.51.",
 "target":"wiki/concepts/Folding.md","reason":"Shorter wording, same conditions"}]}
```

- Select complete body lines for verbatim advisor statements, tables, negatives, limits and historical reasons. The checker records counts and original positions. It also retains names, aliases, block anchors, registered evidence, supported source links and archived version identities across the same-area destination set. Include the old title in aliases after an approved rename. For a planned original relocation use `move` mapping an old path to its new path. It requires identical bytes. Use separate checks of backlinks and heading anchors.
- Choose unique excerpts for a semantic `review`. For a correction add `history` with the exact dated historical explanation that must remain. Document the evidence, old reading and reason. Never settle a substantive dispute with a replacement string.
- After editing run `python3 -B _system/verify.py inspect RECEIPT.json --pin PIN`. Each review key binds both records and their contexts. Give an independent reviewer the relevant passages and underlying evidence within scope. Record their decisions keyed by the returned hashes, e.g. `{"sha256:…":{"reviewer":"second reader","approved":true,"basis":"Same room, condition, metric and sample"}}`. Pass this temporary file to check with `--reviews FILE`. Any rejection, missing decision or later document change blocks that check. Preserve the prior text and resolve the discrepancy. A digest cannot attest to a reviewer's identity or guarantee equivalent meaning.

## Cross-page changes

For an approved structural change add an `impact` array. Use one entry per affected area. Prepare scans that area's compiled files, returns inbound references and an inverse mapping, and pins untouched files and the log prefix. Reconcile the list before edits. Keep a matching `protect` entry for each starting page, `find` questions for old and new names, and a recoverable old snapshot. Treat same-name targets as ambiguous until verified. No link is automatically retargeted.

```json
{"area":"wiki",
 "routes":{"wiki/concepts/Old.md":["wiki/concepts/New.md"]},
 "allow":["wiki/concepts/Reference.md"],
 "current":{"wiki/concepts/Reference.md":{
  "summary":"Confirmed on B only.","lead":["Confirmed on B only."],
  "exclude":["All splits pass."],"links":["wiki/concepts/New.md"]}}}
```

`allow` lists other pages expected to change, including referring pages or generated profiles. Require links in both directions where appropriate. The summary comparison is exact. Lead requirements and exclusions apply to Current understanding, and exclusions also cover the summary. An old claim can remain as dated evidence. The checker tests declared same-area links, block destinations and retained inbound paths. Also inspect heading anchors, alias ambiguity, other authorized areas, remaining conflicts and older versions. Rebuild twice, compare outputs, and rerun the old questions on a separate pre-change copy before moving on.
