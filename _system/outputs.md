# Outputs area

The private group register has one card per independently identifiable research result. Enter a result only with evidence of a stage or an explicit decision to track the work. A new Source, idea, planned experiment or personal CV entry creates no output. Keep research interpretation in wiki/, drafts and supervision with the original student, and personal eligibility in the professional records. Normal builds never share data. Only the exchange route can apply a separate field-level grant or review an incoming fact. The local links ledger owns each mapping.

## Identity

Use `outputs/<category>/OUT-0001-<stable short name>.md`. The six category names and their kind values are 论文 (paper), 专利 (patent), 获奖 (award), 软件与系统 (software), 数据集 (dataset) and 其他成果 (other). Keep titles and names in the language used for the work. Use the English template and headings. Record the group contribution in Contribution.

Start at the generated `outputs/科研成果.md`. Confirm the maximum number across all six categories before allocating the next integer, padded to at least four digits. Begin with OUT-0001. Never fill gaps, reuse an ID, move a card for a title change or remove a retired work. Keep withdrawn and retired cards and all former titles in aliases. Resolve a collision with the owner before writing.

Use `type: research_output`, id, kind, title, aliases, participants, identifiers, stage, as_of (ISO day), share and the three K1 lists. List each participant as a quoted `Name · role` string. Give the specific group or a qualified unknown when the roster is incomplete. State authorship, supervision, collaboration and named award recipients separately. No personal credit is derived. Keep share at none. No Professional identifiers are allocated here.

## Matching and relations

Project membership is maintained once per project in its 04_项目成果/项目成果.md. The private overview follows those links back to their projects. Use project-run:outputs for project-specific evidence, goals and eligibility. Regenerate both boards with a full build after changing an association. One OUT contributes once to group counts regardless of the number of links.

- Keep one paper through preprint, retitle, resubmission and publication when authorship and version evidence support continuity. Add each submission separately. Verify an independently published extension before creating a second card. An identical file, similar title or volume DOI cannot settle identity.
- In identifiers use quoted `scheme:value` entries. Reserve `doi:` for an individual work. `volume-doi:` and `other:` are context only. Qualify `submission:venue/edition/number` and `award:prize/edition/track/recipient`. Other schemes are patent, grant, registration, release and accession. Include the authority or namespace. Use the same card for patent filing and grant. Keep title history in aliases and place the version-to-identifier mapping in event or reference text.
- Check the named recipients on the award list. A paper's authorship never transfers credit automatically. Use one award card with one based-on row per supporting work. Separate software from an independently registered right when both meet the entry test. Keep routine system and data releases on the original card.
- In Relations use Relation, Target, Basis. Allowed relations are based-on, uses, implements, extends, registers, related and distinct-from. Enter the outgoing direction once. Use the full linked card as Target, with a reason and locator in Basis. The overview and records --links derive the other direction. Record distinct-from or extends only after resolving a title overlap against independent evidence. Correct shared work identifiers at the source. Never infer a project association.
- The annual paper table counts confirmed submission rounds by year. Record another round with its own label. Count each work once for first confirmed acceptance and once for first confirmed publication across online and print. Preprints, revisions, rejected outcomes and pending claims do not add acceptances or publications. Withdrawals remain visible on the card. Review eligibility separately before formal reporting.

## Evidence

Keep an Events table with Date, Event, Version, Source and Evidence. Use one actual event per row, in time order. Keep the precision of the evidence (YYYY, YYYY-MM or YYYY-MM-DD). Use unknown only for pending evidence. Version distinguishes drafts, publication versions and submission rounds including venue and paper number when known. The last supported stage as of as_of determines stage. Use revision or note for events that do not advance it.

- Common stages are tracking, review, testing, released, delivered, verified, withdrawn and retired. Paper events include preprint, submitted, rejected, accepted and published. Patent events include filed and granted. Award events include nominated and awarded.
- Use file for one exact registered original in a full wikilink, plus a locator where relevant. Use record for a student note, meeting or Wiki Source with a heading or precise locator. Cite the event's actual evidence. Mere presence of a paper or a record cannot establish submission, acceptance, delivery or publication.
- Use zotero for the complete registered attachment reference followed by a locator. Online availability and version identity require the adapter. Use owner for a specific dated confirmation with its scope in Evidence. Use decision only for a dated tracking decision. Use pending for a claim still awaiting evidence, spelling out the missing item. Pending rows do not advance stage or enter counts.
- Cite student notes, knowledge pages and existing originals using full Vault-relative wikilinks. Preserve original owner, later lead, feedback and all versions. Cross-area references never move the original. Use the relevant area rules when consulting its contents.
- For otherwise unowned files, accept a supplied path or `outputs/Inbox/` under K2. Use `outputs/<category>/<card stem>/Materials/` with distinct version names. Pair paths and digests in order, register each once on that card and link each file from the body with version and purpose. Never open Inbox or Materials as compiled records. Keep pending deliveries in the private backup.

## Write and verify

Use the records and find plan in reference/verification.md. Name the card under page and only new local registrations under materials. Add an output object with the expected id, kind, title, participants, identifiers, stage, as_of and events (all five cells per row, in order). Use linked for a map of reused event file paths to independently verified hashes, and --attachment for each new Zotero event. Pin aliases and visible text with aliases, keep and expect on the outer record. Keep version evidence and the question independent of the new board.

For a new or changed relationship pin relations as the complete list of three-cell rows in the output object. A target cell includes its literal wikilink. Omit relations to preserve the prior table unchanged.

Run `python3 -B _system/build.py --only outputs` after editing. The overview is derived and never edited by hand. Check generated files, full strict lint and `verify.py check` with the pinned receipt. Review any unresolved identity or missing file before the local commit. Include original files and pending deliveries in private versioned backups, separate from tracked cards. A full build tolerates Vaults without outputs/.
