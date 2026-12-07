import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALT = ROOT / "skills" / "vp-alternatives" / "scripts" / "alternatives.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")

COMPARE = """# 比较
## 证据支撑
- A: 框架先行时 3.1 的总图可直接引用摘要里的两个数字
- B: 数据先行时读者在 3.2 才看到方法，数字缺少解释
## 与贡献点一致
- A: 与绪论承诺的贡献顺序一致，无需改绪论
- B: 与绪论顺序相反，要改绪论两处
## 篇幅与可读性
- A: 篇幅不变，增加一页总图
- B: 篇幅不变，需要增加三处回指
## 判断不了
导师是否偏好先看数据，只有导师能判断。
## 推荐
推荐：A
理由：与绪论一致，改动最小，且证据更直接。
"""


class Alt(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name)

    def sh(self, *args):
        return subprocess.run([sys.executable, str(ALT), *args], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=self.cwd)

    def w(self, name, text="内容"):
        p = self.cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return name

    def open_fork(self, fid="F1", options="A=先框架; B=先数据", scope="chapter"):
        return self.sh("open", "--id", fid, "--question", "章节顺序", "--why", "导师说跳", "--scope", scope, "--target", "第3章", "--options", options)

    def criteria(self, fid="F1"):
        return self.sh("criteria", fid, "--set", "证据支撑; 与贡献点一致; 篇幅与可读性")

    def variants(self, fid="F1"):
        for lab in ("A", "B"):
            self.w(f"variants/{fid}-{lab}.docx")
            r = self.sh("variant", fid, "--label", lab, "--commitments", f"版本{lab}的承诺", "--file", f"variants/{fid}-{lab}.docx")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def to_compared(self):
        self.assertEqual(self.open_fork().returncode, 0)
        self.assertEqual(self.criteria().returncode, 0)
        self.variants()
        self.w("cmp.md", COMPARE)
        r = self.sh("compare", "F1", "cmp.md")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_open_limits(self):
        self.assertNotEqual(self.open_fork(options="A=只有一个").returncode, 0)
        self.assertNotEqual(self.open_fork(options="A=a; B=b; C=c; D=d").returncode, 0)
        self.assertNotEqual(self.open_fork(scope="thesis").returncode, 0)
        self.assertEqual(self.open_fork().returncode, 0)
        self.assertNotEqual(self.open_fork().returncode, 0)  # duplicate id

    def test_criteria_before_variants_and_fixed(self):
        self.open_fork()
        self.w("variants/F1-A.docx")
        r = self.sh("variant", "F1", "--label", "A", "--commitments", "x", "--file", "variants/F1-A.docx")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("criteria", r.stderr)
        self.assertNotEqual(self.sh("criteria", "F1", "--set", "a; b").returncode, 0)  # fewer than 3
        self.assertEqual(self.criteria().returncode, 0)
        self.assertEqual(self.sh("variant", "F1", "--label", "A", "--commitments", "x", "--file", "variants/F1-A.docx").returncode, 0)
        r = self.sh("criteria", "F1", "--set", "x; y; z")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("cannot change", r.stderr)

    def test_variant_rules(self):
        self.open_fork(); self.criteria()
        self.w("chapter3.docx")
        r = self.sh("variant", "F1", "--label", "A", "--commitments", "x", "--file", "chapter3.docx")
        self.assertIn("variants/", r.stderr)
        r = self.sh("variant", "F1", "--label", "A", "--commitments", "x", "--file", "variants/none.docx")
        self.assertNotEqual(r.returncode, 0)
        self.w("variants/F1-A.docx")
        self.assertNotEqual(self.sh("variant", "F1", "--label", "A", "--file", "variants/F1-A.docx").returncode, 0)  # no commitments
        self.assertNotEqual(self.sh("variant", "F1", "--label", "Z", "--commitments", "x", "--file", "variants/F1-A.docx").returncode, 0)
        self.assertNotEqual(self.sh("variant", "F1", "--label", "A", "--commitments", "x").returncode, 0)  # neither file nor branch
        self.assertEqual(self.sh("variant", "F1", "--label", "B", "--commitments", "x", "--branch", "alt/f1-b").returncode, 0)

    def test_compare_needs_all_variants_and_evidence(self):
        self.open_fork(); self.criteria()
        self.w("cmp.md", COMPARE)
        self.assertNotEqual(self.sh("compare", "F1", "cmp.md").returncode, 0)  # versions not written
        self.variants()
        bad = COMPARE.replace("- B: 数据先行时读者在 3.2 才看到方法，数字缺少解释\n", "")
        self.w("bad1.md", bad)
        r = self.sh("compare", "F1", "bad1.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("version B has no evidence", r.stdout)
        self.w("bad2.md", COMPARE.replace("导师是否偏好先看数据，只有导师能判断。", "无"))
        self.assertIn("says nothing", self.sh("compare", "F1", "bad2.md").stdout)
        self.w("bad3.md", COMPARE.replace("推荐：A", "推荐：C"))
        self.assertIn("not one of the variants", self.sh("compare", "F1", "bad3.md").stdout)
        self.w("bad4.md", COMPARE.replace("理由：与绪论一致，改动最小，且证据更直接。", "理由：好"))
        self.assertIn("real reason", self.sh("compare", "F1", "bad4.md").stdout)
        self.w("bad5.md", COMPARE.replace("## 篇幅与可读性", "## 别的"))
        self.assertIn("has no '## 篇幅与可读性'", self.sh("compare", "F1", "bad5.md").stdout)
        self.assertEqual(self.sh("compare", "F1", "cmp.md").returncode, 0)

    def test_decide_needs_comparison_and_user(self):
        self.open_fork(); self.criteria(); self.variants()
        r = self.sh("decide", "F1", "--choice", "A", "--reason", "导师倾向框架先行", "--by", "user")
        self.assertIn("no recorded comparison", r.stderr)
        self.w("cmp.md", COMPARE)
        self.sh("compare", "F1", "cmp.md")
        self.assertNotEqual(self.sh("decide", "F1", "--choice", "A", "--reason", "导师倾向框架先行").returncode, 0)
        self.assertNotEqual(self.sh("decide", "F1", "--choice", "Z", "--reason", "导师倾向框架先行", "--by", "user").returncode, 0)
        self.assertNotEqual(self.sh("decide", "F1", "--choice", "A", "--reason", "好", "--by", "user").returncode, 0)
        self.assertEqual(self.sh("decide", "F1", "--choice", "A", "--reason", "导师倾向框架先行", "--by", "user").returncode, 0)

    def test_order_merge_regress_archive_and_record(self):
        self.to_compared()
        self.assertNotEqual(self.sh("merged", "F1", "--evidence", "x", "--by", "user").returncode, 0)  # undecided
        self.sh("decide", "F1", "--choice", "A", "--reason", "导师倾向框架先行", "--by", "user")
        self.w("reg.txt", "sweep: 0 issues")
        self.assertNotEqual(self.sh("regress", "F1", "--evidence", "reg.txt", "--by", "user").returncode, 0)  # not merged
        self.assertNotEqual(self.sh("archive", "F1").returncode, 0)
        self.assertNotEqual(self.sh("merged", "F1", "--by", "user").returncode, 0)  # no evidence
        self.assertEqual(self.sh("merged", "F1", "--evidence", "备份 b1；第3章已替换", "--by", "user").returncode, 0)
        self.w("empty.txt", "")
        self.assertNotEqual(self.sh("regress", "F1", "--evidence", "empty.txt", "--by", "user").returncode, 0)
        self.assertNotEqual(self.sh("archive", "F1").returncode, 0)  # no regression yet
        self.assertEqual(self.sh("gate").returncode, 1)
        self.assertEqual(self.sh("regress", "F1", "--evidence", "reg.txt", "--by", "user").returncode, 0)
        r = self.sh("archive", "F1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.cwd / "variants" / "archive" / "F1" / "F1-B.docx").exists())
        self.assertTrue((self.cwd / "variants" / "F1-A.docx").exists())
        log = (self.cwd / ".vp" / "artifacts" / "project" / "decisions.md").read_text(encoding="utf-8")
        for needle in ("F1 章节顺序", "候选：A=先框架", "判据：证据支撑", "版本 A", "结果：A", "理由：导师倾向框架先行", "回归：reg.txt"):
            self.assertIn(needle, log)
        self.assertEqual(self.sh("gate").returncode, 0)
        self.assertNotEqual(self.sh("archive", "F1").returncode, 0)  # twice

    def test_choose_none_skips_merge(self):
        self.to_compared()
        self.sh("decide", "F1", "--choice", "none", "--reason", "两版都不如原稿清楚", "--by", "user")
        self.assertNotEqual(self.sh("merged", "F1", "--evidence", "x", "--by", "user").returncode, 0)
        self.w("reg.txt", "ok")
        self.assertEqual(self.sh("regress", "F1", "--evidence", "reg.txt", "--by", "user").returncode, 0)
        self.assertEqual(self.sh("archive", "F1").returncode, 0)
        log = (self.cwd / ".vp" / "artifacts" / "project" / "decisions.md").read_text(encoding="utf-8")
        self.assertIn("都不采用，保持原稿", log)
        self.assertTrue((self.cwd / "variants" / "archive" / "F1" / "F1-A.docx").exists())

    def test_gate_and_list(self):
        self.assertEqual(self.sh("gate").returncode, 0)  # nothing opened
        self.open_fork()
        r = self.sh("gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("stopped at 'opened'", r.stdout)
        self.assertIn("F1", self.sh("list", "--open").stdout)

    def test_assemble_gate_sees_open_fork(self):
        assemble = ROOT / "skills" / "vp-assemble" / "scripts" / "assemble.py"
        run = lambda: subprocess.run([sys.executable, str(assemble), "gate"], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=self.cwd).stdout
        self.assertIn("PASS every fork is decided", run())
        self.open_fork()
        self.assertIn("FAIL forks:", run())

    def test_state_is_json(self):
        self.open_fork()
        data = json.loads((self.cwd / ".vp" / "state" / "forks.json").read_text(encoding="utf-8"))
        self.assertEqual(data["forks"][0]["id"], "F1")


if __name__ == "__main__":
    unittest.main()
