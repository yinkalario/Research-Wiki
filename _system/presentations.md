# Presentations area

`presentations/` holds the owner's informal talks: invited talks, keynotes, seminars, workshops, lectures, internal talks (K4). A reviewed report for a funded project stays in its application; a student's own talk stays in the student's records.

| Location | Content |
|---|---|
| `presentations/报告.md` | Generated board (`python3 _system/build.py`): default template, upcoming talks, open follow-ups |
| `presentations/Inbox/` | The single intake (K2) |
| `presentations/Library/` | `PPT制作规范.md` (the owner's slide rules) and `模板/` (templates, not registered) |
| `presentations/<YYYY-MM-DD_short>/<folder>.md` | Record, `type: presentation`, one folder per delivery |
| `.../资料/` | Invitations, programmes and the source material the owner supplies for this talk (earlier decks, papers), registered (K1) |
| `.../版本稿/` | Slide drafts (K3) |
| `.../素材/` | Demos and figure sources, not registered |

**Record.** Required frontmatter: `title`, `event`, `event_type`, `date`, `status` (invited, preparing, ready, delivered, cancelled), `duration` (talk+Q&A minutes, `25+5`); others are in the template. `template` names the file in `Library/模板/` the deck uses; a deck based on an earlier talk repeats that talk's `template`. The talk whose version 1 is newest supplies the board's default template.

**Tables.** `## Files` has one row per deliverable, Template `—`, and Current naming the newest registered draft. `## Versions` uses the template's seven columns, one row per registered draft (feedback goes in Changes; stage draft, shared or delivered). `## Reuse` (Slides, Source, Basis, Public, Note) maps slides to master anchors, wiki pages, Zotero keys, student originals or professional identifiers; Basis is published, verified or student-reported; a row drawing on unpublished student results or on `projects/` content starts as Public `ask`, and none may stay `ask` once status is ready. Slide text never replaces master or wiki text. `## Follow-ups` (Person, Affiliation, Topic, Next step, Due, Status open or done) feeds the board.

**Prepare.** When the owner names a talk, create its folder from the template, copy invitation material from the Inbox into `资料/` and register it, and keep title, abstract and bio in Brief, marking the text sent to the organizer with its date. Outline against the duration. Fill Reuse; ask the owner item by item before an unpublished student result or any `projects/` content becomes Public yes; student results get an acknowledgement slide.

**Slides.** Follow `presentations/Library/PPT制作规范.md`; the owner's request this time outranks the template, and the template outranks the rules. Version 1 (K3) copies the file the owner names (an earlier deck or a template), else the board's default template; a new template goes into `Library/模板/` first. Record it in `template` and in Based on with its SHA-256, which also registers it for clearing its Inbox copy. Once version 1 is registered, file every other Inbox file the owner supplied for this talk: copy it into `资料/`, register it, give its role in Brief (which slides draw on it, or read only), and clear the Inbox copies under K2 after the commit; a file whose talk is unclear stays in the Inbox and is reported. Lint warns (W-PROJECT) while a registered copy is still in the Inbox. Build slides inside the copy; never generate a deck from Markdown. Before status ready, export to PDF in a disposable workspace and record in Export check: slide count against duration, overflow, fonts, embedded media, the slide rules, organizer requirements, no Public `ask`. The clipped-text and row-property checks of `projects.md` do not apply.

**After the talk.** Set status delivered, mark the delivered draft, write Debrief and Follow-ups from what the owner supplies. Propose, without naming the talk, any research question worth a `wiki/questions/` page; write it after the owner agrees. Text the owner accepts goes back to the master or `projects/Library/研究积累.md`. Prepare a one-line professional-record entry (date · type · title · event, session, place · duration · language · mode · host); the owner records it.
