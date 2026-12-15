[English](README.md) | **简体中文**

<h1 align="center">
  <img src="assets/knowledge-wiki-logo.png" alt="Research Wiki logo" width="72" align="absmiddle">
  Research Wiki
</h1>

<p align="center"><strong>把论文、学生进展、项目申请和学术报告，都和原始证据连在一起。</strong></p>

Research Wiki 把论文、文章和研究讨论整理成一个持续生长、处处有出处的知识库，全部是普通 Markdown。Codex、Claude Code 这类 agent 负责更新已有认识、连接相关发现、保留分歧，并引用原始证据，而不是每来一个文件就再写一篇摘要。

本仓库是空的 starter：只有协议、工具、模板和占位页，没有论文、学生、项目或报告。安装与 Zotero 配置见 [docs/setup.zh-CN.md](docs/setup.zh-CN.md)。

## 它能做什么

一个 Obsidian Vault 放四类工作，可以单独用，也可以一起用。

| 专区 | 目录 | 得到什么 |
|---|---|---|
| 文献 | `wiki/`、`raw/`，可选 Zotero | 随论文增加而生长的 Source、Concept、Entity、Question、Synthesis 页面，每条结论都能追到原文的具体页 |
| 学生 | `students/` | 每位学生一份档案，按日期归档的组会（含原始报告和幻灯片）、会前准备、反馈草稿、荐读 |
| 项目 | `projects/` | 每个项目一份研究叙述的 Markdown 母本，每次申请一个文件夹，Office 版本稿只增不改 |
| 报告 | `presentations/` | 每场报告一个文件夹：邀请、幻灯片版本、素材复用记录、后续跟进 |

一个 Markdown 编辑器加一个能读写文件的 agent 就够用。Zotero 和 Obsidian 插件都是可选的。

## 快速开始

1. 用编辑器和 agent 打开 Vault 根目录，说：“读 AGENTS.md，告诉我你在这里能做什么。”
2. **论文**：把 PDF 放进 `inbox/`（接好 Zotero 后也可以放进 Zotero 的 `00 Inbox`），说“Ingest 新论文”。默认是 Standard 深度。
3. **学生**：说“添加 <姓名>，<年份> 入学，研究 <方向>。”把周报和幻灯片放进 `students/<年份_姓名>/Inbox/`，然后说“把这些材料归档到 <姓名> <日期> 的组会。”下次组会前说“帮我准备 <姓名> 的下次组会。”
4. **申请**：说“在项目 <YYYY_简称> 下开始申请 <YYYY_事项>”，并把官方空白表格放进项目的 `Inbox/`。打开 `projects/项目申请.md` 看进行中的申请和截止日期。
5. **报告**：说“准备 <日期> 在 <会议> 的报告”，并把邀请函和要参考的旧报告、论文放进 `presentations/Inbox/`；第一版做出后，它们会归档到这次报告的 `资料/`。打开 `presentations/报告.md` 看即将到来的报告。

## 日常怎么说

把尖括号换成实际内容。只读请求可以离线用现有 Vault 完成。

| 任务 | 对 agent 说 |
|---|---|
| 问文献 | “根据 Wiki 解释 <问题>，给出页面、定位和不确定之处。” |
| Ingest | “处理 inbox 里的材料，先查重，告诉我改了什么。” |
| 读得更深 | “Deep ingest <论文>，告诉我哪些推迟了。” / “Exhaustive ingest <论文>。” |
| 看一个细节 | “解释 <论文> 第 <n> 页的图 <n>。” |
| 保存结论 | “把这次讨论里有证据支持的结论存进 Wiki。” |
| Zotero | “处理 Zotero 00 Inbox。” / “检查 Zotero 重复条目，合并前先给我看。” |
| 归档学生材料 | “把 <姓名> Inbox 里的材料归档到 <日期> 的组会。” |
| 会前准备或进展 | “帮我准备 <姓名> 的下次组会。” / “截至 <日期>，<姓名> 进展到哪了？” |
| 反馈草稿 | “起草一份 <日期> 组会后可以转给 <姓名> 的反馈。” |
| 荐读 | “哪些论文能帮 <姓名> 解决 <问题>？” / “哪些学生用得上 <论文>？” |
| 讨论想法 | “从 <结果> 出发，比较几种解释，以及能区分它们的最小实验。” |
| 保存研究问题 | “把这个研究问题连同反对意见和最小验证实验存下来。” |
| 申请新版本 | “做 <文件> 的下一版：只改 <部分>，改成……” |
| 表格字段 | “这张表上的项目执行期是从哪来的？” |
| 你自己改的 Office | “我改了 <文件>，放在项目 Inbox 里了，登记为下一版。” |
| 幻灯片 | “以 <以前的报告或模板> 为底做第 1 版幻灯片。” |
| 体检 | “跑一遍 lint，报告错误、警告和没能核实的内容。” |

