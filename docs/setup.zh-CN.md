[English](setup.md) | **简体中文**

# 安装与配置：Vault、Zotero MCP、Codex 与 Claude

## 让 agent 帮你配置

把[这份中文指南](https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.zh-CN.md) 或[英文指南](https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.md) 交给 **ChatGPT、Codex 或 Claude** 都可以，说明与配置提示词不绑定某一家客户端。助手不能打开网页时，粘贴 README 正文；本地 agent 也可以直接读取文件。这是手动步骤的替代入口，不需要再安装一遍。

**先确认 agent 实际拥有的权限。** 没有本机工具的聊天只能解释步骤、生成适合你的命令，不能安装软件、修改 Vault 或访问本地 Zotero。需要直接配置时，使用本地 Codex／Claude Code workspace，或另一个已明确连接并授权本机能力的环境。仅接入 Zotero MCP 不会同时授予 Vault 文件访问权。

| 当前使用环境 | 怎样使用本指南 |
|---|---|
| 没有本机工具的 ChatGPT／Claude 聊天 | 读取／粘贴本指南，生成适合你的步骤，由你执行本机操作。 |
| 本地 Codex 桌面版／CLI | 授予 workspace 和执行权限，通过 `AGENTS.md` 接入；按第 4 步配置 MCP，执行共同验收。 |
| 本地 Claude Code | 授予 workspace 和执行权限，通过 `CLAUDE.md` 读取 `AGENTS.md`；按第 5 步配置 MCP，执行同一套验收。 |
| Claude Desktop | 按第 5 步连接 Zotero；写 Wiki 和安装程序还需要相应的本机文件／执行工具，委托前先确认权限。 |

