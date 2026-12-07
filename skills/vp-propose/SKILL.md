---
name: vp-propose
description: 任务流程的阶段 1 到 3：为一个贡献点任务或修订任务建立任务目录，定级，写提案、方案和任务清单，每阶段用脚本检查门禁并记录用户确认。开始一个 L2 及以上的论文任务、把导师或盲审意见变成任务、或需要续做某个任务的前三个阶段时使用。
---

# 提案、方案与任务清单

一个任务的全部文档放在 `.vp/tasks/<任务名>/`。本 Skill 管阶段 1（需求与分级）、2（方案）、3（证据与任务），脚本是 `scripts/task.py`（在项目根运行；`--root` 指定别处）。阶段 4 的撰写按论文流程做，阶段 5 用 `vp-verify`，阶段 6、7 用 `vp-archive`。

L0 和 L1 不走本流程。触及论断或其证据的改动至少是 L2；判断不准时往高一级定。`task.py new` 会拒绝 L0、L1。

## 开始

1. 确认任务类型：**贡献点任务**（证明一个论断）或**修订任务**（回应一组意见）。范围不清时先用需求澄清。
2. 确认论文主文件已备份（Word 用 `vp-medium-word` 的 `backup`；LaTeX 提交一次）。把备份路径或提交号交给下一步。
3. 建目录：

```sh
python <vp-propose 目录>/scripts/task.py new <任务名> --kind claim --level L2 --targets C1 --backup <备份路径>
python <vp-propose 目录>/scripts/task.py new <任务名> --kind revision --level L3 --backup <备份路径>
```

   它会写出 `proposal.md`、`design.md`、`tasks.md`、`task.json`，修订任务另有 `source/` 和 `triage.json`；项目里有验证记录模板时也建 `verification.md`。模板里的“待填”是占位，没清掉门禁不会过。文件格式见 [任务记录格式](references/task-record.md)。

## 阶段 1：需求与分级 → `proposal.md`

- **贡献点任务**：论断一句话写清、预期证据（引用 `plan.md`）、目标章节、需保留的现有论断与措辞（已有内容起点，对照基线核实）、验收条件、不做什么。
- **修订任务**：原始意见逐字存进 `source/`，逐条编号 `R<k>.<n>`，写进 `triage.json`：每条有原文、锚点、分诊（接受、澄清、反驳）、`checked`。**分诊前对照论文实际内容核实，`checked` 只在核实之后才写 true。** 反驳和澄清必须写依据，依据要指到论文里的位置。意见含个人信息时先停下问用户。
- 定级并写明依据。L4（改研究问题、核心论断、范围、方法路线，或动已提交盲审的版本）要先经导师确认：用户转告后运行 `task.py advisor <任务名> --by user`。

门禁与确认：

```sh
python <vp-propose 目录>/scripts/task.py gate <任务名> 1
python <vp-propose 目录>/scripts/task.py confirm <任务名> 1 --by user
```

先 `gate`，把结果写进阶段小结交给用户；用户确认后才运行 `confirm`。不要在用户确认之前运行 `confirm`。

## 阶段 2：方案 → `design.md`

写论证结构、章节落点、受影响的其他部分、回归范围。多个可行方向时用 `vp-brainstorming`，一句话能选定的分叉，把候选、判据、结论追加到 `.vp/artifacts/project/decisions.md`；要写出来才分得出高下的分叉，用 `vp-alternatives`。论断或范围变了，回到阶段 1 重定级。

用户确认后 `confirm <任务名> 2 --by user`。

## 阶段 3：证据与任务 → `claims.json` 与 `tasks.md`

1. 用 `vp-claims` 把目标论断和证据记录写进 `.vp/state/claims.json`：每个目标论断至少有一条证据记录或 `planned_evidence`。**没有来源的证据不写，不编造。**
2. 写 `tasks.md`：每项 `T<n>` 有 `Files`、`Steps`、`Verify`，可选 `Depends`。`Verify` 要是能运行或能逐条核对的检查。修订任务里每条“接受”的意见必须出现在某个任务里。
3. `python <vp-propose 目录>/scripts/task.py check-tasks <任务名>` 检查格式、依赖环。
4. 门禁还要求任务目录里已登记备份（`task.json` 的 `backup`；没有就先备份再补）。

用户确认后 `confirm <任务名> 3 --by user`。

## 之后

- 阶段 4 开始前再核对一次备份，`tasks.md` 是唯一的任务状态：做完一项打一个勾；运行任务 `Verify` 的检查，把命令和结果记进 `verification.md`。全部打勾并每项都在 `verification.md` 有记录后，`task.py confirm <任务名> 4 --by user`。
- `task.py status` 看各任务走到哪一阶段，中断后用它定位。
- 阶段 4 里发现要改论断，回阶段 3；影响范围扩大，回阶段 2。

## 脚本能做什么、不能做什么

能挡住：占位没清、任务缺 `Files` 或 `Verify`、依赖成环、修订意见没核实或没锚点、目标论断没有证据计划、没有备份、跳过前一阶段、L4 没有导师确认记录。

不能做到：判断论断写得对不对、证据是否真的充分、`--by user` 是否真是用户说的。这些靠阶段小结和用户确认。
