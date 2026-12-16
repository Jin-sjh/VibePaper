# 升级说明

本文按版本记录升级时要处理的事项，新版本写在最前面。`vp-onboard` 的“升级”范围按本文执行，步骤见 [升级](upgrade.md)。

当前版本号在 `vp-onboard` 目录下的 `VERSION` 文件里，写成 `主.次.修`：

| 变化的一段 | 含义 | 升级时做什么 |
|---|---|---|
| 修订号 | 只改了 Skill 正文的措辞或修了缺口 | 登记新版本号，受管文件不动 |
| 次版本号 | 流程、Engine 或模板的内容变了，或新增了 Skill | 重新生成流程类受管文件 |
| 主版本号 | Skill 有删除或改名，受管文件的路径或入口区块的格式变了 | 先执行迁移事项，再重新生成 |

## 每个版本怎么写

每个版本一节，标题是版本号，固定写下面五项，没有的写“无”：

- **变化**：这一版改了什么，一两句。
- **删除的 Skill**：逐个写目录名。
- **改名的 Skill**：逐个写“旧目录名 → 新目录名”。
- **迁移事项**：受管文件的路径变动、manifest 字段变动、入口区块格式变动等，写成可以逐条执行的步骤。
- **进行中的任务**：升级时有未结束的任务该怎么处理。主版本必须写；写“无”表示只能先把任务做完再升级。

删除和改名只在主版本里做。

## 骨架来源

本仓库的骨架（接入、升级、manifest、执行记录、Engine 的结构）从代码版 VibeRigor 的提交 `630b1fb`（main，v0.5.0）切出。代码版此后的骨架改进需要手工移植，移植时在这里记一行：移植了什么、对应代码版的哪个提交。

## 0.12.2

- **变化**：清理试跑中记下的小问题。`latex_inspect.py audit` 有风险项时退出码为 1（此前恒为 0，只看退出码会漏），`labels`、`cites`、`audit`、`compile` 的退出码含义写进 `vp-medium-latex`；`fixcheck.py invariants` 把 LaTeX 的 `87.3\%` 当作带单位的数字；`restructure.py check-plan` 可以按顺序收多个文件；`assemble.py gate` 不再输出多余的 “PASS INFO”；`manifest.py` 新增 `progress`，核对执行记录里的“待前置阶段”与 `.vp/` 里前置阶段产物是否矛盾；核验包里分清 `cannot-verify`（读不到来源、只能读回数值）与 `partial`/`no`（取到来源但不足以支撑），并去掉让核验者自建 `findings` 的说法；`vp-medium-latex` 的“工作区是否干净”改为只看论文文件。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装全部 Skill 目录。依赖 `audit` 退出码 0 的自写脚本要改。
- **进行中的任务**：无影响。

## 0.12.1

- **变化**：在真实 Word 生成的测试论文上试跑后修了四处。`docx_inspect.py audit` 检查每个 run 的直接格式（此前只看第一个，段落后半被手改会漏报）；新增 `heading_like_body` 标记，找出“3.2 融合检索”这类手打的、没套标题样式的标题（它们不在大纲和目录里）；内置镜像不再把目录行混进正文，并在 `warning` 里说明目录行数和修订被怎样处理；`verify.py sweep` 认得中文 Word 默认的题注标签“图表 1”。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装全部 Skill 目录。
- **进行中的任务**：无影响。

## 0.12.0

- **变化**：新增全文一致性检查，`vp-verify` 的 `verify.py consistency`。报错：摘要、结论的数字在正文找不到同值（认单位换算和千分位）；摘要、结论里出现论断的禁用措辞。只警告：同一名词前数字不同、正文其他位置的禁用措辞、登记为不用的术语写法。配套 `term`（登记术语）和 `waive`（用户逐条豁免）。最终完整性门 `assemble.py gate` 新增 `--text <全文文本镜像>`，不传或检查报错都不通过。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装全部 Skill 目录；`.vp/workflow/paper-flow.md` 里收尾阶段的总门命令加上 `--text`。新状态文件 `.vp/state/consistency.json` 在第一次登记术语或豁免时生成。
- **进行中的任务**：阶段 5 可以多跑一次 `consistency`；已归档的任务不用重做。

## 0.11.0

- **变化**：三项规则澄清。Engine 增加“前置阶段还没做完时”一节（只读和 L0、L1 直接做，L2 及以上先补备份和基线）；“触及论断”界定为改论断的文字、改强度或改证据本身，把抄错的数字改回与已登记证据一致不算；`ledger.py add` 和 `issues.py add` 的 `--task` 改为可选，省略时记为“小问题”。`vp-fix` 补了“既改数字又润色分两步”和“润色前先看禁用措辞”两条。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装全部 Skill 目录；`.vp/workflow/engine.md` 和 `.vp/workflow/paper-flow.md` 重新项目化。
- **进行中的任务**：无影响。