Codex 和 Claude Code 是平等的维护入口，共用 `_system/` 协议、来源身份、模板和 manifest，不需要互相移交聊天历史。客户端配置格式不同：不要把 Codex TOML 粘进 Claude JSON，反之亦然。参见 [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp) 和 [Claude Code MCP](https://code.claude.com/docs/en/mcp)。

复制下面的提示词，填写四个字段：

```text
请依据这份指南帮我配置 Research Wiki v4：
https://github.com/yinkalario/Research-Wiki/blob/main/docs/setup.zh-CN.md

操作系统：<macOS / Windows>
目标本地客户端：<Codex 桌面版 / Codex CLI / Claude Code / Claude Desktop / 其他>
Vault：<现有文件夹或希望新建的位置>
是否使用 Zotero：<是 / 否>

先确认你是否能访问本机文件、终端和 MCP。没有这些权限时，给我准确的手动步骤，
不要声称已经执行。所有 agent 都读取 AGENTS.md（Claude Code 经由 CLAUDE.md），均遵守
_system 权威协议。按本指南中目标客户端的对应章节配置，不要把当前解释步骤的聊天
客户端与目标客户端混淆。若要求同时配置两者，分别注册并验收，无需重复安装 tool。
修改前检查已安装程序与现有配置，复用可用组件。修改客户端配置前先备份，再定向合并，
保留其他 MCP。新 Vault 使用公开 starter，不要覆盖已有个人 Wiki。
先让 Research Wiki 独立运行。不要寻找其他库、配置共享或设置定时任务。
如果我选择不使用 Zotero，完成第 1 步后就停下，核对 Vault 规则，
给我第 9 步中只用 Vault 的首次入库提示词。

如果可以直接操作本机，请安装缺少的前置工具和 zotero-mcp-server[pdf]，使用真实的
可执行文件绝对路径注册一个本地 STDIO server，并验证连接。优先本地 Zotero 读取；
需要自动 Topics/Methods 分类时，检查 Zotero 版本并配置相应写入方式。账号登录、
密钥输入和 Zotero 授权弹窗由我在本机完成，不要输出 secrets。客户端配置与凭据放在
Vault 外，不要运行 install-skill、覆盖 Wiki adapters、建立 embedding 索引或公开 tunnel。

解析我的稳定个人账号 user ID 和 collection keys，只把绑定写入本 Vault 的
_system/zotero-collections.md。复用已有 roots；缺失或含义不明时先提出具体的最小
初始化方案，再创建。Projects 和 Archive 由我管理，属于保护范围。
按下文完成只读验收，不要为测试而 ingest、移动文章或重构 collections。报告哪些检查
通过、实际改了什么、仍需我手动完成什么，并给出下一步可用的首次 ingest 提示词。
```

普通 ChatGPT 网页 developer mode 使用远程 MCP endpoint，不能直接填入下文的本地 STDIO 命令。具体能力取决于账号和环境；远程 MCP 也不会自动获得 Vault 文件访问权。本指南采用本地客户端，不通过无认证 tunnel 公开 Zotero。若确实需要独立的远程部署，请另行查看 [OpenAI developer-mode 文档](https://developers.openai.com/api/docs/guides/developer-mode)。

## 1. 准备 Vault 和 agent

1. 安装 [Obsidian](https://obsidian.md/download)。需要把网页抓成 Markdown 时，可选装 [Obsidian Web Clipper](https://obsidian.md/clipper)。
2. 获取**公开 starter**，而不是其他人的在用 Vault。在[仓库页面](https://github.com/yinkalario/Research-Wiki) 选择 **Code → Download ZIP**，解压到个人工作目录。已安装 Git 时也可以执行：

   ```bash
   git clone https://github.com/yinkalario/Research-Wiki.git Research_Wiki
   ```

   Clone 后的 `origin` 仍指向公开 starter，并不是你的个人备份仓库。推送个人内容前，先配置自己的 private repository。ZIP 用户也可以先不使用 Git，以后再初始化私有仓库。
3. 在 Obsidian 中选择 **Open folder as vault**，打开同时包含 `_system/`、`wiki/`、`raw/`、`inbox/` 和 adapters 的整个根目录。
4. 安装并登录本地客户端：[Codex](https://learn.chatgpt.com/docs/quickstart) 或 [Claude Code](https://code.claude.com/docs/en/overview)。把 Vault 根目录添加／打开为本地 workspace。云端 checkout 不会自动连接到你电脑上的 Zotero。
5. 对 agent 说：“读取仓库 instructions，了解这个 Wiki，先不要修改文件。”两种客户端都读取 `AGENTS.md`（Claude Code 经由只导入它的 `CLAUDE.md`），共同遵守 `_system/`。

已有 Vault 不要直接用 starter 全量覆盖，必须保留原有知识、raw、manifest 和状态。**不使用 Zotero 时，跳过第 2–8 步，直接使用第 9 步的 Vault 入口。**

请在 [AGENTS.md](../AGENTS.md) 查看本地副本的协议版本，在[更新记录](../CHANGELOG.md)了解版本编号和变化。旧库升级前先读[迁移与恢复指南](../_system/reference/restore.md)。`v1`、`v2` 和 `v3` 分支保留早期版本，`v4` 分支随 v4 系列正式发布更新。本地标签可能更早建好。

<a id="group-outputs"></a>

### 按需创建第一个项目和第一项成果

没有 Zotero、经费或第二个库也能开始研究。用自己的私有副本，让助手按[项目规则](../_system/projects.md)建档。例如可以这样说。

> 新建一个房间声学项目，记下我们打算怎么验证麦克风摆放位置的影响、还有哪些不确定性、下一步做什么。实施目录由我自己安排。

有需要跟踪的成果时再建立课题组成果库。公开模板不含 `outputs/`。读过一篇论文，并不能证明课题组参与了这项工作。

1. 在**自己的私有 Vault** 里新建 `outputs/`，再在其中创建 `Inbox`、`论文`、`专利`、`获奖`、`软件与系统`、`数据集`、`其他成果` 七个子目录。这一步可交给助手。在 Vault 根目录运行 `python3 -B _system/build.py --only outputs`，生成 `outputs/科研成果.md`。使用 Windows Python 启动器时，可把 `python3` 换成 `py -3`。
2. 告诉助手对应的学生档案或其他已登记来源。此前没有归档归属的新证明可放入 `outputs/Inbox/`。让助手遵循[成果规则](../_system/outputs.md)，使用[成果卡模板](../_system/templates/output.md)。将下面的题名和依据换成实际内容。

   > 请根据我提供的出版证明，登记课题组论文《Room Study》。先按旧题名、标识符和存档版本查重，沿用学生原档。记录课题组贡献、事件日期、版本和来源。缺证的事项留待核实，不开启共享。

3. 空库的第一篇论文可以放在 `outputs/论文/OUT-0001-RoomStudy.md`。后续编号从全部类别的最大编号往后排。第二个项目也使用这张卡，保留 `share: none`。让助手构建看板、核实记录，再按题名查回。下面的命令用于更新视图、检查一致性和查看证据链接。

   ```sh
   python3 -B _system/build.py
   python3 -B _system/lint.py --strict
   python3 -B _system/build.py --check
   python3 -B _system/lookup.py records --area outputs RoomStudy --links --all
   ```

<a id="optional-exchange"></a>

### 按需与独立的个人库联用

普通安装无需配置交换功能。公开模板只提供科研库这一侧，不含 Professional Wiki、可用的对端、预先授权的记录或定时任务。客户端只提供科研库，或未能在当前项目中唯一识别个人库时，跳过所有交换命令。

如果你已有兼容的 Professional Wiki，请在需要时将它作为独立文件夹加入当前项目。助手每次都要核对当前项目的文件夹列表，只在本次调用中传入实际根目录。加入文件夹不代表允许发布、复制证据或写入另一库。

[私有交换流程](../_system/reference/exchange.md)要求两库在同一台 Mac 的同一可信账号下运行，对端具备兼容工具，且本机绑定有效。实际执行科研库交换命令时，根目录名须为 `Research_Wiki`。授权、映射和回执保存在两个同步目录之外，克隆仓库或换机都不会自动继承。对端或绑定不可用时，继续处理本库工作，说明未查范围，不自动重绑或沿用旧授权。

## 2. 准备 Zotero 和 PDF 同步

安装 [Zotero，可选安装 Zotero Connector](https://www.zotero.org/download/)。本地访问使用 Zotero 7+，写入方式在第 6 步确定。Better BibTeX 可用于 citation keys，但**不是本 Wiki 或 MCP 的必要依赖**。

1. 各设备在 **Zotero Settings → Sync** 登录账号。Metadata 和批注通过 Zotero 账号同步；附件选择 Zotero Storage 或 WebDAV。使用 WebDAV 时在 Zotero 填写服务商／NAS 的 URL、用户名和密码，并完成 **Verify Server**。WebDAV 同步的是附件，不是正在运行的 Zotero 数据库。参见 [Zotero 同步说明](https://www.zotero.org/support/sync)和[同步设置](https://www.zotero.org/support/preferences/sync)。
2. 导入一份 PDF，使用 Zotero 管理的 **stored attachment**，有文献 metadata 时挂在对应条目下。实际打开一次，确认 PDF 已下载且可读。位于 Zotero storage 外的 linked file 不属于通常的 Zotero 文件同步路线。参见[导入文献](https://www.zotero.org/support/adding_items_to_zotero)。
3. 开启 **Settings → Advanced → Miscellaneous → Allow other applications on this computer to communicate with Zotero**。macOS 在 Zotero 菜单进入 Settings，Windows 在 Edit 菜单进入。使用本地 MCP 时保持 Zotero 运行。参见[上游本地设置](https://github.com/54yyyu/zotero-mcp/blob/main/docs/getting-started.md#configure-zotero)。

本地读取和计算 hash 需要 Zotero 管理／下载的那份 PDF；“PDF 留在 Zotero”不等于电脑完全没有 PDF 文件。不要把 `zotero.sqlite` 移进 NAS／Obsidian 的同步文件夹。iPad、iPhone、Android 继续用 Zotero 阅读和批注；只有需要 agent 读原文的电脑才安装 MCP。

## 3. 安装 Zotero MCP

本指南采用第三方 [54yyyu/zotero-mcp](https://github.com/54yyyu/zotero-mcp)，不是 OpenAI 或 Zotero 官方开发的 server。插件目录中名称相近的产品可能使用其他实现，不要无意配置两份。

只选择**一种安装方式**。下文用 `uv` 管理隔离的 Python tool 环境；`pdf` extra 提供页面图片支持。Wiki 的普通工作流无需 semantic search。包依赖和 extras 见项目的[包配置](https://github.com/54yyyu/zotero-mcp/blob/main/pyproject.toml)。

### macOS：Terminal

如果 `uv --version` 已正常输出，跳过 uv 安装。否则使用 [uv 官方安装器](https://docs.astral.sh/uv/getting-started/installation/)：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

关闭并重新打开 Terminal，然后执行：

```bash
uv --version
uv python install 3.12
uv tool install --python 3.12 "zotero-mcp-server[pdf]"
uv tool update-shell
```

再开一个新 Terminal，检查：

```bash
zotero-mcp version
command -v zotero-mcp
uv tool dir --bin
```

记下真实路径，例如 `/Users/YOUR_NAME/.local/bin/zotero-mcp`。你的安装目录可能不同。

### Windows：原生 PowerShell

初次安装且 Zotero 运行在 Windows 时，建议使用原生 PowerShell 和原生客户端。WSL 是另一个可选运行环境，不是必需，也不代表本地集成会更简单。

如果 `uv --version` 失败，执行 [uv 官方 Windows 安装命令](https://docs.astral.sh/uv/getting-started/installation/)：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

关闭并重新打开 PowerShell，然后执行：

```powershell
uv --version
uv python install 3.12
uv tool install --python 3.12 "zotero-mcp-server[pdf]"
uv tool update-shell
```

再开一个新 PowerShell 窗口，检查：

```powershell
zotero-mcp version
(Get-Command zotero-mcp).Source
uv tool dir --bin
```

记下真实 `.exe` 路径，例如 `C:\Users\YOUR_NAME\.local\bin\zotero-mcp.exe`。仍找不到时，检查 `uv tool dir --bin` 输出的目录；更新 PATH 后也要重启客户端。不要把 Mac 路径填进 Windows。

已经通过 uv 安装、但缺 PDF 支持时，先记录 `zotero-mcp version`，再执行 `uv tool install --force "zotero-mcp-server[pdf]"` 并重连客户端；这可能同时升级包。如果原来用 pipx／pip 安装，应在原环境添加依赖，不要叠加一套安装。参见 [uv tool 环境](https://docs.astral.sh/uv/guides/tools/)。

**本流程不要运行 `zotero-mcp install-skill`**，因为它可能改写 agent 入口文件。这里使用 MCP，保留 Wiki 自己的 adapters。`zotero-mcp setup` 是另一种客户端配置器，不是前置步骤，不必在手动配置完成后再运行。基础流程也不需要 `update-db`、embedding model 或 OpenAI API key。

## 4. 连接 Codex

GUI、配置文件、CLI **选择一种即可**。程序路径来自第 3 步的真实输出，不是包名 `zotero-mcp-server`。使用桌面 GUI 不要求终端已经能运行 `codex`。

### 桌面 GUI

进入 **Settings → MCP servers → Add server**。部分版本入口是 **Plugins → Add → Add MCP server**。填写：

| 字段 | 填写内容 |
|---|---|
| Name | `zotero` |
| Type | `STDIO` |
| Command to launch | `zotero-mcp`／`zotero-mcp.exe` 的真实绝对路径 |
| Arguments | 无参数；删除空参数行 |
| Environment variable name | `ZOTERO_LOCAL`，必须全部大写 |
| Environment variable value | `true` |
| Environment passthrough | 基础配置留空 |
| Working directory | 不设置 |

保存、启用并重启／重连 server；工具列表未刷新时再开新聊天。该程序无参数启动时默认使用 STDIO。参见 [Codex 官方 MCP 配置](https://learn.chatgpt.com/docs/extend/mcp)。

### 配置文件方式

合并到当前生效的用户级 `~/.codex/config.toml`。Windows 通常在 `%USERPROFILE%\.codex\config.toml`，自定义 `CODEX_HOME` 会改变位置。保留现有配置，不要重复创建 `[mcp_servers.zotero]`。不确定时从 GUI 打开当前配置。

macOS 示例：

```toml
[mcp_servers.zotero]
command = "/Users/YOUR_NAME/.local/bin/zotero-mcp"

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
```

Windows 示例，TOML 使用单引号原样保留反斜杠：

```toml
[mcp_servers.zotero]
command = 'C:\Users\YOUR_NAME\.local\bin\zotero-mcp.exe'

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
```

这些机器专属设置放在共享 Vault 之外。参见[配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)。

### 可选 CLI 方式

仅当已经安装 Codex CLI，且 `codex --version` 能运行时使用：

```bash
codex mcp add zotero --env ZOTERO_LOCAL=true -- "/ABSOLUTE/PATH/TO/zotero-mcp"
codex mcp list
```

原生 PowerShell 中命令形式相同，把路径换成真实 Windows `.exe` 路径。出现 `command not found: codex` 代表当前不能使用这条 CLI 路线，改用桌面 GUI 或配置文件即可。参见[官方 CLI 命令](https://learn.chatgpt.com/docs/developer-commands)。

## 5. 连接 Claude

只使用 Codex 时跳过。本机可以同时配置多个客户端，但同一时间只能有一个 agent 写 Wiki。

### Claude Code

安装并登录 Claude Code 后，把实际程序路径填入下面的一行命令：

```bash
claude mcp add --scope user --env ZOTERO_LOCAL=true --transport stdio zotero -- "/ABSOLUTE/PATH/TO/zotero-mcp"
claude mcp get zotero
```

原生 Windows 填写 `.exe` 路径。在 Vault 文件夹重启 Claude Code，通过 `/mcp` 检查连接。User scope 将机器配置保存在共享仓库之外。如果已存在 `zotero`，先检查并编辑原条目，不要重复添加。参见 [Claude Code MCP 文档](https://code.claude.com/docs/en/mcp)。

### Claude Desktop

若当前版本提供 **Settings → Developer → Edit Config**，通过它找到生效的 `claude_desktop_config.json`。常见位置是 macOS 的 `~/Library/Application Support/Claude/` 和 Windows 的 `%APPDATA%\Claude\`，不同构建可能有区别。合并下面的条目，保留其他 `mcpServers`，完全退出并重新打开 Claude Desktop：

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

Windows 替换 `command`，注意 **JSON 反斜杠需要写两次**，例如 `"C:\\Users\\YOUR_NAME\\.local\\bin\\zotero-mcp.exe"`。参见[上游 Claude 配置步骤](https://github.com/54yyyu/zotero-mcp/blob/main/docs/getting-started.md#integrating-with-claude-desktop-and-claude-code)。

Claude Desktop 接通 Zotero server 后获得文献工具；维护 Wiki 还需要另外明确授权 Vault 文件访问并读取协议。没有这项能力时，使用 Claude Code 执行 Wiki 写入。

## 6. 开启分类写入权限

本地可读不代表可以自动分类。Wiki 需要增量修改 collection 成员关系，并在合理情况下创建分类；普通 ingest 不需要顺便重写所有文献 metadata。

### Zotero 10+：本地授权

保持 Zotero 打开，运行：

```bash
zotero-mcp authorize-local
```

由你本人处理 Zotero 弹窗；需要持久授权时选择 **Always Allow**。工具把本地授权保存在 Vault 之外的用户配置中。重启／重连 MCP 后检查：

```bash
zotero-mcp authorize-local --status
```

也可以让已连接的 agent 检查 `zotero_write_capabilities`，必要时调用 `zotero_authorize_local_writes`。能力检查通过不等于已完成真实写入，首次 ingest 的回读会验证实际效果。参见[本地写入授权](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md#local-write-support)。

### 较旧 Zotero：本地读取＋Web API 写入

1. 登录 [Zotero API keys 页面](https://www.zotero.org/settings/keys)，为个人库创建具备所需 library read/write 权限的 key，记下页面显示的数字 **user ID**。
2. 保留 `ZOTERO_LOCAL=true`，在所选 MCP 客户端的私有环境变量配置中添加 `ZOTERO_API_KEY`（该 key）、`ZOTERO_LIBRARY_ID`（该数字 user ID）、`ZOTERO_LIBRARY_TYPE=user`。Secret 在本机输入，不要放进聊天、README 或 Vault 文件。
3. 重连 MCP，让 agent 检查写入能力。通过 Web API 写入后，等待 Zotero 同步完成，再核对桌面状态。

NAS 密码、Zotero 账号密码、Web API key 和本地写入授权是不同的东西。本地读取不需要 Web API key；Zotero 10 完成本地授权后通常也不需要它来写入。没有写入权限时仍可编译知识，但分类／Inbox 收尾必须保留为 pending。参见[连接模式](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md#connection-modes)。

## 7. 绑定个人文献库和 collections

客户端连接与 Wiki 绑定是两件事。修改**个人副本**里的 [`_system/zotero-collections.md`](../_system/zotero-collections.md)，公开 starter 故意保留为 unconfigured。

建议的根分类：

```text
00 Inbox
10 Topics         研究什么
20 Methods        核心方法怎么做
30 Projects       由你管理
90 Archive        由你管理
```

已有分类能承担这些角色时直接复用。Roots 缺失时，确认最小初始化方案，或在 Zotero 手动创建；不必导入别人整套 taxonomy。例如 `10 Topics/Music & Musical Audio` 与 `20 Methods/Generative Modeling` 是两个独立维度。Topics／Methods 使用稳定、描述性的名称，避免每篇论文一个类别或随意加入年份前缀。

对 agent 说：

```text
请配置本 Vault 的 Zotero 绑定。读取个人库的实际 collection tree，确认稳定账号
user ID 以及 Inbox、Topics、Methods 的 keys。把它们、规则版本／日期、受管理分类的
name/key/parent tree 和简明边界写入 _system/zotero-collections.md，并标记
Projects／Archive 受保护。复用已有 roots；缺失或含义不明确时先提方案再创建。
本次只做设置，不 ingest，不改变已有文章的分类关系。
```

手动设置时，在 [Zotero keys 页面](https://www.zotero.org/settings/keys) 取得账号 user ID，用已连接 MCP 的 collection listing 获取 keys／parents，再填入配置文件对应字段。本地 API 的 `0`、SQLite library number `1`、collection 名称和稳定账号 ID 不是同一个东西。不要猜 key，也不要把本机 PDF 目录写进配置。

普通 ingest 可以添加合适的 Topics／Methods 归属，必要时创建含义明确、可复用的新类别。**Projects 和 Archive 受保护。** 对已有类别重命名、移动、合并、拆分或删除，需要先确认具体方案，再复核所有受影响旧文章。可以明确要求全库发现，但不因此自动授权全库重分类。

## 8. 核验连接

在 Zotero 保留一份已下载的已知 PDF，要求执行**只读**验收：

```text
请核验 Research Wiki v4 配置，不 ingest、不修改 Zotero、不保存笔记。
确认能读取 Vault 协议，并识别当前个人文献库。列出绑定的 collection roots，定位我指定
的一篇论文、parent key 和精确 PDF attachment key。解析本机 PDF，计算 SHA-256，读取
指定物理页的文本和一页图片，检查其批注。区分真实零批注与 API 错误。检查写入能力，
但不要实际写入。逐项报告通过／失败，以及实际测试的客户端和操作系统。
不要暴露 credentials，也不要建立索引。
```

各项应分别验收：

- **客户端：** MCP 已连接且工具可调用；仅保存了配置不算成功。
- **原文：** 实际 PDF 文件可访问，已计算 hash，指定页文本／图片可读；只有 metadata 或 abstract 不算完成 PDF ingest。
- **批注：** 取得真实批注或确认空结果；缺失能力需保留为待处理。
- **绑定：** 稳定库身份和 collection keys 与实时数据一致。
- **写入：** 写入路线可用；首次真实 ingest 再测试增量增删与回读。
- **Wiki 访问：** agent 具备 Vault 本机文件读写能力；只读验收不必创建测试文件。

如果同时使用 Codex 和 Claude Code，在两个客户端分别对同一文献库／PDF 执行这份验收，确认 attachment key 和 SHA-256 一致。一边通过不代表另一边已连接。随后在另一客户端开启新会话，只依靠 adapter 和 Wiki 文件查询已有 Source，不重新 ingest，也不修改文件。每个结果单独记录；文档支持不等于已经完成端到端实测。

首次 Source note 出现后，在**每台桌面设备**从 Obsidian 点击一个页码链接，确认打开正确 PDF 和页码。这项检查验证系统链接处理程序，与 MCP 读取和文件 hash 核验分别进行。

## 9. 第一次 ingest

### Zotero 入口

把**选定的一篇论文**放进已配置的 `00 Inbox`，确认 PDF 在本机可打开，然后说：

```text
请对 Zotero 00 Inbox 中的 <论文标题或 item key> 做 Standard Ingest，PDF 留在 Zotero。
先检索已有知识，再决定更新或创建。记录精确附件身份、SHA-256、论文版本、物理页码链接
和实际阅读范围，只快照编译中实际使用的批注／notes。仅分类 Topics／Methods，保留
Projects／Archive。先添加并核验目标归属，只有编译、批注处理、记账和 lint 成功后，
才移除 Inbox 归属。报告修改文件、分类差异和任何未完成步骤。
```

打开 `wiki/Home.md` 和生成的知识页。有持续价值的论文通常会获得 Source note；精确重复或无新材料的来源不必创建空页面。小试点通过后，日常说“请处理 Zotero Inbox”，即可处理待入库论文。

### Vault 入口：可以完全不使用 Zotero

通过 Obsidian Web Clipper 把网页保存到 `inbox/`，或把 PDF／Markdown／文本放进去，再说：“请对 Vault inbox 的新资料做 Standard Ingest。”Agent 保留 canonical raw、核对 hash、更新已有知识，并在协议条件全部通过后清理投递副本。从 Vault 投递的 PDF 仍支持留在 Vault，不会被静默搬到 Zotero。

### 提问与失败续接

可以问：“根据 Wiki 解释这篇论文的公式 3，并回到引用页核验。”Query 默认只读，根据 raw 路径或精确外部来源引用找到原文并核对 hash。Zotero 不可用时，必须区分已有 compiled coverage 与无法重新核验的细节。

PDF hash 在 Vault 与 Zotero 来源间统一查重。已完成 ingest 的重复文件复用知识；待完成分类或新使用批注仍可处理。未完成 ingest 续接剩余工作，分类变化不触发 PDF 重新 ingest。同一篇论文的第二个 Zotero 条目不会被再次归档：agent 会列出这些重复条目，经你确认后通过 Zotero 回收站合并到原条目。分类成功和 Inbox 移除分别记账，失败重试不必全部重来。

实际使用的批注快照位于 `raw/other/`，包含来源身份、PDF hash、annotation／note keys、定位和内容。Payload hash 不含捕获时间，内容变化时创建新快照。这些快照遵循 Vault raw 的文件同步／备份，**不进入 Git**，也不能恢复丢失的 PDF。见 [`_system/zotero.md`](../_system/zotero.md) 与 [`reference/manifest.md`](../_system/reference/manifest.md)。

## 故障排查

| 现象 | 下一步检查 |
|---|---|
| `codex: command not found` | 改用桌面 GUI／配置文件；GUI 配置不要求另外安装 CLI。 |
| 找不到 `zotero-mcp` | 重开终端，查看 `uv tool dir --bin`，客户端填写真实绝对路径。 |
| 保存了 MCP 但连不上 | 确认 Zotero 运行、允许本地通信、`ZOTERO_LOCAL=true` 全大写；删除空参数行，重连并检查客户端错误。 |
| 搜索成功但 PDF 读取失败 | 在 Zotero 打开／下载精确附件。只有 WebDAV 上的远程文件或 metadata 不等于本机有 PDF。 |
| 缺 `fitz`／PyMuPDF，图片读取失败 | 给**同一 tool 环境**补 `pdf` extra，再重连；也可用已核验的本地 PDF reader，报告实际采用的路线。 |
| 可读但分类失败 | 检查本地授权或 hybrid key 权限、write capabilities；不要标记 Inbox 已完成。 |
| 找不到文章、库错误或 key 不存在 | 核对 active personal library、同步状态和实际 root keys。另一台电脑未同步不是重新 ingest 的理由。 |
| Obsidian 链接打不开或内容不对 | 检查 Zotero 已安装、账号／附件对应、PDF 已下载及 `zotero://` 关联，再核对当前文件 hash。 |
| PDF hash 改变 | 登记新快照并调查差异，不静默替换旧引用；必要时从 Zotero 备份恢复旧文件。 |
| Windows Zotero＋WSL agent 失败 | 确认 MCP 究竟在哪个系统运行、怎样连接 Zotero 和解析附件路径。本指南优先原生 Windows，不假设 localhost／路径跨环境通用。 |
| 同名 server 出现两次 | 每客户端保留一份明确配置，安装前检查同名 plugin 的实际实现。 |
| 设置时不断建议 embeddings | 基础检索使用 index、summary 和定向搜索，不用 semantic indexing 修复连接问题。 |

更多实现相关问题见 [Zotero MCP troubleshooting](https://github.com/54yyyu/zotero-mcp/blob/main/docs/troubleshooting.md)。不要把未脱敏的客户端配置或授权文件贴到公开 issue。
