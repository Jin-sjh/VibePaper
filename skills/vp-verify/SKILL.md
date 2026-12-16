---
name: vp-verify
description: 任务流程的阶段 5 内审与回归：把论断和证据交给没见过草稿的新鲜上下文核验者，对核验结果和外来意见逐条裁定，再做一致性、引用、数字、格式四项机械检查，脚本检查门禁。一个任务写完后、交付前使用；也用于核对别人给的评审意见是否属实。
---

# 内审与回归（阶段 5）

三步，缺一不可：**论断核验 → 裁定 → 机械检查**。结果写在 `.vp/tasks/<任务名>/verdicts.json`，人读的部分写进 `verification.md`。脚本是 `scripts/verify.py`（在项目根运行；`--root` 指定别处）。格式见 [核验记录格式](references/verdict-format.md)。

开始前阶段 4 已由用户确认（`task.py status`）。

## 1. 论断核验：交给新鲜上下文

核验者看到论文的草稿，就会顺着草稿往下确认，核验就没有意义。所以：

```sh
python <vp-verify 目录>/scripts/verify.py packet <任务名> [--text-file <只含陈述论断的句子的文件>]
```

它从 `claims.json` 和 `triage.json` 生成 `verify-packet.md`：论断、允许与禁用措辞、证据记录、外来意见原文，**不含** `proposal.md`、`design.md`、`tasks.md` 和论断的修改历史。同时写出 `verdicts.json` 骨架。

- 有子 agent：启动一个**新的**子 agent（不是分叉当前会话，分叉会继承草稿），只把 `verify-packet.md` 和来源材料的路径交给它。
- 没有子 agent：换一个新会话做，或由用户自己核验。`verdicts.json` 的 `verifier` 写 `new-session` 或 `user`。
- `fresh_context` 只在上面确实做到时才写 true。同一个会话里自己再读一遍不算。
- 核验者对每条论断给出：证据是否支撑（`supported`）、措辞是否超出允许强度（`wording_exceeds`）、严重度（`tier`）、证据原文。读不到来源就写 `cannot-verify`，不猜。

严重度：HIGH 来源不存在或与论断直接矛盾；MED 暂时取不到来源；LOW 来源确实无法访问；EXPLAINED 已有具体可辩护的替代解释；none 无问题。**有 HIGH 时不得把论文报告为“已核验”。** 编造的引用永远不能是 EXPLAINED。

## 2. 裁定

核验者的结果和所有外来意见都只是**候选**，要对照论文实际内容和来源再下结论，不照单全收。裁定三种：

| 对象 | 确认 | 否定 | 降级 |
|---|---|---|---|
| 论断 | 成立，措辞在允许范围内 | 证据不支撑，论断撤回或重做 | 论断成立但要降强度或改措辞 |
| 外来意见 | 意见属实，要改 | 意见不成立，**必须引用反驳它的原文** | 属实，但范围或严重度小于所称 |

- 能计算的先计算：数字对数据文件、搜符号、查交叉引用、数出现次数。一次机械核对胜过任何人的自信。
- 裁定推翻核验者（核验者发现了问题而你判确认）时，在 `overrule_evidence` 里写出反驳它的原文或记录。
- 两个评审者意见一致，只是弱证据：模型会犯同样的错。独立的计算才算确认。
- 要同时检查对方提议的改法，不只检查问题：一个“多余的”步骤可能是承重的，一个“修正”的交叉引用可能本来就对。
- 否定和降级的论断、确认和降级的意见必须处理：改稿后写 `handled` 和 `handled_note`，或由用户明确保留（`kept_by_user`）。
- **不为迎合未核实的意见而改正确的内容。** 意见被否定而审稿人读错了，要想想能否在论文里把依据放到读者会看到的地方。涉及研究问题、核心论断、范围的取舍交给用户，不自行裁定。

## 3. 机械检查

四项都要在 `checks` 里记录：`consistency`（编号、交叉引用、术语、缩写）、`citation`（全部引用）、`numbers`（正文数字对数据）、`format`（规则里 L1 的脚本检查）。每项 `pass`（附命令和输出或文件）、`fail`，或 `degraded`（脚本不可用，改人工核验，必须有证据文件和 `confirmed_by: user`）。

- 一致性：`python <vp-verify 目录>/scripts/verify.py sweep <论文文本文件>` 扫图表题注与正文引用：重复题注、悬空引用报错，缺号和没被引用的只警告。Word 先用 `vp-medium-word` 的 `mirror` 取文本，LaTeX 用 `vp-medium-latex` 的 `mirror`（报出的行号是镜像里的行号）；`sweep` 只查图表题注与引用，**不查数字、单位和术语**；题注识别是按行形状猜的，警告要人看。Word 的样式与编号审计用 `vp-medium-word` 的 `audit`。
- 引用：用 `vp-citation-check`，`gate` 通过写 `pass`，附命令和输出；脚本或网络不可用写 `degraded`。数字核对还没有专门的脚本，由主执行者逐项对数据文件，写成 `degraded` 并请用户确认，在阶段小结里写明。
- 格式：Word 用 `vp-medium-word` 的 `check`。

## 门禁与确认

```sh
python <vp-verify 目录>/scripts/verify.py gate <任务名>
python <vp-verify 目录>/scripts/verify.py confirm <任务名> --by user
```

`gate` 的结果写进阶段小结。用户确认后才运行 `confirm`。新增问题回阶段 4，论断问题回阶段 2 或 3。交付前再用完成前验证核对一次。

## 脚本能做什么、不能做什么

能挡住：核验者没标新鲜上下文、目标论断或意见没有裁定、确认了核验者发现的问题却没有反驳依据、否定和降级没处理、否定意见没引原文、四项机械检查缺项或失败、降级检查没有人工确认。

不能做到：确认核验者真的没见过草稿、核验者读来源是否认真、引文是否真实。这些靠 `packet` 只交该交的内容，加上用户抽查 `verdicts.json` 里的 `evidence`。
