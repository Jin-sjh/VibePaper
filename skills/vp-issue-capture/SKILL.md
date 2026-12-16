---
name: vp-issue-capture
description: 记录范围外问题：做任务时发现的、不属于当前任务范围、不修也不影响当前任务通过的问题，先记进问题清单再继续手头的事，交付时请用户逐条决定处理、暂缓或放弃。写 A 时发现 B 有问题、或想到新的贡献点时使用。
---

# 范围外问题

脚本是 `scripts/issues.py`，权威记录在 `.vp/state/issues.json`，每次改动同时重写人读的 `.vp/issues.md`（不要手改）。

## 什么该记，什么不该

- **记**：写第 3 章时发现第 5 章的数字对不上；改一处引用时发现另一处术语不统一；想到一个新的贡献点。不修它，当前任务照样通过。
- **不记，停下问用户**：问题挡住了当前任务，或要改的东西超出已确认的范围。这是范围变化，不是范围外问题。
- **不记，直接升级**：触及论断或其证据的问题，按修订任务处理，不放进清单里躺着。用户还没同意开修订任务时，在阶段小结的“未解决”里（不在任务里时，在给用户的回复里）逐条列出并问用户，不悄悄放下。

## 做法

要记的问题发生在任务之外（小问题流程、结构重组、只读诊断）时省略 `--task`，脚本记为“小问题”。

```sh
python <vp-issue-capture 目录>/scripts/issues.py add --task <当前任务名> --where "第 5 章表 5-2" --kind judgment --summary "表 5-2 的 F1 与 4.3 节正文不一致" --evidence "正文 0.82，表 0.78"
```

`kind`：`mechanical`、`language`、`judgment`、`new-contribution`、`structure`、`other`。记完立刻回到手头的任务，**不顺手修**。每次阶段小结的“未解决”列出本阶段新记的条目。

## 交付时

阶段 6 请用户逐条决定，用户说了才记录：

```sh
python <vp-issue-capture 目录>/scripts/issues.py decide I-001 --as handled|deferred|dropped --by user --note "<原因>" [--handled-in <任务名>]
python <vp-issue-capture 目录>/scripts/issues.py gate --task <当前任务名>
```

`new-contribution` 类的条目，“处理”意味着开一个新的贡献点任务（`vp-propose`），不在这里做。有未决条目时 `vp-archive` 的交付门不通过。

**不替用户提交到外部**：清单只是本项目的记录；要不要把问题报给导师或学校，由用户决定。

## 脚本能做什么、不能做什么

能挡住：条目没有任务、位置、类型、摘要；未经用户决定的条目带着过交付门。

不能做到：判断某个问题是否真属于范围外；发现没有被记下的问题。
