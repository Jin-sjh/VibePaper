import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from test_skeleton import load  # noqa: E402

ISSUES = ROOT / "skills" / "vp-issue-capture" / "scripts" / "issues.py"
FIX = ROOT / "skills" / "vp-fix" / "scripts" / "fixcheck.py"
RES = ROOT / "skills" / "vp-restructure" / "scripts" / "restructure.py"
ARCHIVE = ROOT / "skills" / "vp-archive" / "scripts" / "archive.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=cwd)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name)

    def sh(self, script, *args):
        return run(script, *args, cwd=self.cwd)

    def w(self, name, text):
        (self.cwd / name).write_text(text, encoding="utf-8")
        return name


class IssueTests(Base):
    def add(self, task="ch3"):
        return self.sh(ISSUES, "add", "--task", task, "--where", "第5章", "--kind", "judgment", "--summary", "表对不上")

    def test_task_is_optional(self):
        r = self.sh(ISSUES, "add", "--where", "第5章", "--kind", "judgment", "--summary", "表对不上")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("小问题", (self.cwd / ".vp" / "issues.md").read_text(encoding="utf-8"))

    def test_add_renders_md_and_numbers_ids(self):
        self.assertEqual(self.add().returncode, 0)
        self.add()
        md = (self.cwd / ".vp" / "issues.md").read_text(encoding="utf-8")
        self.assertIn("I-001", md)
        self.assertIn("I-002", md)
        self.assertIn("待处理", md)

    def test_bad_kind_rejected(self):
        r = self.sh(ISSUES, "add", "--task", "t", "--where", "w", "--kind", "bogus", "--summary", "s")
        self.assertNotEqual(r.returncode, 0)

    def test_gate_until_user_decides(self):
        self.add()
        self.assertEqual(self.sh(ISSUES, "gate", "--task", "ch3").returncode, 1)
        self.assertNotEqual(self.sh(ISSUES, "decide", "I-001", "--as", "deferred").returncode, 0)
        self.assertEqual(self.sh(ISSUES, "decide", "I-001", "--as", "deferred", "--by", "user", "--note", "下一轮").returncode, 0)
        self.assertEqual(self.sh(ISSUES, "gate", "--task", "ch3").returncode, 0)
        self.assertIn("暂缓", (self.cwd / ".vp" / "issues.md").read_text(encoding="utf-8"))

    def test_gate_is_per_task(self):
        self.add("other")
        self.assertEqual(self.sh(ISSUES, "gate", "--task", "ch3").returncode, 0)

    def test_archive_gate_6_blocks_on_open_issue(self):
        spec = load(ARCHIVE)
        tdir = self.cwd / ".vp" / "tasks" / "ch3"
        tdir.mkdir(parents=True)
        (tdir / "task.json").write_text(json.dumps({"name": "ch3", "kind": "revision", "level": "L3", "targets": [], "stages": {"5": {}}}), encoding="utf-8")
        (tdir / "tasks.md").write_text("- [x] T1 a\n", encoding="utf-8")
        (tdir / "verification.md").write_text("## 交付\n\n- 论断记录同步：无\n", encoding="utf-8")
        (tdir / "triage.json").write_text("[]", encoding="utf-8")
        (tdir / "response.md").write_text("x", encoding="utf-8")
        self.add("ch3")
        out = [m for ok, m in spec.gate_checks(self.cwd, "ch3", 6) if not ok]
        self.assertTrue(any("issues without a user decision" in m for m in out), out)


