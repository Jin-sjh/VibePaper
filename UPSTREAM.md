# 上游映射表

`skills/` 里除 `vp-onboard`、`vp-workflow-setup`、`vp-rule-intake` 之外的 Skill 都来自下表的上游仓库（经代码版 VibeRigor 收录），以我们的版本为准，上游只在这里记录来源。首次收录时原样复制，只把 `SKILL.md` 的 `name` 改成带 `vp-` 前缀的名称；之后的修改记在“改动”一列。修改只为接入本体系的流程，不改方法本身。第三方内容的完整声明在 `THIRD_PARTY_NOTICES.md`。

## 映射

| 我们的 Skill | 上游仓库 | 上游路径 | 提交 | 改动 |
|---|---|---|---|---|
| `vp-brainstorming` | obra/superpowers | `skills/brainstorming` | `22f0b46` | 经代码版收录（已有改名和删除可视化服务）；设计文档写入 `.vp/tasks/<任务名>/design.md`，前置阶段没有任务目录时写进 `.vp/artifacts/project/decisions.md`；“build”的范围里把产品代码改为改写论文正文 |
| `vp-verification-before-completion` | obra/superpowers | `skills/verification-before-completion` | `22f0b46` | 仅改名 |
| `vp-grilling` | mattpocock/skills | `skills/productivity/grilling` | `fe3b143` | 仅改名 |

## 代码版里有、论文版暂未收录

设计文档列为沿用的 `doubt-driven-development`、`context-engineering`、`spec-explore` 内容偏代码，需要改写，不在第 1 批收录。需要时在对应批次改写后加进上表。
