import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESPOND = ROOT / "skills" / "vp-respond" / "scripts" / "respond.py"
SUBMIT = ROOT / "skills" / "vp-submit" / "scripts" / "submit.py"
DEFENSE = ROOT / "skills" / "vp-defense" / "scripts" / "defense.py"
ASSEMBLE = ROOT / "skills" / "vp-assemble" / "scripts" / "assemble.py"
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
        p = self.cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return name

    def j(self, name, obj):
        return self.w(name, json.dumps(obj, ensure_ascii=False))


GOOD_RESPONSE = """# 意见响应：rev1

## R1.1

- 意见：缺少与方法 B 的对比
- 处理：接受
- 位置：第 5 章 5.2 节，表 5-3
- 改前：表 5-3 只有方法 A 的结果。
- 改后：表 5-3 增加方法 B 一行，准确率为 90.1%。
- 说明：补做了对比，结论不变。

## R1.2

- 意见：创新性不清楚
- 处理：反驳
- 位置：第 2 章 2.4 节
- 改前：无
- 改后：无
- 说明：2.4 节已说明与文献 [7] 的设定差别，保留原表述。

## 给导师或委员会的说明

本轮补充了 R1.1 的对比实验。R1.2 没有改动，理由见该条：2.4 节已有区分。请老师判断是否还需要补充说明。
"""


