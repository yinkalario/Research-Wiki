# Restore or upgrade a Vault

Work on a separate copy first. Keep one writer, finish sync before switching, and retain the old tree until the restored copy passes. Do not publish a private checkout or its history.

## Restore the matching evidence

1. Record the exact Git revision, protocol version, local edits and backup time. Restore the matching text revision into an empty private directory on the commit machine. Keep the existing Vault intact.
2. Overlay the private versioned file backup at its recorded paths. Include `raw/`, pending deliveries, student originals, and all local project and presentation files, including official blanks, templates, media and every draft. Keep the Inbox separate from filed material. A hash verifies bytes but cannot recreate them. Keep a separate backup of local changes outside Git.
3. For every profile with `type: student`, including former students, restore missing empty `Inbox/` and `Notes/` folders next to the profile. Skip `students/Library/`. Preserve existing contents.
4. Reconnect the registered Zotero account and restore its attachments from its own backup or sync. Verify the selected bytes through the configured adapter. A successful offline lint cannot establish live availability or current memberships.
5. Run full-hash lint and check generated files with the matching version. Open a linked original per populated area, check a known query and compare the file list and digests with the backup. Investigate any differences before switching.

## Upgrade v4.4.0 to v4.8.0

1. Keep a matching pre-upgrade snapshot of the Markdown, tools and original evidence. For a Vault still on v4.2.2, also review the two earlier upgrade sections below. Use a separate working copy and preserve later edits. Keep the five knowledge types, the original student folders, project homes and application paths in place.
2. Merge the generic protocol, tools, templates, tests and ignore rules together. Preserve private configuration, indexes of registered evidence, local records and history. Review any tracked files in the optional implementation workspace using Git's file list without opening that workspace. Ignore rules do not untrack existing files. Keep an independent backup of implementation work.
3. Rebuild with `python3 -B _system/build.py`. Use the generated `projects/科研项目.md` for old and new projects. Adopt a legacy home in place only with explicit approval. Keep the output register absent until needed. If used, keep the new cards, their original files and pending intake private. Do not import personal achievement records in bulk.
4. Recheck the current host's project folders. A prior configuration or neighboring folder does not authorize a paired session. Keep the separate per-user exchange history, grants, bindings, originals and receipt checkpoints outside the Vault. A machine change needs its own checks. See [exchange recovery](exchange.md#recovery).
5. Verify the build with `--check` and run `python3 -B _system/lint.py --strict`. Reopen an old name, current and delivered versions, and any affected evidence. On a new starter check that the project list is empty. To roll back, restore the previous revision and matching evidence into another directory. Keep newer records and checkpoints intact. Verify the earlier views before switching and leave prior permissions inactive.

## Upgrade v4.3.0 to v4.4.0

1. Keep the exact old commit and matching file backup. Work in an isolated copy. Record a former name, a revision and its original, and an unresolved delivery when available. Check them with the old tools first.
2. Merge only the generic rules, templates, references, tools and tests. Retain local settings, owner notes, private records, registries, logs and history. Keep personal STATE entries. Never overlay an empty starter on a populated Vault.
3. Leave existing paper notes intact until revised. For a new or edited paper follow the [student rules](../students.md) and [template](../templates/student_paper.md). Reconcile the archived versions against exact hashes and dated evidence. Keep the earlier owner and identify the lead separately. Stop on a disputed version.
4. Follow the [daily and release checks](checks.md). Rebuild twice on the copy and compare the results. Check old names and reopen a changed record through its normal entry point. On a new starter expect empty inventories and no configured external service.
5. If the checks fail, preserve the working copy and any new deliveries separately. Restore the old commit, matching originals and settings into a different directory. Use that revision's tools, repeat the old checks and compare the recorded digests. Reconcile later changes before switching back. Never downgrade over live records.

## Upgrade v4.2.2 to v4.3.0

Keep a private pre-upgrade checkpoint of Git and ignored files. Save the old validation output. Review the protocol diff, merge local customizations, and bring over the generic entry, cards, area rules, references, templates, tools and tests together. Keep your own owner file, collection configuration, manifest, evidence reviews, fixtures, STATE, log, knowledge, private areas and originals. Never replace them with starter examples.

1. Run `python3 -B _system/lookup.py rules --check` and `python3 -B _system/lint.py --strict`. Investigate prior defects separately. Read the affected area rules before editing. Keep the confirmation boundary in AGENTS.
2. Existing flat papers may stay in place. For an approved migration prepare a private table of old and new relative paths, byte sizes and SHA-256 for each original. Back up the bytes at the old names. Prove a forward and reverse copy on the rehearsal tree. Stop for collisions, unknown ownership or a hash mismatch.
3. Use `templates/student_paper.md` under `_system/`. Match each `Notes/<key>.md` to `Materials/论文/<key>/` under the original student. Keep received basenames, old note aliases, version history and verbatim feedback. Update registrations, literal paths and linked anchors together. A successor links to this note. Verify all digests, links and Git exclusions after each batch.
4. Review existing application and presentation records against their templates. Add dated Confirmations and Deliveries where documented. Keep unknown events unknown. For ready and delivered talks, verify every Reuse decision against its evidence and scope. If nothing was reused, retain the empty table and write `No reuse.` below it. Stop on missing permission. Resolve Zotero discrepancies against original records and live evidence before taking any external action.
5. Run the commands below. Preview any stale output before rebuilding. The student builder preserves manual text outside marked regions. Save manual edits and reconcile stale handwritten directory entries separately. If a generated block is damaged, recover its matching version from Git after saving those edits. Recheck the actual diff, inspect representative links and run local evaluation fixtures if present.

```sh
python3 -B _system/build.py --stdout
python3 -B _system/build.py
python3 -B _system/build.py --check
python3 -B _system/lint.py --strict
python3 -B -m unittest discover -s tests
python3 -B tests/student_workflow_smoke.py
```

See [evaluation instructions](evals.md) for private checks. Use the old and new query paths on the same known cases. Repeat the build and check for identical files. Commit the approved logical change locally. Release tags identify the protocol and its text snapshot. Moving the major branch and pushing require explicit authorization.

## Return to the prior version

On a fresh restore of the earlier checkpoint, put every moved original back under its mapped old path using verified backup bytes. Restore the matching Markdown and tools. Verify each path and digest, re-run the old checks and repeat the queries. Reconcile edits and new deliveries made since the checkpoint before switching. Never reset a live Vault over new work. Keep both trees until recovery and sync are verified.
