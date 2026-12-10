# Reference: restoring a Vault

1. Restore the Git working tree on the commit machine (or clone it), then overlay the private versioned file backup: `raw/`, `inbox/`, student deliveries and originals, and every untracked file under `projects/` and `presentations/`, at their recorded paths (K6).
2. For each `students/<student>/` with a top-level `type: student` profile, graduated and departed students included, create missing `Inbox/` and `Notes/` beside the profile. Skip `students/Library/`; keep existing content. Verify the two folders per student.
3. Reconnect Zotero (account sync, WebDAV for PDFs if used) and restore Zotero originals from their own backup; Vault Git holds references, not those PDFs.
4. Run `python3 _system/lint.py` (full hash) and `python3 _system/build.py --check`; open one linked original per area. Hash mismatches or missing files are reported, never papered over: a hash verifies, it cannot recreate.
