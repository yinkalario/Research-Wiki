# Card: Query

Loads: nothing beyond `AGENTS.md`; step 5 on a Zotero original: `zotero.md`. Read-only: a Query writes nothing.

1. Read the `## Catalog` part of `_system/index.md` (its `Layout:` line gives the line range); choose candidates from titles and aliases.
2. Search with `rg` in both languages (the question's terms, English technical terms, Chinese terms, abbreviations) in `_system/index.md` Summaries and `wiki/`.
3. Open at most 5 full pages; on a large page read its lead sections (Concept: Definition, Current understanding; Entity: Overview, Key facts) and the matching section first. Follow meaningful one-hop links only.
4. Answer from the Wiki, naming the pages and original locators used. Mark knowledge that does not come from the Vault; say so when the Wiki lacks evidence.
5. For an exact equation, derivation, figure, table, number or setup detail, resolve the raw file or exact Zotero attachment (through the adapter, never a guessed storage path), verify its hash, and read only the relevant pages and adjacent context. If Zotero is unavailable, answer within compiled coverage and say the original could not be rechecked.
6. Closing check: if the answer compiled cross-source knowledge that is costly to rebuild and reusable, add one line proposing a Promote: target pages (existing first, or a new Question or Synthesis), what is evidence and what is inference.
7. If the user accepts, run the Promote through `ingest-standard.md` from step 4: search again, update before create, trace facts to originals, mark inference. Never save the whole chat answer.

Never modify Wiki pages, index, manifest, STATE, log or Zotero, and never persist annotation snapshots or classify, during a Query.
