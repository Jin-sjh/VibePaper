---
name: vp-version
description: 论文版本管理（发版式）：每个归档任务记为当前版本下的一条 change，只在改动较大或用户要求时才推一个版本并快照文稿和状态；要回到旧版时恢复，并把之后变动过的论断和引用标为待重新核验。改稿改动大了、想存一个“导师意见后”“送审版”这样的节点、想退回某一版或对比两版时使用。
---

# 版本管理

改稿难免要回到旧版，但不为每次修改建一个版本。借软件发版的做法：

- **change**：每个归档的任务（含小问题修复、结构重组）记为当前版本下的一条 change，只存元数据，不存文件。
- **version**：改动累积到较大，或用户要求时才推一个。推版本才做快照：论文主文件（可加图片、数据目录）和 `.vp/state/` 一起存下。名字由用户起，如“导师第一轮意见后”“送审版”，不用语义化版本号。
- **未发布**：当前版本之后的 change 都算未发布。

脚本是 `scripts/version.py`（在项目根运行，`--root` 指定别处），记录在 `.vp/state/versions.json`，快照在 `.vp/versions/`。**版本号 v1、v2 由脚本按顺序给**；用户的名字和说明写进 `--name`、`--note`。

## 平时：记 change

- 任务归档时，`archive.py` 自动调用 `version.py from-task`，不需要手工做。
- 小问题修复（`vp-fix`）和结构重组（`vp-restructure`）没有任务目录，完成后手工记：

```sh
python <vp-version 目录>/scripts/version.py change add --source "<来源>" --summary "改了什么" --level L1 --kind fix
python <vp-version 目录>/scripts/version.py change list          # 未发布的 change；--all 看全部
```

每次记完，脚本会顺带告诉你要不要建议发版。

## 提醒：只建议，不自动推

满足任一条件时脚本打印 `SUGGEST A VERSION`：做过结构重组；累计 L3 及以上的 change 达到阈值（默认 3，`version.py config --threshold N` 调整）；`version.py remind --before submit|respond|defense` 时还有未发布的 change。

**看到提醒就向用户说一句“改动已经比较大，要不要推一个版本”，用户说要才推；说不要就继续，不再追问同一批改动。** 用户也可以随时自己要求推。

## 推版本

先问用户版本叫什么、一句话说明（用户的原话），原因是 `large`（改动大）或 `requested`（用户要求）：

```sh
python <vp-version 目录>/scripts/version.py cut --name "导师第一轮意见后" --note "按导师 5 条意见改完第 3、4 章" --reason requested --by user
```

论文主文件取 `.vp/manifest.json` 的 `paper.mainFile`，也可 `--file` 指定；LaTeX 主文件用 `\input`、`\include`、`\bibliography` 引入的章节和 `.bib` 会自动一并存下并在输出里列出；图、数据目录要一并存的加 `--include 目录`。Word 文件在 Word 里打开时复制可能失败，让用户先保存并关闭。**不是 `--by user` 就不推。**

`version.py list` 看所有版本和未发布数量，`show v2` 看某个版本含哪些 change。

## 对比

```sh
python <vp-version 目录>/scripts/version.py diff v1          # v1 对现在
python <vp-version 目录>/scripts/version.py diff v1 v2
```

按论断级别对比（新增、删除、变动的论断和引用），加标题层面的差异，以及两版之间有哪些 change。不做逐字符的 `.docx` 对比；要看某一段怎么改的，打开两版快照里的文稿自己看（`.vp/versions/<版本>/files/`）。

## 恢复到旧版

**先预览，再恢复，每一步都让用户看到后果：**

```sh
python <vp-version 目录>/scripts/version.py restore v1                 # 只预览，什么都不改
```

预览会列出：将丢弃的 change（该版本之后的全部，含未发布的）、恢复后要重新核验的论断和引用、还开着的任务。把这些给用户看，用户确认后：

```sh
python <vp-version 目录>/scripts/version.py restore v1 --by user
```

恢复做这些事：先把当前文稿和状态存进 `.vp/versions/_safety/<时间>/`（误操作可以找回）；文稿和 `.vp/state/` 一起退回；被丢弃的 change 标为 `reverted`，仍保留在历史里；当前基线改为 v1，下一次推的版本以它为父版本；**该版本之后变动过的论断和引用标为待重新核验**。

恢复后：

```sh
python <vp-version 目录>/scripts/version.py reverify list
python <vp-version 目录>/scripts/version.py reverify done claim:C3 --note "重新核对了证据 ER-…" --by user
python <vp-version 目录>/scripts/version.py gate
```

逐项重新核验（论断回到 `vp-claims` 的晋升门，引用回到 `vp-citation-check`），用户确认一项清一项。`gate` 在全部清除之前不通过，`vp-assemble` 的终检会调用它，所以不会在状态与文稿对不上的情况下放行。

恢复时有进行中的任务，脚本会列出来：它们是照着旧状态开的，恢复后让用户决定继续、改还是放弃。

## 不做什么

分支、合并、多人协作：需要时用用户自己的 git 或网盘。与 `vp-alternatives` 互不冲突：并行试写的副本是一次取舍里的临时文件，不是版本。恢复不会删除任何已推的版本，也不会动论文主文件以外、没有 `--include` 的文件。

## 脚本能做什么、不能做什么

能挡住：没有 `--by user` 的推版本、恢复、清除标记；缺名字或说明；缺文稿或文稿在项目外；同一来源重复记 change；缺摘要的 change；快照与原文件哈希不一致；快照缺文件时的恢复（恢复前就拒绝，不改任何东西）；恢复后标记没清完就过 `gate`。

不能做到：判断改动是否“大到该发版”（只按条件提醒）、`--by user` 是否真是用户说的、某个论断重新核验得对不对、Word 没保存的内容（快照只存磁盘上的文件）。

来源：设计文档 §7.6，没有借用外部 Skill 的文字或脚本。