## 0.10.2

- **变化**：修复在一篇带预埋缺陷的 LaTeX 测试论文上试跑发现的问题。`version.py cut` 对 LaTeX 主文件自动存下它引入的章节和 `.bib`（此前只存主文件），`diff` 同时比对这些文件；`citations.py` 比对作者时把 BibTeX 重音写法和 Unicode 变音符都折成普通字母，`reconcile` 认 LaTeX 镜像里的 `[引:键]`，文件里没有任何标记时报错而不是通过；全部脚本输出统一为 UTF-8（中文 Windows 控制台默认 GBK）；`restructure.py headings` 能读标题后同行带 `\label` 的 LaTeX；`claims.py render` 接受字符串形式的 `where_in_paper`。文字：`vp-verification-before-completion` 更正了“`sweep` 查数字和术语”的错误说法并补了两行；`vp-grilling` 增加“只有用户知道的事实”一类并改正示例；`vp-inventory`、`vp-restructure`、`vp-verify`、`vp-citation-check` 补上 LaTeX 载体的对应做法；`vp-brainstorming` 与 `vp-restructure` 的分工写明。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装全部 Skill 目录；受管文件不动。**LaTeX 多文件项目在 0.10.2 之前推的版本只含主文件，恢复不回章节内容：升级后重新 `version.py cut` 一次作为可用的基线。**
- **进行中的任务**：无影响。

## 0.10.1

- **变化**：`vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion` 由原样收录的上游英文版本改为按论文流程自己重写的中文版本，目录名和在 Engine 里的能力不变。`vp-brainstorming` 的冷读检查提示并入正文，删除 `builder-check-prompt.md`；删除 `vp-grilling/agents/openai.yaml`。三份沿用他人结构的参考文件（`vp-rule-intake` 的 `conflict-priority.md`、`vp-claims` 的 `claim-record.md`、`vp-medium-word` 的 `pandoc-loss.md`）改为自己组织和撰写，文件名、字段、取值和脚本行为都不变。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重装 `vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion`、`vp-rule-intake`、`vp-claims`、`vp-medium-word` 的目录（整目录替换，不要留下旧的 `builder-check-prompt.md` 和 `agents/`）；受管文件不动，已有的 `claims.json` 和 `checklist.json` 不用改。
- **进行中的任务**：无影响。

## 0.10.0

- **变化**：新增 `vp-version`（`version.py`：发版式版本管理。归档的任务自动记为当前版本下的一条 change；只在用户确认后才推版本并快照文稿与 `.vp/state`；改动较大时提醒但不自动推；恢复时文稿和状态一起退回、列出将丢弃的改动、先留安全快照，并把与该版本不同的论断和引用标为待重新核验，未清除前 `gate` 不通过）。新增状态文件 `.vp/state/versions.json` 和目录 `.vp/versions/`。`archive.py` 在归档后自动记一条 change；`vp-assemble` 的最终门增加“版本恢复标记已清除”一行。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认 `vp-version` 已装；`.vp/workflow/engine.md` 重新项目化；已有项目在当前稿子满意时用 `version.py cut` 推第一个版本作为基线；升级前已归档的任务不会自动补记 change，需要时用 `version.py change add` 手工补。
- **进行中的任务**：无影响；这些任务归档时才会记 change。

## 0.9.0

- **变化**：第 9 批：新增 `vp-medium-latex`（`latex_inspect.py`：只读的大纲、标签与引用对账、风险项、文本镜像、基线与标题漂移、带哈希核对的备份，以及不开 shell-escape、拒绝项目外包含、只写 `.vp/build/` 的编译包装；没有编译器时退出码 2 表示降级）。至此 Word 与 LaTeX 两种载体都可用。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认 `vp-medium-latex` 已装；`.vp/workflow/engine.md` 重新项目化，该行改为可用；LaTeX 论文项目接入时按 `vp-medium-latex` 做一次 `backup` 和 `snapshot`。
- **进行中的任务**：无

## 0.8.0

- **变化**：第 8 批：新增 `vp-alternatives`（`alternatives.py`：分叉与取舍。判据先于版本、各版隔离存放并写明承诺、逐项比较且必须有“判断不了”、用户决定、合并后回归、归档写入 `decisions.md`）。新增状态文件 `.vp/state/forks.json`。`vp-assemble` 的最终门增加“分叉都已结案”一行。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认 `vp-alternatives` 已装；`.vp/workflow/engine.md` 重新项目化，该行改为可用；此前手工写进 `decisions.md` 的取舍不用改。
- **进行中的任务**：无

## 0.7.0

