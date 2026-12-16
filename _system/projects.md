# Projects area

`projects/` follows research from exploration through applications, implementation, reporting and project-specific use of results (K4). A project can exist without a grant, application, master, deadline or formal close. Group outputs live in `outputs/`. Professional references are optional. Keep any existing identifiers distinct from the project key.

## Three layers

For an authorized discovery use the exchange card separately. Only a local project association and its evidence can establish a project's contribution or eligibility. Review affected reports when an external claim changes. Do not infer a project from a receipt, title, award, or identifier match.

| Layer | Location | Owns |
|---|---|---|
| Knowledge | `wiki/` and Zotero | Reusable literature knowledge; literature bytes and metadata stay in Zotero |
| Master | `projects/<YYYY_short>/母本/` | The most complete accepted Markdown text of the research narrative, by proposal outline; never regenerates an Office file |
| Application | One call in 01, 03 or legacy applications | Official files, Office drafts (K3), sources, decisions, versions and submitted packages |

## Layout

| Location | Content |
|---|---|
| `projects/科研项目.md` | Generated current view, recovery, reporting and project output views |
| `projects/项目申请.md` | Generated applications and per-file versions, including legacy paths |
| `projects/Library/` | `提纲/` outlines (`type: outline`), `团队与平台.md`, `研究积累.md` |
| `projects/<YYYY_short>/项目主页.md` | New project home. Preserve an existing `<short>.md` as the only home. Use the original start year or first known application year |
| `.../项目历程.md` | Selective, dated turning points for a new or adopted home |
| `.../01_项目申请/<call>/<call>.md` | One proposal, resource request, renewal or other application |
| `.../02_项目实施/` | Optional, unmanaged work. Any structure or none. No mandatory logs or tools |
| `.../03_项目汇报/` | Optional summary notes and formal `<call>/<call>.md` reports |
| `.../04_项目成果/` | Optional `项目成果.md`, `考核指标.md` and registered project-only `证明材料/` |
| `.../母本/` | Modules (`type: project_module`), one per outline part by default; `参考文献.md` (`type: project_references`); `figures/`. Split a module above 25,000 bytes |
| `.../内部资料/` | Internal originals (task book, budget book, defence slides), registered on the home (K1) |
| `.../Inbox/` | Project intake (K2) |
| `.../applications/<call>/<call>.md` | Existing applications and reports remain in place |
| `.../<call>/官方资料/` | Read-only official blanks, notices and instructions registered on the owning record (K1) |
| `.../<call>/版本稿/` | Office drafts (K3) |

Use full Vault-relative links everywhere. Keep one `type: application` record per call (`YYYY_<事项>`) in the primary project. Link its sole home in `project`. For joint work list all supporting homes in `projects`, primary first. Use a distinct call name for a different matter. Preserve existing module, version, source and application paths.

## Current

Use the folder as a fallback identity for an old project. On explicit adoption, add the next unused `RP-0001` style identifier, Current and timeline to the existing home arrangement. Retain the key across renaming, year boundaries, funding and resumption. Keep earlier titles in aliases. Only split a branch if it has its own question, responsible person, progress and conclusions.

Keep three independent dimensions. Research (`research_state`) may be exploring, active, paused or closed. Administrative `status` may be none, applying, active, completed or declined. Each call has its own `stage`. A resource decision cannot change the other two. Record a status change only on evidence for that dimension. Never infer research activity from an older grant status.

Use the template's Current table and evidence cutoff `as_of`. State question, judgment with limits, evidence and locator, goal, blocker, next action, milestone and pending checks. Use unknown or — for missing facts. For a pause give a cause, resumption condition and handoff action. Document participant responsibilities. Record task-book commitments verbatim as G01 etc. Include period, deliverables, limits and source. Keep aspirations separate from results.

Leave workspaces to their owners. No traversal, indexing, execution, link targets, Git intake or assumptions about work in 02. Use an explicitly designated file or project Inbox under K2 for new evidence. Register it in 内部资料/ with its digest. Reuse authorized originals by full owning record and locator. Note missing originals under missing_materials, show unknown and distinguish reports from verified results. Git exclusion provides neither backup nor control over Obsidian or sync software.

## Timeline

