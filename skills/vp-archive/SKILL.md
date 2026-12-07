---
name: vp-archive
description: 任务流程的阶段 6 交付与阶段 7 沉淀归档：把通过核验的论断同步为正式论断，修订任务写逐条响应文档，检查论断记录、论文正文和任务清单一致，写经验记录，再把任务目录归档。一个任务通过内审、准备收尾时使用。
---

# 交付与归档（阶段 6、7）

脚本是 `scripts/archive.py`（在项目根运行；`--root` 指定别处）。阶段 5 已由用户确认后才能开始（`task.py status`）。

## 阶段 6：交付

1. **贡献点任务**：对每个目标论断，用 `vp-claims` 跑 `claims.py gate <ID>` 和 `validate`。通过晋升门的，把状态改为 `formal`，写 `confirmed_by: user` 和 `confirmed_on`，**只在用户于阶段小结里确认之后写**。不通过的，向用户说明哪一点没过，由用户决定降强度、补证据还是放弃（`discarded`）。
2. **修订任务**：先改稿，再写响应文档 `response.md`（模板见 [响应模板](assets/response-template.md)）：每条意见一节，写处理、位置、改前改后、说明，改前改后从论文原文复制；末尾写给导师或委员会的一页说明。**没改的意见不要写成改了。**
3. 问题清单里本任务记下的条目（`vp-issue-capture`，`issues.py list --open --task <任务名>`），请用户逐条决定处理、暂缓或放弃，用户说了才用 `issues.py decide` 记录；把编号和去向写进 `verification.md`。有未决条目时 `gate 6` 不通过。
4. 填完 `verification.md` 的“交付”一节：论断记录同步、响应文档、范围外问题的去向、提交、分享、对外提交的实际状态。不适用的写“无”。
5. 核对三者一致：论断记录、论文正文、`tasks.md`。摘要、结论里引用的论断必须是正式论断。

```sh
python <vp-archive 目录>/scripts/archive.py gate <任务名> 6
python <vp-archive 目录>/scripts/archive.py confirm <任务名> 6 --by user
```

`gate` 的结果写进阶段小结；用户确认后才运行 `confirm`。

向导师、学校提交，推送，分享：每一步都要用户当次明确同意，Agent 不替用户做。

## 阶段 7：沉淀与归档

1. 写 `knowledge.md`，模板用项目里的经验记录模板（`.vp/workflow/templates/knowledge-template.md`）。**只写已验证的根因和做法，不写猜测。** 没有值得记的经验时正文只写“无”，不凑内容。
2. 对整个论文项目都适用的经验，提给用户审核，通过后写进项目规则。不自行改规则。
3. 归档：

```sh
python <vp-archive 目录>/scripts/archive.py gate <任务名> 7
python <vp-archive 目录>/scripts/archive.py archive <任务名> --by user
```

   把整个任务目录移到 `.vp/tasks/archive/YYYY-MM-DD-<任务名>/`，同时记录阶段 7。之后在执行记录里写明归档后的目录，关闭这个执行段，再按提交约定留存。归档目录是证据，不再修改。

下一个任务回到阶段 1（`vp-propose`）。项目上下文变了，更新前置阶段的产物。

## 脚本能做什么、不能做什么

能挡住：任务没打完勾、交付一节有空行或占位、目标论断没有变成用户确认的正式论断（也不是放弃）、修订意见没有逐条响应、没有 `knowledge.md`、归档目标已存在、跳过前一阶段。

不能做到：判断论断是否值得升为正式、响应是否如实、论文正文与论断记录是否真的一致、`--by user` 是否真是用户说的。这些靠 `claims.py` 的晋升门、阶段小结和用户确认。
