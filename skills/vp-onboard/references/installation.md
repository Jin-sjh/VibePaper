# 安装核对

论文体系用到的 Skill 都在本仓库的 `skills/` 下，用一条命令装进目标项目，不需要再安装其他框架。本文由 `vp-onboard` 在接入时执行：检查环境、核对安装结果、登记。

## 1. 检查环境

运行 `python <vp-onboard 的目录>/scripts/detect_env.py`（加 `--json` 得到机器可读结果）。它只检查并报告，缺什么由用户自己安装；每个缺失项都带对应的降级。

| 工具 | 用于 | 缺失时 |
|---|---|---|
| Python 3.10 及以上 | 所有脚本（manifest、清单校验、引用核验、数字核对、Word 审计） | 所有硬门降级为人工核验记录 |
| 网络 | 引用核验 | 引用核验降级为人工核验 |
| pandoc | Word 和 LaTeX 的只读文本镜像 | Agent 直接读原文件，诊断精度下降 |
| LaTeX 编译器 | LaTeX 载体的自动检查 | 降级为手工清单 |
| Word（Windows） | Word 样式与编号审计 | 降级为手工清单 |
| Git | 版本记录与备份 | 备份只靠带时间戳的副本 |

把检测结果和用户知情的降级写进执行记录的“环境检测与降级”，并把摘要写进 manifest 的 `env`。Python 不可用时无法运行 `detect_env.py` 本身，此时由 Agent 用 shell 命令逐项探测，其余照样记录。

## 2. 安装命令

用户通常已经执行过这一步。缺 Skill 时让用户在目标项目根执行，`--agent` 填目标 Agent（如 `claude-code`、`codex`，可以填多个）。完整命令如下（仓库为 `Jin-sjh/vibe-paper`）：

```sh
npx --yes skills add Jin-sjh/vibe-paper --skill "*" --agent <目标Agent> --copy -y
```

Skills CLI 第一次使用前先运行 `npx --yes skills add --help`，以实际输出为准；与本文不符时按实际输出执行，并在执行记录里写明差异。

安装会把每个 Skill 的完整目录复制到目标 Agent 的项目技能目录（Claude Code 是 `.claude/skills/`，Codex 是 `.agents/skills/`），并在项目根生成 `skills-lock.json`。技能是手工复制进来的（没有这个文件）时，在执行记录里记一条差异，不算缺口，但升级时清理旧 Skill 的命令无法用，改为手工删除目录。

## 3. 核对

逐项核对，全部通过才算安装完成：

1. [能力对照表](engine.md) 里状态为 `可用` 的每个 Skill，都能在目标 Agent 的项目技能目录里找到，目录名与 `SKILL.md` 的 `name` 一致。`待建` 的不算缺口，记为“待建”。
2. 带子目录的 Skill 完整：`vp-onboard` 有 `scripts/`、`references/`、`assets/` 和 `VERSION`；`vp-workflow-setup` 有 `references/` 和 `assets/`；`vp-rule-intake` 有 `scripts/`、`references/`；`vp-medium-word` 有 `scripts/`、`references/`；`vp-claims` 有 `scripts/`、`references/`、`assets/`；`vp-propose` 有 `scripts/`、`references/`、`assets/`；`vp-verify` 有 `scripts/`、`references/`；`vp-archive` 有 `scripts/`、`assets/`；`vp-citation-check` 有 `scripts/`、`references/`；`vp-ai-ledger` 有 `scripts/`；`vp-fix`、`vp-issue-capture`、`vp-respond`、`vp-submit`、`vp-defense`、`vp-assemble`、`vp-alternatives`、`vp-version` 有 `scripts/`；`vp-medium-latex` 有 `scripts/`、`references/`；`vp-restructure` 有 `scripts/`、`assets/`；`vp-scope`、`vp-literature`、`vp-study-design`、`vp-inventory` 有 `assets/`，`vp-inventory` 另有 `references/`。
3. 用户级技能目录里没有与本体系同名或去掉 `vp-` 前缀后同名的 Skill。只列出目录名，不读内容也不修改；有同名的就列给用户，建议停用，是否处理由用户决定。
4. 项目同时用代码版时，确认 `vr-` 与 `vp-` 两套 Skill 并存没有同名冲突。

对不上的 Skill 记为缺口，并告诉用户重新执行第 2 步的命令。重装会不提示地覆盖技能目录里手工改过的文件，所以装进项目的 Skill 不要手改，项目特有的调整写到 `.vp/` 下的流程和规则里。

## 4. 登记

把结果写进执行记录的“安装结果”：每个 Skill 是已安装、缺失还是待建，以及是否已在目标 Agent 会话里实测调用。“实测”指 Agent 在会话里按名称加载了这个 Skill 并照它执行；按文件路径读它不算。之后在流程里第一次实际用到某个 Skill 时，把它改为已实测。
