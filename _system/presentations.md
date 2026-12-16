# Presentations area

`presentations/` holds independent talks, including invited talks, keynotes, seminars, workshops, lectures and internal talks (K4). Keep formal project reports in their application record and student talks in the student's records. For a project-related talk, link each actual home in projects, give audience, coverage, cutoff and basis, and use Output use for project-specific OUT citations with exact filenames and slide locators. The project overview derives actual use from dated Deliveries. Leave a one-off verbal update unfiled unless a record is useful.

| Location | Content |
|---|---|
| `presentations/报告.md` | Generated board (`python3 _system/build.py`): default template, upcoming talks, open follow-ups |
| `presentations/Inbox/` | The single intake (K2) |
| `presentations/Library/` | `PPT制作规范.md` (the owner's slide rules) and `模板/` (templates, not registered) |
| `presentations/<YYYY-MM-DD_short>/<folder>.md` | Record, `type: presentation`, one folder per delivery |
| `.../资料/` | Invitations, programmes and the source material the owner supplies for this talk (earlier decks, papers), registered (K1) |
| `.../版本稿/` | Slide drafts (K3) |
| `.../素材/` | Demos and figure sources, not registered |

## Record

Required frontmatter: `title`, `event`, `event_type`, `date`, `status` (invited, preparing, ready, delivered, cancelled), `duration` (talk+Q&A minutes, `25+5`); others are in the template. `template` names the file in `Library/模板/` the deck uses; a deck based on an earlier talk repeats that talk's `template`. The talk whose version 1 is newest supplies the board's default template.

**Tables.** `## Files` has one row per deliverable, Template `—`, and Current naming the newest registered draft. `## Versions` uses the template's seven columns, one row per registered draft (feedback goes in Changes, stage draft, shared or delivered). `## Follow-ups` (Person, Affiliation, Topic, Next step, Due, Status open or done) feeds the board.

`## Reuse` maps Slides, Source, Basis (published, verified or student-reported), Public, Note and Owner record. Keep one table. For ready and delivered, missing or unresolved decisions fail lint. If nothing is reused, keep the empty table and add the separate line `No reuse.` below it.

- Public `yes` applies only to the recorded use. For student-reported results, private student sources (including a Wiki citation to a registered original) or project material, start at `ask`. Require an item-specific owner decision, its date (YYYY-MM-DD in Owner record), evidence and scope in Note. Other rows may omit the last column in legacy tables. Verification alone grants no permission. Review source, quotation, version, audience and slides manually. Do not extend an earlier decision. Slide text never replaces master or wiki text.
- Public `no` requires Slides `excluded` or an internal talk with Note starting `Internal only.` Verify exclusions in the actual deck. Lint checks the record only. Never infer consent or modify the decision to pass.

Record explicit owner adoption under `## Confirmations`, actual use under `## Deliveries` (Date, Files, Evidence). One dated package per row, exact registered filenames separated by ; or +. Version status links each file to Versions, Files, latest confirmation and delivery, and Open questions (one unresolved bullet per item). Same-day ties follow table order. A single legacy delivered row identifies the version only. Otherwise missing evidence stays unknown. Ready alone confirms neither event.

## Prepare

When the owner names a talk, create its folder from the template, copy invitation material from the Inbox into `资料/` and register it, and keep title, abstract and bio in Brief, marking the text sent to the organizer with its date. Name the actual presenter in Brief from the owner or the programme, or leave `unknown`. Making a deck does not make the owner its presenter. Outline against the duration. Fill Reuse; ask the owner item by item before an unpublished student result or any `projects/` content becomes Public yes; student results get an acknowledgement slide.

## Slides

Follow `presentations/Library/PPT制作规范.md`; the owner's request this time outranks the template, and the template outranks the rules. Version 1 (K3) copies the file the owner names (an earlier deck or a template), else the board's default template; a new template goes into `Library/模板/` first. Record it in `template` and in Based on with its SHA-256, which also registers it for clearing its Inbox copy. Once version 1 is registered, file every other Inbox file the owner supplied for this talk: copy it into `资料/`, register it, give its role in Brief (which slides draw on it, or read only), and clear the Inbox copies under K2 after the commit; a file whose talk is unclear stays in the Inbox and is reported. Lint warns (W-PROJECT) while a registered copy is still in the Inbox. Build slides inside the copy; never generate a deck from Markdown. Before status ready, export to PDF in a disposable workspace and record in Export check: slide count against duration, overflow, fonts, embedded media, the slide rules, organizer requirements, no Public `ask`. The clipped-text and row-property checks of `projects.md` do not apply.

## After the talk

Set status delivered, mark the delivered draft, write Debrief and Follow-ups from what the owner supplies. Propose, without naming the talk, any research question worth a `wiki/questions/` page; write it after the owner agrees. Text the owner accepts goes back to the master or `projects/Library/研究积累.md`. Only when the owner is confirmed as the actual presenter, prepare a one-line professional-record entry (date · type · title · event, session, place · duration · language · mode · host); the owner records it. For a deck made on someone else's behalf, or an unknown presenter, prepare no entry and infer no personal credit. Filing, versions and reuse follow the same rules either way.
