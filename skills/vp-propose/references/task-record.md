# 任务记录格式

任务目录 `.vp/tasks/<任务名>/`。任务名只用字母、数字、汉字和连字符，不能叫 `archive`。

## task.json

脚本读写，不手工改 `stages`。

```json
{
  "name": "ch3-latency-claim",
  "kind": "claim",
  "level": "L2",
  "created": "2026-12-07",
  "targets": ["C1"],
  "backup": ".vp/backup/thesis-20261207-1030.docx",
  "stages": {"1": {"confirmed_by": "user", "confirmed_on": "2026-12-07"}},
  "advisor_confirmed": {"reported_by": "user", "on": "2026-12-07"}
}
```

- `kind`：`claim` 或 `revision`。`level`：L2、L3、L4。
- `targets`：本任务涉及的论断 ID，对应 `.vp/state/claims.json`。修订任务也可以填。
- `stages`：已由用户确认的阶段，键是阶段号 1–7。阶段 1–4 由 `task.py`、阶段 5 由 `verify.py`、阶段 6–7 由 `archive.py` 写入。

## triage.json（修订任务）

```json
[
  {"id": "R1.1", "text": "第三章实验样本量偏小", "anchor": "3.2 节第 2 段", "triage": "接受",
   "reason": "", "checked": true},
  {"id": "R1.2", "text": "结论过强", "anchor": "5.1 节", "triage": "反驳",
   "reason": "5.1 节第 3 句已写明限定在测试集上，见表 4-2", "checked": true}
]
```

- `id` 形如 `R1.2`：第 1 份意见的第 2 条。
- `triage`：接受、澄清、反驳。澄清和反驳必须有 `reason`。
- `checked`：只在对照论文实际内容核实后写 true。
- 每个 `id` 必须在 `proposal.md` 里出现。

## tasks.md

```md
- [ ] T1 补充消融实验
  - Files: 第 4 章 4.3 节；results/ablation.csv
  - Steps: 跑三组对照，写 4.3 节
  - Verify: 4.3 节数字与 results/ablation.csv 一致；全文引用核验通过
  - Depends: 无
```

- 行首必须是 `- [ ] T<数字>`，完成改成 `- [x]`。子项缩进，键是 `Files`、`Steps`、`Verify`、`Depends`。
- `Files` 和 `Verify` 必填且不含“待填”。`Depends` 写任务编号，用逗号分隔，无依赖写“无”。

## 其余文档

`verification.md` 按验证记录模板；`knowledge.md` 按经验记录模板；`verdicts.json` 的格式见 `vp-verify`；响应文档 `response.md` 见 `vp-archive`。
