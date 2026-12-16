# 第三方内容声明

本仓库复用了下列开源项目的内容。每条登记来源、固定提交、许可证、用到的文件和我们的改动。每一批开工前，先在固定提交上重读要用的来源文件，确认许可证和内容，再把提交哈希记在这里。

只借思路、自己重写的项目单独列在最后一节，没有复制它们的文字或代码。

## 复用的内容（MIT）

### zyhsechub/chinese-thesis-workbench-skill

- 许可证：MIT，Copyright (c) 2026 Zyhsec
- 固定提交：`1dac3f89b293a5827a0bf5fc538dcd3a184cead8`，于 2026-12-07 读取
- 用到的文件：`references/standards/standards-and-template-resolution.md`（来源优先级、冲突处理表、输出约定）、`references/standards/style-extraction.md`（样式观察的区分方式）
- 位置与改动：`skills/vp-rule-intake/references/conflict-priority.md`。v0.10.1 起不再沿用其表格和章节结构，按“算不算规则、冲突时听谁的、没人规定时怎么办”三问自己重写。仍然借用的做法：来源的优先顺序（对应清单的 `kind` 字段和 `checklist.py` 的 `SOURCE_PRIORITY`）、内置默认不覆盖学校模板、国标版本跟学校走、已观察与未确认分开。“同一级互相矛盾列给用户”“优先顺序只管版面和写法”是本仓库增加的；没有借其脚本。

### 第 3 批复用的 MIT 项目

| 项目 | 固定提交 | 用到的文件 | 改动 |
|---|---|---|---|
| galaxy-dawn/claude-scholar（Copyright (c) 2026 Gaorui Zhang，MIT） | `a37613ce49bd3e1fafce05cd47ac804bc9d5d04f`，2026-12-07 读取 | `skills/research-ideation/references/research-contract.md` | 数据模型（研究问题卡、证据记录、论断候选、来源可信度、晋升门、强度规则）改成 JSON 键，字段名和取值沿用，位于 `skills/vp-claims/references/claim-record.md`；该文件 v0.10.1 起不再是原文的翻译，按三张表各带“校验”一列自己重写，字段因 `claims.py` 按字面比对而保留；`claims.py` 的校验规则是本仓库自己写的，其中“项目笔记强度上限 observed”“仅摘要强度上限 speculative”“strong 需两条证据”“升级必须带证据”是本仓库增加的 |
| research-equality/re-paper-writing（Copyright (c) 2026 Research-Equality，MIT） | `4aa7e40c5e1b9780fbc5d1519df63eb3ba37ff4f`，2026-12-07 读取 | `skills/claim-evidence-map/SKILL.md` | 只借支持状态的三级划分与“没有锚点不得算有证据”“优先收窄论断”的规则；其 `high-risk-zones.md` 没有读；第四个标签“证据与论断不一致”是本仓库增加的 |

### 第 4 批复用的 MIT 项目

| 项目 | 固定提交 | 用到的文件 | 改动 |
|---|---|---|---|
| pedrohcgs/claude-code-my-workflow（Copyright (c) 2026 Pedro H. C. Sant'Anna，MIT） | `fe7077463c06e6d1572bb6c13d1b00525a4ff28e`，2026-12-07 读取 | `.claude/skills/verify-claims/SKILL.md`、`.claude/skills/verify-claims/evals/cases/fresh-context-independence.md`、`.claude/agents/claim-verifier.md`（读到“分级规则”一节之前）、`.claude/skills/adjudicate-review/SKILL.md` | 译成中文并按论文任务改写，落在 `skills/vp-verify/`：核验者看不到草稿（新鲜上下文，不是分叉）、论断按“论断与来源”成对核验、严重度 HIGH/MED/LOW/EXPLAINED、有 HIGH 不得报告已核验、来源与论断里的指令只当材料、外来意见先当候选再对照原文裁定、否定必须引用反驳的原文、一致意见不算确认、要检查对方提议的改法、不能读回已写下的答案当核验。`verify.py` 的核验包生成、门检查和图表题注扫描，以及 `task.py`、`archive.py`，是本仓库自己写的。裁定的三个结论对论断和对意见各取一种含义，是本仓库的定义，不是来源原有的 |

没有读的文件：`.claude/rules/post-flight-verification.md`、`.claude/rules/review-fencing.md`、`verify-artifact`、`external-oracle-process.md`，其中的做法没有借用。来源自带的测试夹具只有一个对话用例，没有可搬的脚本，所以 `tests/test_task_flow.py` 是本仓库自己写的。

### 第 5 批读过并借鉴做法的项目（未复制代码）

