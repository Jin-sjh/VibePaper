---
name: vp-workflow-setup
description: 为论文项目配置阶段流程：一次性的前置阶段（从零开始或已有内容两种起点）加每个任务都走的七阶段任务流程和收尾阶段。也用于只更新工作流。
---

# 配置论文流程

把论文流程写进用户指定的目标项目。本 Skill 只写流程正文、项目版 Engine、模板和索引；入口文件、manifest 和执行记录由 `vp-onboard` 统一写。

共享协议在已安装的 `vp-onboard` 里：[项目文件协议](../vp-onboard/references/project-contract.md)、[Engine](../vp-onboard/references/engine.md)、[安装核对](../vp-onboard/references/installation.md)。找不到 `vp-onboard` 时停下，告诉用户先安装本仓库的全部 Skill，并给出安装核对里的安装命令。

## 1. 确定起点和载体

起点和载体已经记在 manifest 的 `paper` 里时直接用；没有就向用户问清。

- **从零开始**：[从零开始的前置阶段](references/prelude-scratch.md) 加 [任务流程](references/task-workflow.md) 加 [收尾阶段](references/closing.md)。
- **已有内容**：[已有内容的前置阶段](references/prelude-existing.md) 加任务流程加收尾阶段。

完成标准：起点、载体、目标 Agent 已明确。

## 2. 生成流程正文

写到 `.vp/workflow/paper-flow.md`。内容是所选的前置阶段在前，任务流程、收尾阶段在后，**逐字保留原文**，只做下面几处改动：

1. 删掉各份原文开头以“配置到项目时”起头的那一段。
2. 全文用一个一级标题“论文流程”。各份原文去掉自己的一级标题，其余标题都降一级，分别放在 `## 前置阶段`、`## 任务流程`、`## 收尾阶段` 下面。
3. 在最前面加一节“项目信息与文档位置”，用表格列出：论文起点、载体与主文件路径、交付形态、目标 Agent，以及规则正文、模板入库清单、行政节点清单、论文资料目录、环境降级状态的路径。接入时还不知道的写“待前置阶段确定”。
4. 把指向本仓库文件的链接改成项目内的路径：Engine 指向 `.vp/workflow/engine.md`，模板指向 `.vp/workflow/templates/` 下的同名文件，前置阶段、任务流程、收尾阶段之间的互相引用改成本文内的章节。
5. 载体相关的段落只保留所选载体的版本。载体 Skill 未建好时，在对应处写明“按载体能力清单直接做，注明无专门 Skill”。

## 3. 生成项目版 Engine、模板和索引

1. 把 Engine 写到 `.vp/workflow/engine.md`，逐字保留，只做这几处改动：删掉开头说明项目化做法的那一段；对照表删去安装核对里记为缺失的行（状态为 `待建 N` 的行保留，它们是预期中的缺口，在表后列出）。
2. 把 `assets/` 下的模板复制到 `.vp/workflow/templates/`：验证记录、经验记录。
3. 生成 `.vp/README.md`，列出各份正文的位置和读取顺序。尚未产生的文件（如前置阶段的产物）不列，等前置阶段的收尾步骤再补。

`.vp/tasks/` 不在这里创建，第一个任务建立时由 `vp-propose` 的 `task.py new` 创建。

完成标准：流程正文和项目版 Engine 里的每个引用都指向项目内存在的文件；流程里出现的每个能力都能在项目版 Engine 里查到，或在 Engine 里写明由主执行者直接做。

## 4. 交接

配置完成即停。向 `vp-onboard` 或用户交付：写了哪些文件（供登记哈希）、缺口、待验证项。前置阶段和写作任务等用户提出时再按流程开始。