Append a keyed row for a consequential trial, failure, decision, acceptance, pause, restart or adopted recommendation. Give actual and recorded dates, what happened, evidence or unknown, why it mattered and the next action. The latest event follows occurrence date, then entry date and append order. Absence of a new record says nothing about activity. Correct an earlier event by appending its key in Corrects, citing evidence and naming affected judgments and report links. Keep historical reports and proof unchanged. Use — for no affected reports.

## Reports

Formal midterm, annual, final and other reporting calls use `kind` midterm, annual, final and report in 03. Include legacy reports by kind. Record audience, coverage, cutoff and basis. Use Progress to compare goal, original commitment, this period, cumulative work, evidence, gap and next action. Keep dated Feedback stages suggested, adopted, implemented and verified distinct. Store a dated summary directly in 03 only when useful, with type project_summary, project, title, audience, coverage, cutoff, basis and feedback. A temporary oral update needs no file.

Reference independent talks through the owning presentation's projects list. Link a student's report in the home under Other reports (Student record, Audience, Coverage, Cutoff, Basis, Feedback). Keep originals, delivery history and student handover at their owner. Mark a later correction against the affected record without silently revising a submitted claim. Actual use comes only from a registered version in a dated Submissions or Deliveries row paired with an Output use row (Output, Version, Locator, Project). Use the full home link or — for a single owner. A mention in a draft or confirmed file alone proves no delivery.

## Outputs

Create one Outputs row per OUT in the project. Link the card, list goal keys separated by semicolons or —, record the contribution, mention (yes, no or pending), support (funded, in-kind, none or pending), funding acknowledgment (acknowledged, absent, pending or none) and evidence. Refer to existing originals in place. Register only project-specific proof on this record. Both overviews derive the project list from these rows. See the output card for group deduplication and original custody.

Optional Targets preserve each indicator, goal, period or reporting call, rule version, original wording, locator, unit, target, inclusion, exclusion and deduplication. Append new rules. Keep separate dated Assessments by indicator, period, rule and OUT with a reviewer and evidence. Latest date then append order controls within that exact key. Never carry eligibility into another rule or period. Pending and ineligible are excluded. For a numeric target count each eligible OUT once under the OUT rule. Use manual for other units and verify the gap separately. Actual reporting, a funding acknowledgment, a contribution and eligibility are independent.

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

Check the field table, home, registered originals and accepted master first. For personal facts use the exact authorized evidence, its locator and date. A draft by itself proves nothing. In a paired project only, consult the relevant attached professional record read-only if needed. Cite its identifier and field. Never store its location.

In Research alone retain existing references and past verification dates without claiming a fresh check. When evidence is insufficient leave just that field pending, continue other sections and group material gaps for the owner. Recheck pending fields when evidence becomes available. Preserve prior submissions. Keep distinct quantities apart (execution period versus a quota usage period), recompute totals from parts and record the calculation. Facts of this application's year (same-year applications, host organization, AI use) belong to the record, not the master.

## Create

Create the new home and timeline from templates in `YYYY_<short>`. Expose the four areas on the home. Make optional directories only as needed. For a funded project add modules from its outline when useful. For a formal matter create the record in 01 or 03 with 官方资料/ and 版本稿/ as needed. Copy approved blanks and notices unchanged and register them. Use the actual home in each template. Rebuild the boards.

## Version

K3, with version 1 copied from the official blank (Files Template), or from the base the owner names when Template is `—`. Log the agent's drafting, editing and checking under AI use. The delivery check adds: no clipped text (every paragraph appears completely in the rendered pages; a fixed-height row hides overflow without changing page count; match each paragraph as an ordered sequence, tolerating labels a renderer interleaves across a page break); row and paragraph properties compared as well as text; page count and breaks, tables, fonts, check boxes, signature space. Changes must fall only on named content and recorded layout adjustments. When a field shared by several files changes, check every file and record the consistency check.

**Owner edits.** K3; then list text differences from the previous version and from the master. Write differences back to the master only after the owner confirms which are accepted, marking those paragraphs accepted with their source version.

## Submit and close

Record each submission (exact drafts, channel, receipt or explicit proof pending) and set stage `submitted`. Append each approved, declined or withdrawn outcome with date and evidence under Outcomes. Update only the call. Record a change to the main project separately when independently evidenced. Preserve submitted files and evidence on later edits. Do not infer acceptance from filing or delivery.

## Literature and questions

Cite papers by Zotero key in `参考文献.md`; missing papers follow K4. A research question raised here becomes an ordinary `wiki/questions/` page without the project name, following `knowledge.md` and the Question template.