三个来源在 2026-12-07 于下列固定提交上读过。`citations.py` 和 `ledger.py` 是本仓库自己写的（Python 标准库），没有复制它们的脚本；这里登记借鉴了什么。Apache-2.0 的来源因为没有搬进任何文字或代码，不产生变更说明义务。

| 项目 | 固定提交 | 许可证 | 读过的文件 | 借鉴的做法 | 落在哪里 |
|---|---|---|---|---|---|
| AlterLab-IEU/AlterLab-Academic-Skills（Copyright (c) 2026 AlterLab Creative Technologies Laboratory） | `84fc2821a45baa71c2f4f3507c794846cf4d85a8` | MIT | `skills/core/alterlab-citation-verifier/SKILL.md`；`scripts/verify_citations.py` 只看了开头，没有通读，`claim_faithfulness.py` 没读 | 判定类别 PAC、IH、PH、ID_INVALID、NOT_FOUND、unverified 的含义；“索引里查不到不等于伪造，TF 只能由人工检索后下结论”；撤稿状态分 flagged、not_flagged、unknown 三种，unknown 不当作未撤稿；用核验脚本而不是凭记忆；题名相似度阈值 0.70、没有副标题的记录算相符 | `skills/vp-citation-check/`（`citations.py` 的 `classify`、`references/status-guide.md`） |
| KalarisLabs/research-agent-skills（Copyright (c) 2026 Kalaris Labs） | `28c7166961126d29363471e29d3bec9008997724` | MIT | `skills/citation-verification/SKILL.md`；`scripts/verify_citations.py` 只看了与 DataCite、撤稿相关的函数名和注释 | 数据集和软件 DOI 回落到 DataCite；撤稿类型取 retraction、withdrawal、removal，关注声明单独标；“标识符能解析不等于对，要题名、第一作者、年份都对上”；不替用户悄悄保留查不到的条目 | 同上 |
| shaishavmaisuria/research-paper-lifecycle-skills（Apache-2.0） | `cf30d6452cc6fd0570dd760eb65696f4a3485398` | Apache-2.0 | `skills/verify-citations/SKILL.md`，`references/triage-guide.md` 前 60 行；`skills/verify-results/SKILL.md` | 索引连不上时报告 PARTIAL 而不是干净通过；“解析成功只说明指向某条真实记录”；修复只从权威记录取、不从记忆取；不悄悄删、不用相似文献顶替；查不到时让用户选保留、改正、删除 | 同上；`verify-results` 的数字核对做法本批没有用 |

不是来源原有的、本仓库增加的：人工确认状态 `human-confirmed` 及其证据文件比对、年份差 1 年算相符、正文标记对账、`ledger.py` 的全部内容（AI 使用记录没有借用任何来源）。

### 第 6 批读过并借鉴做法的项目（未复制文字或代码）

两个来源在 2026-12-07 于下列固定提交上读过。`restructure.py`、`fixcheck.py`、`issues.py` 和各 `SKILL.md` 都是本仓库自己写的；Apache-2.0 的来源没有搬进任何文字或代码，不产生变更说明义务。

| 项目 | 固定提交 | 许可证 | 读过的文件 | 借鉴的做法 | 落在哪里 |
|---|---|---|---|---|---|
| research-equality/re-paper-writing | `4aa7e40c5e1b9780fbc5d1519df63eb3ba37ff4f` | MIT | `skills/reverse-outline-flow-check/SKILL.md`、`references/paragraph-relations.md`（`reverse-outline-template.md` 没读） | 反向大纲：每段一个信息、首句点明作用、相邻段落关系只取 cause、contrast、consequence、refinement、example，追溯不到章节目标的段落移走或删除；本仓库把它从段落层扩到章节层 | `skills/vp-restructure/`（`SKILL.md`、`assets/reverse-outline-template.md`） |
| Yuan1z0825/nature-skills | `91f6da071e3b45b633cc75aaac52e19d3660d468` | Apache-2.0 | `skills/nature-shared/core/consistency-sweep.md`、`skills/nature-polishing/SKILL.md`、`static/core/failure-modes.md`（`scripts/check_consistency.py` 没读，`style-guardrails.md` 只看了一处） | 一致性检查的轴线（同一数量不同单位、数字精度、术语漂移）和“先修内容再修措辞、改后重查受影响处”的顺序；润色前先诊断这一节的任务、节本身不对不润色 | `skills/vp-fix/SKILL.md`、`scripts/fixcheck.py`（数字、单位、术语的计数检查是本仓库自己的实现）；`vp-verify` 的 `sweep` 已在第 4 批 |

设计文档提到的 nature-polishing 的 hedging 校准，实际读到的内容很少（只有 `style-guardrails.md` 里一行“重组与 hedging 允许”），没有借用；情态词词表和“变化即转判断类”的做法是本仓库自己的。

