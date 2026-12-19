**English** | [简体中文](README.zh-CN.md)

<h1 align="center">
  <img src="assets/knowledge-wiki-logo.png" alt="Research Wiki logo" width="72" align="absmiddle">
  Research Wiki
</h1>

<p align="center"><strong>Connect research papers, student progress, projects, group outputs and talks to their original evidence.</strong></p>

Research Wiki turns papers, articles and research discussions into an evolving, source-grounded knowledge base kept in plain Markdown. An agent such as Codex or Claude Code updates existing understanding, connects related findings, keeps disagreements visible and cites the original evidence, instead of writing a new summary for every file.

This empty starter includes the protocol, tools, templates and placeholder pages. It contains no personal records. Follow the [setup guide](docs/setup.md) to make a private copy and optionally connect Zotero.

## What it does

One Obsidian Vault supports five kinds of work. Use any of them alone or together.

| Area | Folder | What you get |
|---|---|---|
| Literature | `wiki/`, `raw/`, optional Zotero | Source notes, Concepts, Entities, Questions and Syntheses that grow as papers arrive, each claim traceable to a page of the original |
| Students | `students/` | One profile per student, dated meetings with the original reports and slides, prep briefs, feedback drafts and reading suggestions |
| Projects | `projects/` | Research questions, decisions, next steps, applications, formal reports and evidence for each project's use of results |
| Group outputs | `outputs/` in your private copy | One card per result, with former names, versions, roles, related works and links to the original evidence |
| Talks | `presentations/` | One folder per talk: invitation, slide versions, reuse tracking and follow-ups |

A Markdown editor and a file-capable agent are enough. Zotero and Obsidian plugins are optional.

## Quick start

