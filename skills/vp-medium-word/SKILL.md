---
name: vp-medium-word
description: 论文用 Word 写时的载体适配：只读检查 .docx（大纲、样式、页面、字段、批注、隐藏格式风险）、生成只读文本镜像、固定基线并比对标题漂移、核对学校模板里能量化的格式条款、改动前做带校验的备份。论文主文件是 .docx 时，读文件、诊断格式、盘点已有内容、做格式核对都用它。
---

# Word 载体

本 Skill 把 `.docx` 变成流程能读、能核对的东西，**不修改论文主文件**。写回 Word 的方式见 [能力与边界](references/capabilities.md)。脚本只用 Python 标准库，在项目根运行：

`python <本 Skill 的目录>/scripts/docx_inspect.py <子命令> ...`（Claude Code 下目录是 `.claude/skills/vp-medium-word`）

## 1. 先备份，再读

1. 论文主文件是用户的活文件。第一次读之前运行 `backup <docx>`，把带时间戳的副本放进 `.vp/backup/`，脚本会核对副本哈希。已有备份且哈希与当前文件一致时不用重做。
2. 用户可能同时开着 Word 编辑；脚本只读，但读到的是保存过的版本。让用户确认已保存再读。

## 2. 读什么用什么

| 要知道的 | 子命令 | 用在哪 |
|---|---|---|
| 章节结构、各节字数 | `outline` | 内容盘点、结构检查、分章统计 |
| 用到哪些样式，字体字号行距 | `styles` | 模板入库的样式观察、现状诊断 |
| 页面尺寸、页边距、页眉页脚、页码 | `page` | 模板入库、格式核对 |
| 目录、交叉引用、题注编号、文献管理器引用、批注、修订、公式、文本框 | `fields` | 判断引用是自动还是手写；判断文本镜像会丢什么 |
| 导师或评审批注及其锚定的原文 | `comments` | 意见回应的输入 |
| 隐藏格式风险 | `audit` | 现状诊断；风险项含义见 [审计项](references/audit-flags.md) |
| 只读文本 | `mirror --out <文件>` | Agent 读全文；有 pandoc 用 pandoc，没有用内置版 |

读 `mirror` 的结果时先看 `engine` 和 [文本镜像丢什么](references/pandoc-loss.md)：镜像只用来读和定位，**永远不改镜像再当作论文**。

## 3. 固定基线与标题漂移

已有内容起点的“基线固定”用 `snapshot <docx> --out .vp/artifacts/project/baseline.json`：记录文件哈希、大纲、页面、字段计数。之后任何阶段用 `diff-outline <基线 json 或 docx> <当前 docx>` 比对标题：被删、新增、改名或改级。标题变化是重组、改稿的信号，不是默认错误；它要对得上任务清单里的某一项，对不上就停下问用户。

## 4. 核对模板里能量化的条款

模板入库清单里 `method: script` 的条目带 `metric` 时，运行 `check <docx> .vp/rules/intake/checklist.json`：

- 已实现的 `metric`：`body_font_size_pt`、`body_line_spacing`（倍数）、`body_first_line_indent_chars`、`heading1_size_pt`、`heading2_size_pt`、`heading3_size_pt`、`margin_top_cm`、`margin_bottom_cm`、`margin_left_cm`、`margin_right_cm`。
- 结果是 PASS、FAIL 或 NEEDS-LLM。落在缓冲区内的 PASS 带 “near” 说明，按警告报告。章节之间取值不一致时给 NEEDS-LLM 并写出各个取值，不取平均。
- 清单里没有 `metric` 的 script 条目会列在 `not_checked`，不会被当成通过。字体名、页眉页脚内容、版面目测这类条目走 `module` 或 `manual`，由 `styles`、`page` 的输出加人工判断。
- `FAIL` 的条目只报告，不自动改文档。

## 5. 边界与降级

- 只处理 `.docx`。`.doc` 请用户先另存为 `.docx`；`.docm`、受密码保护的文件不读，告诉用户。
- 脚本读样式靠 `styles.xml` 的继承链加直接格式，**读不出 Word 实际排版结果**（分页、自动编号的显示值、字体回退）。版面类结论标 `layout_review`，请用户在 Word 里目视确认。
- 没有 Python 时本 Skill 的脚本都不能用，Agent 直接读文件内容并在执行记录里登记降级；没有 pandoc 时用内置镜像，表格、公式、脚注、文本框不在其中。
- 写回 Word 的能力见 [能力与边界](references/capabilities.md)：本版本不提供自动写回。

## 完成标准

本次用到的每个子命令都有实际输出；备份已存在且哈希核对过；`audit` 的风险项和 `check` 的 FAIL 已列给用户，不自行改文档。