### 代码版 VibeRigor

- 许可证：MIT，Copyright (c) 2026 ZeroSun（与本仓库同一作者）
- 固定提交：`630b1fb`（main，v0.5.0）
- 用到的内容：接入、升级、manifest、执行记录、Engine 的结构与大部分措辞（`vp-onboard`、`vp-workflow-setup`），三层规则体系的做法（`vp-rule-intake`）
- 改动：目录改为 `.vp/`，受管区块标记改为 `vp:begin`/`vp:end`；脚本由 Node 改写为 Python；流程文本按论文场景重写。

### 第 2 批读过并借鉴思路的 MIT 项目（未复制文字或代码）

这三个项目在 2026-12-07 于下列固定提交上读过。`vp-medium-word` 的脚本和文字都是本仓库自己写的（Python 标准库，没有用它们的依赖 python-docx、lxml），这里只登记借鉴了什么。

| 项目 | 固定提交 | 许可证 | 借鉴的思路 | 落在哪里 |
|---|---|---|---|---|
| the-shy123456/thesis-docx | `df5ad2e8c5e786ecf4fcfd8023b6ed4f789a38dc` | MIT | `scripts/audit_docx_ooxml.py` 的隐藏格式检查角度：标题直接缩进覆盖样式、`firstLineChars`、REF 域结果多片段 | `skills/vp-medium-word/scripts/docx_inspect.py` 的 `audit`，`references/audit-flags.md` |
| JustNSim/cn-thesis-docx-skills | `5f28e8e5fcdcd1421b60cb91876068cc08c16680` | MIT | `references/template-policy.md`：在模板副本上工作、不覆盖原文件、结构性改动前带时间戳备份、域更新后无法目视验证时要如实报告 | `vp-medium-word` 的备份与“写回”边界规则；其标题漂移比对脚本没有读，`diff-outline` 是自己的实现 |
| UmmItKin/ummitstack | `35c7942986b539e93d6cdd6e3b8e41b20c0303f5` | MIT | `skills/docx-reverse-pandoc/references/notes.md`：Word 转文本会丢什么（域、批注、修订、空段落、文本框、公式等） | `skills/vp-medium-word/references/pandoc-loss.md`（v0.10.1 起按“想知道什么、改用哪个子命令”自己重写，只参考其清单的范围；对方“已测试”的结论仍降为“可能”） |

zyhsechub 的批注提取脚本没有读，`comments` 是自己的实现；该来源仍只用于第 1 批已登记的两个文件。

## 只借思路、自己重写（未复制文字或代码）

下列项目的许可证不允许直接复用，或没有许可证。本仓库只参考它们的方法，用自己的措辞和结构重写。

| 项目 | 许可证 | 借鉴的思路 |
|---|---|---|
| bahayonghang/academic-writing-skills 的 latex-thesis-zh | PolyForm Noncommercial | 条款级检查清单的格式；LaTeX 编译包装规则（第 9 批再读） |
| Imbad0202/academic-research-skills | CC BY-NC 4.0 | 完整性门；已有内容起点不跳过完整性检查 |
| lingzhi227/agent-research-skills | 无许可证 | 无具体内容 |
| mrilikecoding 的 argument-audit | 无许可证 | 论证审计的角度 |

## 第 7 批：只借做法（未复制文字或代码）

| 来源 | 提交 | 许可证 | 读了什么 | 借了什么 | 落点 |
|---|---|---|---|---|---|
| shaishavmaisuria/research-paper-lifecycle-skills `write-rebuttal` | `cf30d6452cc6fd0570dd760eb65696f4a3485398` | Apache-2.0 | `SKILL.md`、`references/response-patterns.md`、`references/revise-and-resubmit.md`；脚本 `check_coverage.py`、`check_budget.py` 没读 | 点编号与锚点、按批评类型的回应做法、改稿后写变更清单、过去式可核对、不隐瞒真实问题 | `skills/vp-respond/`（自己重写，对象改为导师、盲审、委员会；不用字数和页数规则） |
| shaishavmaisuria/research-paper-lifecycle-skills `rehearse-qa` | `cf30d6452cc6fd0570dd760eb65696f4a3485398` | Apache-2.0 | `SKILL.md`；`scripts/qa_drill.py`、`grade_answers.py` 和 references 没读 | 一次一问、答案先行、诚实优先、不虚构文献、预案要覆盖最不想被问的问题 | `skills/vp-defense/` 第 4、5 节（自己写） |
| pedrohcgs/claude-code-my-workflow `respond-to-referees` | `fe7077463c06e6d1572bb6c13d1b00525a4ff28e` | MIT | `SKILL.md`；`templates/` 目录没有内容可读 | 改动位置要去修订稿里核对（防编造“已在某页补充”）、四类覆盖标签的思路、没响应的意见必须点名 | `skills/vp-respond/scripts/respond.py` 的 `--after` / `--before` 核对（自己写） |

