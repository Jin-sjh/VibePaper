# 核验记录格式（verdicts.json）

`verify.py packet` 生成骨架，核验者和主执行者填写，`verify.py gate` 检查。

```json
{
  "verifier": "subagent",
  "fresh_context": true,
  "date": "2026-12-07",
  "claims": [
    {"id": "C1", "supported": "yes", "wording_exceeds": false, "tier": "none",
     "evidence": "doi:10.1/x 第 5 页表 2：延迟 41ms→33ms", "adjudication": "确认",
     "reason": "数字与来源一致，措辞限定在测试集上",
     "overrule_evidence": "", "handled": false, "handled_note": "", "kept_by_user": null}
  ],
  "findings": [
    {"id": "R1.2", "adjudication": "否定", "evidence": "5.1 节第 3 句已写明限定在测试集上",
     "reason": "审稿意见读漏了限定语", "handled": false, "handled_note": "", "kept_by_user": null}
  ],
  "checks": [
    {"name": "consistency", "result": "pass", "evidence": "verify.py sweep thesis.txt：无重复题注和悬空引用", "confirmed_by": ""},
    {"name": "citation", "result": "degraded", "evidence": ".vp/backup/citation-manual-20261207.md", "confirmed_by": "user"},
    {"name": "numbers", "result": "pass", "evidence": "第 4.3 节数字对 results/ablation.csv，逐项相符", "confirmed_by": ""},
    {"name": "format", "result": "pass", "evidence": "docx_inspect.py check thesis.docx checklist.json：全部通过", "confirmed_by": ""}
  ]
}
```

## 字段

- `verifier`：`subagent`、`new-session` 或 `user`。`fresh_context`：核验者没有见过草稿和写作推理时才是 true。
- `claims[].supported`：`yes`、`partial`、`no`、`cannot-verify`。`wording_exceeds`：true 或 false。`tier`：`none`、`HIGH`、`MED`、`LOW`、`EXPLAINED`。
- `claims[].adjudication`、`findings[].adjudication`：`确认`、`否定`、`降级`。含义见 SKILL.md 的表。
- `overrule_evidence`：裁定为确认、但核验者发现了问题（`supported` 不是 yes、措辞超出、或 tier 是 HIGH、MED、LOW）时必填。
- `handled` 加 `handled_note`：已在论文里处理，写明改了哪里。`kept_by_user`：用户明确保留不改，写 `{"on": "日期"}`。
- `findings` 覆盖 `triage.json` 的每一条意见；没有外来意见的任务可以是空列表。
- `checks` 四项必须齐：`consistency`、`citation`、`numbers`、`format`。`degraded` 要 `confirmed_by: "user"` 并有 `evidence`。

## 严重度的使用

- HIGH：编造的引用、与来源直接矛盾。在处理之前不得说论文“已核验”。
- MED：重试或补一份本地副本后重新核验。
- LOW：来源确实读不到；论断不一定错，只是没人独立确认。向用户列出并写进阶段小结。
- EXPLAINED：数字或方向上的差异，作者已经写下具体可辩护的替代解释（另一个版本、设定、样本、取整规则）。含糊的“版本不同”“取整”不算。
