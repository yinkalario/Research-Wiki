# Reference: Zotero duplicate items and collection restructuring

Rarely used. Rules of `zotero.md` still apply; Projects and Archive stay protected.

## Duplicate items

The manifest hash gate keeps the Wiki free of duplicate knowledge; it does not remove a second Zotero item for the same paper. Zotero allows double imports, so duplicates arrive through ordinary use.

1. **Detect** as `zotero.md` says, at every discovery, and on request for the whole library.
2. **Verify.** Hash every candidate's PDF. An exact duplicate's PDF bytes equal a PDF of its match. Same identifier with different bytes is a new snapshot, never a merge. An item without a PDF, or with a different item type or conflicting metadata that matters, is listed for the user.
3. **Propose.** List each group: keeper, items to merge, memberships, child attachments, notes and annotation counts. The keeper holds the completed non-duplicate record that Source pages link; otherwise the oldest item. The user approves listed groups; approval covers exactly those.
4. **Preserve.** Read annotations and child notes of every item to be merged first (`zotero.md`, Annotations). A merge carries collections, tags and children onto the keeper; a carried Projects or Archive membership is the user's own relationship and is reported, not removed. Record the pre-merge snapshot (memberships, children, PDF hashes) in the log and the group list in STATE before the first write.
5. **Merge and verify.** Use the adapter's merge so merged items go to the recoverable Zotero Trash; never empty it and never delete an item or attachment directly. Read back each keeper: live, managed memberships equal the pre-merge ones plus carried ones, merged items trashed. A carried Inbox on a completed keeper is removed as the usual separate step. Report where every attachment ended: re-parented, or trashed with its item.
6. Byte-identical PDFs left under one keeper are reported. Trashing the redundant copy needs its own approval and never touches the attachment Source pages link.
7. **Bookkeeping.** The merged item's classification record becomes a tombstone: `merged_into` the keeper's `zotero_items` key (a registered, unmerged record), `classification_status: complete`, `inbox_status: not_applicable`, empty planned and after lists, last verified memberships in `memberships_before`, date and outcome in `reason`; never plan writes for it. A re-parented attachment's external record takes the keeper's `item_key` and moves to the keeper's `source_refs`; one trashed with its item stays with the tombstone; a redundant copy trashed later keeps its record, leaves the keeper's `source_refs` and says so in `coverage.deferred`. Keys, hashes and `duplicate_of` never change. Log before and after. No hash, note, knowledge or `updated` date changes.

Reversal: restore from the Zotero Trash and compare with the logged snapshot; Git restores only Vault bookkeeping.

## Collection review and migration

At user-triggered Zotero ingest or maintenance, compare the live Topics and Methods tree with the baseline in `zotero-collections.md`: names, parent keys, rule revision. The live tree is actual membership; the baseline is not authority to undo later human edits. Projects changes trigger nothing.

1. Misleading names, duplicate scopes or conflicting structure: propose old and new names and boundaries, key mapping, affected collections and item counts with examples. Cross-dimension overlap is not an error. Renaming, moving, merging, splitting or deleting needs approval of the concrete plan, which covers its stated reclassification.
2. Before changing, log the full affected tree and a paginated membership snapshot; keep progress and remaining keys in STATE. Recheck for human changes before writes; a conflict pauses that item.
3. Reevaluate every item in affected collections and descendants; splits also review candidates in the broader branches. Source notes and metadata first, then targeted reading. A spelling rename still checks memberships.
4. Add verified target membership before removing only the approved obsolete one; keep Projects, Archive and manual exceptions. Never "delete collection and items"; verify the inventory before an approved collection deletion. No test collections in the real library.
5. Record before and after, decisions, unresolved cases and the new rule revision; update the baseline only with verified results. Later external edits get a new plan, not a silent migration. Classification never triggers re-ingest.

Reversal compares current membership with logged deltas and applies a reviewed inverse without undoing intervening manual edits. Missing historic PDF bytes need a Zotero backup or the user's original.
