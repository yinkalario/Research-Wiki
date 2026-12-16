**English** | [简体中文](setup.zh-CN.md)

# Setup: Vault, Zotero MCP, Codex and Claude

## Ask an agent to set it up

You can give [this English guide](https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.md) or the [Chinese guide](https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.zh-CN.md) to **ChatGPT, Codex, or Claude**. The instructions and setup prompt are client-neutral. If the assistant cannot fetch the page, paste the guide text; a local agent can read the file directly. This is an alternative to following the manual steps below, not an additional installation.

**Check the agent's actual access first.** A chat with no local tools can explain and tailor commands but cannot install software, edit your Vault, or access local Zotero. Use a local Codex/Claude Code workspace, or another explicitly connected environment with the necessary permissions, for direct setup. Zotero MCP alone does not grant access to your Vault files.

| Your current environment | How to use this guide |
|---|---|
| ChatGPT or Claude chat without local tools | Read/paste this guide, ask for tailored instructions, and perform local steps yourself. |
| Local Codex desktop/CLI | Grant workspace and execution access; use `AGENTS.md`, step 4 for MCP, and the common acceptance checks. |
| Local Claude Code | Grant workspace and execution access; use `AGENTS.md` (through `CLAUDE.md`), step 5 for MCP, and the same acceptance checks. |
| Claude Desktop | Connect Zotero using step 5. Wiki writes and installation additionally require suitable local file/execution tools; verify access before delegating. |

Codex and Claude Code are equal maintenance entrypoints: both use the same `_system/` protocol, source identities, templates and manifest. They do not need each other's chat history. Their client configurations differ; do not paste Codex TOML into Claude JSON or vice versa. See [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp) and [Claude Code MCP](https://code.claude.com/docs/en/mcp).

Copy this prompt and fill the four fields:

```text
Help me set up Research Wiki v4 using this guide:
https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.md

OS: <macOS / Windows>
Target local client: <Codex desktop / Codex CLI / Claude Code / Claude Desktop / other>
Vault: <existing folder or desired new folder>
Use Zotero: <yes / no>

First establish whether you have local filesystem, terminal, and MCP access. If not,
give me the exact manual steps and do not claim to have performed them.
Every agent reads AGENTS.md (Claude Code through CLAUDE.md). Both must follow the
authoritative _system files. Configure the target client using its own instructions
in this guide, not the client currently explaining them. If both local clients
are requested, register and verify each independently; do not install the tool twice.
Inspect existing installations/configuration before making changes. Reuse working
components. Back up a client config before a targeted merge; preserve other servers.
For a new Vault use the public starter; never overwrite an existing personal Wiki.
Keep Research Wiki independent. Do not look for another library, configure sharing
or schedule a task. If I chose no Zotero, stop after step 1, check the Vault
instructions and give me the Vault-only prompt in step 9.

If you can execute locally, install missing prerequisites and zotero-mcp-server[pdf],
register one local STDIO server using its actual absolute executable path, and verify
it. Use local Zotero reads. For automatic Topics/Methods filing, check the installed
Zotero version and configure its supported write route. Let me complete account
sign-in, secret entry, and Zotero authorization dialogs locally; never print secrets.
Keep client config/credentials outside the Vault. Do not run install-skill, overwrite
Wiki adapters, build an embedding index, or expose a public tunnel as setup shortcuts.

Resolve my stable personal-library user ID and collection keys, then update only
_system/zotero-collections.md for this binding. Reuse existing roots. If required
roots do not exist or meanings are ambiguous, propose the exact minimal structure
before creating it. Projects and Archive are user-managed and protected.
Run the read-only acceptance checks below. Do not ingest, move papers, or rewrite
existing collections merely to test setup. Report what passed, what was actually
changed, remaining manual actions, and the exact first-ingest prompt I can use.
```