## 东西放在哪

```text
Research_Wiki/
├── AGENTS.md             每个 agent 第一个读的文件（CLAUDE.md 只引用它）
├── wiki/                 编译后的知识：Home.md、sources/、concepts/、entities/、questions/、syntheses/
├── raw/                  Vault 自有的原件（papers、web、other、assets）；走文件备份，不进 Git
├── inbox/                新材料的投递区
├── students/             私有：档案、Materials/<分类>、Meetings、Notes、Inbox
├── projects/             私有：项目主页、母本/、applications/ 及 Office 版本稿
├── presentations/        私有：每场报告一个文件夹，Library/ 放幻灯片规范和模板
└── _system/              协议和记账
    ├── knowledge.md · zotero.md · students.md · projects.md · presentations.md · contracts.md
    ├── cards/            每类任务一张卡：步骤和要读的文件
    ├── reference/        很少用的流程，以及 v3 旧节号对照表
    ├── templates/        页面和记录模板
    ├── lookup.py · lint.py · build.py   读取、检查和构建
    ├── owner.md          可选、私有：你的长期偏好（回复方式、Git 习惯、外部文件夹）
    ├── DECISIONS.md · STATE.md · log.md
    └── index.md · manifest.json · zotero-collections.md
```

通过 Zotero 导入的 PDF 留在 Zotero 里；Wiki 只记录它的身份、哈希、页码链接和阅读覆盖范围，不存第二份。笔记里用到的批注以小快照形式存在 `raw/other/`。

## agent 怎么工作

- agent 先读 `AGENTS.md` 和私有的 `_system/owner.md`（如有），再读所有相关任务卡及卡上指定的章节。任务范围扩大时先补读规则，匹配不确定时展开完整文件。
- **提问只读不写。** 有价值的回答末尾会附一句“建议保存”，你同意之前什么都不写。“Research Mode”允许 agent 在一次会话里自动保存稳定结论，结束时汇报。
- **三种阅读深度。** Standard（默认）产出可用于研究的笔记；Deep 顺着核心论证读到每个支撑它的公式、图表和附录；Exhaustive 覆盖全部重要内容。Deep 和 Exhaustive 要你明确提出。
- **先更新，再新建。** 新证据写进页面里对应的那一节，页面讲的是当前认识，而不是一串追加记录。
- **先问再动**：改动超过十页、合并、改名或删除、重大科学分歧、改协议，都会先征求你同意。唯一的自动删除是：原件已登记、核验并提交后，清掉 Inbox 里的那份副本。
- agent 用 `python3 -B _system/lint.py --strict` 检查链接、元数据、哈希和私有区。构建工具更新索引、私有看板、带标记的学生表格和 STATE 计数。

## Zotero

Zotero 是可选的，只用 Vault 也能完整工作。接入后，agent 读取绑定的 `00 Inbox`，把论文归入你的 Topics 和 Methods 分类，保留 Projects 和 Archive 不动。逐项核对所选附件、编译、批注和分类回读，全部满足条件并通过 lint 后才从 Inbox 移除并回读。重复条目只按你批准的清单合并。你的文库配置在 `_system/zotero-collections.md`。安装和客户端配置（Zotero MCP、Codex、Claude、故障排查）见[安装指南](docs/setup.zh-CN.md)。

## 学生、项目和报告

- 学生目录链接到最近一次组会和各篇论文。归档保留带日期的原件。只读准备尊重你排除的材料。反馈会区分学生自述、你的原话和归纳，发给学生什么由你决定。
- **项目。** Office 文件就是最终交付物。第 1 版复制官方空白表；之后每一版复制上一版，只改你点名的内容，版式得以保留。每份草稿的哈希和改动都有记录，交付前会对比渲染后的页面。你自己改过的文件从项目 Inbox 回来；母本只在你确认后才改。签字和提交由你完成。
- **报告。** 第 1 版复制你指定的幻灯片或模板，没指定就用上次用的模板。幻灯片遵循 `presentations/Library/PPT制作规范.md`。未发表的学生结果或项目内容，要你逐条同意后才上幻灯片。讲完后，跟进事项和一行成果记录会替你准备好。

项目材料从项目 Inbox 或你指定的路径接收。私有偏好文件里指定的专业履历参考目录只读。

每篇新论文在原登记学生的目录下使用一个 `Materials/论文/<key>/` 文件夹，存放稿件、评审和回复。长期档案放在 `Notes/<key>.md`。选用 `RoomStudy` 这样的固定短名，论文改题时把旧名保留为别名。换人接手时让新负责人链接到同一份档案，保留各版原件与导师原话。以前平铺存放的论文仍可使用。

