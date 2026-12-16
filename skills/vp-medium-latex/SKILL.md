---
name: vp-medium-latex
description: 论文用 LaTeX 写时的载体适配：只读检查源文件（大纲、交叉引用、引用键与 .bib 对账、风险项）、生成只读文本镜像、固定基线并比对标题变化、带校验的备份、不开 shell-escape 的编译包装。论文主文件是 .tex 时，读文件、诊断、盘点已有内容、查引用和编号、编译检查都用它。
---

# LaTeX 载体

本 Skill 让 `.tex` 项目能被流程读、查、编译，**不修改论文源文件**。只写内容层：正文改动由主执行者在 `.tex` 里直接做，文档类、样式文件、学校模板不动，除非用户明确要求并走修订任务。脚本只用 Python 标准库，在论文项目的根运行：

`python <本 Skill 的目录>/scripts/latex_inspect.py <子命令> main.tex ...`（Claude Code 下目录是 `.claude/skills/vp-medium-latex`）

能力与降级见 [能力与边界](references/capabilities.md)。

## 1. 先备份，再读

1. 有 git 的先看论文文件（`.tex`、`.bib`、图和数据）相对 HEAD 有没有未提交的改动：有就让用户先提交；只有论文以外的文件不干净（如未跟踪的 `SKILLS-INDEX.txt`）不挡。备份以 git 提交为准，提交由用户同意后做。
2. 没有 git 或要多一道保险：`backup main.tex` 把主文件、所有 `\input`/`\include` 的文件、`.bib`、`.cls`、`.sty`、`.bst` 打包进 `.vp/backup/`，打包后逐个核对哈希。
3. 备份在第一次改动之前，不在之后。

## 2. 读什么用什么

| 要知道的 | 子命令 | 用在哪 |
|---|---|---|
| 章节结构、各节字数、每节在哪个文件 | `outline` | 内容盘点、结构检查、分章统计 |
| 引用了不存在的 `\label`、重复和没人引用的标签 | `labels` | 编号和交叉引用检查 |
| `\cite` 的键在不在 `.bib`、重复键、没被引用的条目 | `cites` | 与 `vp-citation-check` 的对账 |
| 风险项 | `audit` | 现状诊断；含义见下 |

退出码：`labels` 有缺失或重复的标签、`cites` 有缺失的键或 `.bib` 文件、`audit` 有任何风险项时为 1，否则 0；`compile` 没有编译器时为 2（降级）。退出码 1 是“有东西要看”，不是脚本坏了，要把输出读完再回答。
| 只读文本，展开所有 `\input` | `mirror --out <文件>` | Agent 读全文；丢什么见文件头 |

`audit` 的风险项：

- `shell_escape`：源里有 `\write18`、管道式 `\input`、minted 之类需要 shell-escape 的包，或 latexmkrc、`% !TEX` 里打开了它。**本流程不替用户打开 shell-escape**，要用请用户自己编译。
- `outside_include`、`missing_include`、`include_cycle`：包含了项目外的文件、文件不存在、循环包含。项目外的文件不读不编译。
- `hardcoded_ref`：正文里手打了“图 3-1”“Table 2”，移动章节后会过期，应改成 `\ref`。
- `macro_redefinition`：正文文件里重定义宏，屏幕上印出来的可能和源里写的不同。
- `undefined_ref`、`duplicate_label`、`undefined_cite`、`missing_bib`：编号和引用的硬问题。
- `todo`：待补标记，计入注释里的。
- `manual_spacing`：用大量 `\vspace`/`\hspace` 手工撑版面。

风险项是要看的地方，不是判决。读 `mirror` 之前先看文件头：公式、浮动体位置、宏展开结果、条件编译都不在里面，**镜像只用来读和定位，不改镜像当论文**。

## 3. 固定基线与标题漂移

`snapshot main.tex --out .vp/artifacts/project/baseline.json` 记录各文件哈希、大纲、标签数、引用数。之后用 `diff-outline <基线 json 或 main.tex> main.tex` 比对标题：被删、新增、改级、顺序变了。标题变化是重组或改稿的信号，要对得上任务清单里的某一项，对不上就停下问用户。LaTeX 另可用 `git diff` 看逐行改动。

## 4. 编译检查

```sh
python <vp-medium-latex 目录>/scripts/latex_inspect.py compile main.tex --dry-run
python <vp-medium-latex 目录>/scripts/latex_inspect.py compile main.tex
```

- 先 `audit` 式预检：有 `shell_escape`、项目外包含、缺文件时**拒绝编译**，告诉用户原因。
- 命令固定带 `-no-shell-escape -interaction=nonstopmode -halt-on-error`，输出只写到 `.vp/build/`，不写进源目录。优先 latexmk，其次 xelatex、lualatex、pdflatex（中文论文一般要 xelatex 或 lualatex，按学校模板要求，不自己猜）。
- 输出：错误行、未定义引用警告数、溢出框数。**编译通过只说明源能编出来，不说明排版符合学校格式**，格式要看 PDF，由用户确认。
- 没装编译器时退出码是 2，表示降级：让用户在自己的编辑器里编译并给日志，格式检查退回人工清单。

## 5. 其他载体能力

| 能力 | 做法 |
|---|---|
| 对比 | `git diff`；`diff-outline` |
| 备份 | git 提交；`backup` 打包 |
| 自动检查 | `labels`、`cites`、`audit`、`compile` |
| 结构重组 | 移动文本块，移动后跑 `labels`、`cites` 再编译，`vp-restructure` 照常多一次人工确认 |
| 并行变体 | git 分支，`vp-alternatives` 里用 `--branch` |

## 完成标准

本次用到的每个子命令都有实际输出；备份存在；`audit` 的风险项和编译问题已列给用户，不自行改学校模板或文档类。

## 脚本能做什么、不能做什么

能挡住：引用了不存在的标签或文献、重复标签、项目外的包含、需要 shell-escape 的源、手打的图表编号被带进来、标题被悄悄改动、备份与原文件不一致。

不能做到：看到排版结果（分页、浮动体位置、宏最终印出什么）、判断格式是否符合学校规定、理解自定义宏和条件编译、读 `.bbl` 之外的 biblatex 后端行为。这些靠编译后看 PDF 和用户确认。

来源：编译包装规则（不开 shell-escape、拒绝项目外包含）和“只写内容层、源只读”的原则是设计文档里的思路，脚本自己写，没有复制外部项目的文字或代码。latex-thesis-zh 是 PolyForm Noncommercial，ChineseResearchLaTeX 仓库缺 LICENSE，两者都只借思路，登记在 `THIRD_PARTY_NOTICES.md`。
