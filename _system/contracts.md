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

- Copy and register only from a supplied path or the area's intake: inbox/, students/<year_name>/Inbox/, projects/<YYYY_short>/Inbox/, presentations/Inbox/. Never access, watch or mirror personal archives. Only a read-only reference folder named in owner.md is exempt.
- Clear only untracked Inbox copies with another verified copy. Require identical SHA-256 registered at the canonical location (K1, Versions, Based on or manifest pointing to raw), passing lint and a successful registration commit on the commit machine, including prior commits for redeliveries. Without Git retain Inbox copies. For literature also verify source-owned attachments or confirm no preservation needed.
- Use system trash where available. Always keep raw/, wiki/, only copies, unverified, unreadable, unfiled deferred or unresolved files (owner, date, line or role). Report all cleared and kept files with reasons.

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

- For intake and version changes pin expected objects, hashes and natural questions before writing (reference/verification.md). Build, check generated views, run strict lint, then look up the new and earlier records independently. Verify passages and reopen original bytes. Keep unresolved receipts pending. Inspect and commit locally. Recheck the committed result before K2 cleanup or handover.

- One logical diff per operation. Lint, inspect git diff and commit per owner policy. Never automate destructive Git operations.
- Track wiki/, _system/, docs, Markdown records and .gitkeep. Exclude raw and Inbox content, student materials and Office files, project and talk binaries, intakes, originals and drafts. Keep these locally and in versioned private backup. Hashes verify but cannot restore bytes.
- Keep .git/ only on the commit machine, outside sync. Elsewhere write and lint, never claim a diff or commit, retain Inbox copies and report pending files. Recheck status, diff, manifest/raw and lint on the commit machine.
- Sync cannot coordinate writers (I3). Zotero syncs separately, possibly via WebDAV. Back up its originals separately. See reference/restore.md.
