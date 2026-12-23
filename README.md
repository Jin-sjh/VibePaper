<div align="center">

# VibeRigor-Paper

**让 AI 助手按阶段、带证据、经你确认地帮你把论文写完**

[![check](https://github.com/Jin-sjh/VibePaper/actions/workflows/check.yml/badge.svg)](https://github.com/Jin-sjh/VibePaper/actions/workflows/check.yml)
[![license](https://img.shields.io/github/license/Jin-sjh/VibePaper)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Jin-sjh/VibePaper?label=version)](skills/vp-onboard/references/upgrade-notes.md)

[核心亮点](#核心亮点) · [流程总览](#流程总览) · [快速开始](#快速开始) · [使用指南](#使用指南) · [学校规则与三层落位](#学校规则与三层落位) · [Skill 一览](#skill-一览) · [工作原理](#工作原理) · [项目状态](#项目状态)

</div>

VibeRigor-Paper 是一组 Agent Skill（前缀 `vp-`），装进你的论文项目后，Agent 会按固定流程推进：先定研究问题和论断，再写、改、核验，**每一步停下等你确认**。它不替你写结论，也不替你确认任何事。第一个目标是**硕士学位论文，Word 优先**；LaTeX 支持只读检查和安全编译。

体系用到的 Skill 全部在本仓库的 `skills/` 下，一条命令装进项目，脚本只用 Python 标准库。仓库名和前缀是占位名，设计文档见 [docs/paper-edition-design.md](docs/paper-edition-design.md)。

## 核心亮点

### 1. AI 给的参考文献是编的

每条引用入库都要先查到真实来源（Crossref、DataCite、arXiv 等），查不到的不能用。实在查不到的，只能由你拿出证据文件人工确认，并留下记录。没有通过的引用，过不了最终完整性门。

### 2. 写到后面前后对不上

每个贡献点是一条有证据的**论断**：写明允许的措辞和禁用的更强措辞，证据按强度分级，仅有摘要的来源不能支撑论断。摘要和结论只能引用你确认过的正式论断。全文一致性检查编号、交叉引用、术语、数字和缩写。

### 3. 导师和盲审的意见，改完就乱

意见原文存档，逐条编号并分诊为接受、澄清或反驳，不会为迎合意见而默认全盘接受。改完生成逐条回应文档：处理、位置、改前改后，另附给导师或委员会的一页说明。

### 4. 想退回上一版，却找不到了

借软件发版的做法：每次修改只是当前版本下的一条 change，改动大了或你要求时才推一个版本。恢复时文稿和论断、引用状态一起退回，退回前先列出会丢掉什么，恢复前自动留安全快照。详见 [版本管理](#版本管理)。

### 5. 学校的格式和流程要求多、还总变

把学校规范、模板和通知逐条提取成带出处的规则清单，再按"违反时由谁发现"分三层落位；开题、中检、查重、预答辩、送审、答辩、归档各有检查点。有新通知时更新清单即可。详见 [学校规则与三层落位](#学校规则与三层落位)。

### 6. 已经写了一半，不知道缺什么

已有内容的论文先备份，再盘点章节、数据、图表和引用，逐条对照论断与证据，从现有正文反推大纲，最后给出按优先级排好的缺口清单，并固定一个基线供之后对比。

### 7. 学校要求披露 AI 使用，事后补不出来

每次 AI 改动文本都记下范围和类型；最后据此生成披露声明草稿，由你审阅修改后才算数。学校对 AI 使用有更严规定时，按提取出的规则执行。

## 流程总览

先看总图，再看四个分图。每个部分有固定的编号和颜色，总图和分图用的是同一套：

- 🟦 **① 从零开始**：接入后从研究问题起步，定贡献点和证据计划。
- 🟩 **② 已有内容**：接入后先备份，摸清已写的内容，再固定基线。
- 🟨 **③ 任务流程**：每个贡献点、每次改稿都走一遍，按改动大小分级。
- 🟪 **④ 收尾阶段**：全部任务完成后组装、终检、披露、提交。

```mermaid
flowchart TD
    A[安装 Skill] --> B1
    subgraph ON[vp-onboard 接入]
        direction LR
        B1[检测环境、核对 Skill] --> B2[配置论文流程] --> B3[学校模板入库，生成规则] --> B4[写项目入口]
    end
    B4 --> C{论文起点}
    C -->|从零开始| P1[① 从零开始<br/>立项定位 → 文献与空白 → 研究设计]
    C -->|已有内容| P2[② 已有内容<br/>备份 → 盘点 → 诊断 → 基线]
    P1 --> P3[③ 任务流程<br/>每个贡献点、每次改稿一轮]
    P2 --> P3
    B3 -.->|规则贯穿每个任务| P3
    P3 -->|全部任务完成| P4[④ 收尾阶段<br/>组装 → 一致性 → 终检门 → 披露 → 提交]

    classDef common fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef p1 fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef p2 fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef p3 fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef p4 fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#4c1d95
    class A,B1,B2,B3,B4,C common
    class P1 p1
    class P2 p2
    class P3 p3
    class P4 p4
    style ON fill:#f9fafb,stroke:#9ca3af,color:#111827
```

### 🟦 ① 从零开始

```mermaid
flowchart TD
    D1[立项定位 → brief.md<br/>研究问题、范式、学校和导师要求] --> D2[文献与空白 → literature.md<br/>贡献点清单 claims.json]
    D2 --> D3[研究设计 → plan.md<br/>每个贡献点预设用什么证据证明]
    D2 -.->|文献里的每个引用| Q[进入引用核验待办]
    D3 --> D4[每个贡献点各开一个任务，进入 ③]

    classDef p1 fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef p3 fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef note fill:#ffffff,stroke:#2563eb,stroke-dasharray:4 3,color:#1e3a8a
    class D1,D2,D3 p1
    class D4 p3
    class Q note
```

最后一步用黄色，表示从这里开始转入 ③ 的任务流程。预设的证据拿不到时，由你决定缩小、替换还是删掉这个贡献点。

### 🟩 ② 已有内容

```mermaid
flowchart TD
    E0[先备份主文件<br/>此后所有改动都先有备份] --> E1[内容盘点 → inventory.md<br/>章节、数据、图表、引用及状态]
    E1 --> E2[现状诊断 → diagnosis.md]
    subgraph DIAG[诊断：先查完整性，再诊断]
        direction LR
        E2a[引用核验、数字与数据核对] --> E2b[论断与证据对照、反向大纲、缺口清单]
    end
    E2 --> DIAG
    DIAG --> E3[基线固定 → baseline.md、baseline.json<br/>哈希、标题快照、字数、引用数]
    E3 --> E4[每个保留的贡献点各开一个任务，进入 ③]

    classDef p2 fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef p2strong fill:#16a34a,stroke:#14532d,stroke-width:2px,color:#ffffff
    classDef p3 fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    class E0,E1,E2,E3 p2
    class E2a,E2b p2strong
    class E4 p3
    style DIAG fill:#f0fdf4,stroke:#16a34a,stroke-width:2px,stroke-dasharray:6 4,color:#14532d
```

诊断只描述现状，不改论文；完整性检查没过的先记入问题清单，并在诊断里标出受影响的论断。

### 🟨 ③ 任务流程

```mermaid
flowchart TD
    I1[贡献点：要证明的论断] --> G
    I2[导师、盲审、答辩、审稿意见<br/>原文存档，逐条编号分诊] --> G
    I3[小问题：错字、润色、单条引用] --> G
    G{定级 L0–L4}
    G -->|L0、L1| F[小问题流程<br/>分类 → 最小验证 → 查波及范围 → 留记录]
    G -->|L4| ADV[先经导师确认]
    ADV --> S1
    G -->|L2、L3| S1
    subgraph SEVEN[七阶段：每个阶段结束等你确认]
        direction TB
        S1[1 需求与分级<br/>proposal.md] --> S2[2 方案<br/>design.md] --> S3[3 证据与任务<br/>claims.json、tasks.md]
        S3 --> S4[4 执行与撰写<br/>新引用先核验、AI 改动记录]
        S4 --> S5[5 内审与回归<br/>新鲜上下文核验论断、裁定、一致性检查]
        S5 --> S6[6 交付<br/>论断转正式；修订任务出响应文档]
        S6 --> S7[7 沉淀与归档<br/>knowledge.md]
    end
    X1[分叉与取舍：多种写法时先定判据再比较] -.-> S2
    X2[范围外问题记入 issues.md，不顺手改] -.-> S6
    S7 -.->|改动较大或你要求| V[推一个版本]

    classDef p3 fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef p3strong fill:#d97706,stroke:#78350f,stroke-width:2px,color:#ffffff
    classDef note fill:#ffffff,stroke:#d97706,stroke-dasharray:4 3,color:#78350f
    class I1,I2,I3,F,ADV,S1,S2,S3,S4,S5,S6,S7 p3
    class G p3strong
    class X1,X2,V note
    style SEVEN fill:#fffbeb,stroke:#d97706,stroke-width:2px,stroke-dasharray:6 4,color:#78350f
```

做完一个任务回到入口接下一个，全部完成后进入 ④。小问题流程里发现改动触及论断或证据时，升级为修订任务。

### 🟪 ④ 收尾阶段

```mermaid
flowchart TD
    Z1[组装绪论、综述、摘要、结论<br/>只引用正式论断] --> Z2[全文一致性<br/>编号、交叉引用、术语、数字]
    Z2 --> Z3[查重：你自己提交学校系统<br/>报告回来后按判断类问题处理]
    Z3 --> Z4{最终完整性门<br/>assemble.py gate}
    Z4 -->|任一项不通过| Z0[回 ③ 开任务修]
    Z4 -->|全部通过| Z5[披露声明：据 AI 记录起草，你确认]
    Z5 --> Z6[提交、送审、答辩<br/>每一步都要你当次明确同意]

    classDef p4 fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#4c1d95
    classDef p4strong fill:#7c3aed,stroke:#4c1d95,stroke-width:2px,color:#ffffff
    classDef p3 fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    class Z1,Z2,Z3,Z5,Z6 p4
    class Z4 p4strong
    class Z0 p3
```

最终完整性门一条命令跑完所有检查：论断记录合法、没有停在假设或候选的论断、所有任务已归档、引用核验通过、AI 记录完整、范围外问题都有决定、行政节点完成或受阻有原因、分叉都已结案、版本恢复留下的核验标记已清除，以及五项人工记录（一致性、格式、数字、查重、规则）。任何一项不通过就不放行。

## 快速开始

VibeRigor-Paper 是一组 Agent Skill。接入时调用一次入口；接入之后日常写作不需要手动调用它们，由项目入口文件里的受管区块驱动流程。

### 前置条件

- **Python 3.10 及以上**：所有脚本只用标准库，不需要 `pip install`。
- **Node.js 22 或更高**：运行 Skills CLI 安装 Skill。
- **Git**：备份和版本记录用；没有的话备份只靠带时间戳的副本。
- 可选：网络（引用核验）、pandoc（读 Word 和 LaTeX 的文本镜像）、LaTeX 编译器、Windows 上的 Word（样式与编号审计）。缺了不影响接入，对应的检查降级为人工核验清单，接入时会逐项告诉你缺什么。

### 1. 安装 Skill

在**你的论文项目根目录**安装本仓库的全部 Skill。本流程主要按 Claude Code 设计和使用：

```sh
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent claude-code --copy -y
```

用 Codex 的话把 `claude-code` 换成 `codex`：Skill 能装，入口文件写 `AGENTS.md`，但 Codex 这条路径还没有实测过。命令会把所有 `vp-` Skill 复制到项目的技能目录（Claude Code 是 `.claude/skills/`，Codex 是 `.agents/skills/`），并在项目根生成 `skills-lock.json`。第一次用 Skills CLI 时可以先运行 `npx --yes skills add --help` 确认参数。

其他 Agent 的安装指令，以及全部 `--agent` 取值与安装目录的对照表，见[各 Agent 的安装指令](docs/install-commands.md)。

项目同时用了代码版 VibeRigor（`vr-` 前缀）时，两套 Skill 可以并存，入口文件里的受管区块互不干扰。

### 2. 接入项目

在论文项目里打开 Agent，提出：

> 用 vp-onboard 为这个项目完整接入论文工程体系。

Agent 会一次问你一个问题：项目路径和你用的 Agent；只写论文还是论文加代码；**论文起点**（从零开始，还是已经写了一部分）；**载体**（Word 还是 LaTeX，已有内容的话指出论文主文件）；交付形态（目前只支持学位论文）。

然后它检查环境、核对 Skill 是否装全、生成流程文件，并请你提供**学校的论文模板和格式规范**（撰写规范、模板文件、开题、中检、查重、送审、答辩的通知，导师的要求）。没有材料也可以先接入，之后补：它会先以国标为默认基线，并标注为"未经学校确认"。

接入完成后 Agent 停下，不会开始写论文。项目里多出这些东西：

| 位置 | 是什么 |
|---|---|
| `CLAUDE.md` 或 `AGENTS.md` 里的 `vp:begin` 区块 | 项目入口：之后每次对话 Agent 都靠它找到流程 |
| `.vp/workflow/` | 论文流程正文、项目版能力表、模板 |
| `.vp/rules/` | 从学校模板提炼出的规则和检查清单 |
| `.vp/manifest.json`、`.vp/state/workflow-state.md` | 接入记录和执行记录；会话中断后新会话靠它接着做 |
| `.vp/state/`、`.vp/artifacts/project/` | 论断、引用、AI 记录等结构化状态，和各阶段的论文资料 |

## 使用指南

### 前置阶段（每篇论文一次）

接入后先做一次性的前置阶段，每一步产出文档、等你确认才进下一步：

| | 从零开始 | 已有内容 |
|---|---|---|
| 0 | | 先备份主文件 |
| 1 | 立项定位 → `brief.md`（`vp-scope`） | 内容盘点 → `inventory.md`（`vp-inventory`） |
| 2 | 文献与空白 → `literature.md`、贡献点清单（`vp-literature`、`vp-claims`） | 现状诊断 → `diagnosis.md` |
| 3 | 研究设计 → `plan.md`（`vp-study-design`） | 基线固定 → `baseline.md` |

向 Agent 提出"开始前置阶段"即可。之后每个贡献点各开一个任务。

### 日常写作（每个任务）

像平时一样向 Agent 提需求，它会自己选对应的流程：

- "给第 3 章补一个对照实验" → 贡献点任务。
- "导师提了 5 条意见，帮我处理" → 修订任务，最后写逐条回应文档。把意见原文（邮件、批注文件、盲审意见）的位置给它。
- "把 3.2 节第二段的错别字改了" → 小问题，直接改并做最小验证。
- "把第 4 章拆成两章" → 结构重组，保证段落只搬不改。
- "这一段有两种写法，帮我比一比" → 分叉与取舍：先定判据，各写一版，逐项比较，推荐并标出它判断不了的部分，由你决定。
- 干活时发现不属于当前任务的问题 → 先记进 `.vp/issues.md`，不顺手改，交付时由你逐条决定处理。

每个任务先定级，等级决定走多少流程：

| 级别 | 典型情况 | 怎么走 |
|---|---|---|
| L0 | 错字、标点、编号 | 小问题：直接改，做最小验证 |
| L1 | 局部润色、单条引用修正，不改论断 | 小问题（`vp-fix`） |
| L2 | 改写一段或一节的论证、补少量证据 | 七阶段，可精简 |
| L3 | 新增或重做一个贡献点、调整章节结构 | 七阶段完整版；章节调整走结构重组 |
| L4 | 改研究问题、核心论断、范围、方法路线，或改动已提交盲审的版本 | 七阶段完整版，**先经导师确认** |

触及论断或证据的改动至少是 L2，拿不准就往高一级定。L2 及以上依次走七个阶段，每个阶段结束输出"产物、验证、未解决、下一阶段"小结，**你确认才进入下一阶段**；需求有歧义、方案与事实矛盾、要改研究问题、验证反复失败时，Agent 会中途停下问你。

| 阶段 | 产物 |
|---|---|
| 1 需求与分级 | `proposal.md`；修订任务另有逐条分诊 |
| 2 方案 | `design.md` |
| 3 证据与任务 | 证据记录与论断候选（`claims.json`）、`tasks.md` |
| 4 执行与撰写 | 改后的章节、`verification.md` 里的证据记录 |
| 5 内审与回归 | 论断核验、裁定、一致性与引用检查，补全 `verification.md` |
| 6 交付 | 论断同步为正式论断；修订任务的响应文档 |
| 7 沉淀与归档 | `knowledge.md`，任务目录归档 |

推送、分享、提交给导师或学校、投稿，每一步都要你当次明确同意，Agent 不替你做。全部任务完成后向 Agent 提出"开始收尾阶段"，进入 ④。

### 版本管理

论文改稿免不了回到旧版。这里**不是每改一次就存一个版本**：

- 每个归档的任务、每次小问题修复，只是当前版本下的一条 **change**（只记改了什么，不存文件）。
- 改动累积较大，或你主动要求时，才推一个 **version**：把论文主文件和 `.vp/state` 一起存一份快照。版本名由你起，如"导师第一轮意见后""送审版"。
- 做过结构重组、L3 及以上改动累计到 3 个，或提交、送审、答辩之前，Agent 会提醒"要不要推一个版本"。**只提醒，你说推才推。**
- 恢复到旧版：先预览"将丢弃哪些改动"，你确认后才恢复。文稿和论断、引用状态一起退回，恢复前自动留安全快照；该版本之后变动过的论断和引用要重新核验，没核验完终检不放行。
- 不做分支、合并和多人协作，那些交给你自己的 git 或网盘。

可以这样说：「这版改动比较大，帮我推一个版本，叫"导师第一轮意见后"」「对比一下 v1 和现在有哪些论断变了」「退回到 v1」。

### Word 和 LaTeX

- **Word**：Agent **只读**检查你的 docx（大纲、样式、批注、字段、格式核对），**不会往 Word 里写回**。修改由你在 Word 里动手，Agent 告诉你改什么、在哪。每次改之前先备份。
- **LaTeX**：同样只读检查（大纲、标签与引用对账、风险项），另有不开 shell-escape、拒绝项目外包含的安全编译包装；没有编译器时降级为手工清单。

### 更新、升级与恢复

- 只调整某一部分时，提出"用 vp-onboard 仅更新规则"或"仅更新工作流"。更新前 Agent 会核对文件哈希，你手工改过的文件会先问你怎么合并。
- 本仓库出了新版时分两步升级。当前版本号在 [VERSION](skills/vp-onboard/VERSION)，各版的变化在 [升级说明](skills/vp-onboard/references/upgrade-notes.md)。
  1. 先提交项目当前的状态，再在项目根重跑安装命令，把 Skill 换成新版。
  2. 在项目里对 Agent 提出"用 vp-onboard 升级论文工程体系"。Agent 比对版本后清理已删除的 Skill、重新生成流程类文件、登记新版本号，细节见 [升级步骤](skills/vp-onboard/references/upgrade.md)。
- 装进项目的 Skill 不要手改：重装会不提示地覆盖它们。项目特有的调整写到 `.vp/` 下的流程和规则里，那里有哈希保护。
- 日常流程不会联网检查新版，升级的时机由你决定。
- 接入或某个任务中途中断，在新会话里让 Agent 继续即可：它会读 `.vp/state/workflow-state.md`，核对未完成步骤的实际状态后接着做。

## 学校规则与三层落位

学校的格式要求写在 Word 文档和通知里，AI 可能没读到、读错或读漏。接入时 `vp-rule-intake` 向你要这些材料，**逐条提取成带出处的规则清单**，由你确认后才生效，再按"违反时由谁发现"落位，保障强度 L1 > L2 > L3：

| 层 | 放什么 | 怎么生效 | 默认位置 |
|---|---|---|---|
| L1 工具检查 | 脚本能判定、有数值阈值的规则：页边距、字号、行距、编号格式等 | 载体 Skill 的检查脚本执行，没有时降级为人工清单 | 清单里 `method: script` 的条目 |
| L2 章节规则 | 改到某章节才需要的规则：摘要、绪论、参考文献、附录的写法和篇幅 | 改某章节前按章节名匹配索引加载 | `.vp/rules/scopes/<部分名>.md` |
| L3 全局与专题 | 语言与术语、引用格式标准及版本、AI 使用与披露、盲审版处理 | 全局正文常驻；专题命中任务条件时读取 | `.vp/rules/project.md`、`.vp/rules/topics/<专题名>.md` |

几条设计原则：

- **每条规则带出处**：来自学校规范的哪一条、哪份通知，都写明；条目之间有冲突时列给你决定，不自行取舍。
- **没有学校材料时**：以国标（GB/T 7713.1、GB/T 7714）为默认基线，所有条目标注"未经学校确认"，拿到材料后再更新。
- **不得自行补条目**：新增和修改规则都先经你确认。
- **同时生成行政节点清单**：开题、中检、查重、预答辩、送审、答辩、答辩后限期提交、归档，每个节点有检查点和证据要求。
- **有新通知时更新**：对 Agent 提出"用 vp-onboard 仅更新规则"，并给出新材料。

完整写法见 [vp-rule-intake](skills/vp-rule-intake/SKILL.md)。

## Skill 一览

| Skill | 用途 |
|---|---|
| [vp-onboard](skills/vp-onboard/SKILL.md) | 入口：为项目接入、更新或升级论文体系，写项目入口 |
| [vp-workflow-setup](skills/vp-workflow-setup/SKILL.md) | 配置论文流程：前置阶段、七阶段任务流程、收尾阶段 |
| [vp-rule-intake](skills/vp-rule-intake/SKILL.md) | 学校模板入库：提取规则清单，三层落位，生成行政节点清单 |
| [vp-scope](skills/vp-scope/SKILL.md)、[vp-literature](skills/vp-literature/SKILL.md)、[vp-claims](skills/vp-claims/SKILL.md)、[vp-study-design](skills/vp-study-design/SKILL.md)、[vp-inventory](skills/vp-inventory/SKILL.md) | 前置阶段：立项定位、文献与空白、论断与证据记录、研究设计、已有内容的盘点与诊断 |
| [vp-propose](skills/vp-propose/SKILL.md)、[vp-verify](skills/vp-verify/SKILL.md)、[vp-archive](skills/vp-archive/SKILL.md) | 任务流程：提案与建任务、内审与回归、交付与归档 |
| [vp-respond](skills/vp-respond/SKILL.md) | 导师、盲审、答辩委员会、审稿人意见的分诊与回应 |
| [vp-fix](skills/vp-fix/SKILL.md)、[vp-restructure](skills/vp-restructure/SKILL.md)、[vp-issue-capture](skills/vp-issue-capture/SKILL.md)、[vp-alternatives](skills/vp-alternatives/SKILL.md) | 小问题、结构重组、范围外问题记录、分叉与取舍 |
| [vp-citation-check](skills/vp-citation-check/SKILL.md)、[vp-ai-ledger](skills/vp-ai-ledger/SKILL.md) | 引用核验硬门、AI 使用记录与披露声明 |
| [vp-version](skills/vp-version/SKILL.md) | 发版式版本管理：change、版本快照、恢复、对比 |
| [vp-submit](skills/vp-submit/SKILL.md)、[vp-defense](skills/vp-defense/SKILL.md)、[vp-assemble](skills/vp-assemble/SKILL.md) | 行政节点与提交、答辩材料、收尾组装与最终完整性门 |
| [vp-medium-word](skills/vp-medium-word/SKILL.md)、[vp-medium-latex](skills/vp-medium-latex/SKILL.md) | 载体：Word 与 LaTeX 的只读检查、基线、备份 |
| [vp-grilling](skills/vp-grilling/SKILL.md)、[vp-brainstorming](skills/vp-brainstorming/SKILL.md)、[vp-verification-before-completion](skills/vp-verification-before-completion/SKILL.md) | 通用：需求澄清、方案比较、完成前验证。做法借自开源项目，按论文流程自己重写，来源见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

## 工作原理

- **流程**：[从零开始](skills/vp-workflow-setup/references/prelude-scratch.md)或[已有内容](skills/vp-workflow-setup/references/prelude-existing.md)的前置阶段，加共用的[任务流程](skills/vp-workflow-setup/references/task-workflow.md)和[收尾阶段](skills/vp-workflow-setup/references/closing.md)。接入时选一种前置阶段生成到项目的 `.vp/workflow/`。
- **Engine**：[能力对照表](skills/vp-onboard/references/engine.md)把能力映射到具体的 Skill，并规定自动推进、阶段小结和何时停下询问。
- **论断与证据**：`.vp/state/claims.json` 记录研究问题、证据（ID、来源类型、强度）和论断候选（允许措辞、禁用的更强措辞）；通过晋升门并经你确认的才成为正式论断，摘要和结论只能引用它们。
- **引用**：`.vp/state/citations.json` 记录每条引用的核验状态，只有 verified 和带证据文件的 human-confirmed 算通过；撤稿会被标出。
- **计划**：`tasks.md` 是唯一的计划和任务状态，每个任务写明改哪些章节、步骤和验证方式，缺了不能进入执行。
- **核验**：内审交给新鲜上下文的核验者，只看论断和证据，看不到写作时的推理；对每条意见和核验结果给出确认、否定、降级的裁定，不为迎合未核实的意见改正确的内容。
- **门**：每个阶段的门由脚本检查并记录你的确认（`--by user`）。脚本只能挡住明显的疏漏，不能判断证据是否真实、`--by user` 是否真是你说的。
- **经验**：每个任务结束写 `knowledge.md`；项目级经验经你审核后写回规则。
- **文件**：流程、规则、状态和执行记录放在 `.vp/`，详见 [项目文件协议](skills/vp-onboard/references/project-contract.md)。

对 Agent 的要求只有两条：能加载项目里的 Skill，会读项目入口文件。子 agent 等功能有就用，没有时流程照常进行。

## 项目状态

项目处于早期，**真实论文上尚未使用过**。

- **已验证**：Claude Code 的安装命令实测通过（27 个 Skill、90 个文件全部复制）；GitHub Actions 自检通过；195 个自动化测试和自检通过，测试数据全部是合成的。
- **部分验证**：LaTeX 安全编译包装只测了拒绝和降级路径，没有真正编译过；接入流程只在合成项目上走通。
- **尚未验证**：用户自己的 Word 论文端到端；Codex 里的运行；真实会话里逐个加载 Skill；升级路径的完整试跑。

已知没做的：Word 写回（有意不做）、数字核对脚本（终检里是人工记录）。逐项的实测记录和已知限制见 [项目状态](docs/status.md)。

## 参与贡献

改动后运行自检，它也会在每次 PR 时自动运行：

```sh
python tools/check.py
python -m unittest discover -s tests
```

`tools/check.py` 检查 Skill 命名、能力表、上游登记、链接和措辞是否一致。完整测试约需两三分钟。环境检测：`python skills/vp-onboard/scripts/detect_env.py` 会列出缺什么、对应怎样降级。

## 许可证

本仓库以 [MIT](LICENSE) 许可证发布。借鉴和复用的第三方内容的来源与各自的许可证见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)；当前没有原样收录的上游 Skill，历史记录见 [上游映射表](UPSTREAM.md)。仓库骨架从代码版 VibeRigor 的提交 `630b1fb`（main，v0.5.0）切出。
