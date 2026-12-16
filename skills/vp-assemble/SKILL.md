---
name: vp-assemble
description: 收尾阶段的组装与终检：写绪论、综述、摘要、结论等依赖全文的部分，做全文一致性，运行最终完整性门（一次汇总论断、任务、引用、AI 记录、问题清单、行政节点和各项人工核验记录），确认披露声明。全部贡献点和修订任务完成后使用。
---

# 组装与终检

[收尾阶段](../vp-workflow-setup/references/closing.md) 的第 1–4 步用本 Skill。第 5 步行政节点用 `vp-submit`。每一步输出阶段小结，等用户确认。脚本是 `scripts/assemble.py`（在项目根运行，`--root` 指定别处）。

## 1. 组装

写或改绪论、综述、摘要（含英文摘要）、结论、致谢等依赖全文的部分，先备份。

- **只引用正式论断。** 摘要和结论里的每个论断，在论断记录里都是 `formal` 且用户确认过；绪论里承诺的每项贡献，正文里都有对应的论断和证据。
- 摘要与结论的措辞强度不超过论断记录的强度（`strong`/`supported`/`observed`），不因为“摘要要吸引人”而加强。
- 摘要的数字、结论里的数字抄自正文，不重新写。
- 每次 AI 改动记 AI 使用记录（`vp-ai-ledger`，`touches` 写明）。

## 2. 全文一致性

编号、交叉引用、术语、缩写、数字、图表引用、参考文献格式、摘要与正文的一致。

- 题注与引用：`vp-verify` 的 `verify.py sweep` 对全文跑一遍；
- 数字、措辞强度、术语：`vp-verify` 的 `verify.py consistency` 对全文跑一遍，警告逐条看；
- 引用标记对应条目：`citations.py reconcile`；
- 格式：Word 用 `docx_inspect.py check`；
- 结构问题走 `vp-restructure`，语言问题走 `vp-fix`，发现的范围外问题记 `vp-issue-capture`。

扫描结果、输出和结论存成文件，供第 3 步当证据。

## 3. 查重与最终完整性门

学校的查重由用户自己提交和取回，报告回来后按 `vp-submit` 里的说明处理。

没有脚本能检查的项，由用户看过证据后记录：

```sh
python <vp-assemble 目录>/scripts/assemble.py record consistency --evidence .vp/artifacts/project/consistency-report.md --by user
python <vp-assemble 目录>/scripts/assemble.py record format      --evidence .vp/artifacts/project/format-check.txt --by user
python <vp-assemble 目录>/scripts/assemble.py record numbers     --evidence .vp/artifacts/project/number-trace.md --by user
python <vp-assemble 目录>/scripts/assemble.py record similarity  --evidence .vp/artifacts/project/similarity-report.pdf --by user
python <vp-assemble 目录>/scripts/assemble.py record rules       --evidence .vp/artifacts/project/l1-output.txt --by user
```

- `numbers`：正文每个数字能追到验证记录（论断记录的证据、任务的核验记录）。总门里的脚本只比对摘要、结论与正文；数字对数据文件仍是人工核对加记录。
- `rules`：项目规则里 L1（可用工具检查的条款）的检查输出。
- 证据文件要真有内容：一份报告、命令输出、签了字的清单都行，空文件不行。

然后运行总门：

```sh
python <vp-assemble 目录>/scripts/assemble.py gate --text <全文的文本镜像>
```

总门依次检查：论断记录合法，没有停在假设或候选的论断，正式论断都有用户确认；所有任务已归档（并列出降级为人工核验的检查）；引用核验门（人工确认的引用单独列出数量和清单）；AI 记录门（含每个开始写作的任务都有记录）；范围外问题都有用户决定；行政节点都完成或受阻有原因；分叉都已结案；版本恢复标出的论断和引用都已重新核验；全文一致性（`vp-verify` 的 `consistency`：摘要结论的数字对正文、摘要结论里的禁用措辞，报错即不通过，警告只给数量）；上面五项人工记录；披露声明。**任何一项不通过就不进入下一步**。

通过只表示项目自己的记录齐全，不表示学校会接受。

## 4. 披露声明

```sh
python <vp-ai-ledger 目录>/scripts/ledger.py disclosure --out .vp/artifacts/project/ai-disclosure-draft.md
```

草稿交用户审阅和修改，每一条“待作者确认”都由用户处理。学校对 AI 使用有更严规定时，按模板入库抽出的规则改写。**声明由用户确认才算数，Agent 不替用户声明。** 用户确认后：

```sh
python <vp-assemble 目录>/scripts/assemble.py confirm-disclosure --by user
```

草稿里还有“待作者确认”或“待填”时，脚本拒绝记录。

`assemble.py status` 随时查看哪些检查已有记录。

## 脚本能做什么、不能做什么

能挡住：论断没落定、任务没归档、引用不过关、AI 记录漏记、问题没决定、节点没完成、人工核验没有证据、披露没确认。

不能做到：判断摘要和结论是否真的忠于正文、一致性扫描是否扫全了、证据文件是否真的说明了它名字所说的事、`--by user` 是否真是用户说的。脚本调用的是同一仓库里其他 Skill 的脚本，缺任何一个都会让对应一行失败。
