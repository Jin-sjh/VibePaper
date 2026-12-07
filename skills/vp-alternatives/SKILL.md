---
name: vp-alternatives
description: 分叉与取舍：同一段、节或章有两三种写法或论证路线时，先定判据，再各写一版、隔离存放、逐项比较，给推荐并标明判断不了的部分，由用户取舍，选中版合回主稿，其余归档并写入决策记录，最后回归。任何阶段出现多个方向、没法凭一句话选定时使用。
---

# 分叉与取舍

任何阶段都可能触发：论证路线有两种、一节有两种组织方式、一个实验结果有两种写法。**能一句话选定的不开分叉**，直接写进决策记录；要开分叉，是因为只有写出来、摆在一起才看得出差别。脚本是 `scripts/alternatives.py`（在项目根运行，`--root` 指定别处），状态在 `.vp/state/forks.json`。

## 流程

**1. 立分叉点。** 写下要决定什么、为什么现在要决定、每个方案的核心思路。范围限于段、节、章（整篇的分叉先拆成章级）。最多 2–3 个方案。

```sh
python <vp-alternatives 目录>/scripts/alternatives.py open --id F1 --question "第 3 章的方法是先讲整体框架还是先讲数据" --why "导师说读起来跳" --scope chapter --target "第3章" --options "A=先框架后数据; B=先数据后框架"
```

**2. 判据先行。** 写任何一版之前先定比较维度，至少 3 条，之后不能改：论证强度与证据支撑、与贡献点的一致性、篇幅与可读性、读者视角、导师偏好、改动成本。不把“我更喜欢”当判据；判据来自论文的目的和学校、导师的要求。

```sh
python <vp-alternatives 目录>/scripts/alternatives.py criteria F1 --set "证据支撑; 与贡献点一致; 篇幅与可读性; 改动成本"
```

**3. 并行试写。** 同一范围、同样深度各写一版，隔离存放，标明“待取舍”。**不碰主稿。**

- Word：在 `variants/` 下建副本（先用 `vp-medium-word` 的备份约定），例如 `variants/F1-A.docx`。
- LaTeX：每版一个 git 分支。

每版写明它向读者承诺了什么（一个论断、一个数字、一个顺序），比较时要用：

```sh
python <vp-alternatives 目录>/scripts/alternatives.py variant F1 --label A --commitments "框架先于数据; 3.1 节给出总图" --file variants/F1-A.docx
```

版本里新增的论断、数字、引用，仍受论断记录和引用核验约束，不因为“只是备选”而放松。AI 参与试写的，照常记 AI 使用记录。

**4. 比较。** 写 `COMPARE.md`（格式见脚本说明）：每条判据下，每一版各一行证据；一节“判断不了”，写 Agent 判断不了、需要作者或导师来判断的部分；一节“推荐”，写推荐哪版和理由。

- 证据是具体的：指出段落、数字、交叉引用、要移动多少内容，不写“更流畅”“更清晰”。
- **必须有判断不了的部分。** 真正的备选方案之间，总有取决于作者意图或导师口味的东西，写成“无”说明没有认真比较。
- 不替用户编造“审稿人会喜欢”之类没有来源的判断。

```sh
python <vp-alternatives 目录>/scripts/alternatives.py compare F1 .vp/artifacts/project/F1-compare.md
```

**5. 取舍：用户决定。** 把比较摆给用户，Agent 的推荐只是推荐。用户可以选一版，也可以都不采用（`none`，保持原稿）。

```sh
python <vp-alternatives 目录>/scripts/alternatives.py decide F1 --choice A --reason "导师倾向框架先行，且 3.1 的总图能直接对应摘要" --by user
```

**6. 合并与归档。** 选中版合回主稿（先备份，Word 在副本上改后按 `vp-medium-word` 的约定替换），然后：

```sh
python <vp-alternatives 目录>/scripts/alternatives.py merged F1 --evidence "备份 .vp/backup/..；第 3 章已替换" --by user
```

**7. 回归。** 合并后对全文做一致性回归：`verify.py sweep`、`citations.py reconcile`、格式检查（见 `vp-assemble` 第 2 步）。结果存成文件作证据；改变了论断的，升级为修订任务。

```sh
python <vp-alternatives 目录>/scripts/alternatives.py regress F1 --evidence .vp/artifacts/project/F1-regression.txt --by user
python <vp-alternatives 目录>/scripts/alternatives.py archive F1
```

`archive` 把问题、候选、判据、各版承诺、结果和理由追加到 `.vp/artifacts/project/decisions.md`，没选中的 Word 副本移进 `variants/archive/F1/`。LaTeX 的分支脚本不删，由用户在决策记录安全之后自己处理。

`alternatives.py list --open` 看未结案的分叉，`gate` 在每个分叉都归档时通过。`vp-assemble` 的总门会调用它。

## 与其他流程的关系

- `vp-propose` 阶段 2 遇到多个可行方向：先用 `vp-brainstorming` 讲清楚要什么；仍然取舍不下，开分叉。结论写进设计文档的“分叉与取舍”一节。
- `vp-restructure` 的备选大纲是结构类的分叉，已有自己的确认字段，不重复开分叉。
- 取舍牵动论断本身（改研究问题、核心论断、范围）时，回到阶段 1 重新定级，不在分叉里悄悄决定。
- 一版里发现范围外的问题，记 `vp-issue-capture`，不顺手改。

## 脚本能做什么、不能做什么

能挡住：判据在版本之后才定、没有承诺的版本、版本放在主稿位置、少于两个方案或多于三个、比较缺某版某条判据的证据、没有“判断不了”、推荐不在候选里或没有理由、没有比较就决定、没有用户的 `--by user`、没合并就回归、没回归就归档、分叉没结案。

不能做到：判断哪一版更好、证据是否真实、`--by user` 是否真是用户说的、合并时是否把对的文字放对了地方。这些靠比较文件里的具体证据、用户的决定和合并后的回归。

来源：流程来自设计文档第 7.5 节，没有借用外部 Skill 的文字或脚本。
