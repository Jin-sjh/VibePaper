# 项目状态

这里记录 VibeRigor-Paper 各部分实测到了什么程度，哪些还没有验证。摘要见 [README](../README.md#项目状态)。

## 已验证

- **安装命令（Claude Code）**：2026-12-07 在一个空的临时 Git 项目里执行 `npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent claude-code --copy -y`。27 个 Skill、90 个文件（含 `scripts/`、`assets/`、`references/` 子目录）全部复制，内容与仓库一致（比对时忽略换行符）；从安装位置运行 `detect_env.py` 和 `version.py` 正常。测的是提交 `fb5bb05`；当时仓库名还是 `vibe-paper`，经 GitHub 重定向安装，改名为 `VibePaper` 之后没有重测。
- **自动化测试**：`python -m unittest discover -s tests` 共 195 个用例通过，`python tools/check.py` 通过。测试数据全部是合成的（合成 `.docx`、合成论断和引用记录），不含任何真实论文。
- **CI**：`.github/workflows/check.yml` 在提交 `5636f3b` 上的第一次运行通过（ubuntu、Python 3.12，自检加全部单元测试）；具体用例数和耗时需登录 GitHub 才能看日志，没有核对。
- **引用核验的联网查证**：只抽测过几条真实引用，其余用合成数据测。

## 部分验证

- **带预埋缺陷的测试论文（2026-12-16，v0.10.1）**：自写一篇 5 章的 LaTeX 小论文（真实文献加 14 处预埋缺陷），走了接入、LaTeX 检查、引用联网核验、论断记录、一个贡献点任务的阶段 1–5（含新鲜上下文的子 agent 核验）、润色不变量、版本、最终门。预埋的假文献、错年份、撤稿文献、缺失的引用键和标签、手打编号、TODO、润色时改数字都被脚本挡住；数字不一致（87.3 对 85.3、1200 对 1000）、单位写法不一、术语漂移、过强措辞当时没有脚本能查，靠人工和子 agent 读出来（v0.12.0 的 `consistency` 在同一篇测试论文上查出了这四类；正文数字对数据文件仍没有脚本）。另用三个新会话各跑一个场景：`vp-grilling` 和 `vp-verification-before-completion` 被正确选中并照做；章节重组的场景选中了 `vp-restructure`，`vp-brainstorming` 没有被读到；之后用“一节内部怎么展开”的场景补测了一次，它被正确选中并照做。试跑发现的缺陷在 v0.10.2 修复。这不是真实论文，也没有编译过。
- **带预埋缺陷的 Word 测试论文（2026-12-16，v0.12.0）**：用本机 Word 生成一份真实 .docx（目录域、题注 SEQ、表格、批注、未接受的修订、手打标题、直接格式），跑了大纲、字段、批注、审计、镜像、图表扫描、引用对账、全文一致性、备份和快照。已修四处（见 v0.12.1）。数字不一致、过强措辞、编号对不上被脚本查出；批注作者名、WPS 兼容性、Word 里真正改稿的写回流程没有覆盖（Word 载体按设计只读）。

- **LaTeX 安全编译包装**：测试机器上没有 TeX，只测了拒绝（项目外包含、shell-escape）和降级（退出码 2）路径，没有真正编译过。
- **接入流程**：用合成项目让一个新的子 agent 从头走过一次接入，走通；没有在你的真实论文项目里接入过。

## 尚未验证

- **真实论文**：没有在真实的硕士论文上端到端跑过。设计文档定义的"第一版完成"标准是用户自己的 Word 论文走完第 1–7 批，这一条还没有达成。
- **Codex**：安装命令和会话里的实际运行都没有试过。
- **真实 Agent 会话里的 Skill 加载**：没有在真实会话里逐个检查 27 个 Skill 是否都能加载。
- **升级路径**：没有完整试跑的记录。

## 已知限制

- **不写回 Word**：有意不做，所有对 `.docx` 的修改由用户在 Word 里完成。
- **数字核对没有脚本**：终检里的"正文数字可追溯到验证记录"是人工记录。
- **版本对比对 `.docx` 只比较标题层面**，不做逐字符比对；快照只存磁盘上已保存的文件。
- **引用核验**：在索引里查不到不等于伪造，只能转为人工确认；`--by user` 是否真是用户的话，脚本无法判断。
- **脚本只挡明显的疏漏**：证据是否真实、论断是否站得住，仍要用户自己判断。

## 批次

| 批次 | 内容 | 版本 |
|---|---|---|
| 1 | 骨架：`vp-onboard`、`vp-workflow-setup`、`vp-rule-intake`，通用的 `vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion` | v0.1.0 |
| 2 | Word 载体：`vp-medium-word`（只读检查、基线与标题漂移、格式核对） | v0.2.0 |
| 3 | 前置阶段：`vp-scope`、`vp-literature`、`vp-claims`、`vp-study-design`、`vp-inventory` | v0.3.0 |
| 4 | 任务流程核心：`vp-propose`、`vp-verify`、`vp-archive` | v0.4.0 |
| 5 | 引用核验与 AI 记录：`vp-citation-check`、`vp-ai-ledger` | v0.5.0 |
| 6 | 小问题与结构重组：`vp-fix`、`vp-restructure`、`vp-issue-capture` | v0.6.0 |
| 7 | 意见回应、提交、答辩、收尾：`vp-respond`、`vp-submit`、`vp-defense`、`vp-assemble` | v0.7.0 |
| 8 | 分叉与取舍：`vp-alternatives` | v0.8.0 |
| 9 | LaTeX 载体：`vp-medium-latex` | v0.9.0 |
| 10 | 版本管理：`vp-version` | v0.10.0 |
| — | 三个通用 Skill（`vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion`）由收录的上游版本改为自己重写 | v0.10.1 |
| — | 修复测试论文试跑发现的缺陷（LaTeX 多文件快照、引用比对、输出编码等） | v0.10.2 |
| — | 规则澄清：前置阶段未完成时的处理、“触及论断”的界定、小问题的任务名可选 | v0.11.0 |
| — | 全文一致性检查（摘要结论的数字对正文、禁用措辞、同名词不同数字、登记的术语写法）并接入最终门 | v0.12.0 |
| — | 在真实 Word 生成的测试论文上试跑，修 Word 线四处问题 | v0.12.1 |
| — | 清理试跑记下的小问题（audit 退出码、`\%` 单位、多文件 check-plan、记录与产物核对等） | v0.12.2 |
