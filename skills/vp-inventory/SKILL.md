---
name: vp-inventory
description: 论文已写了一部分时的前置阶段：内容盘点、现状诊断（先做完整性检查，再对照论断与证据、反向大纲、缺口清单）、基线固定。接手已有论文、判断它现在是什么状态、固定一个可对比的起点时使用。
---

# 内容盘点、现状诊断与基线

已有内容起点的前置阶段三步，每步产出一个文件，放在 `.vp/artifacts/project/`，每步结束输出阶段小结并等用户确认。**诊断只描述现状，不改论文。**

论文主文件是 Word 时，读文件、样式、批注、字段都用 `vp-medium-word`（先装好它）；是 LaTeX 时用 `vp-medium-latex`。下文写的是 Word 的子命令，LaTeX 的对应子命令在括号里。

## 0. 备份

第一件事。Word：用 `vp-medium-word` 的 `backup` 生成带校验的副本（LaTeX：Git 提交，或 `vp-medium-latex` 的 `backup`）。之后任何改动都先有备份，不得经 pandoc 往返回写 Word。

## 1. 内容盘点 → `inventory.md`

模板见 [盘点模板](assets/inventory-template.md)。Word 用 `outline`（章节、字数）、`fields`（图表、公式、引用类型、批注、修订）、`comments`（遗留批注）。LaTeX 用 `outline`、`labels`、`cites`、`audit`，图表数从 `mirror` 或源文件里数。记录：

- 每个章节的标题、字数、状态（完整、草稿、缺失、存疑）。
- 实验、数据、图表、引用列表，及各自状态。
- 论文主文件、模板文件、学校规范分别在哪。
- `fields` 里 `text_boxes`、`equations`、修订大于 0 时，注明文本镜像覆盖不到这部分。

门禁：清单覆盖主文件的全部章节、图、表；用户确认没有漏掉的材料。

## 2. 现状诊断 → `diagnosis.md`

**先过一次完整性检查，再诊断。** 步骤见 [完整性检查](references/integrity-check.md)。不通过的记入问题清单，不挡住诊断，但在诊断里标出受影响的论断。

然后写诊断，模板见 [诊断模板](assets/diagnosis-template.md)：

1. **论断与证据对照**：论文里实际在主张什么。先查摘要、引言、结论。每条主张写进 `claims.json`（用 `vp-claims`，状态 `candidate`），填 `support_status`：有证据、证据不足、无证据、证据与论断不一致。没有清晰锚点的主张不得标“有证据”。
2. **反向大纲**：从正文逐段反推大纲，对照目录，找缺失、重复、顺序问题。
3. **缺口清单**：缺的贡献点、缺的证据、缺的章节，按优先级排序。

门禁：每个主张都在对照表里；用户确认诊断，并确认哪些主张作为正式贡献点保留（保留的走 `vp-claims` 的晋升门，由用户确认）。

## 3. 基线固定 → `baseline.md`

Word：运行 `snapshot <docx> --out .vp/artifacts/project/baseline.json`，记录文件哈希和标题快照，再按 [基线模板](assets/baseline-template.md) 写 `baseline.md`：主文件路径、备份文件、时间、各章字数、引用数、图表数、通过和未通过的完整性检查项。

门禁：备份存在且能打开；用户确认以它为基线。基线之后用载体 Skill 的 `diff-outline` 对账标题变化。LaTeX 的基线同样用 `vp-medium-latex` 的 `snapshot` 生成 `baseline.json`。

## 4. 之后

用缺口清单开任务：缺的贡献点每个走任务流程；结构问题走结构重组；零散语言和格式问题走小问题。任务流程阶段 1 的“需保留的现有行为”在这里写成“需保留的现有论断与措辞”，对照基线核实。

## 完成标准

三个文件都已产出并确认；`claims.json` `validate` 通过；基线 JSON 的哈希与备份一致。
