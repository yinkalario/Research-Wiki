# Card: Zotero item or batch

Loads: zotero.md zotero-collections.md
On ingest: cards/ingest-standard.md
On classify: contracts.md#K6
On snapshot: reference/manifest.md
On waiver: reference/manifest.md
On restructure: reference/zotero-maintenance.md contracts.md#K6

1. Verify library identity, Inbox, Topics, Methods, keys, ancestry and live tree.
2. Discover the requested scope with compact metadata through the last page.
3. Check duplicate items before attachments. For local history use lookup.py manifest KEY --all --json. Leave candidates unfiled and in Inbox until resolved. For merges or collection changes load restructure and require an approved list.
4. Before ingest load the Standard card and its rules. Serially resolve each PDF, hash it, check duplicates, read at the selected depth, check this attachment's annotations, snapshot only used content. Resume from records. Do not reread completed items or let one failure permit unverified writes.
5. Plan the batch once. Run separate Concept and Entity passes, then integrate each page's changes together (K5).
6. Re-resolve and re-hash the selected version before finalizing. Check the intake receipt with fresh bytes (reference/verification.md). Apply Standard steps 7–8. Log both passes, including none.
7. Load classify even for resumed filing. Persist classification plans. Add and verify memberships, then separately remove Inbox only after all checks and read back. Log before/after keys, lint and commit. Without Git report pending commit.
8. Report compilation, annotations, classification and Inbox steps separately.

Exclude group libraries, deletion, attachment replacement, metadata and annotation edits, automatic tags. Never empty Zotero Trash.
