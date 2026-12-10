# Card: Zotero Inbox or item batch

Loads: `ingest-standard.md` and its files, `_system/zotero.md`, `_system/zotero-collections.md`; annotation snapshots: `reference/manifest.md`. Merges or collection restructuring: `reference/zotero-maintenance.md`.

1. Confirm the stable library identity; resolve `00 Inbox`, Topics and Methods by key and ancestry.
2. Discover the scope with compact metadata, paginated to completion.
3. Run the duplicate-item check over discovered items before resolving attachments. Candidates are neither filed nor removed from Inbox until resolved; merging needs the user's approval of the listed groups.
4. Per item, serially: resolve the PDF attachment, hash it, run the duplicate gate, read per the chosen mode, read the selected attachment's annotations, preserve only used annotations. One item's failure never authorizes unverified writes for it or rereading completed items; resume from durable state, not chat memory.
5. Plan the batch's Wiki changes once. Run a Concept pass and an Entity pass over the whole batch, collecting each page's deltas, and integrate each page once, in place. Over 10 page changes: post the plan and wait.
6. Re-hash before finalizing. Bookkeeping, lint and commit as in `ingest-standard.md` steps 7–8; log both passes, naming `none` when empty.
7. Classify: persist each item record first; add Topics and Methods memberships; read back. Then, as a separate step once every gate passes, remove Inbox membership; read back. Log before/after keys, lint, commit (K6); a device without Git reports the pending commit.
8. Report compilation, annotations, classification and Inbox completion separately.

Outside ordinary authority: group libraries, deleting items, replacing attachments, rewriting metadata, writing annotations, automatic tags. Never empty the Zotero Trash.
