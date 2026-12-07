---
name: vp-claims
description: 建立和维护论文的论断与证据记录：研究问题卡、证据记录、论断候选，以及候选晋升为正式论断的五点晋升门。写贡献点、给论断配证据、判断一句话能不能写进论文、检查有没有悄悄加强论断时使用。
---

# 论断与证据

论文里“主张了什么、凭什么主张”只有一个权威记录：`.vp/state/claims.json`。其他文件（`claims.md`、诊断表、各任务的提案）都从它派生或引用它。脚本只读这个 JSON，不解析自由文本。

字段、来源可信度、强度规则见 [记录格式](references/claim-record.md)，空白起点见 [模板](assets/claims-template.json)。脚本在项目根运行：

`python <本 Skill 的目录>/scripts/claims.py <validate|gate|design|summary|render> [文件]`（Claude Code 下目录是 `.claude/skills/vp-claims`）

## 1. 怎么用

| 场景 | 做法 |
|---|---|
| 一个模糊想法变成研究方向 | 写研究问题卡（`questions`）。字段都填，“什么会推翻它”不能空 |
| 读到一条能用的文献或得到一个结果 | 先写证据记录（`evidence`），再让论断引用它。没有来源的证据不写 |
| 想在论文里写一句主张 | 先写成论断候选（`claims`，状态 `candidate`），写明允许措辞和**禁用的更强措辞** |
| 论断的强度要升高 | 在 `history` 追加一条：从哪级到哪级、凭哪些证据。不能直接改 `strength` |
| 论断要成为正式贡献点 | 运行 `gate <ID>`，五点全过，再由用户确认，写 `status: formal`、`confirmed_by: user`、`confirmed_on` |
| 想法没有证据支撑 | 保持 `hypothesis`，它可以存在，但不能被润色成正文里的结论 |

## 2. 五点晋升门

`gate` 逐点输出 PASS 或 FAIL，任一点 FAIL 就不能是 `candidate` 或 `formal`：

1. 至少有一条证据记录。
2. 来源类型够强：强度高于 `observed` 的论断，至少要有一条完整论文、预印本、数据集或实验产物。
3. 强度没有悄悄升级：论断强度不高于它的证据所能承载的，`strong` 要两条以上证据；`history` 里每次升级都写了证据，且最后一条落在当前强度。
4. 允许措辞和禁用的更强措辞都写了。
5. 有反对的证据时，写在 `uncertainty` 里保留，不删除。

## 3. 谁来写，谁来确认

- Agent 起草记录，并运行 `validate`；`validate` 不通过的记录不得当作结果交付。
- **正式论断必须用户确认**，脚本拒绝没有 `confirmed_by: user` 的 `formal`。Agent 不替用户确认。
- 已有内容起点：诊断阶段给每条论文里实际存在的主张填 `support_status`（有证据、证据不足、无证据、证据与论断不一致），含义见记录格式。
- 论断改了强度、措辞或被丢弃，同一次改动里同步更新 `history`、引用它的 `where_in_paper` 和 `claims.md`（`render` 重新生成）。

## 4. 输出与降级

- `render --out .vp/artifacts/project/claims.md` 生成给人看的表。
- `summary` 给出各状态和强度的计数，以及需要关注的论断（未过门、预设证据拿不到）。
- 没有 Python 时，按记录格式手写 `claims.md` 并逐条自查五点，在执行记录里登记“降级为人工核验”。

## 完成标准

`validate` 输出 OK；每个 `candidate` 和 `formal` 论断的 `gate` 全过；正式论断都有用户确认；没有无来源的证据。
