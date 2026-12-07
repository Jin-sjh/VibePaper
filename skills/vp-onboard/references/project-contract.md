# 项目文件协议

所有接入都作用于用户指定的目标论文项目。目标项目与本套 Skill 的源码仓库是两回事。

本套体系与代码版 VibeRigor（`vr-` Skill、`.viberigor/`）可以在同一个项目里共存：Skill 名、项目内目录、入口文件的受管区块标记都不相同，互不引用。

## 文件布局

路径按这个顺序确定：用户本次指定 → 项目已有的同类位置 → 下表默认值。项目已有等价位置时登记并沿用。目录在有实际内容时才创建，不建空目录。

| 内容 | 默认位置 |
|---|---|
| 产物索引与读取顺序 | `.vp/README.md` |
| 接入清单 | `.vp/manifest.json` |
| 论文流程正文 | `.vp/workflow/paper-flow.md` |
| 项目版 Engine | `.vp/workflow/engine.md` |
| 流程用到的模板 | `.vp/workflow/templates/` |
| 执行记录（给人读） | `.vp/state/workflow-state.md` |
| 结构化状态（给脚本和门读） | `.vp/state/*.json`，各文件的格式由产生它的 Skill 定义 |
| 全局规则正文 | `.vp/rules/project.md` |
| 章节或部分规则 | `.vp/rules/scopes/<部分名>.md` |
| 规则专题 | `.vp/rules/topics/<专题名>.md` |
| 模板入库：来源登记、清单 | `.vp/rules/intake/sources.md`、`.vp/rules/intake/checklist.json`、`.vp/rules/intake/checklist.md` |
| 模板入库：来源原件 | `.vp/rules/intake/source/` |
| 跨任务的论文资料 | `.vp/artifacts/project/`，见“论文资料” |
| 单个任务的全部文档 | `.vp/tasks/<任务名>/` |
| 行政节点清单 | `.vp/artifacts/project/delivery-checklist.md`，由模板入库生成 |
| 范围外问题清单 | `.vp/state/issues.json`（脚本读写）与由它生成的 `.vp/issues.md`（人读），第一次记录时由 `vp-issue-capture` 创建 |
| 决策记录（分叉与取舍） | `.vp/artifacts/project/decisions.md` |
| 版本记录与快照 | `.vp/state/versions.json`（脚本读写）与 `.vp/versions/<版本号>/`（文稿和 `.vp/state` 的快照）、`.vp/versions/_safety/`（恢复前自动留的安全快照），由 `vp-version` 创建；不是受管文件 |
| 论文主文件的备份 | `.vp/backup/`（带时间戳，不是受管文件）；载体能力清单另有规定时按它 |
| 技能目录、检查脚本 | 各工具和 Agent 的原生位置 |

写入分工：入口文件、manifest 和执行记录由主执行者统一写；模块只写自己的正文。

## 入口受管区块

在 Agent 的项目入口（如 `AGENTS.md`、`CLAUDE.md`）里维护唯一一对标记，只改标记内的内容，区块外的用户正文原样保留，**也包括代码版的 `viberigor` 区块**。

```md
<!-- vp:begin -->
适用范围：<论文写作任务 | 本项目只写论文>。
开始论文写作前先读执行记录，核对未完成步骤的实际状态，再从那里继续。
- 执行记录：<实际相对路径>
- 论文流程：<实际相对路径>
- 项目规则：<实际相对路径>，并按其中的章节索引和专题索引补读命中的规则
- 其余文件的索引：<实际相对路径>
<!-- vp:end -->
```

生成时填入真实路径，删去未接入的行。相对路径以入口文件所在目录为基准。区块里只写路径，不用任何 Agent 专有的导入语法。

项目类型是“论文加代码”时，两个区块各写各的适用范围：代码任务按 `viberigor` 区块，论文写作任务按 `vp` 区块；不重复也不覆盖对方的指令。再次运行时只更新 `vp` 区块；发现单边标记、重复区块，或两个区块的规则相互矛盾时，列出具体条目和影响，暂停受影响的写入并询问用户。

## 更新前对比

manifest 的 `files` 记录每个受管文件上次写入时的 sha256。哈希按统一成 LF 换行后的内容计算。

哈希和版本号的计算、写入和核对都用 `vp-onboard` 自带的脚本，在项目根执行，不要手工拼命令或手工改 `files` 和 `version`：

```sh
python <vp-onboard 的目录>/scripts/manifest.py verify                 # 核对全部受管文件
python <vp-onboard 的目录>/scripts/manifest.py record <键> [<键>...]   # 写入后登记哈希
python <vp-onboard 的目录>/scripts/manifest.py forget <键>             # 文件不再受管时移除
python <vp-onboard 的目录>/scripts/manifest.py version                 # 比对装着的版本与 manifest 里记的版本
python <vp-onboard 的目录>/scripts/manifest.py stamp                   # 把装着的版本号写进 manifest
```

键是文件相对项目根的路径。入口文件只对受管区块算哈希，键写成 `<入口文件>#vp`，范围是两个标记行之间的内容，不含标记行。

更新任何已有的受管文件前先运行 `verify`，按结果处理：

- `ok`：用户没有改过，直接更新。
- `CHANGED`，或文件存在但 manifest 里没有记录：有本体系之外的修改。停下来向用户展示差异，由用户决定保留自己的修改、接受新版本，还是手工合并。
- `MISSING`：文件已被删除。告诉用户，询问是重新生成还是用 `forget` 移除。

每次写入受管文件后立即用 `record` 登记。

## manifest

`.vp/manifest.json` 记录下面这些信息，初始内容见 [manifest 模板](../assets/manifest-template.json)：

