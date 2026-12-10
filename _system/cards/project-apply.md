# Card: project, application, form field or Office version

Loads: `_system/projects.md`, `_system/contracts.md`. Private (K4).

1. Open `projects/项目申请.md`, then the project home and the application record; ask if two remain plausible. Take files only from the project `Inbox/` or a path the owner gives (K2).
2. Read the record's Files, Mapping and Field check tables; open only the modules, originals and drafts the task needs.
3. Field question: follow the lookup order in `projects.md`; give value, source and locator; recompute totals.
4. New version (K3): copy the latest registered draft (or the named base) to `<File>_v(N+1)` first, change only named content in place, register hash and every change, point Files at it, log AI use.
5. Before delivery: render old and new drafts, compare page by page, run the clipped-text and row-property checks, check shared fields across files; record the Delivery check.
6. Owner-edited file: identify file line and base by text, register it as the next version, list differences from the master, write back only what the owner confirms.
7. `python3 _system/lint.py`, `python3 _system/build.py`, then `--check`; inspect the diff; commit Markdown only; clear verified Inbox copies (K2). Report records, drafts, the delivery check, open questions. Signing and submitting stay with the owner.