class FixTests(Base):
    def check(self, before, after, *extra):
        self.w("b.txt", before)
        self.w("a.txt", after)
        return self.sh(FIX, "invariants", "b.txt", "a.txt", *extra)

    def test_pure_rewording_passes(self):
        r = self.check("我们在表 3-1 中给出结果，准确率为 92.5%，见 [3]。", "结果见表 3-1，准确率为 92.5%，参见 [3]。")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_changed_number_or_unit_fails(self):
        self.assertEqual(self.check("延迟降低 20%。", "延迟降低 25%。").returncode, 1)
        self.assertEqual(self.check("Latency is 35 mm.", "Latency is 35 cm.").returncode, 1)

    def test_latex_escaped_percent_keeps_its_unit(self):
        r = self.check("准确率达到 87.3\\%。", "准确率达到 85.3\\%。")
        self.assertIn("removed ['87.3%']", r.stdout)
        self.assertEqual(self.check("准确率达到 87.3\\%。", "准确率为 87.3%。").returncode, 0)

    def test_changed_citation_or_xref_fails(self):
        self.assertIn("citation marker", self.check("as shown in [3].", "as shown in [4].").stdout)
        self.assertIn("cross-reference", self.check("see Figure 2.", "see Figure 3.").stdout)
        self.assertEqual(self.check("As in (Smith, 2019).", "As in (Smith, 2020).").returncode, 1)
        self.assertEqual(self.check("参见图 3-1。", "参见图 3-2。").returncode, 1)

    def test_listed_term_count_must_match(self):
        r = self.check("The sample was tested; each sample passed.", "The specimen was tested; each sample passed.", "--terms", "sample")
        self.assertEqual(r.returncode, 1)
        self.assertIn("glossary term", r.stdout)

    def test_modal_change_is_soft_only(self):
        r = self.check("The results suggest that A may help.", "The results show that A helps.")
        self.assertEqual(r.returncode, 0)
        self.assertIn("SOFT", r.stdout)
        r = self.check("结果表明方法可能有效。", "结果证明方法有效。")
        self.assertEqual(r.returncode, 0)
        self.assertIn("SOFT", r.stdout)

    def test_record_appends(self):
        r = self.sh(FIX, "record", "--class", "language", "--where", "摘要", "--what", "去口语化", "--verify", "invariants 通过")
        self.assertEqual(r.returncode, 0)
        self.sh(FIX, "record", "--class", "mechanical", "--where", "x", "--what", "y", "--verify", "z")
        data = json.loads((self.cwd / ".vp" / "state" / "fixes.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["fixes"]), 2)


class RestructureTests(Base):
    DOC = "# 1 绪论\n\n背景段。\n\n问题段。\n\n# 2 方法\n\n方法段一。\n\n方法段二。\n\n# 3 结果\n\n结果段。\n"

    def test_latex_heading_followed_by_label_on_the_same_line(self):
        self.w("c.tex", "\\chapter{方法}\n\\section{整体框架}\\label{sec:framework}\n\\section[短]{融合 \\textbf{检索}}\\label{sec:f}\n")
        out = self.sh(RES, "headings", "c.tex").stdout
        self.assertIn("整体框架", out)
        self.assertNotIn("label", out)
        self.assertIn("融合 \\textbf{检索}", out)

    def test_check_plan_reads_several_files_in_order(self):
        self.w("plan.json", json.dumps({"headings": ["1 绪论", "2 方法"]}, ensure_ascii=False))
        self.w("c1.md", "# 1 绪论\n\n甲。\n")
        self.w("c2.md", "# 2 方法\n\n乙。\n")
        self.assertEqual(self.sh(RES, "check-plan", "plan.json", "c1.md", "c2.md").returncode, 0)
        self.assertEqual(self.sh(RES, "check-plan", "plan.json", "c2.md", "c1.md").returncode, 1)

    def test_headings_listing(self):
        self.w("d.md", self.DOC)
        self.assertIn("方法", self.sh(RES, "headings", "d.md").stdout)

    def test_check_plan_matches_ignoring_numbers(self):
        self.w("d.md", "# 1 绪论\n\n# 2 结果\n\n# 3 方法\n")
        self.w("plan.json", json.dumps({"headings": ["1 绪论", "2 结果", "3 方法"]}, ensure_ascii=False))
        self.assertEqual(self.sh(RES, "check-plan", "plan.json", "d.md").returncode, 0)
        self.w("plan.json", json.dumps({"headings": ["1 绪论", "2 方法", "3 结果"]}, ensure_ascii=False))
        r = self.sh(RES, "check-plan", "plan.json", "d.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("different order", r.stdout)

    def test_missing_and_extra_headings(self):
        self.w("d.md", "# 绪论\n\n# 额外\n")
        self.w("plan.json", json.dumps({"headings": ["绪论", "方法"]}, ensure_ascii=False))
        out = self.sh(RES, "check-plan", "plan.json", "d.md").stdout
        self.assertIn("方法", out)
        self.assertIn("额外", out)

    def test_pure_move_passes_and_loss_fails(self):
        moved = "# 1 绪论\n\n背景段。\n\n问题段。\n\n# 2 结果\n\n结果段。\n\n# 3 方法\n\n方法段一。\n\n方法段二。\n"
        self.w("b.md", self.DOC)
        self.w("a.md", moved)
        self.assertEqual(self.sh(RES, "paragraphs", "b.md", "a.md").returncode, 0)
        self.w("a.md", moved.replace("方法段二。\n", ""))
        r = self.sh(RES, "paragraphs", "b.md", "a.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("方法段二", r.stdout)
        self.w("a.md", moved + "\n方法段一。\n")
        self.assertEqual(self.sh(RES, "paragraphs", "b.md", "a.md").returncode, 1)  # duplicated

    def test_edit_during_move_is_visible(self):
        self.w("b.md", self.DOC)
        self.w("a.md", self.DOC.replace("结果段。", "结果段（已改）。"))
        r = self.sh(RES, "paragraphs", "b.md", "a.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("new or altered", r.stdout)

    def test_gate(self):
        d = self.cwd / "r1"
        d.mkdir()
        self.assertEqual(self.sh(RES, "gate", "r1").returncode, 1)
        plan = {"name": "n", "backup": "", "changes_claims": False, "headings": ["绪论"], "confirmed_by": "", "confirmed_on": ""}
        (d / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        for n in ("reverse-outline.md", "diagnosis.md", "regression.md"):
            (d / n).write_text("（待填）", encoding="utf-8")
        r = self.sh(RES, "gate", "r1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("backup", r.stdout)
        plan.update(backup="b.docx", confirmed_by="user", confirmed_on="2026-12-07")
        (d / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        for n in ("reverse-outline.md", "diagnosis.md", "regression.md"):
            (d / n).write_text("done", encoding="utf-8")
        self.assertEqual(self.sh(RES, "gate", "r1").returncode, 0)
        plan["changes_claims"] = True
        (d / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        self.assertIn("revision task", self.sh(RES, "gate", "r1").stdout)

    def test_latex_headings(self):
        self.w("d.tex", "\\chapter{绪论}\n\n文字。\n\n\\section{背景}\n")
        self.assertIn("背景", self.sh(RES, "headings", "d.tex").stdout)


if __name__ == "__main__":
    unittest.main()