- `targets`：本项目接入的 Agent，每项写成 `{"agent": "claude-code", "entry": "CLAUDE.md"}`。
- `projectType`：`paper` 或 `both`（论文加代码）。
- `paper`：`start`（`scratch` 或 `existing`）、`medium`（`word` 或 `latex`）、`form`（第一版只有 `thesis`，期刊和会议是配置位）、`mainFile`（论文主文件路径，已有内容或 Word 项目填写）。
- `env`：接入时 `detect_env.py --json` 的结果摘要，写成 `{"<工具>": "found" 或 "missing"}`，如 `{"python": "found", "pandoc": "missing"}`，用于知道哪些门处于降级状态。
- `paths`：文件布局表各项的实际路径，未接入或还没有实际内容的填 `null`（`tasks` 在第一个任务建立时才填，`index` 等在文件写出后才算数）。`index`、`state`、`workflow`、`engine`、`rules` 填文件，其余填目录。
- `files`：受管文件的键到哈希的映射，只由脚本写。受管文件是本体系生成的索引、流程正文、项目版 Engine、模板、全局规则正文、章节规则、专题、模板入库产物（`checklist.json`、`checklist.md`、`sources.md`），以及入口文件的受管区块。执行记录、结构化状态、论文资料、范围外问题清单和各任务目录里的文档不算受管文件。
- `version`：受管文件是照哪一版 Skill 生成的，只由脚本的 `stamp` 写。

更新时保留已有字段。

## 执行记录与结构化状态

执行记录是中断后恢复的依据，由 `vp-onboard` 按 [执行记录模板](../assets/workflow-state-template.md) 建立，之后由主执行者维护。它有当前摘要、步骤表、事件历史三部分，格式和步骤 ID 规则沿用代码版：一步等于流程里的一个阶段，写成 `S<执行段>-<阶段号>`（接入、升级这类没有七阶段的执行段，一步对应入口 Skill 的一个编号小节，如 `S1-1` 到 `S1-5`）；阶段开始前标“进行中”，结束后立即写结果，证据满足门才标“已完成”；恢复时先核对“进行中”步骤的真实结果再继续。

需要脚本读取的状态（论断与证据、引用核验状态、AI 使用记录、各任务和各阶段的状态、门的检查结果）写成 `.vp/state/` 下的 JSON，人读的产物写成 Markdown；脚本只读 JSON，不解析自由文本。

## 链接写法

生成的 Markdown 文件里，方括号加圆括号形式的链接用相对于该文件所在目录的路径；写在反引号里的路径用相对项目根的路径。

## 提交

论文项目是文件夹时不要求 Git。项目是 Git 仓库时，本地提交是流程的一部分，按论文流程里的“提交约定”进行；项目不是 Git 仓库时，备份靠带时间戳的副本。升级全程不提交。推送、分享、投稿、提交给学校或导师的每一步都要用户当次明确同意。

## 文档语言

格式里的关键字和模板自带的标题保持原文，其余正文跟随用户使用的语言。

## 论文资料

跨任务共享的资料放 `.vp/artifacts/project/`，任务文档引用它们：

| 资料 | 位置 | 产生它的阶段 |
|---|---|---|
| 立项定位 | `brief.md` | 前置：立项定位 |
| 文献与空白 | `literature.md` | 前置：文献与空白 |
| 论断清单 | `claims.md`（人读）与 `.vp/state/claims.json`（脚本读） | 前置，并在任务里更新 |
| 研究设计 | `plan.md` | 前置：研究设计 |
| 内容盘点、现状诊断、基线 | `inventory.md`、`diagnosis.md`、`baseline.md` | 前置（已有内容起点） |
| 行政节点清单 | `delivery-checklist.md` | 模板入库 |
| 决策记录 | `decisions.md` | 分叉与取舍 |

## 任务产物

一个 L2 及以上任务的全部文档放在同一个任务目录 `.vp/tasks/<任务名>/`：

| 文件 | 内容 | 写入阶段 |
|---|---|---|
| `proposal.md` | 要证明的论断或要回应的意见、等级、预期证据、目标章节、验收条件 | 1 |
| `design.md` | 论证结构与章节落点、分叉与取舍结论 | 2 |
| `tasks.md` | 任务清单，唯一的计划和任务状态 | 3 |
| `verification.md` | 证据记录、论断核验、裁定、一致性与引用检查、交付状态 | 3–6 |
| `knowledge.md` | 本任务沉淀的经验 | 7 |

修订任务另有 `source/`（原始意见）和响应文档。目录结构与文件格式的细则由 `vp-propose` 定义（见其 `references/task-record.md`）；另有 `task.json`（各阶段的用户确认，脚本读写）、`triage.json`（修订任务）、`verdicts.json`（阶段 5）。任务结束时整个目录移到 `.vp/tasks/archive/YYYY-MM-DD-<任务名>/`。

## 使用 Skill

- 使用 Skill 时把本任务目录和要写的具体文件路径交给它。
- 用完后核对改动文件的清单；出现计划外的文件时停下询问用户。
- 论文主文件（尤其是 Word）只在备份之后改，备份方式见所选载体的能力清单。

## 验收

接入、更新或升级完成前逐项核对：

- 受管区块唯一，区块外内容（含代码版的 `viberigor` 区块）未变。
- 入口、流程、规则、索引里的每个引用都指向真实存在的文件。
- manifest 的每个路径与实际文件一致，`files` 里每个受管文件的哈希与磁盘上的内容一致。
- 完整接入和升级之后，`manifest.py version` 的 `step` 是 `none`。
- 环境检测结果已写进执行记录，每个处于降级状态的门用户都已知情。
- 汇报时把“文件已写入”和“已在目标 Agent 里确认加载”分开说；后者未实测就写“待验证”。
