# Task card: project application, form field or new version

Detailed rules: SCHEMA section 13, WORKFLOW section 21. Project content is private: keep it out of wiki pages, public exports and external searches.

1. Open `projects/项目申请.md`, then the project home and the application record. Ask if two projects or applications remain plausible. Take files only from the project `Inbox/` or a path the owner gives; never browse the owner's own project archive.
2. Read the record's Files, Mapping and Field check tables; open only the master modules, originals and drafts the task needs.
3. Field question: answer from the field-check table, project home and internal originals, master, professional identifier, then the owner, in that order. Give the value with its source and locator; keep execution and usage periods apart; recompute totals.
4. New version: copy the latest registered draft (or the base the instruction names, recorded in Based on) to `<File>_v(N+1)` first, change only the named content in place, register its hash and every content and layout change in Versions, point Files at it. A layout fix needed to keep content visible (row height, line spacing) is allowed but named and registered. Never edit a registered draft or rebuild a form from Markdown; if a library rewrites every part, check the other parts are unchanged.
5. Before delivery: render old and new drafts to PDF (Word where available) in a disposable workspace, compare page by page, confirm every paragraph is fully visible (fixed-height rows clip silently; across a page break, match in order and tolerate interleaved labels), compare row properties too, list differences, check shared fields across files, and record the result in Delivery check.
6. Owner-edited file in `Inbox/`: identify its file line and base version by text, not filename; register it as the next version, list differences from the master, write back only what the owner confirms, then clear the Inbox copy (section 21).
7. Run `python3 _system/lint.py` and `python3 _system/build_projects.py` (then `--check`), inspect the diff, commit Markdown only. Signing and submitting stay with the owner.
