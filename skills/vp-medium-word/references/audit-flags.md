# 审计项

`audit` 只报告，不改文档。每项都是“Word 里肉眼看不出，但会在格式调整或更新域时出问题”的隐藏格式。前三项的检查思路参考 thesis-docx（MIT，见 `THIRD_PARTY_NOTICES.md`），脚本是本仓库用标准库重写的。

| 标志 | 含义 | 怎么处理 |
|---|---|---|
| `heading_direct_indent` | 标题段落自带缩进，覆盖了样式 | 在样式里统一设定，去掉段落上的直接缩进 |
| `body_first_line_chars_direct` | 正文段落直接设了“字符”单位的首行缩进 | 改回样式控制，否则改样式时这些段落不跟着变 |
| `heading_double_numbering` | 标题样式自动编号，文字里又手写了编号 | 删掉文字里的编号，或取消样式编号，二选一 |
| `ref_field_multi_result` | 交叉引用的结果由多个文字片段组成 | 在 Word 里更新域，仍不行就重新插入引用 |
| `empty_paragraph_spacing` | 连续空段落用作留白 | 改用段前段后间距或分页符 |
| `direct_run_formatting` | 正文段落的字体或字号是直接设的，和样式不一致 | 清除直接格式让样式生效，或把现有外观定义成样式 |

没有出现标志不等于格式合规：`audit` 查的是隐藏机制，合规与否看 `check` 对学校条款的核对。
