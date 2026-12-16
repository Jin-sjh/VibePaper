# 上游映射表

本表登记**原样收录**的上游 Skill：从别的仓库复制进来、只做少量改动的。`tools/check.py` 要求 `skills/` 里每个不是本仓库自己写的 Skill 在这里有一行。

当前没有原样收录的 Skill，`skills/` 下全部是本仓库自己写的。借了做法、文字自己重写的来源登记在 `THIRD_PARTY_NOTICES.md`。

## 映射

| 我们的 Skill | 上游仓库 | 上游路径 | 提交 | 改动 |
|---|---|---|---|---|

## 曾经收录、已重写

v0.1.0 到 v0.10.0 期间，下面三个 Skill 是经代码版 VibeRigor 原样收录的英文版本，内容面向写代码。v0.10.1 起按论文流程用中文重写，只保留做法，不再含上游文字。

| Skill | 原上游 | 原提交 | 重写后保留的做法 |
|---|---|---|---|
| `vp-brainstorming` | obra/superpowers `skills/brainstorming` | `22f0b46` | 先弄清为什么再给方案、方案由用户选、成文后冷读、确认前不动笔 |
| `vp-verification-before-completion` | obra/superpowers `skills/verification-before-completion` | `22f0b46` | 先点名检查、本轮运行、读完输出、说法不超过证据 |
| `vp-grilling` | mattpocock/skills `skills/productivity/grilling` | `fe3b143` | 分轮问当前可问的问题、每题带推荐答案、事实自己查 |

## 代码版里有、论文版暂未收录

设计文档列为沿用的 `doubt-driven-development`、`context-engineering`、`spec-explore` 内容偏代码。需要时按论文流程自己重写，不原样收录。