Ordinary ChatGPT web developer-mode connections use a remote MCP endpoint, not the local STDIO command below. Account capabilities vary. Remote MCP also does not by itself provide local Vault access. This guide uses local clients; it does not publish Zotero through an unauthenticated tunnel. See [OpenAI's developer-mode guide](https://developers.openai.com/api/docs/guides/developer-mode) if you intentionally need a separate remote deployment.

<a id="five-minute-quick-start"></a>

## 1. Prepare your Vault and agent

1. Install [Obsidian](https://obsidian.md/download). For web-to-Markdown capture, optionally install [Obsidian Web Clipper](https://obsidian.md/clipper).
2. Get the **public starter**, not another person's active Vault. Download **Code → Download ZIP** from [the repository](https://github.com/yinkalario/Research-Wiki), extract it, and choose a private working folder. With Git installed, the equivalent is:

   ```bash
   git clone https://github.com/yinkalario/Research-Wiki.git Research_Wiki
   ```

   A clone still has the public starter as `origin`; it is not your personal backup remote. Before publishing your own commits, configure your own private repository. ZIP users can work without Git and initialize a private repository later.
3. In Obsidian choose **Open folder as vault**, selecting the whole folder containing `_system/`, `wiki/`, `raw/`, `inbox/`, and the adapters.
4. Install/sign in to your chosen local client: [Codex](https://learn.chatgpt.com/docs/quickstart) or [Claude Code](https://code.claude.com/docs/en/overview). Add/open the Vault root as the local workspace. A cloud checkout is not automatically connected to the Zotero running on your computer.
5. Ask: “Read the repository instructions and orient yourself to this Wiki. Do not modify files yet.” Both clients read `AGENTS.md` (Claude Code through a `CLAUDE.md` that only imports it) and obey `_system/`.

Do not copy starter files wholesale over an existing Vault: keep its knowledge, raw, manifest and state. **Without Zotero, skip steps 2–8 and use the Vault entry in step 9.**

Check the version of this copy in [AGENTS.md](../AGENTS.md). See the [release history](../CHANGELOG.md) for numbering and the [upgrade and recovery guide](../_system/reference/restore.md) before migrating an existing Vault. Branches `v1`, `v2` and `v3` preserve earlier editions. The `v4` branch advances when a v4 release is published. A local tag may be newer.

<a id="group-outputs"></a>

### Optional first project and group output

You can start a project without Zotero, a grant or a second library. In your private copy, ask the agent to follow the [project rules](../_system/projects.md).

> Start a project on room acoustics. Record how we will test the effect of microphone placement, what remains uncertain and the next step. Leave the implementation folder to me.

Start the group register when you have a result to track. The public starter deliberately omits `outputs/`. A reading note alone does not establish a group contribution.

1. In **your private Vault**, create `outputs/` with seven subfolders named `Inbox`, `论文`, `专利`, `获奖`, `软件与系统`, `数据集` and `其他成果`. You can ask the agent to do this. From the Vault root run `python3 -B _system/build.py --only outputs` to generate `outputs/科研成果.md`. Use `py -3` in place of `python3` if you use the Windows Python launcher.
2. Give the agent the existing student record or other registered source. Put new, independently owned evidence in `outputs/Inbox/`. Use the [output rules](../_system/outputs.md) and [card template](../_system/templates/output.md). Try this request with a real title and evidence.

   > Register our paper “Room Study” using the publication evidence I provided. Search its former titles, identifiers and archived versions first. Reuse the student original. Document the group's contribution, event date, version and source. Leave uncertain claims pending and keep sharing off.

3. In an empty register the first paper could be `outputs/论文/OUT-0001-RoomStudy.md`. Use the next free number above the maximum across all categories. A second project links to the same card. Keep `share: none`. Have the agent rebuild and verify the record, then look it up by title. These commands refresh the views, check consistency and display the evidence links.

   ```sh
   python3 -B _system/build.py
   python3 -B _system/lint.py --strict
   python3 -B _system/build.py --check
   python3 -B _system/lookup.py records --area outputs RoomStudy --links --all
   ```

<a id="optional-exchange"></a>

### Optional exchange with a separate library

Ordinary setup is complete without this feature. The starter provides the Research side only. It includes no Professional Wiki, live peer, preapproved records or scheduled maintenance. When the host reports only Research Wiki, or does not identify one unambiguous peer in the current project, skip all exchange commands.

If you already operate a compatible Professional Wiki, explicitly add its separate folder to the current project. The agent checks project membership each time and supplies the current root for that invocation only. Attaching a folder grants no permission to publish, copy evidence or write to the other library.

The [private exchange procedure](../_system/reference/exchange.md) assumes one trusted account on the same Mac, an existing compatible peer and valid local bindings. The live Research command runs from a root named `Research_Wiki`. Private grants, mappings and receipts live outside both synced folders. A fresh clone or a second computer does not inherit them. If the peer or its binding is unavailable, continue local work and report the missing coverage. Do not silently rebind or reuse old grants.

<a id="zotero-in-v2-optional"></a>

## 2. Prepare Zotero and PDF sync

Install [Zotero and, optionally, Zotero Connector](https://www.zotero.org/download/). Use Zotero 7+ for local access; the write route is chosen in step 6. Better BibTeX is optional for citation keys and is **not required** by this Wiki or MCP setup.

1. Sign in under **Zotero Settings → Sync** on each device. Metadata and annotations use Zotero account sync. Choose Zotero Storage or WebDAV for attachments; for WebDAV enter your provider/NAS URL and credentials in Zotero and complete **Verify Server**. WebDAV syncs attachment files, not the live Zotero database. See [Zotero syncing](https://www.zotero.org/support/sync) and [Sync settings](https://www.zotero.org/support/preferences/sync).
2. Import one PDF as a **stored attachment**, using a paper's metadata record when available. Open it in Zotero to ensure it is downloaded and readable. A linked file outside Zotero storage is not the ordinary Zotero file-sync route. See [adding items](https://www.zotero.org/support/adding_items_to_zotero).
3. Enable **Settings → Advanced → Miscellaneous → Allow other applications on this computer to communicate with Zotero**. On macOS Settings is in the Zotero menu; on Windows it is under Edit. Keep Zotero running during local MCP use. See [upstream local setup](https://github.com/54yyyu/zotero-mcp/blob/main/docs/getting-started.md#configure-zotero).

The local managed/downloaded PDF is necessary for local reading and hashing; keeping PDFs in Zotero does not mean the computer has no PDF bytes. Do not move `zotero.sqlite` into your NAS/Obsidian sync folder. iPad/iPhone/Android can continue reading and annotating in Zotero; install MCP only on computers where the agent will read originals.

## 3. Install Zotero MCP

This guide uses the third-party [54yyyu/zotero-mcp](https://github.com/54yyyu/zotero-mcp) project. It is not an OpenAI- or Zotero-official server. A similarly named plugin in a directory may use another implementation: do not configure two copies accidentally.

Use **one installation method**. Below, `uv` manages an isolated Python tool environment. The `pdf` extra supplies page-image support; semantic search is unnecessary for the Wiki's normal workflow. Package extras and requirements are defined in the project's [package configuration](https://github.com/54yyyu/zotero-mcp/blob/main/pyproject.toml).

### macOS: Terminal

If `uv --version` works, skip its installation. Otherwise use the [official uv installer](https://docs.astral.sh/uv/getting-started/installation/):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close and reopen Terminal, then run:

```bash
uv --version
uv python install 3.12
uv tool install --python 3.12 "zotero-mcp-server[pdf]"
uv tool update-shell
```

Open a new Terminal again and verify:

```bash
zotero-mcp version
command -v zotero-mcp
uv tool dir --bin
```

Record the actual executable path, for example `/Users/YOUR_NAME/.local/bin/zotero-mcp`. Your installation may use a different directory.

### Windows: native PowerShell

For a beginner using native Windows Zotero, use native PowerShell and a native client. WSL is an optional separate environment; it is not required and is not automatically simpler for this local integration.

If `uv --version` fails, run the [official Windows installer](https://docs.astral.sh/uv/getting-started/installation/):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close and reopen PowerShell, then run:

```powershell
uv --version
uv python install 3.12
uv tool install --python 3.12 "zotero-mcp-server[pdf]"
uv tool update-shell
```

Open a new PowerShell window and verify:

```powershell
zotero-mcp version
(Get-Command zotero-mcp).Source
uv tool dir --bin
```

Record the real `.exe` path, for example `C:\Users\YOUR_NAME\.local\bin\zotero-mcp.exe`. If lookup still fails, inspect the directory printed by `uv tool dir --bin` and restart the client after updating PATH. Do not paste a Mac path into Windows.

If the package is already installed with uv but lacks PDF support, record `zotero-mcp version` and use `uv tool install --force "zotero-mcp-server[pdf]"`, then reconnect the client. This may update the package. If it was installed with pipx/pip, use that same environment instead of layering another installation. See [uv tool environments](https://docs.astral.sh/uv/guides/tools/).

**Do not run `zotero-mcp install-skill` for this setup:** it may modify agent entrypoints. We use MCP and retain this Wiki's adapters. `zotero-mcp setup` is an alternative client configurator, not a prerequisite; avoid running it on top of a working manual configuration. No `update-db`, embedding model, or OpenAI API key is needed for the baseline route.

## 4. Connect Codex

Choose **one** of GUI, config file, or CLI. The program path is the actual output from step 3, not the package name `zotero-mcp-server`. Codex's GUI works without a `codex` executable on your shell PATH.

### Desktop GUI

Open **Settings → MCP servers → Add server**. Some builds expose this as **Plugins → Add → Add MCP server**. Set:

| Field | Value |
|---|---|
| Name | `zotero` |
| Type | `STDIO` |
| Command to launch | Absolute `zotero-mcp` / `zotero-mcp.exe` path |
| Arguments | No arguments; remove empty argument rows |
| Environment variable name | `ZOTERO_LOCAL` — all uppercase |
| Environment variable value | `true` |
| Environment passthrough | Empty for this baseline |
| Working directory | Leave unset |

Save, enable the server, restart/reconnect it, and start a new chat if the tool list has not refreshed. The installed server defaults to STDIO when invoked without arguments. [Official Codex MCP setup](https://learn.chatgpt.com/docs/extend/mcp).

### Config file alternative

Merge into the active user-level `~/.codex/config.toml` (Windows normally `%USERPROFILE%\.codex\config.toml`; a custom `CODEX_HOME` changes the location). Preserve existing settings and avoid a duplicate `[mcp_servers.zotero]` table. Use the GUI's active configuration if unsure.

macOS example:

```toml
[mcp_servers.zotero]
command = "/Users/YOUR_NAME/.local/bin/zotero-mcp"

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
```

Windows example—TOML literal quotes preserve backslashes:

```toml
[mcp_servers.zotero]
command = 'C:\Users\YOUR_NAME\.local\bin\zotero-mcp.exe'

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
```

Keep these machine-specific settings outside the shared Vault. [Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).

### CLI alternative

Only if the Codex CLI is installed and `codex --version` works:

```bash
codex mcp add zotero --env ZOTERO_LOCAL=true -- "/ABSOLUTE/PATH/TO/zotero-mcp"
codex mcp list
```

The same command works in native PowerShell with the actual Windows `.exe` path. `command not found: codex` means this CLI route is unavailable; use the desktop GUI or config-file route. [Official CLI commands](https://learn.chatgpt.com/docs/developer-commands).

## 5. Connect Claude

Skip this step if you only use Codex. Multiple configured clients are fine; only one may write the Wiki at a time.

### Claude Code

After installing/signing in to Claude Code, run this one-line command with your real executable path:

```bash
claude mcp add --scope user --env ZOTERO_LOCAL=true --transport stdio zotero -- "/ABSOLUTE/PATH/TO/zotero-mcp"
claude mcp get zotero
```

On native Windows use the `.exe` path. Restart Claude Code in the Vault folder and run `/mcp` to check the connection. User scope keeps machine configuration outside the shared repository. If `zotero` already exists, inspect/edit it instead of adding a duplicate. [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp).

### Claude Desktop

Use **Settings → Developer → Edit Config**, where available, to locate the active `claude_desktop_config.json`. Typical locations are `~/Library/Application Support/Claude/` on macOS and `%APPDATA%\Claude\` on Windows; alternate builds may differ. Merge this entry with any existing `mcpServers` and fully restart Claude Desktop:

```json
{
  "mcpServers": {
    "zotero": {
      "command": "/Users/YOUR_NAME/.local/bin/zotero-mcp",
      "env": { "ZOTERO_LOCAL": "true" }
    }
  }
}
```

For Windows replace `command` with your path and **double backslashes in JSON**, for example `"C:\\Users\\YOUR_NAME\\.local\\bin\\zotero-mcp.exe"`. [Upstream Claude client setup](https://github.com/54yyyu/zotero-mcp/blob/main/docs/getting-started.md#integrating-with-claude-desktop-and-claude-code).

A connected Claude Desktop Zotero server enables literature tools. Maintaining this Wiki additionally requires explicitly granted access to the Vault files and its protocol. If that is absent, use Claude Code for Wiki writes.

## 6. Enable collection writes

Local reads alone cannot guarantee automatic filing. The Wiki needs incremental collection membership writes and, when justified, category creation. It does **not** need permission to rewrite every paper's metadata as part of ingest.

### Zotero 10+: local authorization

With Zotero open, run:

```bash
zotero-mcp authorize-local
```

Approve the Zotero dialog yourself; choose **Always Allow** if you want persistent access. The tool stores the local authorization in its user configuration outside the Vault. Restart/reconnect the MCP server, then check:

```bash
zotero-mcp authorize-local --status
```

Alternatively ask the connected agent to inspect `zotero_write_capabilities` and, if needed, invoke `zotero_authorize_local_writes`. A configured capability is not proof a real write succeeded; first-ingest read-back provides that verification. [Local write authorization](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md#local-write-support).

### Older Zotero: local reads + web writes

1. Sign in at [Zotero API keys](https://www.zotero.org/settings/keys). Create a key for your personal library with the required library read/write access. Record the numeric **user ID** shown there.
2. Keep `ZOTERO_LOCAL=true`. In the chosen MCP client's private environment settings add `ZOTERO_API_KEY` (the key), `ZOTERO_LIBRARY_ID` (that numeric user ID), and `ZOTERO_LIBRARY_TYPE=user`. Enter the secret locally; do not paste it into chats, README, or Vault files.
3. Reconnect MCP. Ask it to inspect write capabilities. Allow Zotero sync to finish after web writes before verifying desktop state.

A NAS password, a Zotero account password, a web API key, and a local-write authorization are different credentials. Web API credentials are unnecessary for local reads and normally unnecessary for authorized Zotero 10 local writes. No write access means compilation can still work, but classification/Inbox completion must remain pending. [Connection modes](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md#connection-modes).

## 7. Bind your library and collections

Client connection and Wiki configuration are separate. Update the **personal copy** of [`_system/zotero-collections.md`](../_system/zotero-collections.md); the public starter intentionally leaves it unconfigured.

Suggested roots:

```text
00 Inbox
10 Topics         What the research is about
20 Methods        How the central method works
30 Projects       Managed by you
90 Archive        Managed by you
```

Reuse existing roots if they serve these roles. When roots are missing, approve a minimal initialization or create them manually in Zotero; there is no need to import someone else's entire taxonomy. For example, `10 Topics/Music & Musical Audio` and `20 Methods/Generative Modeling` are separate axes. Prefer stable, descriptive names over per-paper categories or year prefixes in Topics/Methods.

Ask the agent:

```text
Configure this Vault's Zotero binding. Read the live personal-library collection tree
and resolve the stable account user ID and actual Inbox/Topics/Methods keys. Record
them, the rule revision/date, managed name/key/parent tree and concise assignment
boundaries in _system/zotero-collections.md. Record Projects/Archive as protected.
Reuse existing roots. Propose missing or ambiguous roots before creating anything.
Do not ingest or change existing paper memberships during this setup.
```

For manual setup, obtain the account user ID from [Zotero's keys page](https://www.zotero.org/settings/keys), use the connected MCP's collection listing to get keys/parents, and fill the matching fields in the configuration file. A local API alias such as `0`, a SQLite library number such as `1`, a collection name, and a stable account ID are not interchangeable. Do not invent keys or put the local attachment directory here.

Ordinary ingest adds suitable Topics/Methods memberships and may create an unambiguous reusable missing category. **Projects and Archive are protected.** Renaming, moving, merging, splitting, or deleting an existing category requires a concrete approved plan and reevaluation of all affected older items. Whole-library discovery is supported when requested; it does not authorize whole-library reclassification.

## 8. Verify the connection

Keep one known PDF downloaded in Zotero. Ask for a **read-only** check:

```text
Verify Research Wiki v4 setup without ingesting, modifying Zotero, or saving notes.
Confirm the Vault protocol is readable and identify the active personal library.
List the configured collection roots; locate one paper I identify, its parent key,
and its exact PDF attachment key. Resolve the local PDF, calculate SHA-256, read
one specified physical page as text and one page as an image, and inspect its
annotations. Distinguish zero annotations from an API error. Check write capability
without performing a write. Report pass/fail separately for every capability and
which client/OS you actually tested. Do not expose credentials or build an index.
```

Accept these results separately:

- **Client:** the MCP is connected and tools can be called; a saved configuration alone is insufficient.
- **Original evidence:** actual PDF bytes are accessible, a hash was calculated, selected-page text/image reading works. Metadata or an abstract alone does not pass PDF ingest.
- **Annotations:** actual records or a verified empty response; missing capabilities remain pending.
- **Binding:** stable library identity and collection keys match the live tree.
- **Writes:** the route is available; the first real ingest will test incremental add/remove and read-back.
- **Wiki access:** the agent has local file read/write capability for the Vault; a read-only check does not need to create a test file.

If using both Codex and Claude Code, run this checklist in each client against the same library/PDF; confirm the same attachment key and SHA-256. A pass in one client does not prove the other is connected. Then open a fresh session in the other client, read its adapter and the Wiki files, and query the existing Source without re-ingesting or changing files. Record each result separately; documentation support is not an end-to-end test result.

After the first Source note exists, click one page link from Obsidian on **each desktop** and verify the correct PDF/page opens. This checks the OS link handler, separately from MCP reading and byte-hash verification.

## 9. Ingest your first source

### Zotero entry

Put **one selected paper** into the configured `00 Inbox` and ensure its PDF opens locally. Then ask:

```text
Standard Ingest the paper <title or item key> from Zotero 00 Inbox. Keep its PDF in
Zotero. Search existing knowledge before creating pages. Record exact attachment
identity, SHA-256, paper version, physical-page links and actual reading coverage.
Snapshot only annotations/notes used in compilation. Classify only Topics/Methods;
preserve Projects and Archive. Add and verify target memberships first. Remove
only Inbox membership after compilation, annotation handling, bookkeeping and lint
succeed. Report files changed, classification deltas and any unfinished stage.
```

Open `wiki/Home.md` and the resulting knowledge pages. A worthwhile paper usually gets a Source note; exact duplicates or sources with no new material need no empty page. Once this pilot works, request “Process Zotero Inbox” for the pending papers.

### Vault entry: works with or without Zotero

Clip a web page to `inbox/` with Obsidian Web Clipper, or place a PDF/Markdown/text file there. Ask: “Standard Ingest the new material in Vault inbox.” The agent preserves canonical raw, checks hashes, updates existing knowledge, and performs verified delivery-copy cleanup when all protocol conditions pass. Vault-delivered PDFs remain supported; they are not silently moved to Zotero.

### Ask questions and resume failures

Ask: “According to my Wiki, explain this paper's Equation 3 and verify the cited page.” Query is read-only; it resolves the original by raw path or exact external reference and checks the hash. If Zotero is unavailable, the answer must distinguish existing compiled coverage from details it cannot reverify.

Exact hashes are compared across Vault and Zotero sources. A completed duplicate reuses compiled knowledge; pending classification or newly used annotations can still be handled. An incomplete ingest resumes its unfinished work. Classification does not trigger PDF re-ingest. A second Zotero item for a paper that is already filed is not filed again: the agent lists such duplicates and, after your approval, merges them into the original item through the Zotero Trash. Successful filing and Inbox removal are separately recorded so a retry does not start over.

Used annotation snapshots live in `raw/other/`, with source identity, PDF hash, annotation/note keys, locators and content. Their payload hash excludes capture time; changes produce a new snapshot. These snapshots follow Vault raw synchronization/backup, **not Git**, and do not recover a missing PDF. See [`_system/zotero.md`](../_system/zotero.md) and [`reference/manifest.md`](../_system/reference/manifest.md).

## Troubleshooting

| Symptom | Next check |
|---|---|
| `codex: command not found` | Use the desktop GUI/config file; CLI installation is optional for GUI setup. |
| `zotero-mcp` not found | Reopen terminal; inspect `uv tool dir --bin`; use the actual absolute executable path in the client. |
| MCP saved but disconnected | Start Zotero, enable local communication, verify uppercase `ZOTERO_LOCAL=true`, remove empty argument rows, reconnect and inspect client errors. |
| Searching works but PDF reading fails | Open/download the exact attachment in Zotero. WebDAV-only remote bytes and metadata are not a local PDF. |
| `fitz` / PyMuPDF missing, or page image fails | Add the `pdf` extra to the **same** tool environment, then reconnect. A verified local PDF reader is a valid fallback; report which route worked. |
| Reading works but classification fails | Check local authorization or hybrid key permissions using write capabilities; do not mark Inbox complete. |
| Tool says no items, wrong library, or key missing | Verify active personal library, sync state and actual root keys. Do not re-ingest solely because another computer has not synced. |
| Obsidian link opens nothing/wrong content | Verify installed Zotero, matching account/attachment, downloaded PDF and `zotero://` association; compare current bytes with the recorded hash. |
| PDF hash changed | Register a new snapshot and investigate; do not silently replace old citations. Restore old bytes from Zotero backup if necessary. |
| Windows Zotero + WSL agent fails | Check which OS runs the MCP, how it reaches Zotero and resolves attachment paths. Prefer a native Windows stack for this guide; never assume localhost/paths cross environments. |
| Same server appears twice | Keep one deliberate registration per client; inspect a similarly named plugin before adding another server. |
| Setup keeps proposing embeddings | Baseline Wiki retrieval uses index, summaries and targeted search. Do not run semantic indexing to fix a connection problem. |

More implementation-specific diagnostics: [Zotero MCP troubleshooting](https://github.com/54yyyu/zotero-mcp/blob/main/docs/troubleshooting.md). Never attach an unredacted client config or authorization file to a public issue.
