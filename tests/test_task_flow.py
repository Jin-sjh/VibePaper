import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
import os
import subprocess

ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def run(script, *args):
    # No -I here: isolated mode would ignore PYTHONIOENCODING, and the scripts print Chinese.
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", env=ENV)


TASK = ROOT / "skills" / "vp-propose" / "scripts" / "task.py"
VERIFY = ROOT / "skills" / "vp-verify" / "scripts" / "verify.py"
ARCHIVE = ROOT / "skills" / "vp-archive" / "scripts" / "archive.py"
VERIFICATION_TEMPLATE = ROOT / "skills" / "vp-workflow-setup" / "assets" / "verification-template.md"

CLAIMS = {
    "questions": [],
    "evidence": [{"id": "ER-20261207-lat-01", "source": "exp/run1.csv", "source_type": "experiment artifact", "strength": "supported", "supports": ["C1"]}],
    "claims": [{"id": "C1", "text": "方法 A 降低延迟约 20%", "status": "candidate", "strength": "supported", "evidence": ["ER-20261207-lat-01"],
                "allowed_wording": "在测试集上降低约 20%", "forbidden_wording": "显著提升所有场景"}],
}
TASKS_OK = "- [ ] T1 补实验\n  - Files: 第 4 章\n  - Steps: 跑三组\n  - Verify: 数字对 results.csv\n  - Depends: 无\n- [ ] T2 写节\n  - Files: 第 4.3 节\n  - Verify: 引用核验通过\n  - Depends: T1\n"