`projects/项目申请.md` 和 `presentations/报告.md` 的 Version status 表按文件区分最新稿、你确认的版本和实际提交或交付的版本。证据不足时显示未知。报告已经就绪，是否讲完仍要看交付记录。每次复用授权仅覆盖指定材料、听众和用途。

## 用 v4.4.0 查找证据

可以直接提问，例如 `python3 -B _system/lookup.py search --question "如何测量房间混响时间？"`。结果不全时加上 `--expand` 再查，打开原段落核对。对有权访问的学生档案，可用 `python3 -B _system/lookup.py records --area students RoomStudy --links --all` 核对原归档人和当前跟进人。写入后从同一入口查回，参见[日常检查和恢复](_system/reference/checks.md)。

在 Vault 根目录执行以下只读命令，把示例换成自己的检索词。新建的空模板里还没有论文。

```sh
python3 -B _system/lookup.py rules query --find "room acoustics" 房间声学
python3 -B _system/lookup.py search "room acoustics" --all
python3 -B _system/lookup.py body "room acoustics" --all
python3 -B _system/lookup.py read wiki/Home.md --outline
python3 -B _system/lookup.py rules student-prep:paper --find RoomStudy
```

检索覆盖完整索引，默认返回前十个候选。可用别名和双语关键词补查。通过 `read PATH.md --heading NAME` 或 `--line 20-40` 展开上下文。追加 `--next PATH.md` 及对应参数可一并读取另一页，每份私有记录都要单独指定匹配的 `--area`。用 `--all` 读取完整内容。工具也能查登记和日志。精确数字仍须核对已登记的原件。没有工具时可直接按 Markdown 规则工作。

已有 Vault 升级前请先读[迁移与恢复指南](_system/reference/restore.md)和[更新记录](CHANGELOG.md)。

## 在 Obsidian 里浏览

从 `wiki/Home.md` 开始；用搜索、反向链接和关系图。如果看不到页面属性，把 **设置 → 编辑器 → 文档属性** 设为 **显示**。关系图稀疏是正常的，不会为了好看去凑链接。`_system/index.md` 是给 agent 用的目录，不是证据。

## 同步、备份和 Git

- 同一时间只能有一个写入者：不要让两个 agent、两台电脑，或 Obsidian 加脚本同时编辑。切换前等文件同步完成。
- Git 只在一台提交机上保存文本历史，`.git/` 从不同步。原件（`raw/`、学生材料、Office 版本稿）留在 Vault 和带版本的文件备份里，不进 Git。哈希能核验它们，但不能恢复它们。
- 重要写入后看看：`git status --short`、`git diff`、`git log --oneline`。agent 只在本地提交，你说了才 push。
- 恢复步骤见 `_system/reference/restore.md`。

## 隐私与分享

空模板排除了个人状态、记录和原件。在用的 Vault 可能包含受版权保护的 PDF、学生记录、未发表项目和个人笔记，请保持私有。私有 Wiki 页可以注明来源并引用已登记的学生原件，不得链接到项目或报告区。公开导出和外部检索都须排除这三个私有区及引用其中私有内容的材料。如要分享修改后的模板，先检查差异，再导出干净副本。

## 常见问题

**为什么一篇论文没有单独成页？** 如果它只是加强了已有的 Concept，更新那一页更有用。`no_material` 表示原件已登记，但没有值得编译的新内容。

**inbox 里的文件要我自己删吗？** 不用。原件以相同哈希登记、lint 通过、提交成功后，agent 会清掉 Inbox 副本；条件不满足就保留，并说明原因。

**页面用什么语言写？** 跟你提问的语言走：只要有中文就写中文，否则写英文。技术术语保留原文。

**需要 embedding 或向量数据库吗？** 不需要。索引、摘要、别名和搜索就够用，除非检索评测显示不够。

**以前的“WORKFLOW section 19”这类引用怎么查？** 协议 v4 已替换那两个文件；`_system/reference/v3-section-map.md` 列出了每个旧章节的新位置。

## 协议文件

- [AGENTS.md](AGENTS.md)：每类任务读什么、底线规则、需要先问的边界。
- [专区规则](_system/)：`knowledge.md`、`zotero.md`、`students.md`、`projects.md`、`presentations.md`，以及它们共用的 `contracts.md`。
- [任务卡](_system/cards/)和[附录](_system/reference/)。
- [决策](_system/DECISIONS.md)、[当前状态](_system/STATE.md)、[更新记录](CHANGELOG.md)。
- 一次性的学生 wiki 迁移脚本已归档在 `_system/migrations/archive/`。
