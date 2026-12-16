# Card: lint repair, protocol or release

Loads: STATE.md DECISIONS.md#8.,14. contracts.md
On knowledge: knowledge.md DECISIONS.md#1.,3.,4.,5.,6.
On students: students.md DECISIONS.md#10.
On outputs: outputs.md DECISIONS.md#15.
On exchange: reference/exchange.md DECISIONS.md#16.
On projects: projects.md DECISIONS.md#12.
On presentations: presentations.md DECISIONS.md#13.
On zotero: zotero.md DECISIONS.md#6.,9.
On release: knowledge.md students.md outputs.md projects.md presentations.md zotero.md reference/exchange.md DECISIONS.md

1. Include affected areas and recent relevant log entries (lookup.py log OBJECT --full). Use release for global review. Run lint (--codes, --zone). May repair stale index via build, uniquely resolvable broken links and clear required frontmatter defects. Report only, never auto-repair: ambiguous links, missing manifest files, unregistered or unexplained duplicate hashes, needs_review pages, unsourced numbers/quotes, possible merges/splits and scientific conflicts. Distinguish unreachable Zotero, missing attachments, unavailable bytes and mismatches. Never substitute a PDF. Log error and warning counts, including zero. Without Python check manually and disclose.
2. Protocol needs K5. Edit current rules in place with their checks. Update decisions only for changed rationale or decisions. Propose exact files, reason, read order, validation and recovery before changing archives, area splits, sharding, load order or durable paths. Obtain approval, execute as one operation.
3. Keep STATE to open items. Log is append-only. Propose archiving before moving entries. Inspect system sizes, avoid premature infrastructure.
4. Release per decision 11. Change AGENTS version and CHANGELOG, log schema change, commit, annotate tag vX.Y.Z. Move major branch only with push approval. Sync generic parts to starter and check for private terms (K4).
