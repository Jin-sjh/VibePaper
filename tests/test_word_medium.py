import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from test_skeleton import run  # noqa: E402

INSPECT = ROOT / "skills" / "vp-medium-word" / "scripts" / "docx_inspect.py"
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

STYLES = f"""<w:styles {NS}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:eastAsia="宋体"/><w:sz w:val="24"/></w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:line="360" w:lineRule="auto"/><w:ind w:firstLineChars="200"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:numId w:val="1"/></w:numPr><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:sz w:val="32"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:basedOn w:val="Normal"/></w:style>
</w:styles>"""

BODY_TEXT = "这是一段足够长的正文内容，用来作为正文段落参与格式检查。"


def p(text, style=None, extra=""):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/>{extra}</w:pPr>' if style else (f"<w:pPr>{extra}</w:pPr>" if extra else "")
    return f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"


def make_docx(path, headings2="第二章 方法", extra_body=""):
    ref = ('<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> REF _Ref1 \\h </w:instrText></w:r>'
           '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>图</w:t></w:r><w:r><w:t>1</w:t></w:r>'
           '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
    doc = (f"<w:document {NS}><w:body>"
           + p("绪论", "Heading1") + p(BODY_TEXT) + p(BODY_TEXT)
           + p(headings2, "Heading1") + p(BODY_TEXT)
           + '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:commentRangeStart w:id="0"/><w:r><w:t>小节</w:t></w:r><w:commentRangeEnd w:id="0"/></w:p>'
           + p("") + p("") + ref + extra_body
           + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:bottom="1417" w:left="1701" w:right="1701"/></w:sectPr>'
           + "</w:body></w:document>")
    comments = f'<w:comments {NS}><w:comment w:id="0" w:author="导师" w:date="2026-11-01T10:00:00Z"><w:p><w:r><w:t>这里要补充依据</w:t></w:r></w:p></w:comment></w:comments>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/comments.xml", comments)


class WordMediumTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.docx = self.tmp / "thesis.docx"
        make_docx(self.docx)

    def tearDown(self):
        self.dir.cleanup()

    def out(self, *args):
        done = run(INSPECT, *map(str, args))
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return json.loads(done.stdout)

    def test_handtyped_heading_and_second_run_formatting_are_flagged(self):
        direct = '<w:p><w:r><w:t>前半句用样式。</w:t></w:r><w:r><w:rPr><w:sz w:val="26"/></w:rPr><w:t>后半句字号被手改。</w:t></w:r></w:p>'
        toc = p("3.3 目录里的行\t5", "TOC1")
        make_docx(self.docx, extra_body=p("3.2 融合检索") + direct + toc)
        flags = self.out("audit", self.docx)["flags"]
        self.assertEqual([x["text"] for x in flags["heading_like_body"]], ["3.2 融合检索"])  # not the TOC line, not a long sentence
        self.assertTrue(any("前半句" in x["text"] for x in flags["direct_run_formatting"]))

    def test_builtin_mirror_leaves_out_toc_lines_and_says_so(self):
        make_docx(self.docx, extra_body=p("摘要\t1", "TOC1"))
        out = self.tmp / "m.md"
        info = self.out("mirror", self.docx, "--out", out, "--builtin")
        self.assertNotIn("摘要\t1", out.read_text(encoding="utf-8"))
        self.assertIn("table-of-contents", info["warning"])

    def test_outline_levels_and_lengths(self):
        rows = self.out("outline", self.docx)["headings"]
        self.assertEqual([(r["level"], r["text"]) for r in rows], [(1, "绪论"), (1, "第二章 方法"), (2, "小节")])
        self.assertGreater(rows[0]["chars"], len(BODY_TEXT))

    def test_styles_resolved_through_chain(self):
        styles = self.out("styles", self.docx)["styles_in_use"]
        body = styles["Normal"]
        self.assertEqual((body["size_pt"], body["font_east_asia"]), (12.0, "宋体"))
        self.assertEqual(body["line_spacing"], {"kind": "multiple", "value": 1.5})
        self.assertEqual(styles["Heading1"]["size_pt"], 16.0)

    def test_page_margins_in_cm(self):
        s = self.out("page", self.docx)["sections"][0]
        self.assertEqual((s["page_width_cm"], s["margin_left_cm"]), (21.0, 3.0))

    def test_comments_have_anchor_text(self):
        c = self.out("comments", self.docx)["comments"][0]
        self.assertEqual((c["author"], c["text"], c["anchor"]), ("导师", "这里要补充依据", "小节"))

    def test_fields_counts_ref(self):
        f = self.out("fields", self.docx)
        self.assertEqual((f["fields"].get("REF"), f["comments"]), (1, 1))

    def test_audit_flags(self):
        counts = self.out("audit", self.docx)["counts"]
        self.assertEqual(counts["heading_double_numbering"], 1)  # "第二章 方法" under an auto-numbered style
        self.assertEqual(counts["ref_field_multi_result"], 1)
        self.assertEqual(counts["empty_paragraph_spacing"], 1)
        self.assertEqual(counts["heading_direct_indent"], 0)

    def test_check_pass_fail_near_and_unchecked(self):
        items = [
            {"id": "FMT-001", "item": "正文小四", "method": "script", "metric": "body_font_size_pt", "threshold": {"value": 12, "unit": "pt", "buffer": 0}},
            {"id": "FMT-002", "item": "行距 2 倍", "method": "script", "metric": "body_line_spacing", "threshold": {"value": 2.0, "unit": "x", "buffer": 0.1}},
            {"id": "FMT-003", "item": "行距 1.6 倍", "method": "script", "metric": "body_line_spacing", "threshold": {"value": 1.6, "unit": "x", "buffer": 0.1}},
            {"id": "FMT-004", "item": "上边距 3", "method": "script", "metric": "margin_top_cm", "threshold": {"value": 3.0, "unit": "cm", "buffer": 0}},
            {"id": "FMT-005", "item": "无 metric", "method": "script", "threshold": {"value": 1, "unit": "x", "buffer": 0}},
        ]
        path = self.tmp / "checklist.json"
        path.write_text(json.dumps({"items": items}), encoding="utf-8")
        done = run(INSPECT, "check", str(self.docx), str(path))
        self.assertEqual(done.returncode, 1)  # one FAIL
        got = {r["id"]: r for r in json.loads(done.stdout)["results"]}
        self.assertEqual(got["FMT-001"]["status"], "PASS")
        self.assertEqual(got["FMT-002"]["status"], "FAIL")
        self.assertEqual(got["FMT-003"]["status"], "PASS")
        self.assertIn("near", got["FMT-003"]["note"])
        self.assertEqual(got["FMT-004"]["status"], "FAIL")  # top margin is 2.5 cm, expected 3
        self.assertEqual(json.loads(done.stdout)["not_checked"], ["FMT-005"])

    def test_snapshot_and_diff_outline_find_drift(self):
        snap = self.tmp / "baseline.json"
        self.out("snapshot", self.docx, "--out", snap)
        self.assertTrue(self.out("diff-outline", snap, self.docx)["identical"])
        other = self.tmp / "later.docx"
        make_docx(other, headings2="第二章 研究方法", extra_body=p("新增节", "Heading2"))
        diff = self.out("diff-outline", snap, other)
        self.assertFalse(diff["identical"])
        self.assertEqual(len(diff["changed"]), 1)
        self.assertEqual(diff["added"], ["2: 新增节"])

    def test_backup_copies_and_verifies(self):
        result = self.out("backup", self.docx, "--dir", self.tmp / "bk")
        self.assertTrue(Path(result["backup"]).exists())

    def test_mirror_builtin_keeps_headings(self):
        out = self.tmp / "m.md"
        self.assertEqual(self.out("mirror", self.docx, "--out", out, "--builtin")["engine"], "builtin")
        text = out.read_text(encoding="utf-8")
        self.assertIn("# 绪论", text)
        self.assertIn("## 小节", text)

    def test_not_a_docx_is_a_clear_error(self):
        bad = self.tmp / "bad.docx"
        bad.write_bytes(b"not a zip")
        done = run(INSPECT, "outline", str(bad))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("not a readable .docx", done.stderr)


if __name__ == "__main__":
    unittest.main()
