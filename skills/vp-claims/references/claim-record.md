# 记录格式

数据模型采用 claude-scholar 的 `research-contract.md`（MIT，固定提交见 `THIRD_PARTY_NOTICES.md`）：研究问题卡、证据记录、论断候选、来源可信度、晋升门、强度规则。本文是中文改写，字段名改成 JSON 键，并加了本仓库自己的脚本规则（标注为“本仓库增加”）。

## 研究问题（`questions`）

| 键 | 含义 |
|---|---|
| `id` | `RQ1`、`RQ2`… |
| `question` | 问题本身 |
| `type` | `exploratory`（探索）、`confirmatory`（验证）、`applied`（应用） |
| `hypothesis`、`why` | 假设、为什么重要 |
| `current_evidence`、`missing_evidence` | 已有的证据、缺的证据 |
| `supports`、`falsifies` | 什么结果会支持它，什么结果会推翻它 |
| `next_action` | 最小的下一步，要比“多读文献”具体 |
| `decision` | `explore`、`read more`、`run experiment`、`stop` |

## 证据记录（`evidence`）

| 键 | 含义 |
|---|---|
| `id` | `ER-YYYYMMDD-简短英文标识-NN`，如 `ER-20261207-latency-01`。同一条证据在下游一律复用同一个 ID，不用 `E1` 这类含糊的名字 |
| `source` | DOI、链接、本地文件路径。**没有来源的不写** |
| `source_type` | `full paper`、`preprint`、`dataset`、`experiment artifact`、`project note`、`abstract-only`、`webpage placeholder` |
| `supports`、`contradicts` | 支持或反对的论断 ID 列表 |
| `method`、`limitation`、`relevance` | 方法或数据集或指标；局限；与本研究的关系 |
| `strength` | `speculative`（推测）、`observed`（观察到）、`supported`（有明确证据）、`strong`（多个证据锚点或统计上严谨的项目证据） |

### 来源可信度

- 完整论文、预印本：写明方法、数据集、指标、局限后，可以支撑 `observed`、`supported`、`strong`。
- 数据集、实验产物：写明分析单位、指标、来源、分析局限后，可以支撑项目自己的论断。
- 项目笔记：可以支撑假设和计划，不能支撑“文献表明”这类论断。**本仓库增加**：脚本把它的强度上限定为 `observed`。
- 仅摘要、网页占位：只能用于发现和“待读”。**本仓库增加**：脚本把它的强度上限定为 `speculative`；文献里只读过摘要的，在 `literature.md` 标“仅摘要”，不能当作论断的证据。

## 论断（`claims`）

| 键 | 含义 |
|---|---|
| `id`、`text`、`question` | `C1`…；论断文字；对应的研究问题 |
| `status` | `hypothesis`（假设）、`candidate`（候选）、`formal`（正式）、`discarded`（丢弃） |
| `strength` | 同证据的四级 |
| `evidence` | 证据 ID 列表 |
| `allowed_wording`、`forbidden_wording` | 允许的措辞；禁用的更强措辞 |
| `uncertainty`、`next_check` | 不确定的地方，含反对证据；下一步检查什么 |
| `decision` | `keep`、`weaken`、`revise`、`discard` |
| `history` | 强度变化记录：`{on, from, to, evidence}`。升级必须带证据 **（本仓库增加）** |
| `planned_evidence` | 研究设计阶段预设的证据，见 `vp-study-design` |
| `where_in_paper` | 论文里出现这条论断的位置，如“摘要”“第 4.2 节” |
| `support_status` | 已有内容起点的诊断标签：`有证据`、`证据不足`、`无证据`、`证据与论断不一致` |
| `confirmed_by`、`confirmed_on` | 正式论断的用户确认 |

## 诊断标签的来源

`support_status` 前三个对应 re-paper-writing 的 `claim-evidence-map`（MIT）的 `supported`、`partially-supported`、`needs-evidence`，第四个“证据与论断不一致”是本仓库增加的，用于证据存在但说的不是这件事。没有清晰锚点的论断不得留在“有证据”。证据不足时优先收窄论断，而不是拉伸对证据的解释。

## 强度规则

- 不得在没有点名证据的情况下升级强度。
- 摘要、引言、结论是主张最集中、最容易写过头的位置，诊断时先查这三处。
