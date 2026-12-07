---
name: vp-study-design
description: 为每个论文贡献点预设要拿什么证据证明、怎样判定算证明了、落在哪一章，产出 plan.md 并写进论断记录的 planned_evidence。相当于代码版的测试先行。前置阶段第 3 步，也用于贡献点调整后更新设计。
---

# 研究设计

先定义“证明了”是什么样，再去找证据或做实验。产出 `.vp/artifacts/project/plan.md`，模板见 [plan 模板](assets/plan-template.md)；同时把每条预设写进 `claims.json` 里对应论断的 `planned_evidence`。

## 1. 每个贡献点要回答

| 项 | 要求 |
|---|---|
| 证据类型 | 实验、数据分析、理论推导、案例、文献论证，按 `brief.md` 的学科范式选 |
| 材料 | 需要什么数据、代码、样本、文献；现在有没有（`available`） |
| 判定标准 | 事先写下：什么结果算支持，什么结果算不支持。要可判定，如“延迟降低不少于 15%”，不写“效果明显” |
| 落点 | 预期写在哪一章 |

`planned_evidence` 每项的键是 `type`、`material`、`criterion`、`section`、`available`（`true` 或 `false`）。

## 2. 检查

运行 `python <vp-claims 的目录>/scripts/claims.py design`：每个 `candidate` 和 `formal` 论断都有预设证据，每项有类型、判定标准、落点，并明确写了有没有材料。

`available: false` 的项，**由用户决定**缩小论断、换一种证据，还是删掉这个贡献点。Agent 不替用户降低判定标准来迁就拿得到的证据：判定标准定下之后，只有用户能改，改动记在 `plan.md` 的“变更”一节。

## 3. 学位论文的额外项

记录开题的要求和进度。开题是行政节点，由模板入库生成的行政节点清单推进，这里只记录与研究设计有关的部分：开题时承诺了哪些贡献点、导师是否确认了方法路线。已承诺的方法路线之后要改，属于 L4 改动。

## 门禁

每个贡献点都有预设证据和判定标准；拿不到证据的贡献点已由用户决定处理方式。通过后每个贡献点各开一个任务，走任务流程。

## 完成标准

`claims.py design` 输出 OK；`plan.md` 与 `planned_evidence` 一致；用户已确认。
