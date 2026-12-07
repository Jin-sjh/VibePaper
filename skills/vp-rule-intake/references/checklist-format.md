# 清单格式

模板入库的权威结果是 `.vp/rules/intake/checklist.json`，同目录的 `checklist.md` 由 `checklist.py render` 生成，给用户确认用。校验用 `scripts/checklist.py validate`。

条款级清单的思路（每条带条款号、检查方式、状态词、阈值缓冲）借鉴 bahayonghang/academic-writing-skills 的 latex-thesis-zh（PolyForm Noncommercial，只借思路，没有复制其文字或代码）。

## 结构

```json
{
  "school": "", "college": "", "major": "", "updated_on": "2026-12-07",
  "standards": { "thesis_structure": "GB/T 7713.1-2025", "references": "GB/T 7714-2015", "references_source": "S1" },
  "sources": [
    { "id": "S1", "kind": "school_template", "path_or_url": "source/学校撰写规范.docx", "date": "2026-09-01", "note": "" }
  ],
  "items": [
    {
      "id": "FMT-001",
      "item": "正文宋体小四，行距 1.5 倍",
      "source": "S1",
      "clause": "撰写规范 第 3.2 条",
      "method": "script",
      "layer": "L1",
      "scope": "全文正文",
      "status": "pending",
      "threshold": { "value": 12, "unit": "pt", "buffer": 0.10 },
      "tags": []
    }
  ],
  "process_items": [
    { "id": "PRC-001", "item": "中期检查", "source": "S2", "clause": "通知第 2 条", "when": "2027-03", "materials": ["中期检查表"], "status": "pending" }
  ],
  "confirmed": false, "confirmed_by": null, "confirmed_on": null
}
```

## 字段

- `id`：前缀按类型，如 `FMT`（格式）、`STR`（结构与篇幅）、`CIT`（引用）、`LNG`（语言与术语）、`AIU`（AI 使用与披露）、`BLD`（盲审版处理），后接三位序号。
- `source`、`clause`：出处。`source` 必须是 `sources` 里登记的 ID；`clause` 写文件里的条款号、页码或标题位置。**没有出处的不写成规则。**没有来源的默认值只能用 `source: "default"` 并带标签 `default_not_school_confirmed`。
- `method`：`script`（脚本能判定）、`module`（由某个载体或检查模块判定，如 Word 样式审计）、`llm`（需要语言模型判断）、`manual`（只能人看，如版面目测）。
- `layer`：`L1` 只给 `method: script`；`L2` 是改到某章节或部分时才加载的规则；`L3` 是全局和专题规则。
- `scope`：适用范围，如“全文正文”“摘要”“参考文献”“第 1 章”。
- `status`：初始 `pending`；检查后为 `PASS`、`FAIL`、`NEEDS-LLM`（脚本给不出结论，转语言模型）、`MODULE`（交给模块检查）、`MANUAL`（等人工）、`SKIP`（本论文不适用，写明原因）。
- `threshold`：脚本判定的数值阈值 `{value, unit, buffer}`，`buffer` 默认 0.10，即 ±10% 内视为接近，报警告而不是失败；样式类阈值（字体、字号）按精确值比对时 `buffer` 写 0。**没有阈值的条目不能用 `script`，退回 `llm`。**
- `metric`：只给 `method: script` 的条目，指明脚本量哪个指标，由载体 Skill 解释。Word 载体已实现 `body_font_size_pt`、`body_line_spacing`、`body_first_line_indent_chars`、`heading1_size_pt`、`heading2_size_pt`、`heading3_size_pt`、`margin_top_cm`、`margin_bottom_cm`、`margin_left_cm`、`margin_right_cm`。script 条目没有 `metric` 时载体核对会把它列为未核对，不算通过。
- `tags`：`default_not_school_confirmed`、`needs_confirmation`（来源不清或不官方，不强制执行，列给用户）、`layout_review`（需要 Word 或 PDF 目视确认的版面项）。

## 流程要求

开题、中期检查、查重、预答辩、送审、答辩、答辩后提交、归档这类节点，只写 `process_items`，不进 `items`，并生成 `.vp/artifacts/project/delivery-checklist.md`（按时间排序，含材料和来源）。时间和材料以学校当年通知为准，通知里没有的不填。

## 确认

用户逐条或分组确认清单后，写 `confirmed: true`、`confirmed_by: "user"`、`confirmed_on`。校验脚本拒绝没有这三项的已确认清单。确认之后清单才写入规则文件；Agent 不得自行补条目。