class Project:
    def __init__(self, test):
        self.dir = tempfile.TemporaryDirectory()
        test.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        (self.root / ".vp" / "state").mkdir(parents=True)
        (self.root / ".vp" / "workflow" / "templates").mkdir(parents=True)
        (self.root / ".vp" / "workflow" / "templates" / "verification-template.md").write_text(VERIFICATION_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
        (self.root / ".vp" / "manifest.json").write_text('{"paths": {"tasks": null}, "files": {}}', encoding="utf-8")
        (self.root / ".vp" / "state" / "claims.json").write_text(json.dumps(CLAIMS, ensure_ascii=False), encoding="utf-8")
        (self.root / "backup.docx").write_text("x", encoding="utf-8")

    def sh(self, script, *args):
        return run(script, "--root", str(self.root), *args)

    def dirpath(self, name):
        return self.root / ".vp" / "tasks" / name

    def write(self, name, file, text):
        (self.dirpath(name) / file).write_text(text, encoding="utf-8")

    def task_json(self, name):
        return json.loads((self.dirpath(name) / "task.json").read_text(encoding="utf-8"))

    def new_claim_task(self, name="ch4", level="L2"):
        r = self.sh(TASK, "new", name, "--kind", "claim", "--level", level, "--targets", "C1", "--backup", "backup.docx")
        assert r.returncode == 0, r.stderr + r.stdout
        return name

    def confirm(self, script, name, stage):
        args = ["confirm", name] + ([str(stage)] if script != VERIFY else []) + ["--by", "user"]
        return self.sh(script, *args)

    def through_stage_4(self, name="ch4"):
        self.write(name, "proposal.md", "论断 C1")
        assert self.confirm(TASK, name, 1).returncode == 0
        self.write(name, "design.md", "论证结构")
        assert self.confirm(TASK, name, 2).returncode == 0
        self.write(name, "tasks.md", TASKS_OK)
        assert self.confirm(TASK, name, 3).returncode == 0
        self.write(name, "tasks.md", TASKS_OK.replace("[ ]", "[x]"))
        self.write(name, "verification.md", "T1 通过\nT2 通过\n")
        r = self.confirm(TASK, name, 4)
        assert r.returncode == 0, r.stdout
        return name


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)

    def test_new_creates_files_and_manifest_path(self):
        name = self.p.new_claim_task()
        for f in ("proposal.md", "design.md", "tasks.md", "task.json", "verification.md"):
            self.assertTrue((self.p.dirpath(name) / f).exists(), f)
        self.assertEqual(json.loads((self.p.root / ".vp" / "manifest.json").read_text(encoding="utf-8"))["paths"]["tasks"], ".vp/tasks")

    def test_small_levels_are_refused(self):
        r = self.p.sh(TASK, "new", "x", "--kind", "claim", "--level", "L1")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(self.p.dirpath("x").exists())

    def test_template_placeholders_block_stage_1(self):
        name = self.p.new_claim_task()
        r = self.p.sh(TASK, "gate", name, "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("待填", r.stdout)

    def test_confirm_requires_by_user_and_gate(self):
        name = self.p.new_claim_task()
        self.assertNotEqual(self.p.sh(TASK, "confirm", name, "1").returncode, 0)
        self.assertEqual(self.p.confirm(TASK, name, 1).returncode, 1)
        self.assertEqual(self.p.task_json(name)["stages"], {})

    def test_stages_cannot_be_skipped(self):
        name = self.p.new_claim_task()
        self.p.write(name, "design.md", "ok")
        r = self.p.confirm(TASK, name, 2)
        self.assertEqual(r.returncode, 1)
        self.assertIn("stage 1 is confirmed", r.stdout)

    def test_l4_needs_advisor(self):
        name = self.p.new_claim_task(level="L4")
        self.p.write(name, "proposal.md", "论断")
        self.assertEqual(self.p.sh(TASK, "gate", name, "1").returncode, 1)
        self.assertEqual(self.p.sh(TASK, "advisor", name, "--by", "user").returncode, 0)
        self.assertEqual(self.p.sh(TASK, "gate", name, "1").returncode, 0)

    def test_tasks_check_finds_missing_fields_and_cycles(self):
        name = self.p.new_claim_task()
        self.p.write(name, "tasks.md", "- [ ] T1 a\n  - Files: x\n  - Depends: T2\n- [ ] T2 b\n  - Files: y\n  - Verify: v\n  - Depends: T1\n")
        r = self.p.sh(TASK, "check-tasks", name)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Verify is empty", r.stdout)
        self.assertIn("cycle", r.stdout)
        self.p.write(name, "tasks.md", TASKS_OK)
        self.assertEqual(self.p.sh(TASK, "check-tasks", name).returncode, 0)
        self.assertEqual(self.p.sh(TASK, "check-tasks", name, "--done").returncode, 1)

    def test_stage_3_needs_claim_plan_and_backup(self):
        name = self.p.new_claim_task()
        self.p.write(name, "proposal.md", "p")
        self.p.confirm(TASK, name, 1)
        self.p.write(name, "design.md", "d")
        self.p.confirm(TASK, name, 2)
        self.p.write(name, "tasks.md", TASKS_OK)
        # claim loses its evidence
        data = json.loads(json.dumps(CLAIMS))
        data["claims"][0]["evidence"] = []
        (self.p.root / ".vp" / "state" / "claims.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        r = self.p.sh(TASK, "gate", name, "3")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no evidence record and no planned_evidence", r.stdout)
        data["claims"][0]["planned_evidence"] = [{"type": "实验", "criterion": "x", "section": "4", "available": True}]
        (self.p.root / ".vp" / "state" / "claims.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.p.sh(TASK, "gate", name, "3").returncode, 0)
        task = self.p.task_json(name)
        task["backup"] = ""
        (self.p.dirpath(name) / "task.json").write_text(json.dumps(task), encoding="utf-8")
        self.assertEqual(self.p.sh(TASK, "gate", name, "3").returncode, 1)

    def test_stage_4_needs_ticks_and_verification_lines(self):
        name = self.p.new_claim_task()
        self.p.write(name, "proposal.md", "p")
        self.p.confirm(TASK, name, 1)
        self.p.write(name, "design.md", "d")
        self.p.confirm(TASK, name, 2)
        self.p.write(name, "tasks.md", TASKS_OK)
        self.p.confirm(TASK, name, 3)
        self.assertEqual(self.p.sh(TASK, "gate", name, "4").returncode, 1)
        self.p.write(name, "tasks.md", TASKS_OK.replace("[ ]", "[x]"))
        r = self.p.sh(TASK, "gate", name, "4")
        self.assertIn("no line in verification.md", r.stdout)
        self.p.write(name, "verification.md", "T1 T2")
        self.assertEqual(self.p.sh(TASK, "gate", name, "4").returncode, 0)

    def test_revision_triage_rules(self):
        r = self.p.sh(TASK, "new", "rev1", "--kind", "revision", "--level", "L3", "--backup", "backup.docx")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.p.write("rev1", "proposal.md", "R1.1 R1.2")
        self.assertEqual(self.p.sh(TASK, "gate", "rev1", "1").returncode, 1)
        (self.p.dirpath("rev1") / "source" / "review.txt").write_text("意见原文", encoding="utf-8")
        items = [
            {"id": "R1.1", "text": "样本量小", "anchor": "3.2", "triage": "接受", "checked": True},
            {"id": "R1.2", "text": "结论过强", "anchor": "5.1", "triage": "反驳", "reason": "", "checked": False},
        ]
        self.p.write("rev1", "triage.json", json.dumps(items, ensure_ascii=False))
        r = self.p.sh(TASK, "gate", "rev1", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not checked against the paper", r.stdout)
        self.assertIn("needs a reason", r.stdout)
        items[1].update({"reason": "5.1 节已限定在测试集上", "checked": True})
        self.p.write("rev1", "triage.json", json.dumps(items, ensure_ascii=False))
        self.assertEqual(self.p.sh(TASK, "gate", "rev1", "1").returncode, 0)

    def test_status_lists_open_tasks(self):
        self.p.new_claim_task()
        r = self.p.sh(TASK, "status")
        self.assertIn("ch4", r.stdout)
        self.assertIn("next stage 1", r.stdout)


def good_verdicts():
    return {
        "verifier": "subagent", "fresh_context": True, "date": "2026-12-07",
        "claims": [{"id": "C1", "supported": "yes", "wording_exceeds": False, "tier": "none", "evidence": "表 2", "adjudication": "确认", "reason": "数字一致"}],
        "findings": [],
        "checks": [{"name": n, "result": "pass", "evidence": "ran it"} for n in ("consistency", "citation", "numbers", "format")],
    }


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)
        self.name = self.p.new_claim_task()

    def gate(self):
        return self.p.sh(VERIFY, "gate", self.name)

    def test_gate_needs_stage_4(self):
        self.p.write(self.name, "verdicts.json", json.dumps(good_verdicts(), ensure_ascii=False))
        r = self.gate()
        self.assertEqual(r.returncode, 1)
        self.assertIn("stage 4 is confirmed", r.stdout)

    def test_packet_hides_drafting_material(self):
        self.p.write(self.name, "proposal.md", "SECRET-PROPOSAL-REASONING")
        self.p.write(self.name, "design.md", "SECRET-DESIGN-REASONING")
        data = json.loads(json.dumps(CLAIMS))
        data["claims"][0]["history"] = [{"on": "2026-12-01", "from": "observed", "to": "supported", "evidence": ["x"], "why": "SECRET-HISTORY"}]
        (self.p.root / ".vp" / "state" / "claims.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        r = self.p.sh(VERIFY, "packet", self.name)
        self.assertEqual(r.returncode, 0, r.stderr)
        packet = (self.p.dirpath(self.name) / "verify-packet.md").read_text(encoding="utf-8")
        self.assertIn("方法 A 降低延迟约 20%", packet)
        self.assertIn("ER-20261207-lat-01", packet)
        self.assertNotIn("SECRET", packet)
        skeleton = json.loads((self.p.dirpath(self.name) / "verdicts.json").read_text(encoding="utf-8"))
        self.assertEqual([c["id"] for c in skeleton["claims"]], ["C1"])
        self.assertEqual(self.gate().returncode, 1)  # an unfilled skeleton never passes

    def test_good_verdicts_pass_after_stage_4(self):
        self.p.through_stage_4(self.name)
        self.p.write(self.name, "verdicts.json", json.dumps(good_verdicts(), ensure_ascii=False))
        r = self.gate()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.p.confirm(VERIFY, self.name, 5).returncode, 0)
        self.assertIn("5", self.p.task_json(self.name)["stages"])

    def mutated(self, mutate):
        self.p.through_stage_4(self.name)
        v = good_verdicts()
        mutate(v)
        self.p.write(self.name, "verdicts.json", json.dumps(v, ensure_ascii=False))
        return self.gate()

    def test_not_fresh_context_fails(self):
        r = self.mutated(lambda v: v.update(fresh_context=False))
        self.assertEqual(r.returncode, 1)
        self.assertIn("fresh context", r.stdout)

    def test_missing_claim_verdict_fails(self):
        r = self.mutated(lambda v: v.update(claims=[]))
        self.assertIn("C1: no verdict", r.stdout)

    def test_confirming_over_a_finding_needs_overrule_evidence(self):
        def m(v):
            v["claims"][0].update(supported="no", tier="HIGH")
        r = self.mutated(m)
        self.assertEqual(r.returncode, 1)
        self.assertIn("overrule_evidence", r.stdout)

    def test_reject_must_be_handled(self):
        def m(v):
            v["claims"][0].update(supported="no", tier="HIGH", adjudication="否定")
        self.assertIn("not handled", self.mutated(m).stdout)

    def test_kept_by_user_counts_as_handled(self):
        def m(v):
            v["claims"][0].update(supported="partial", adjudication="降级", kept_by_user={"on": "2026-12-07"})
        self.assertEqual(self.mutated(m).returncode, 0)

    def test_degraded_check_needs_user_confirmation(self):
        def m(v):
            v["checks"][1] = {"name": "citation", "result": "degraded", "evidence": "manual.md", "confirmed_by": ""}
        self.assertEqual(self.mutated(m).returncode, 1)

        def m2(v):
            v["checks"][1] = {"name": "citation", "result": "degraded", "evidence": "manual.md", "confirmed_by": "user"}
        self.assertEqual(self.mutated(m2).returncode, 0)

    def test_missing_check_fails(self):
        r = self.mutated(lambda v: v["checks"].pop())
        self.assertIn("check 'format'", r.stdout)

    def test_refutation_of_a_comment_must_cite_text(self):
        self.p.through_stage_4(self.name)
        self.p.write(self.name, "triage.json", json.dumps([{"id": "R1.1", "text": "t", "anchor": "a", "triage": "反驳", "reason": "r", "checked": True}], ensure_ascii=False))
        v = good_verdicts()
        v["findings"] = [{"id": "R1.1", "adjudication": "否定", "evidence": "", "reason": "读漏了"}]
        self.p.write(self.name, "verdicts.json", json.dumps(v, ensure_ascii=False))
        self.assertIn("must cite the text", self.gate().stdout)
        v["findings"][0]["evidence"] = "5.1 节第 3 句"
        self.p.write(self.name, "verdicts.json", json.dumps(v, ensure_ascii=False))
        self.assertEqual(self.gate().returncode, 0)


class SweepTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    TEXT = (
        "## 摘要\n\n准确率达到 87.3\\%，证明了方法有效。响应时间为 850 ms。数据集共 1,200 个问题。\n\n"
        "## 第 1 章 绪论\n\n见第 3 章和图 4.1，2024 年提出。共 1200 个问题，使用检索增广生成。\n\n"
        "## 第 4 章 实验\n\n准确率为 85.3%，响应时间为 0.85 秒，测试用 1000 个问题。这证明不了什么。\n\n"
        "## 结论\n\n### 展望\n\n准确率 85.3%。\n"
    )

    def consistency(self, text=None, claims=None):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        (root / ".vp" / "state").mkdir(parents=True)
        (root / ".vp" / "state" / "claims.json").write_text(json.dumps({"claims": claims if claims is not None else [
            {"id": "C1", "status": "formal", "forbidden_wording": "证明；显著优于"}, {"id": "C2", "status": "discarded", "forbidden_wording": "准确率"}]}, ensure_ascii=False), encoding="utf-8")
        (root / "m.md").write_text(text or self.TEXT, encoding="utf-8")
        return root, lambda *a: run(VERIFY, "--root", str(root), *a)

    def test_consistency_finds_the_abstract_number_and_wording(self):
        root, sh = self.consistency()
        r = sh("consistency", str(root / "m.md"))
        self.assertEqual(r.returncode, 1)
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
        self.assertEqual(len(fails), 2, r.stdout)          # 87.3% and 证明 in the abstract; nothing else
        self.assertIn("87.3", fails[0])
        self.assertIn("证明", fails[1])
        self.assertNotIn("850", r.stdout)                  # 850 ms equals 0.85 秒
        self.assertNotIn("1,200 个", "".join(fails))       # 1,200 equals 1200 in the body
        warns = "".join(l for l in r.stdout.splitlines() if l.startswith("WARN"))
        self.assertIn("个问题", warns)                      # 1200 against 1000
        self.assertIn("证明", warns)                        # forbidden wording outside the front matter only warns
        self.assertNotIn("C2", r.stdout)                   # a discarded claim does not count

    def test_consistency_terms_and_waivers(self):
        root, sh = self.consistency()
        f = str(root / "m.md")
        self.assertEqual(sh("term", "--use", "检索增强生成", "--avoid", "检索增广生成").returncode, 0)
        out = sh("consistency", f).stdout
        self.assertIn("检索增广生成", out)
        keys = [l.split("[")[1].split("]")[0] for l in out.splitlines() if l.startswith("FAIL")]
        self.assertNotEqual(sh("waive", f, keys[0], "--reason", "x").returncode, 0)             # not the user
        self.assertNotEqual(sh("waive", f, "deadbeef", "--reason", "x", "--by", "user").returncode, 0)  # no such finding
        for k in keys:
            self.assertEqual(sh("waive", f, k, "--reason", "导师确认", "--by", "user").returncode, 0)
        r = sh("consistency", f)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("2 finding(s) waived", r.stdout)

    def test_consistency_clean_text_and_missing_front(self):
        root, sh = self.consistency("## 摘要\n\n共 3 个模型，准确率 85.3%。\n\n## 实验\n\n准确率 85.3\\%。\n", [])
        r = sh("consistency", str(root / "m.md"))
        self.assertEqual(r.returncode, 0, r.stdout)
        root, sh = self.consistency("## 实验\n\n准确率 85.3%。\n", [])
        self.assertIn("no abstract or conclusion", sh("consistency", str(root / "m.md")).stdout)

    def test_sweep_reads_the_chinese_word_caption_label(self):
        r = self.sweep("见图表 1。\n图表 1 系统整体框架\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def sweep(self, text):
        f = Path(self.dir.name) / "t.txt"
        f.write_text(text, encoding="utf-8")
        return run(VERIFY, "sweep", str(f))

    def test_clean_text_passes(self):
        r = self.sweep("如图 3-1 所示，结果良好。\n图 3-1 系统结构\n表 3-1 参数\n见表 3-1。\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_dangling_reference_and_duplicate_caption_fail(self):
        r = self.sweep("见图 3-2。\n图 3-1 系统结构\n图 3-1 系统结构\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("3.2", r.stdout)
        self.assertIn("2 captions", r.stdout)

    def test_gap_and_unreferenced_are_warnings_only(self):
        r = self.sweep("见表 1。\n表 1 a\n表 3 b\n")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("WARN", r.stdout)
        self.assertIn("never referenced", r.stdout)

    def test_english_labels(self):
        r = self.sweep("Figure 2 shows the setup.\nFigure 1. Overview\nFigure 2. Setup\nSee Figure 1.\n")
        self.assertEqual(r.returncode, 0, r.stdout)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)
        self.name = self.p.new_claim_task()
        self.p.through_stage_4(self.name)
        self.p.write(self.name, "verdicts.json", json.dumps(good_verdicts(), ensure_ascii=False))
        assert self.p.confirm(VERIFY, self.name, 5).returncode == 0
        delivered = VERIFICATION_TEMPLATE.read_text(encoding="utf-8")
        filled = []
        for line in delivered.splitlines():
            filled.append(line + "无" if line.startswith("- ") and line.rstrip().endswith("：") else line)
        self.p.write(self.name, "verification.md", "T1 T2\n" + "\n".join(filled))

    def make_formal(self, formal=True):
        data = json.loads(json.dumps(CLAIMS))
        c = data["claims"][0]
        if formal:
            c.update(status="formal", confirmed_by="user", confirmed_on="2026-12-07")
        (self.p.root / ".vp" / "state" / "claims.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_candidate_claim_blocks_delivery(self):
        r = self.p.sh(ARCHIVE, "gate", self.name, "6")
        self.assertEqual(r.returncode, 1)
        self.assertIn("C1", r.stdout)

    def test_formal_claim_without_user_confirmation_blocks(self):
        self.make_formal()
        data = json.loads((self.p.root / ".vp" / "state" / "claims.json").read_text(encoding="utf-8"))
        data["claims"][0]["confirmed_by"] = "agent"
        (self.p.root / ".vp" / "state" / "claims.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.p.sh(ARCHIVE, "gate", self.name, "6").returncode, 1)

    def test_empty_delivery_lines_block(self):
        self.make_formal()
        self.p.write(self.name, "verification.md", "T1 T2\n" + VERIFICATION_TEMPLATE.read_text(encoding="utf-8"))
        r = self.p.sh(ARCHIVE, "gate", self.name, "6")
        self.assertEqual(r.returncode, 1)
        self.assertIn("empty 交付 lines", r.stdout)

    def test_full_path_to_archive(self):
        self.make_formal()
        self.assertEqual(self.p.confirm(ARCHIVE, self.name, 6).returncode, 0, self.p.sh(ARCHIVE, "gate", self.name, "6").stdout)
        r = self.p.sh(ARCHIVE, "archive", self.name, "--by", "user")
        self.assertEqual(r.returncode, 1)  # no knowledge.md yet
        self.p.write(self.name, "knowledge.md", "无")
        r = self.p.sh(ARCHIVE, "archive", self.name, "--by", "user")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse(self.p.dirpath(self.name).exists())
        archived = list((self.p.root / ".vp" / "tasks" / "archive").glob(f"*-{self.name}"))
        self.assertEqual(len(archived), 1)
        task = json.loads((archived[0] / "task.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(task["stages"]), ["1", "2", "3", "4", "5", "6", "7"])

    def test_revision_needs_response_for_every_comment(self):
        r = self.p.sh(TASK, "new", "rev1", "--kind", "revision", "--level", "L3", "--backup", "backup.docx")
        self.assertEqual(r.returncode, 0)
        self.p.write("rev1", "triage.json", json.dumps([{"id": "R1.1", "text": "t", "anchor": "a", "triage": "接受", "checked": True}], ensure_ascii=False))
        task = self.p.task_json("rev1")
        task["stages"] = {str(i): {"confirmed_by": "user", "confirmed_on": "2026-12-07"} for i in range(1, 6)}
        (self.p.dirpath("rev1") / "task.json").write_text(json.dumps(task), encoding="utf-8")
        self.p.write("rev1", "tasks.md", "- [x] T1 a\n")
        self.p.write("rev1", "verification.md", "## 交付\n\n- 论断记录同步：无\n")
        r = self.p.sh(ARCHIVE, "gate", "rev1", "6")
        self.assertIn("response.md exists", r.stdout)
        self.assertEqual(r.returncode, 1)
        self.p.write("rev1", "response.md", "## R1.1\n已改。")
        r = self.p.sh(ARCHIVE, "gate", "rev1", "6")
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