- **变化**：第 7 批（意见回应、提交、答辩、收尾）：新增 `vp-respond`（`respond.py`：响应文档与分诊表一致、改动文字确实在修订稿里）、`vp-submit`（`submit.py`：行政节点记录与盲审版残留检查）、`vp-defense`（`defense.py`：讲稿计时、问答预案、幻灯片图表来源）、`vp-assemble`（`assemble.py`：最终完整性门，汇总论断、任务、引用、AI 记录、问题清单、行政节点和人工核验记录）。新增状态文件 `.vp/state/milestones.json`、`.vp/state/assemble.json`。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认四个新 Skill 已装；`.vp/workflow/engine.md` 重新项目化，四行改为可用；`.vp/workflow/paper-flow.md` 的收尾阶段按新的 `closing.md` 更新；已手工写过响应文档的项目，核对每条的“处理”与 `triage.json` 一致后运行 `respond.py check`。
- **进行中的任务**：无

## 0.6.0

- **变化**：第 6 批：新增 `vp-fix`（小问题，`fixcheck.py`：语言改动后检查数字、引用标记、交叉引用、术语有没有变）、`vp-restructure`（结构重组，`restructure.py`：标题顺序对账、段落一个不少、记录门禁）、`vp-issue-capture`（范围外问题，`issues.py`）。范围外问题的权威记录改为 `.vp/state/issues.json`，`.vp/issues.md` 由它生成；`vp-archive` 的交付门会检查本任务记下的问题都已由用户决定。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认三个新 Skill 已装；`.vp/workflow/engine.md` 和任务流程重新项目化；已手写过 `.vp/issues.md` 的项目，把条目用 `issues.py add` 迁入（旧文件会被重写，先备份）。
- **进行中的任务**：无

## 0.5.0

- **变化**：第 5 批：新增 `vp-citation-check`（`citations.py`：登记参考文献、联网查证、人工确认须有证据文件、硬门、正文对账）和 `vp-ai-ledger`（`ledger.py`：AI 使用记录、用户审阅、披露声明草稿、检查每个任务有记录）。引用和 AI 记录有了 `.vp/state/citations.json`、`.vp/state/ai-ledger.json`。数字核对仍没有专门脚本。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认两个新 Skill 已装；`.vp/workflow/engine.md` 重新项目化，两行改为可用；已手写过引用核验记录或 AI 使用记录的项目，按两个 Skill 的格式迁成 JSON，并运行 `gate`。
- **进行中的任务**：无

## 0.4.0

- **变化**：第 4 批（任务流程核心）：新增 `vp-propose`（阶段 1–3，`task.py`）、`vp-verify`（阶段 5，`verify.py`：核验包、裁定门、图表题注扫描）、`vp-archive`（阶段 6、7，`archive.py`）。任务目录有了 `task.json`，记录每个阶段的用户确认；脚本拒绝跳过阶段。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认三个新 Skill 已装；`.vp/workflow/engine.md` 重新项目化，三行改为可用；已手工建过任务目录的项目，在目录里补一个 `task.json`（格式见 `vp-propose/references/task-record.md`），已确认的阶段写进 `stages`，之后才能用脚本继续。
- **进行中的任务**：无

## 0.3.0

- **变化**：第 3 批（前置阶段）：新增 `vp-scope`、`vp-literature`、`vp-claims`、`vp-study-design`、`vp-inventory`。论断与证据有了权威记录 `.vp/state/claims.json` 和校验脚本 `claims.py`（五点晋升门、禁止悄悄升级强度、正式论断须用户确认）。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：重新运行安装核对，确认五个新 Skill 已装；`.vp/workflow/engine.md` 重新项目化，前置阶段五行改为可用；已手写过 `claims.md` 或 `.vp/state/` 下论断记录的项目，按 `vp-claims` 的记录格式迁成 `claims.json` 并运行 `validate`。
- **进行中的任务**：无

## 0.2.0

- **变化**：第 2 批（Word 载体）：新增 `vp-medium-word`（只读检查 `.docx`、文本镜像、基线与标题漂移比对、`check` 核对模板里可量化的格式条款、带校验的备份）；清单条目可带 `metric` 字段。不提供自动写回 Word。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：论文载体是 Word 的项目，重新运行安装核对，确认 `vp-medium-word` 已装；`.vp/workflow/engine.md` 需要重新项目化，把 Word 载体一行改为可用。已有的 `checklist.json` 不用改，没有 `metric` 的 script 条目会在 `check` 里列为“未核对”。
- **进行中的任务**：无

## 0.1.0

- **变化**：第一个版本，第 1 批（骨架）：`vp-onboard`、`vp-workflow-setup`、`vp-rule-intake`，以及从代码版收录的 `vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion`。其余 Skill 在 Engine 里记为“待建”。
- **删除的 Skill**：无
- **改名的 Skill**：无
- **迁移事项**：无
- **进行中的任务**：无
