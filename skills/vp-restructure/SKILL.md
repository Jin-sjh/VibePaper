---
name: vp-restructure
description: 结构重组流程：备份，反向大纲，诊断缺失、重复、顺序和论断无证据，建备选大纲等用户确认，再拆分、合并、移动，最后全文回归。章节顺序不对、内容重复、要拆分或合并章节、论证主线乱时使用。
---

# 结构重组

一个独立的中等流程，比小问题重、比七阶段轻。记录放在 `.vp/artifacts/project/restructure/<日期>-<名称>/`：`plan.json`、`reverse-outline.md`、`diagnosis.md`、`regression.md`，Word 另有 `move-sheet.md`。脚本是 `scripts/restructure.py`。

**如果重组会改变论断本身，停下，升级为修订任务**（`vp-propose`）。重组只动位置和组织，不动论断、数字、引用。

## 步骤

1. **备份**。Word：`vp-medium-word` 的 `backup`；LaTeX：Git 提交。把备份路径或提交号写进 `plan.json` 的 `backup`。**备份之前不移动任何东西。** 同时取一份重组前的文本存进记录目录：Word 用 `vp-medium-word` 的 `mirror`，LaTeX 用 `vp-medium-latex` 的 `mirror`。
2. **反向大纲**（模板见 [反向大纲模板](assets/reverse-outline-template.md)）：先章节层，再逐章段落层。每个段落只写它实际传达的一个信息，与上一段的关系只用 cause、contrast、consequence、refinement、example 五种；对不上的是跳跃，一个段落有两个信息要拆分，追溯不到章节目标的要移走或删除。
3. **诊断**（[诊断模板](assets/diagnosis-template.md)）：缺失、重复、顺序、论断无证据。论断对不对证据，查 `.vp/state/claims.json` 的 `support_status`。只描述问题，不改论文。
4. **备选大纲，等用户确认**：至少两个，各写代价（要移动哪些段落、牵动哪些交叉引用），给推荐和理由，**标明判断不了的部分**。备选大纲之间取舍不下、需要先弄清用户到底要什么时，才用 `vp-brainstorming`。用户选定后把确认的标题顺序写进 `plan.json` 的 `headings`，写 `confirmed_by: user` 和日期。用户确认之前不动稿。
5. **拆分、合并、移动**。
   - LaTeX：直接移动文本块，每一步一个提交。
   - Word：**只读载体，不自动写回**。写成逐项的 `move-sheet.md`（把哪一段从哪里移到哪里，编号和交叉引用怎么改），多设一次人工确认，由用户在 Word 里用修订模式操作；Word 的目录、题注、交叉引用是域，移动后要更新域并核对。
6. **回归**（[回归模板](assets/regression-template.md)）。拿到重组后的文本后（论文拆成多个 `.tex` 文件时用 `mirror` 的输出，不用单个 `.tex`）：

```sh
python <vp-restructure 目录>/scripts/restructure.py check-plan <plan.json> <重组后的文本>
python <vp-restructure 目录>/scripts/restructure.py paragraphs <重组前的文本> <重组后的文本>
```

   `check-plan` 查标题顺序是否与确认的大纲一致（忽略编号）；`paragraphs` 查纯移动是否一个段落不少、不多、不改（有意的拆分、合并、改写会显示出来，逐条写进 `regression.md` 并请用户确认）。再跑标题漂移对账、题注扫描、引用对账、`audit`，见回归模板。摘要、绪论、结论要与新顺序一致，人工读。
7. **门禁**：

```sh
python <vp-restructure 目录>/scripts/restructure.py gate <记录目录>
```

   通过后输出阶段小结（产物、验证、未解决、下一步），等用户确认；项目是 Git 仓库时按提交约定提交。

## 记入版本

重组结束、回归通过后，记一条 change（`--kind restructure`）。它会触发 `vp-version` 的发版提醒；是否推新版本由用户决定：

```sh
python <vp-version 目录>/scripts/version.py change add --source "<重组名>" --summary "拆分了第3章" --kind restructure
```

## 脚本能做什么、不能做什么

能挡住：没有备份记录、重组声明改了论断、没有用户确认的大纲、记录文件缺失或占位没清、重组后标题与确认的大纲不符、纯移动时段落丢失、重复或被改。

不能做到：判断新结构是否更好；检查移动后的论证是否仍然连贯；检查图表编号是否按新顺序重排（题注扫描只报重复、悬空和缺号）。标题对不上、文本镜像损耗（域、批注、文本框）都会影响比对，镜像覆盖不到的部分要直接读原文件。
