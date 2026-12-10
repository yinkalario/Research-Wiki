# Task card: presentation, slides or after-talk debrief

Detailed rules: SCHEMA section 14, WORKFLOW section 22 (which defers to section 21 for versions, intake and validation). Presentation content is private: keep it out of wiki pages, public exports and external searches.

1. Open `presentations/报告.md`, then the record. Take files only from `presentations/Inbox/` or a path the owner gives.
2. New talk: folder `YYYY-MM-DD_<short>` from the template; register invitation material in `资料/`; keep title, abstract and bio as sent in Brief; outline against the duration.
3. Reuse: link master anchors, wiki pages, Zotero keys, student originals or professional identifiers; ask item by item before an unpublished student result or `projects/` content goes Public yes.
4. Slides: follow `presentations/Library/PPT制作规范.md` (this request > template > rules). v1 copies the file the owner names, else the board's default template; record `template`, and Based on with its SHA-256. Later versions copy the latest draft, change only named content, register hash and changes. Never generate a deck from Markdown.
5. Before ready: export to PDF in a disposable workspace; record in Export check slide count against duration, overflow, fonts, embedded media, the slide rules, organizer requirements, no Public ask.
6. After the talk: status delivered, mark the delivered draft, write Debrief and Follow-ups, propose wiki questions without naming the talk, prepare the professional-record entry for the owner.
7. Run `python3 _system/lint.py` and `python3 _system/build_projects.py` (then `--check`), inspect the diff, commit Markdown only.
