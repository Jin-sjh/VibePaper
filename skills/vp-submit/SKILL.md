---
name: vp-submit
description: 学位论文的行政节点与提交：记录开题、中期检查、查重、预答辩、送审、答辩、答辩后提交、归档等节点的截止、材料、状态和证据；检查盲审版有没有残留作者、导师信息和致谢。收尾阶段按学校通知推进节点、准备送审版时使用。
---

# 行政节点与提交

节点的顺序、时间、材料以**学校当年的通知**为准。模板入库（`vp-rule-intake`）若生成过 `.vp/artifacts/project/delivery-checklist.md`，从它建节点；没有就问用户。清单里没有的节点不自行补。

状态记在 `.vp/state/milestones.json`，人读版 `.vp/artifacts/project/delivery-status.md` 由脚本生成，不手改。脚本是 `scripts/submit.py`（在项目根运行，`--root` 指定别处）。

## 先问是否发版

提交、送审之前运行 `version.py remind --before submit`；脚本建议发版时，问用户要不要把这一稿推成一个版本（送审版最好有独立快照）。用户不要就跳过。

## 记录节点

```sh
python <vp-submit 目录>/scripts/submit.py add --id M3 --name "送审（盲审）" --due 2027-04-20 --materials "盲审版论文; 查重报告" --source "教务处通知 2027-03-01"
python <vp-submit 目录>/scripts/submit.py list --open
python <vp-submit 目录>/scripts/submit.py set M3 --status done --evidence "系统回执截图 .vp/evidence/m3.png" --by user
python <vp-submit 目录>/scripts/submit.py set M4 --status blocked --reason "等导师签字" --owner 导师 --by user
python <vp-submit 目录>/scripts/submit.py gate
```

- `set` 都要 `--by user`：向导师、学校、系统提交的每一步由用户自己做，用户当次说了才记。**Agent 不替用户提交、发邮件、上传。**
- 完成必须有证据（回执、通知编号、文件、用户提交的日期）；受阻必须写原因和负责人。
- `list` 显示距截止的天数，过期的标出来；快到期的提醒用户，不替用户决定顺延。

## 盲审版

送审用的盲审版要按学校规定隐去作者、导师等信息，通常还要去掉致谢。

1. 在备份副本上改，不动正式稿。
2. 请用户列出需要隐去的串：姓名、导师、学号、实验室、单位、常见的自引写法。
3. 检查文本残留：

```sh
python <vp-submit 目录>/scripts/submit.py blind-check 盲审版.txt --terms "张三; 李老师; 2021123456; XX 实验室"
```

文本搜索看不到页眉页脚、文档属性、批注、修订记录和图片里的文字。这几处在 Word 里手动检查：文件属性里的作者、批注与修订是否清空，页眉页脚，图中水印和截图里的路径、账号。自引改成第三人称是否合规，按学校通知。

## 查重

学校指定的系统由用户自己提交和取回报告，Agent 不操作。报告回来后：把需要处理的段落作为判断类问题处理（`vp-fix`）。**不为降重只改表面措辞**：重复来自合理引用就改成规范引用，来自自己已发表的内容就按学校规定标注。报告文件作为收尾阶段 `similarity` 检查的证据（`vp-assemble`）。

## 答辩后

答辩委员会和导师的修改意见走修订任务（`vp-respond`）。答辩后限期提交的材料和归档也是节点，记进同一份清单。

## 脚本能做什么、不能做什么

能挡住：节点没状态、完成没证据、受阻没原因和负责人、盲审版里还有列出的串和致谢标题。

不能做到：知道学校有哪些节点和截止、判断材料是否合规、看到文本以外的残留信息、确认 `--by user` 真是用户说的。这些靠学校通知、用户核对和 Word 里的手工检查。