class RespondTests(Base):
    def setup_task(self, response=GOOD_RESPONSE):
        self.j(".vp/tasks/rev1/triage.json", [
            {"id": "R1.1", "text": "缺少对比", "anchor": "表 5-3", "triage": "接受", "reason": "", "checked": True},
            {"id": "R1.2", "text": "创新性", "anchor": "2.4 节", "triage": "反驳", "reason": "2.4 节已写", "checked": True},
        ])
        self.w(".vp/tasks/rev1/response.md", response)
        self.w("before.txt", "第5章 表 5-3 只有方法 A 的结果。")
        self.w("after.txt", "表 5-3 增加方法 B 一行，准确率为 90.1%。")

    def test_complete_response_passes(self):
        self.setup_task()
        r = self.sh(RESPOND, "check", "rev1", "--before", "before.txt", "--after", "after.txt")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_missing_section_and_placeholder(self):
        self.setup_task(GOOD_RESPONSE.replace("## R1.2", "## R9.9").replace("准确率为 90.1%。\n- 说明：补做了对比，结论不变。", "准确率为 90.1%。\n- 说明：待填"))
        r = self.sh(RESPOND, "check", "rev1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("R1.2: has no", r.stdout)
        self.assertIn("R9.9", r.stdout)
        self.assertIn("placeholder", r.stdout)

    def test_claimed_change_not_in_revised_text(self):
        self.setup_task()
        self.w("after.txt", "表 5-3 没有变化。")
        r = self.sh(RESPOND, "check", "rev1", "--before", "before.txt", "--after", "after.txt")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not found in the revised text", r.stdout)

    def test_before_text_must_be_copied(self):
        self.setup_task()
        self.w("before.txt", "完全不同的内容。")
        r = self.sh(RESPOND, "check", "rev1", "--before", "before.txt", "--after", "after.txt")
        self.assertIn("not found in the text before revision", r.stdout)

    def test_rebuttal_with_change_text_fails(self):
        self.setup_task(GOOD_RESPONSE.replace("- 改后：无\n- 说明：2.4", "- 改后：已在 2.4 节补充一句\n- 说明：2.4"))
        r = self.sh(RESPOND, "check", "rev1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("反驳 changes nothing", r.stdout)

    def test_decision_must_match_triage(self):
        self.setup_task(GOOD_RESPONSE.replace("- 处理：反驳", "- 处理：接受"))
        r = self.sh(RESPOND, "check", "rev1")
        self.assertIn("differs from the triage decision", r.stdout)

    def test_declined_comment_must_be_in_the_note(self):
        self.setup_task(GOOD_RESPONSE.replace("R1.2 没有改动，理由见该条：2.4 节已有区分。", "其余意见均已处理。"))
        r = self.sh(RESPOND, "check", "rev1")
        self.assertIn("declined comments not named", r.stdout)

    def test_unwritten_note_fails(self):
        self.setup_task(GOOD_RESPONSE.split("## 给导师或委员会的说明")[0] + "## 给导师或委员会的说明\n\n用不超过一页写：这一轮改了什么\n")
        self.assertEqual(self.sh(RESPOND, "check", "rev1").returncode, 1)

    def test_matrix(self):
        self.setup_task()
        out = self.sh(RESPOND, "matrix", "rev1").stdout
        self.assertIn("R1.1", out)
        self.assertIn("完整", out)


class SubmitTests(Base):
    def add(self, i="M1", name="送审"):
        return self.sh(SUBMIT, "add", "--id", i, "--name", name, "--due", "2027-04-20", "--materials", "盲审版; 查重报告")

    def test_add_list_render(self):
        self.assertEqual(self.add().returncode, 0)
        self.assertNotEqual(self.add().returncode, 0)  # duplicate id
        self.assertIn("送审", self.sh(SUBMIT, "list").stdout)
        self.assertIn("M1", (self.cwd / ".vp" / "artifacts" / "project" / "delivery-status.md").read_text(encoding="utf-8"))

    def test_set_needs_user_and_evidence(self):
        self.add()
        self.assertNotEqual(self.sh(SUBMIT, "set", "M1", "--status", "done", "--evidence", "回执").returncode, 0)
        self.assertNotEqual(self.sh(SUBMIT, "set", "M1", "--status", "done", "--by", "user").returncode, 0)
        self.assertNotEqual(self.sh(SUBMIT, "set", "M1", "--status", "blocked", "--reason", "等签字", "--by", "user").returncode, 0)

    def test_gate(self):
        self.assertEqual(self.sh(SUBMIT, "gate").returncode, 1)  # nothing recorded
        self.add()
        self.add("M2", "答辩")
        self.assertEqual(self.sh(SUBMIT, "gate").returncode, 1)
        self.sh(SUBMIT, "set", "M1", "--status", "done", "--evidence", "回执截图", "--by", "user")
        self.sh(SUBMIT, "set", "M2", "--status", "blocked", "--reason", "等导师签字", "--owner", "导师", "--by", "user")
        self.assertEqual(self.sh(SUBMIT, "gate").returncode, 0)

    def test_blind_check(self):
        self.w("blind.txt", "# 摘要\n\n作者张三在李老师指导下完成。\n\n# 致谢\n\n感谢。\n")
        r = self.sh(SUBMIT, "blind-check", "blind.txt", "--terms", "张三; 李老师; 王五")
        self.assertEqual(r.returncode, 1)
        self.assertIn("张三", r.stdout)
        self.assertIn("致谢", r.stdout)
        self.assertNotIn("王五", r.stdout.split("NOTE")[0])
        self.w("blind.txt", "# 摘要\n\n本文研究……\n")
        self.assertEqual(self.sh(SUBMIT, "blind-check", "blind.txt", "--terms", "张三").returncode, 0)


class DefenseTests(Base):
    def test_timing_over_and_within(self):
        body = "这是一句讲稿。" * 20  # 140 characters
        self.w("s.md", "## 背景\n\n" + body + "\n\n## 方法\n\n" + body + "\n\n## 结果\n\n" + body + "\n")
        self.assertEqual(self.sh(DEFENSE, "timing", "s.md", "--minutes", "5").returncode, 0)
        r = self.sh(DEFENSE, "timing", "s.md", "--minutes", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("over the slot", r.stdout)

    def test_timing_ignores_notes_and_flags_empty_slide(self):
        self.w("s.md", "## 一\n\n[停顿三秒，指向图]（备注：不要读）\n\n## 二\n\n说话。\n")
        r = self.sh(DEFENSE, "timing", "s.md", "--minutes", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("has no spoken script", r.stdout)

    def test_qa_check(self):
        self.j(".vp/state/claims.json", {"claims": [{"id": "C1", "status": "formal"}, {"id": "C2", "status": "candidate"}]})
        qa = [
            {"question": "样本为什么这么少？", "kind": "limitation", "headline": "样本受限于伦理审批，已在 6.2 节说明影响范围。", "where": "第 6 章 6.2 节", "claims": ["C1"], "rehearsed": True},
            {"question": "方法是否可推广？", "kind": "weakness", "headline": "这个问题很好，我认为可以", "where": "第 4 章", "claims": ["C2"]},
            {"question": "无依据", "kind": "method", "headline": "", "where": "", "claims": []},
        ]
        self.j("qa.json", qa)
        r = self.sh(DEFENSE, "qa-check", "qa.json")
        self.assertEqual(r.returncode, 1)
        out = r.stdout
        self.assertIn("PASS Q1", out)
        self.assertIn("filler", out)
        self.assertIn("not formal", out)
        self.assertIn("no headline answer", out)
        self.assertIn("not yet rehearsed", out)

    def test_deck_check(self):
        self.w("t.txt", "图 3-2 系统结构\n\n表 4-1 结果对比\n")
        self.j("deck.json", [{"n": 1, "title": "结构", "source": "图 3-2"}, {"n": 2, "title": "结果", "source": "表 4-1"}, {"n": 3, "title": "回看", "source": "第3章"}])
        r = self.sh(DEFENSE, "deck-check", "deck.json", "--text", "t.txt")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("after chapter 4", r.stdout)
        self.j("deck.json", [{"n": 1, "title": "凭空", "source": "图 9-9"}])
        self.assertEqual(self.sh(DEFENSE, "deck-check", "deck.json", "--text", "t.txt").returncode, 1)


class AssembleTests(Base):
    def minimal(self):
        self.j(".vp/state/claims.json", {"questions": [], "evidence": [], "claims": []})
        self.j(".vp/state/citations.json", {"entries": [{"key": "a", "title": "t", "status": "verified", "retraction": "not_flagged"}]})
        (self.cwd / ".vp" / "tasks" / "archive").mkdir(parents=True, exist_ok=True)
        self.sh(SUBMIT, "add", "--id", "M1", "--name", "答辩")
        self.sh(SUBMIT, "set", "M1", "--status", "done", "--evidence", "通知", "--by", "user")

    def record_all(self):
        for name in ("consistency", "format", "numbers", "similarity", "rules"):
            self.w(f"ev/{name}.txt", "ok")
            self.assertEqual(self.sh(ASSEMBLE, "record", name, "--evidence", f"ev/{name}.txt", "--by", "user").returncode, 0)

    def test_empty_project_fails(self):
        r = self.sh(ASSEMBLE, "gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("gate(s) failed", r.stdout)

    def test_record_rules(self):
        self.w("ev.txt", "ok")
        self.assertNotEqual(self.sh(ASSEMBLE, "record", "numbers", "--evidence", "ev.txt").returncode, 0)  # no --by user
        self.assertNotEqual(self.sh(ASSEMBLE, "record", "bogus", "--evidence", "ev.txt", "--by", "user").returncode, 0)
        self.assertNotEqual(self.sh(ASSEMBLE, "record", "numbers", "--evidence", "missing.txt", "--by", "user").returncode, 0)
        self.w("empty.txt", "")
        self.assertNotEqual(self.sh(ASSEMBLE, "record", "numbers", "--evidence", "empty.txt", "--by", "user").returncode, 0)

    def test_disclosure_refuses_unreviewed_draft(self):
        self.assertNotEqual(self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user").returncode, 0)  # no draft
        self.w(".vp/artifacts/project/ai-disclosure-draft.md", "第 3 章改写（待作者确认）")
        self.assertNotEqual(self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user").returncode, 0)
        self.w(".vp/artifacts/project/ai-disclosure-draft.md", "第 3 章语言润色。")
        self.assertEqual(self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user").returncode, 0)

    def test_full_pass(self):
        self.minimal()
        self.record_all()
        self.w(".vp/artifacts/project/ai-disclosure-draft.md", "语言润色。")
        self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user")
        r = self.sh(ASSEMBLE, "gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("full-text consistency: not run", r.stdout)
        self.w("mirror.md", "## 摘要\n\n准确率为 85.3%。\n\n## 实验\n\n准确率为 85.3%。\n")
        r = self.sh(ASSEMBLE, "gate", "--text", "mirror.md")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("ALL GATES PASS", r.stdout)

    def test_abstract_number_missing_from_body_blocks_the_gate(self):
        self.minimal()
        self.record_all()
        self.w(".vp/artifacts/project/ai-disclosure-draft.md", "语言润色。")
        self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user")
        self.w("mirror.md", "## 摘要\n\n准确率为 87.3%。\n\n## 实验\n\n准确率为 85.3%。\n")
        r = self.sh(ASSEMBLE, "gate", "--text", "mirror.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("full-text consistency: 1 finding", r.stdout)

    def test_each_blocker_is_reported(self):
        self.minimal()
        self.record_all()
        self.w(".vp/artifacts/project/ai-disclosure-draft.md", "语言润色。")
        self.sh(ASSEMBLE, "confirm-disclosure", "--by", "user")
        # an open task, a candidate claim, a failing citation, an undecided issue
        (self.cwd / ".vp" / "tasks" / "ch3").mkdir(parents=True)
        self.j(".vp/state/claims.json", {"questions": [], "evidence": [], "claims": [{"id": "C9", "status": "candidate"}]})
        self.j(".vp/state/citations.json", {"entries": [{"key": "b", "title": "t", "status": "NOT_FOUND"}]})
        self.sh(ROOT / "skills" / "vp-issue-capture" / "scripts" / "issues.py", "add", "--task", "x", "--where", "w", "--kind", "judgment", "--summary", "s")
        out = self.sh(ASSEMBLE, "gate").stdout
        self.assertIn("tasks still open", out)
        self.assertIn("citation gate", out)
        self.assertIn("issues:", out)
        self.assertIn("claims", out)

    def test_deleted_evidence_file_fails(self):
        self.minimal()
        self.record_all()
        (self.cwd / "ev" / "numbers.txt").unlink()
        out = self.sh(ASSEMBLE, "gate").stdout
        self.assertIn("numbers: evidence file", out)


if __name__ == "__main__":
    unittest.main()
