# 记录格式

`.vp/state/claims.json` 有三张表：`questions`（要回答什么）、`evidence`（手里有什么）、`claims`（据此主张什么）。三者靠 ID 互相引用，`claims.py validate` 检查引用是否都存在。

下面每张表的“校验”一列写脚本检查什么；写“无”的字段只给人读，脚本不看内容。键名和取值是英文，因为脚本按字面比对，不要翻译或改写。

## 研究问题（`questions`）

| 键 | 含义 | 校验 |
|---|---|---|
| `id` | `RQ1`、`RQ2`… | 不重复 |
| `question` | 问题本身 | 不能空 |
| `type` | `exploratory`（探索）、`confirmatory`（验证）、`applied`（应用） | 只能取这三个 |
| `hypothesis`、`why` | 假设；为什么重要 | 无 |
| `current_evidence`、`missing_evidence` | 已有的证据；还缺的证据 | 无 |
| `supports`、`falsifies` | 什么结果支持它；什么结果推翻它 | 无 |
| `next_action` | 最小的下一步，要比“多读文献”具体 | 无 |
| `decision` | `explore`、`read more`、`run experiment`、`stop` | 只能取这四个 |

`falsifies` 脚本不查，但必须填：写不出什么结果会推翻它的，还只是主题，不是问题。

## 证据（`evidence`）

| 键 | 含义 | 校验 |
|---|---|---|
| `id` | `ER-YYYYMMDD-英文短标识-NN`，如 `ER-20261207-latency-01` | 格式；不重复 |
| `source` | DOI、链接或本地文件路径 | 不能空：**没有来源的证据不写** |
| `source_type` | 见下表 | 只能取表里的七种 |
| `strength` | `speculative`（推测）、`observed`（观察到）、`supported`（有明确证据）、`strong`（多个锚点或统计上严谨） | 不超过来源类型的上限 |
| `supports`、`contradicts` | 支持或反对的论断 ID 列表 | 所列 ID 必须是已有的论断 |
| `method`、`limitation`、`relevance` | 方法、数据集或指标；局限；与本研究的关系 | 无 |

同一条证据在提案、核验记录、响应文档里一律用同一个 ID，不另起 `E1` 这类名字。

### 来源类型决定强度上限

| `source_type` | 是什么 | 最高强度 | 能支撑什么 |
|---|---|---|---|
| `full paper`、`preprint` | 读过全文的论文、预印本 | `strong` | 任何论断；要写明方法、数据集、指标、局限 |
| `dataset`、`experiment artifact` | 数据集、自己的实验产物 | `strong` | 本项目自己的论断；要写明分析单位、指标、分析的局限 |
| `project note` | 项目笔记、讨论记录 | `observed` | 假设和计划；撑不起“文献表明” |
| `abstract-only` | 只读过摘要 | `speculative` | 只用来发现线索，标记“待读” |
| `webpage placeholder` | 还没核实的网页 | `speculative` | 同上 |

只读过摘要的文献，在 `literature.md` 里也标“仅摘要”，读完全文再改类型。

## 论断（`claims`）

| 键 | 含义 | 校验 |
|---|---|---|
| `id`、`text` | `C1`…；论断文字 | 不重复；不能空 |
| `question` | 对应的研究问题 ID | 必须存在 |
| `status` | `hypothesis`（假设）、`candidate`（候选）、`formal`（正式）、`discarded`（丢弃） | 取值；`candidate` 和 `formal` 必须过晋升门 |
| `strength` | 同证据的四级 | 取值；晋升门第 3 点 |
| `evidence` | 证据 ID 列表 | 所列 ID 必须存在 |
| `allowed_wording`、`forbidden_wording` | 正文里可以用的措辞；禁用的更强措辞 | 晋升门第 4 点：两项都要有 |
| `uncertainty` | 不确定的地方，含反对的证据 | 晋升门第 5 点：有反对证据时不能空 |
| `history` | 强度变化记录，每条 `{on, from, to, evidence}` | 晋升门第 3 点：升级要带证据，最后一条落在当前强度 |
| `decision` | `keep`、`weaken`、`revise`、`discard` | 取值 |
| `confirmed_by`、`confirmed_on` | 用户确认 | `formal` 必须是 `confirmed_by: user` 且有日期 |
| `support_status` | 现状诊断的标签，见下 | 只能取四个标签 |
| `planned_evidence` | 预设的证据，每条 `{type, criterion, section, available}` | `design` 子命令：`candidate` 和 `formal` 至少一条，四项都填，`available` 写 `true` 或 `false` |
| `next_check`、`where_in_paper` | 下一步检查什么；论文里出现的位置，如“摘要”“第 4.2 节” | 无 |

晋升门的五点及其含义在 `vp-claims` 的 SKILL 第 2 节，这里不重复。

### 强度怎么变

- 论断的强度不高于它引用的证据里最强的一条；`strong` 至少要两条证据。
- 要升级，在 `history` 追加一条并写明凭哪些证据，再改 `strength`。只改 `strength` 不记 `history`，晋升门不通过。
- 降级和丢弃随时可以，同样记一条。

### 现状诊断的标签（`support_status`）

已有内容起点里，给论文中实际写出来的每条主张贴一个：

| 标签 | 什么时候用 |
|---|---|
| `有证据` | 能指到具体的证据锚点（图、表、数据、引文的具体位置） |
| `证据不足` | 有证据，但只够撑一部分，或强度不够 |
| `无证据` | 找不到任何支撑 |
| `证据与论断不一致` | 证据存在，但说的不是这件事 |

指不出锚点的不留在 `有证据`。证据不足时先把论断收窄，而不是把证据往宽里解释。

摘要、引言、结论是主张最集中、最容易写过头的地方，诊断时先查这三处。

## 来源

三张表的划分和字段、来源类型与可信度的对应、强度四级借自 galaxy-dawn/claude-scholar 的 `research-contract.md`（MIT）；诊断标签的前三个借自 research-equality/re-paper-writing 的 `claim-evidence-map`（MIT）。强度上限、`strong` 需两条证据、升级必须带证据、第四个诊断标签、全部校验规则和本文的文字是本仓库自己的，见仓库根目录 `THIRD_PARTY_NOTICES.md`。
