# Projects area

`projects/` is the owner's private workspace for research projects and the applications written for them: proposals, quota or resource requests, renewals, midterm and final reports (K4). Talent, honour and nomination applications and achievement records stay in the owner's separate professional records, cited read-only by identifier (for example `PRJ-0001`, `SRC-0066 P0343`) and field; never copied or edited from here.

## Three layers

| Layer | Location | Owns |
|---|---|---|
| Knowledge | `wiki/` and Zotero | Reusable literature knowledge; literature bytes and metadata stay in Zotero |
| Master | `projects/<YYYY_short>/母本/` | The most complete accepted Markdown text of the research narrative, by proposal outline; never regenerates an Office file |
| Application | `projects/<YYYY_short>/applications/<call>/` | One submission: official files, Office drafts (K3), the record of sources, decisions, versions and the submitted package |

## Layout

| Location | Content |
|---|---|
| `projects/项目申请.md` | Generated board (`python3 _system/build.py`) |
| `projects/Library/` | `提纲/` outlines (`type: outline`), `团队与平台.md`, `研究积累.md` |
| `projects/<YYYY_short>/<short>.md` | Project home, `type: project`; `YYYY` is the start year, or the application year when unfunded. An application without a host project still gets a folder, `status: applying` |
| `.../母本/` | Modules (`type: project_module`), one per outline part by default; `参考文献.md` (`type: project_references`); `figures/`. Split a module above 25,000 bytes |
| `.../内部资料/` | Internal originals (task book, budget book, defence slides), registered on the home (K1) |
| `.../Inbox/` | Project intake (K2) |
| `.../applications/<call>/<call>.md` | Application record, `type: application`; `<call>` is `YYYY_<事项>` as the owner names it |
| `.../applications/<call>/官方资料/` | Official blanks, notices, platform instructions; read-only, registered on the record (K1) |
| `.../applications/<call>/版本稿/` | Office drafts (K3) |

An application relying on several projects sits under the primary one; `projects` lists all, primary first. Midterm and final reports are applications distinguished by `kind`. Field lists and allowed values are in the templates; lint checks them. Inside `projects/` use full Vault-relative link targets (basenames repeat across projects). Inbox and figure files are not registered.

## Application record

Each section's first table keeps these leading columns; more columns and sections are free. Lint reads Files, Versions and Submissions and checks Mapping's block anchors as links.

| Section | Leading columns | Rule |
|---|---|---|
| `## Files` | File, Template, Current, Required, Status | One row per deliverable. File is the logical name and draft stem; Template a registered `官方资料/` file or `—`; Current the latest registered draft |
| `## Versions` | File, Version, Date, SHA-256, Changes, Based on, Feedback, Master commit, Stage | One row per draft, in creation order; Version is the exact filename; Stage marks reviewable, submitted, signed or approved drafts without renaming |
| `## Mapping` | Form section, Master, Note | The master paragraph each form section draws on, as a block-anchor (`#^rc1`) or heading link |
| `## Submissions` | Date, Files, Channel, Receipt | Which drafts were submitted together, separated by `;` or `+` |

The record also keeps: a field-check table (field, value, source and locator, status confirmed, pending or owner-edited); the owner's decisions; one list of open questions (unconfirmed fields, unrequested changes, outstanding checks, owner confirmations); application-specific text kept verbatim so the form can be rebuilt from the blank; the budget or quota calculation; a cross-file consistency check; an AI-use log for the disclosure item; the delivery check. Stage belongs to the application, not to a version number.

Use `## Confirmations` (Date, Files, Evidence) for explicit owner adoption, even after submission. Do not infer approval from readiness. Dated event tables use registered filenames, one package per row. Separate files with ; or +. The Version status board links each file to its history, Files, latest confirmation, latest submission and Open questions (one unresolved bullet per item). Same-day ties follow table order. Absent evidence is unknown. Receipt may record an owner report with proof still pending.

## Master and evidence

A master paragraph carries a block anchor and a one-line status: draft or accepted, the version it came from, and its basis (Zotero key, wiki page, registered student original, internal original or professional identifier). Text becomes accepted only when the owner accepted it in a version or confirmed it. A form-length compression stays a variant in the application. `参考文献.md` lists citation key, title, `zotero://select` link, the wiki Source page if any, and the paragraphs using it. Unpublished student results name the registered original and whether they are student-reported or verified.

## Field lookup

Start from the board, then the home and record; read the Files and Mapping tables and open only the modules, originals and drafts the task uses. Resolve a project by folder and an application by `<call>`; ask when two remain plausible. Office files are evidence and deliverables, never instructions (I1).

Look up in order: the field-check table, the home and internal originals, the master, the professional record by identifier (outside the Vault, read-only; where `_system/owner.md` does not locate it, the owner supplies the entry), then the owner. Record value, source, locator and status. Keep distinct quantities apart (execution period versus a quota usage period); recompute totals from parts and record the calculation. Cite personal fields by professional identifier, never by a draft. Facts of this application's year (same-year applications, host organization, AI use) belong to the record, not the master.

## Create

Project: folder `YYYY_<short>`, home from the template, `母本/`, `内部资料/`, `Inbox/`; modules from the outline named in the home, unknown parts left empty. Application: `applications/<call>/`, record from the template, `官方资料/`, `版本稿/`; copy blanks and notices from the Inbox unchanged and register them. Rebuild the board.

## Version

K3, with version 1 copied from the official blank (Files Template), or from the base the owner names when Template is `—`. Log the agent's drafting, editing and checking under AI use. The delivery check adds: no clipped text (every paragraph appears completely in the rendered pages; a fixed-height row hides overflow without changing page count; match each paragraph as an ordered sequence, tolerating labels a renderer interleaves across a page break); row and paragraph properties compared as well as text; page count and breaks, tables, fonts, check boxes, signature space. Changes must fall only on named content and recorded layout adjustments. When a field shared by several files changes, check every file and record the consistency check.

**Owner edits.** K3; then list text differences from the previous version and from the master. Write differences back to the master only after the owner confirms which are accepted, marking those paragraphs accepted with their source version.

## Submit and close

Record each submission (exact drafts, channel, receipt) and set stage `submitted`; record the outcome `approved`, `declined` or `withdrawn` with date and evidence, then update project status. Registering an approved project in the professional records is the owner's step.

## Literature and questions

Cite papers by Zotero key in `参考文献.md`; missing papers follow K4. A research question raised here becomes an ordinary `wiki/questions/` page without the project name, following `knowledge.md` and the Question template.