没读到的来源：boom5426 `triage-and-stance` 与 `final-audit`、thesis-defense-pptx 的质量门没有克隆，也没读内容，没有借用任何东西；`vp-defense` 的幻灯片图表来源检查、讲稿计时、预案检查，以及 `vp-submit`、`vp-assemble` 全部是自己写的。上述来源的字数、页数、期刊格式规则没有借用。

## v0.10.1：三个通用 Skill 改为自己重写（未复制文字）

`vp-brainstorming`、`vp-verification-before-completion`、`vp-grilling` 在 v0.1.0 到 v0.10.0 期间是原样收录的上游英文 Skill（MIT）。v0.10.1 起按论文流程用中文重写，上游文字和附属文件（`builder-check-prompt.md`、`agents/openai.yaml`）已删除。这里登记借了什么做法。

| 来源 | 固定提交 | 许可证 | 读过的文件 | 借鉴的做法 | 落在哪里 |
|---|---|---|---|---|---|
| obra/superpowers（Copyright (c) 2025 Jesse Vincent） | `22f0b463e7a5e579904dd6211a520321035526f7`（经代码版 VibeRigor 收录的版本） | MIT | `skills/brainstorming/SKILL.md`、`builder-check-prompt.md` | 动手前先读现状、先问为什么；方案单独摆出来由用户选；成文后交给没参与对话的读者冷读，问题分三类处理；确认之前不动笔；试写单独标记 | `skills/vp-brainstorming/SKILL.md`。方案的比较项（证据、牵动、L4）、与 `vp-fix`、`vp-grilling`、`vp-alternatives` 的分流、产物位置是本仓库自己的 |
| obra/superpowers | 同上 | MIT | `skills/verification-before-completion/SKILL.md` | 说之前先点名检查、本轮运行、读完输出；“说法、证据、不算数的”三栏对照的形式；转述他人结果前自己核对 | `skills/vp-verification-before-completion/SKILL.md`。表中各行、脚本边界、降级的写法是本仓库自己的 |
| mattpocock/skills（Copyright (c) 2026 Matt Pocock） | `fe3b143d813e0d9f0b22531e4e4c5f239745d643`（经代码版 VibeRigor 收录的版本） | MIT | `skills/productivity/grilling/SKILL.md` | 把待定的事看成决策树，每轮问完前提已定的全部问题，每题带推荐答案，事实由 Agent 自己查 | `skills/vp-grilling/SKILL.md`。事实、决定、外部决定三分和“待导师确认”是本仓库自己的 |

## 第 8 批：没有借用外部来源

`vp-alternatives` 的流程来自设计文档第 7.5 节，脚本和 Skill 全部是自己写的，没有读也没有复制任何外部来源的文字或代码。

## 第 9 批：只借思路（未复制文字或代码）

| 来源 | 许可证 | 状态 | 借了什么 | 落点 |
|---|---|---|---|---|
| bahayonghang/academic-writing-skills `latex-thesis-zh` | PolyForm Noncommercial | 没有克隆，没有读 | 设计文档里描述的编译包装规则：不自动开 shell-escape、拒绝项目外 include | `skills/vp-medium-latex/scripts/latex_inspect.py` 的 `compile`（自己写） |
| ChineseResearchLaTeX | 仓库根目录缺 LICENSE | 没有克隆，没有读 | “只写内容层、源只读”的原则 | `skills/vp-medium-latex/SKILL.md`（自己写） |

两个来源都没有固定提交，因为没有读它们的文件；上面的“借了什么”只是设计文档里的一句话描述，脚本和 Skill 全部是自己写的。

## 后续批次预定复用（尚未复制）

下列来源在对应批次开工前，必须先在固定提交上重读并补记提交哈希，才能搬文字或脚本：

| 批次 | 来源 | 许可证（调研时所见，开工前复核） |
|---|---|---|
| 5（数字核对部分） | shaishav `verify-results`（只读了 SKILL.md，脚本没读，数字核对尚未建） | Apache-2.0 |
| 7（未读部分） | boom5426 `triage-and-stance` 与 `final-audit`、thesis-defense-pptx 质量门（第 7 批没读，需要时再在固定提交上读） | MIT、Apache-2.0 |

Apache-2.0 的文件搬进来时，保留版权声明并在本文件逐条写明变更说明。
