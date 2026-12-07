# VibeRigor-Paper

给 Agent 一套分阶段、需人工确认的工程流程，推动一篇论文从头到尾完成（Skill 前缀 `vp-`）。第一个目标是硕士学位论文，Word 优先，LaTeX 随后。仓库名和前缀是占位名。

设计文档：[docs/paper-edition-design.md](docs/paper-edition-design.md)（已批准）。
第三方内容声明：[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。收录的上游 Skill：[UPSTREAM.md](UPSTREAM.md)。

骨架从代码版 VibeRigor 的提交 `630b1fb`（main，v0.5.0）切出。

## 当前进度

| 批次 | 内容 | 状态 |
|---|---|---|
| 1 | 骨架：`vp-onboard`、`vp-workflow-setup`、`vp-rule-intake`，通用的 `vp-grilling`、`vp-brainstorming`、`vp-verification-before-completion` | 已完成（v0.1.0，未经真实论文验证） |
| 2 | Word 载体适配：`vp-medium-word`（只读检查、基线与标题漂移、格式核对；不写回 Word） | 已完成（v0.2.0，只用合成文档测过，未经真实论文验证） |
| 3 | 前置阶段：`vp-scope`、`vp-literature`、`vp-claims`（含 `claims.py`）、`vp-study-design`、`vp-inventory` | 已完成（v0.3.0，只用合成数据测过） |
| 4 | 任务流程核心：`vp-propose`（含 `task.py`）、`vp-verify`（含 `verify.py`）、`vp-archive`（含 `archive.py`） | 已完成（v0.4.0，只用合成数据测过） |
| 5 | 引用核验与 AI 记录：`vp-citation-check`（含 `citations.py`）、`vp-ai-ledger`（含 `ledger.py`）；数字核对仍是人工 | 已完成（v0.5.0，联网查证只抽测过几条，其余用合成数据测） |
| 6 | 小问题与结构重组：`vp-fix`（含 `fixcheck.py`）、`vp-restructure`（含 `restructure.py`）、`vp-issue-capture`（含 `issues.py`） | 已完成（v0.6.0，只用合成数据测过） |
| 7 | 意见回应、提交、答辩、收尾：`vp-respond`（`respond.py`）、`vp-submit`（`submit.py`）、`vp-defense`（`defense.py`）、`vp-assemble`（`assemble.py`，最终完整性门） | 已完成（v0.7.0，只用合成数据测过） |
| 8 | 分叉与取舍：`vp-alternatives`（`alternatives.py`） | 已完成（v0.8.0，只用合成数据测过） |
| 9 | LaTeX 载体：`vp-medium-latex`（`latex_inspect.py`） | 已完成（v0.9.0，只用合成数据测过；编译包装在没有 TeX 的机器上只测了拒绝和降级路径） |
| 10 | 版本管理：`vp-version`（`version.py`，发版式：change 与 version、快照、恢复） | 已完成（v0.10.0，只用合成数据测过） |

## 自检与测试

```sh
python tools/check.py
python -m unittest discover -s tests
```

## 环境

脚本用 Python（标准库）。缺 Python、网络、pandoc、LaTeX 或 Word 时，对应的检查降级为人工核验记录；`python skills/vp-onboard/scripts/detect_env.py` 会列出缺什么和降级方式。