1. Open the Vault root in your editor and agent. Ask: “Read AGENTS.md and tell me what you can do here.”
2. **Paper.** Drop a PDF into `inbox/` (or the Zotero `00 Inbox` once Zotero is connected) and ask “Ingest the new paper.” Standard depth is the default.
3. **Student.** Ask “Add <name>, entering in <year>, researching <topic>.” Put the weekly report and slides in `students/<year_name>/Inbox/`, then ask “File these materials for <name>'s <date> meeting.” Before the next meeting ask “Prepare for <name>'s next meeting.”
4. **Project.** Ask “Start an exploratory project on room acoustics. Record the question, the first test and the next step.” No grant or application is required. Open `projects/科研项目.md` to review progress.
5. **Application.** Ask “Start an application <YYYY_call> under project <YYYY_short>” and put the official blank forms in the project `Inbox/`. Open `projects/项目申请.md` for open applications and deadlines.
6. **Group output.** [Set up your private register](docs/setup.md#group-outputs), then ask “Register this paper for the group. Check its former title and link to the existing student archive.”
7. **Talk.** Ask “Prepare the talk at <event> on <date>” and put the invitation and any earlier decks or papers in `presentations/Inbox/`. Once version 1 exists they are filed in the talk's `资料/`. Open `presentations/报告.md` for upcoming talks.

## Everyday requests

Replace the angle-bracket fields. Read-only requests work offline with the existing Vault.

| Task | Say to the agent |
|---|---|
| Ask the literature | “Using the Wiki, explain <question>. Cite the pages, locators and uncertainties.” |
| Ingest | “Ingest the materials in the inbox. Check for duplicates and tell me what changed.” |
| Read deeper | “Deep-ingest <paper> and report what was deferred.” / “Exhaustively ingest <paper>.” |
| Look at one detail | “Explain Figure <n> on page <n> of <paper>.” |
| Save a conclusion | “Save the supported conclusions of this discussion into the Wiki.” |
| Zotero | “Ingest the Zotero 00 Inbox.” / “Check for duplicate Zotero items and show me before merging.” |
| File student material | “File <name>'s Inbox for the <date> meeting.” |
| Prepare or check status | “Prepare me for <name>'s next meeting.” / “Where does <name> stand as of <date>?” |
| Feedback draft | “Draft feedback I could forward to <name> after the <date> meeting.” |
| Reading suggestions | “Which papers could help <name> with <problem>?” / “Which students could use <paper>?” |
| Discuss an idea | “Starting from <result>, compare explanations and the smallest experiment that separates them.” |
| Save a research question | “Save this research question with its objections and the smallest test.” |
| Resume a project | “Why did we pause <project>? What evidence would let us restart, and what should we try first?” |
| Review outputs | “Which results count toward this project's current target? Show me the evidence and any remaining gap.” |
| Application version | “Make the next version of <file>: change only <section> as follows …” |
| Form field | “Where does the project period on this form come from?” |
| Your own Office edits | “I edited <file> and put it in the project Inbox. Register it as the next version.” |
| Slides | “Make version 1 of the slides from <earlier talk or template>.” |
| Health check | “Run lint and report errors, warnings and anything you could not verify.” |

## Where things live

```text
Research_Wiki/
├── AGENTS.md             The one file every agent reads first (CLAUDE.md imports it)
├── wiki/                 Compiled knowledge: Home.md, sources/, concepts/, entities/, questions/, syntheses/
├── raw/                  Vault-owned originals (papers, web, other, assets); file backup, not Git
├── inbox/                Delivery area for new Vault material
├── students/             Private: profiles, Materials/<category>, Meetings, Notes, Inbox
├── projects/             Private project homes, timelines, applications, reports and links to results
├── outputs/              Optional private register created on first use, absent from the starter
├── presentations/        Private: one folder per talk, Library/ slide rules and templates
└── _system/              Protocol and bookkeeping
    ├── knowledge.md · zotero.md · students.md · projects.md · outputs.md · presentations.md · contracts.md
    ├── cards/            One card per task: the steps and what to load
    ├── reference/        Rarely used procedures and the v3 section map
    ├── templates/        Page and record templates
    ├── lookup.py · lint.py · build.py   Read, validate and rebuild
    ├── owner.md          Optional private preferences such as reply style and Git policy
    ├── DECISIONS.md · STATE.md · log.md
    └── index.md · manifest.json · zotero-collections.md
```

PDFs imported through Zotero stay in Zotero; the Wiki records their identity, hash, page links and reading coverage, never a second copy. Annotations used in a note are kept as small snapshots in `raw/other/`.

## How the agent works

- The agent reads `AGENTS.md`, the private `_system/owner.md` if present, and all relevant task cards. Each card lists its required sections. A change of scope loads the extra rules before work proceeds. Read the full relevant files if a match is uncertain.
- **Questions are read-only.** A useful answer ends with a one-line proposal to save it; nothing is written until you agree. “Research Mode” lets the agent save stable conclusions during one session and report them at the end.
- **Three reading depths.** Standard (default) produces a research-usable note; Deep follows the central argument into every equation, figure and appendix that carries it; Exhaustive covers everything material. You choose Deep or Exhaustive explicitly.
- **It updates before it creates.** New evidence goes into the existing section of a page, so pages state current knowledge rather than a list of additions.
- **It asks first** before changing more than ten pages, merging, renaming or deleting, a major scientific conflict, or a protocol change. The only automatic deletion is removing an Inbox copy after the original is registered, checked and committed.
- The agent checks links, metadata, hashes and private areas with `python3 -B _system/lint.py --strict`. The builder refreshes the index, private boards, marked student tables and STATE inventory.

## Zotero

Zotero is optional; the Vault-only route works without it. When connected, the agent reads the bound `00 Inbox`, files papers into your Topics and Methods collections, never touches Projects or Archive, and checks selected attachments, compilation, annotations and verified filing separately. The agent removes a paper from the Inbox only after these checks and lint pass, then confirms the change. Duplicate items are merged only from a list you approve. Your library settings are in `_system/zotero-collections.md`. Installation and client setup (Zotero MCP, Codex, Claude, troubleshooting) are in the [setup guide](docs/setup.md).

## Students, projects, outputs and talks

- The student directory links to the most recent meeting and each manuscript. Filing preserves dated originals. Read-only prep respects your exclusions. Feedback distinguishes student reports, your words and interpretation. You decide what reaches the student.
- **Projects.** Keep the current assessment and next step in `项目主页.md` and record turning points in `项目历程.md`. Research can continue after a grant closes. Use `01_项目申请/` for new applications and `03_项目汇报/` for formal reports. Existing applications can stay in place. Organize `02_项目实施/` freely. Wiki tools skip it and Git ignores new files there. Back it up separately and supply selected evidence via the project Inbox or a file you name.
- **Office files.** Version 1 copies the official blank. Later versions preserve the layout and change only what you name. Each draft has a hash and a change record. Compare rendered pages before delivery. Your own edits come back through the project Inbox. Master text changes only after you confirm. You sign and submit.
- **Group outputs.** Keep one OUT number across title changes, resubmissions, acceptance and publication. Link the same result from `04_项目成果/项目成果.md` in each contributing project. Document the contribution, funding and eligibility for each project and reporting period separately. A paper can support an award without every author being a named recipient. See the [project rules](_system/projects.md) and [output rules](_system/outputs.md).
- **Talks.** Version 1 copies the deck or template you name, else the last one used. Slides follow `presentations/Library/PPT制作规范.md`. Unpublished student results or project content go on a slide only after you say yes, item by item. After the talk, follow-ups are prepared for you. A one-line entry for your own record is added only when you are confirmed as the actual presenter. A deck made for someone else is filed, versioned and reused in the same way, with no personal credit. If the presenter is unclear, none is inferred.

For each new manuscript, keep drafts, reviews and replies in `Materials/论文/<key>/` under the original student and maintain one `Notes/<key>.md`. Use a short stable key such as `RoomStudy`. Keep title changes and former names as aliases. When work changes hands, link the new lead to the original record. Keep dated originals and verbatim feedback together. Existing flat papers can stay where they are.

The Version status tables in `projects/项目申请.md` and `presentations/报告.md` distinguish the latest draft, the version you confirmed and the file actually submitted or delivered. Missing evidence stays unknown. A ready talk still needs a delivery record. Each reuse decision stays with the specified material, audience and scope.

## Working alone or with a second library

Research Wiki works independently in any supported client. The starter contains no Professional Wiki or active exchange. With only Research Wiki attached, the agent skips exchange entirely. If an application needs a personal fact you cannot verify, leave just that field pending.

If you already have a compatible Professional Wiki, add its separate folder to the current project when needed. The agent uses only the folders the client explicitly identifies for that project. If the second folder is absent or ambiguous, work stays local. Never save a peer path in the Vault. Each library manages its own records. Sharing selected facts or transferring evidence requires separate approval. See [requirements for optional exchange](docs/setup.md#optional-exchange).

## Finding evidence with v4.5.4

Try a question with `python3 -B _system/lookup.py search --question "How was room decay measured?"`. If the first results are incomplete, repeat with `--expand` and check the cited passages. For an authorized student archive try `python3 -B _system/lookup.py records --area students RoomStudy --links --all`. Check the original owner and the current lead. See [daily checks and recovery](_system/reference/checks.md) for verifying a new record through the same entry point.

From the Vault root, try these read-only commands with your own search terms. An empty starter has no papers to return.

```sh
python3 -B _system/lookup.py rules query --find "room acoustics" 房间声学
python3 -B _system/lookup.py search "room acoustics" --all
python3 -B _system/lookup.py body "room acoustics" --all
python3 -B _system/lookup.py read wiki/Home.md --outline
python3 -B _system/lookup.py rules student-prep:paper --find RoomStudy
python3 -B _system/lookup.py rules project-run --find RoomStudy
```

Search checks the full index and normally returns ten candidates. Try aliases and both languages. Read the evidence around a match with `read PATH.md --heading NAME` or `--line 20-40`. Append `--next PATH.md` with its own options to read another page. Each private path needs its own matching `--area`. Use `--all` for complete context. The helper also finds manifest records and log entries. Check exact quantitative claims against registered originals. The Markdown works without the helper.

Upgrading an existing Vault? Read the [migration and recovery guide](_system/reference/restore.md) and [release notes](CHANGELOG.md) before replacing files.

## Browsing in Obsidian

Start from `wiki/Home.md`; use Search, Backlinks and the Graph. If page properties are hidden, set **Settings → Editor → Properties in document** to **Visible**. A sparse graph is normal; links are never added just to fill it. `_system/index.md` is a catalog for agents, not evidence.

## Sync, backup and Git

- Only one writer at a time: never let two agents, two computers or Obsidian plus a script edit at once. Wait for file sync to finish before switching.
- Git keeps text history on one commit machine. Never sync `.git/`. Back up originals, including `raw/`, student materials, Office drafts, output evidence and pending deliveries, separately from Git. Hashes check files but cannot restore them.
- After important writes: `git status --short`, `git diff`, `git log --oneline`. The agent commits locally and pushes only when you say so.
- To restore, follow `_system/reference/restore.md`.

## Privacy and sharing

Keep your live Vault and its repository private. Private Wiki pages may cite a registered student original with attribution. Pages in `wiki/` cannot link into projects, outputs or presentations. Exclude student records, projects, outputs, talks, private exchange data and any dependent private material from public exports and external searches. Review the diff and export a fresh clean copy to share a customized starter.

## FAQ

**Why did a paper not get its own page?** When it only strengthens an existing Concept, updating that page is more useful. `no_material` means the original is registered but added nothing worth compiling.

**Do I delete inbox files myself?** No. The agent removes an Inbox copy once the original is registered with the same hash, lint passes and the commit succeeded; otherwise it keeps the file and says why.

**Which language will pages use?** You can specify a language for any page or deliverable. Otherwise the agent considers its audience and format, the existing page or project, and the source. For example, you can discuss a paper in Chinese while keeping your research notes in English. Changing the reply language leaves existing content alone. Personal defaults belong in the optional private `_system/owner.md`.

**Do I need embeddings or a vector database?** No. The index, summaries, aliases and search are enough until a retrieval check shows otherwise.

**What about old references like “WORKFLOW section 19”?** Protocol v4 replaced those files; `_system/reference/v3-section-map.md` maps every old section.

## Protocol files

- [AGENTS.md](AGENTS.md): what every task loads, the invariants and the confirmation boundary.
- [Area rules](_system/) include `knowledge.md`, `zotero.md`, `students.md`, `projects.md`, `outputs.md`, `presentations.md` and shared `contracts.md`.
- [Task cards](_system/cards/) and [reference](_system/reference/).
- [Decisions](_system/DECISIONS.md), [State](_system/STATE.md), [Changelog](CHANGELOG.md).
- The one-time student-wiki migration script is archived in `_system/migrations/archive/`.
