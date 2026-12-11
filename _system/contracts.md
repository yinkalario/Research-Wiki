# Shared contracts K1–K6

Rules shared by `students/`, `projects/` and `presentations/`; literature uses K2 and K6 too. Area files add only their parameters. K5 is in `AGENTS.md`.

## K1 Evidence registration

- Registered locations: student `Materials/`, project `内部资料/`, application `官方资料/`, presentation `资料/`. Every file there is registered on its owning record. Vault raw uses the manifest instead.
- The record carries paired lists: `materials` (Vault-relative paths), `material_hashes` (`sha256:<64 lowercase hex>` at the same position) and `missing_materials` (a known but unavailable legacy name, path or locator, with no digest). Each path must resolve to bytes with that hash. Empty lists are valid. Quote wikilinks in YAML.
- Hash the actual bytes. A matching name never proves identity. Distinct bytes with one name get distinct readable versioned filenames, and both are kept with their relationship stated.
- Verified, missing and unreadable are different states. Never invent a lost file, report, slide or page number.
- Prose gives each material's role, locators and version relationships.
- On a compiled page (a private-area page or a `wiki/` page, K4), a registered, hash-checked original may be listed in `sources`. A profile, summary, Inbox copy or missing-material placeholder is not provenance.
- Lint skips Office owner files named `~$…` unless they have a document header. Codes: E-MATERIAL, E-PROJFILE, E-RAWHASH.

## K2 Inbox intake and verified cleanup

- Intakes: `inbox/` (Vault-delivered literature), `students/<year_name>/Inbox/`, `projects/<YYYY_short>/Inbox/`, `presentations/Inbox/`. Files enter an area only through its Inbox or a path the user gives for that task, and are then copied and registered. Never read, scan, watch or mirror the user's own archives outside the Vault; the only exception is a read-only reference folder that `_system/owner.md` names.
- Remove an Inbox file without asking only when all hold: (a) a copy with identical SHA-256 is registered at its canonical place (a K1 list, a Versions row or Based on cell, or a manifest record pointing to the canonical raw file); (b) `python3 _system/lint.py` passes; (c) on the commit machine, the commit containing that registration has succeeded, or it was committed earlier; (d) the Inbox file is not tracked by Git and is not the user's only copy. The literature inbox also needs its source-owned attachments captured and verified, or confirmed to need no preservation.
- An exact re-delivery of registered material qualifies. Move removed files to the system trash where one exists.
- Keep any file whose owner, date, file line or role is unresolved, that is unreadable, or whose analysis was deferred without filing, and say why. List cleared and kept files in the report.
- This never covers `raw/`, `wiki/` or any unverified file. A device without `.git/` keeps Inbox copies until the commit machine completes (c).

## K3 Office versions are append-only

- The Office file is the deliverable; Markdown never regenerates a form or a deck. Drafts live in `版本稿/` as `<File>_vN.<ext>`, one version line per deliverable, N rising within each file.
- Version 1 copies its base byte for byte (the area file names the base). Each later version first copies the latest registered draft of that file, unless the instruction names another base, recorded in Based on. A registered draft is never modified; a correction is the next version.
- Change only the named content, in place: text runs, table cells, check boxes. Keep styles, fonts, tables, page setup and signature space; never rebuild a table. A layout adjustment that keeps the named content visible is allowed: make the smallest one, name it, and ask first when it changes how the rest looks. Prefer replacing only the edited part (`word/document.xml`, a sheet, a slide); a library that rewrites every part is acceptable only after checking that the other parts are unchanged in canonical form.
- Register each draft in Versions: SHA-256, every content and layout change (enough to rebuild it from its base), Based on, the feedback it answers, and stage. Point Files at it. A change no feedback asked for goes to Open questions.
- An owner-edited file: identify its file line and base by comparing text with the registered drafts, not by filename, and ask when two remain plausible. Hash it, copy it to the next version, register it as an owner edit, and base the next round on it. An earlier ready mark stays; the new draft becomes Current and is marked ready only after its own delivery check.
- Before delivery, render the new draft and its predecessor (for version 1, its base) to PDF in a disposable workspace, with the owner's application where available, and compare; report differences that may come from the renderer as such. The area file adds its checks.
- The owner signs, seals and submits. Old drafts are cleaned only on request, through the system trash; bases, registered originals, delivered or submitted drafts and drafts whose text was accepted are always kept. Codes: E-PROJFILE, W-PROJECT.

## K4 Private areas and links

- Project and presentation pages may link to `wiki/` and student pages, always with full Vault-relative targets; student pages may link back by full path. A `wiki/` page never links into `projects/` or `presentations/` and never names an unpublished project or a talk. Inside this private Vault a `wiki/` page may cite a K1-registered student original and name the student whose work it draws on, keeping student-reported results attributable (K1); such pages stay out of public exports and the public starter.
- Private records stay out of `_system/index.md`, the manifest, public exports, published examples, the public starter (protocol, empty templates, a generic outline and synthetic fixtures only) and external services. External searches use public topic terms only.
- Text meant for a student, collaborator or organizer is prepared for the user to review and forward; sending is a separate action with a named destination.
- A paper needed by private work: search the whole Zotero library by DOI, other identifiers, title and version. An existing item is read-only; report it and leave its memberships. Only a verified new work is added, to `00 Inbox` only; an inconclusive check means no write. Never write the Projects collection except an item list the user dictates (`zotero.md`), send private records to Zotero, or query with a private project title.
- Code: E-PRIVATE.

## K6 Git and synchronization

- One ingest or maintenance operation is one logical diff. After writing: lint, inspect `git diff`, commit per the user's Git policy. Never run destructive Git operations automatically.
- Git tracks `wiki/`, `_system/`, documentation, Markdown records and `.gitkeep`. `.gitignore` excludes `raw/` and `inbox/` content, student Inbox, materials and Office files, and every non-Markdown file under `projects/` and `presentations/` plus all of their intake, original and draft folders. Those stay in the local Vault and its versioned private backup; tracked hashes verify them but cannot restore a missing file.
- `.git/` lives only on the commit machine; file sync never copies it. A device without `.git/` may write and lint, never claims a diff or commit, keeps Inbox copies and reports pending files. The commit machine then rechecks status, diff, manifest-to-raw consistency and lint before committing.
- File sync does not coordinate writers (I3). Zotero syncs through its account (PDFs possibly via WebDAV); back up Zotero originals separately. Restore: `reference/restore.md`.
