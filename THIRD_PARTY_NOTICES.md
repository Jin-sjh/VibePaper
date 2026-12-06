# 第三方内容声明

本仓库复用了下列开源项目的内容。每条登记来源、固定提交、许可证、用到的文件和我们的改动。每一批开工前，先在固定提交上重读要用的来源文件，确认许可证和内容，再把提交哈希记在这里。

只借思路、自己重写的项目单独列在最后一节，没有复制它们的文字或代码。

## 复用的内容（MIT）

### obra/superpowers

- 许可证：MIT，Copyright (c) 2025 Jesse Vincent
- 固定提交：`22f0b463e7a5e579904dd6211a520321035526f7`（经代码版 VibeRigor 收录，见 `UPSTREAM.md`）
- 用到的文件：`skills/brainstorming`、`skills/verification-before-completion`
- 改动：见 `UPSTREAM.md`

### mattpocock/skills

- 许可证：MIT，Copyright (c) 2026 Matt Pocock
- 固定提交：`fe3b143d813e0d9f0b22531e4e4c5f239745d643`（经代码版 VibeRigor 收录）
- 用到的文件：`skills/productivity/grilling`
- 改动：仅改名

### zyhsechub/chinese-thesis-workbench-skill

- 许可证：MIT，Copyright (c) 2026 Zyhsec
- 固定提交：`1dac3f89b293a5827a0bf5fc538dcd3a184cead8`，于 2026-12-07 读取
- 用到的文件：`references/standards/standards-and-template-resolution.md`（来源优先级、冲突处理表、输出约定）、`references/standards/style-extraction.md`（样式观察的区分方式）
- 位置与改动：`skills/vp-rule-intake/references/conflict-priority.md`。内容为改写：来源类别对应本仓库清单的 `kind` 字段，国标版本的处理、冲突表和五部分输出沿用其结构，增加“同一级互相矛盾列给用户”一行；样式观察一节只借区分已观察与未确认的做法，没有借其脚本。

### 代码版 VibeRigor

- 许可证：MIT，Copyright (c) 2026 ZeroSun（与本仓库同一作者）
- 固定提交：`630b1fb`（main，v0.5.0）
- 用到的内容：接入、升级、manifest、执行记录、Engine 的结构与大部分措辞（`vp-onboard`、`vp-workflow-setup`），三层规则体系的做法（`vp-rule-intake`）
- 改动：目录改为 `.vp/`，受管区块标记改为 `vp:begin`/`vp:end`；脚本由 Node 改写为 Python；流程文本按论文场景重写。

## 只借思路、自己重写（未复制文字或代码）

下列项目的许可证不允许直接复用，或没有许可证。本仓库只参考它们的方法，用自己的措辞和结构重写。

| 项目 | 许可证 | 借鉴的思路 |
|---|---|---|
| bahayonghang/academic-writing-skills 的 latex-thesis-zh | PolyForm Noncommercial | 条款级检查清单的格式；LaTeX 编译包装规则（第 9 批再读） |
| Imbad0202/academic-research-skills | CC BY-NC 4.0 | 完整性门；已有内容起点不跳过完整性检查 |
| lingzhi227/agent-research-skills | 无许可证 | 无具体内容 |
| mrilikecoding 的 argument-audit | 无许可证 | 论证审计的角度 |

## 后续批次预定复用（尚未复制）

下列来源在对应批次开工前，必须先在固定提交上重读并补记提交哈希，才能搬文字或脚本：

| 批次 | 来源 | 许可证（调研时所见，开工前复核） |
|---|---|---|
| 2 | cn-thesis-docx-skills（模板安全编辑、标题漂移对比）、thesis-docx `audit_docx_ooxml.py`、ummitstack pandoc 损耗表、zyhsechub 批注提取 | MIT |
| 3 | claude-scholar `research-contract.md`、re-paper-writing `claim-evidence-map` | MIT |
| 4 | pedrohcgs `verify-claims`、`adjudicate-review` | MIT |
| 5 | alterlab-citation-verifier、kalarislabs DataCite 与撤稿检查、shaishav PARTIAL-PASS 与 `verify-results` | MIT、Apache-2.0 |
| 6 | re-paper-writing `reverse-outline-flow-check`、nature-skills `consistency-sweep` 与 polishing 诊断 | MIT、Apache-2.0 |
| 7 | shaishav `write-rebuttal`、boom5426 `triage-and-stance` 与 `final-audit`、pedrohcgs `respond-to-referees`、thesis-defense-pptx 质量门 | Apache-2.0、MIT |

Apache-2.0 的文件搬进来时，保留版权声明并在本文件逐条写明变更说明。
