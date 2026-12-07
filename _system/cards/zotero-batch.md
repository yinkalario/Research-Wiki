# Task card: Zotero Inbox batch

Detailed rules: WORKFLOW sections 15–18, SCHEMA section 11, `_system/zotero-collections.md`. Read those sections for this task; per paper, follow `ingest-standard.md`.

1. Confirm the stable library identity and resolve `00 Inbox`, Topics and Methods by key.
2. Discover Inbox items with compact metadata, paginated to completion.
3. Run the duplicate-item check (section 18) over the discovered items before resolving attachments. Candidates are not filed or removed from Inbox until resolved; merging needs the user's approval of the listed groups.
4. Per item, serially: resolve the PDF attachment, hash it, run the duplicate gate, read per the chosen mode, read annotations of the selected attachment, preserve only used annotations.
5. Plan the batch's Wiki changes once: collect the deltas for each Concept and Entity across all papers, then integrate each page once (in place, per `ingest-standard.md` step 6). Do not rewrite the same page once per paper. More than 10 page changes: post the plan and wait.
6. Bookkeeping and lint as in `ingest-standard.md` steps 7–8; log both the Concept pass and the Entity pass, naming `none` when empty.
7. Classification: persist the item record (memberships before, planned add/remove, reason) before writing; add Topics/Methods memberships, read back; then remove Inbox membership as a separate step after every completion gate passes; read back.
8. Report compilation, annotations, classification and Inbox completion separately.

Projects and Archive are protected. Never delete items or attachments; never empty the Zotero Trash.
