---
name: vp-ai-ledger
description: AI 使用记录：每次 AI 改动论文文本都记录位置、类型、工具、是否触及数字引用论断，用户审阅后标记，交付前据此生成披露声明草稿，并检查每个开始写作的任务都有记录。阶段 4 每次 AI 改动文本之后、收尾阶段生成披露声明、最终完整性门检查时使用。
---

# AI 使用记录与披露声明草稿

记录在 `.vp/state/ai-ledger.json`，脚本是 `scripts/ledger.py`（`--file` 改位置，`--root` 改项目根）。谁改文本谁记：Agent 每次改完就记一条，不攒到最后；脚本看不到没记过的改动。

## 记录

```sh
python <vp-ai-ledger 目录>/scripts/ledger.py add --task <任务名> --kind rewrite --where "第 3 章 3.2 节第 2 段" --tool "<工具名>" --what "改写论证顺序，未加新内容" --touches none
```

- `kind`：`drafting` 撰写、`rewrite` 改写、`language` 语言润色、`translation` 翻译、`structure` 结构调整、`summary` 文献或材料摘要、`analysis` 数据分析或代码、`figure` 图表、`other`。
- `where` 写到段或节；整章都动写“第 N 章（全章）”。
- `touches` 必须明确：`numbers`、`citations`、`claims` 里的几项，或 `none`。**没动就写 none，不留空。** 判断不准时按动了写。
- 小问题流程（`vp-fix`）和结构重组没有任务目录：省略 `--task`，脚本记为“小问题”。
- 一个任务里没有用 AI 改文本：`add --none --task <任务名>`，让门禁知道不是漏记。
- 触及数字、引用、论断的条目，改完要用户审阅，审阅后：`review <ID> --by user`。只在用户确实看过那处改动之后才运行。

语言润色类改动还要用 `vp-fix` 的 `invariants` 做“数字、引用、交叉引用、术语没变”的检查，把结果写进 `--what`。

## 检查与披露

```sh
python <vp-ai-ledger 目录>/scripts/ledger.py gate --tasks
python <vp-ai-ledger 目录>/scripts/ledger.py disclosure --out .vp/artifacts/project/ai-disclosure-draft.md
```

- `gate`：字段齐全；触及数字、引用、论断的条目已由用户审阅；`--tasks` 还检查每个已开始写作的任务（含已归档）都有记录或“没用 AI”。其余未审阅的条目给警告。
- `disclosure` 生成披露声明**草稿**，只含记录里有的事实，没审阅的条目标“待作者确认”。草稿交用户审阅和修改；**声明由用户确认后才算数，Agent 不替用户声明。** 学校对 AI 使用有更严规定时，以模板入库抽出的规则为准，按其要求的措辞改写。
- `summary` 按类型和位置汇总，阶段小结里用。

## 在流程里的位置

阶段 4 每次 AI 改动文本之后记一条；阶段 5 前核对本任务有记录；收尾阶段第 4 步生成草稿；最终完整性门要求 `gate --tasks` 通过。

## 脚本能做什么、不能做什么

能挡住：字段缺失、`touches` 没明确、风险条目没有用户审阅、开始写作的任务没有任何记录。

不能做到：发现没有被记录的 AI 改动；判断 `touches` 填得对不对；判断披露措辞是否满足学校要求。靠记录习惯、用户抽查和学校规则。
