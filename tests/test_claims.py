import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from test_skeleton import run, load  # noqa: E402

CLAIMS = ROOT / "skills" / "vp-claims" / "scripts" / "claims.py"

GOOD = {
    "questions": [{"id": "RQ1", "question": "方法 A 是否降低延迟", "type": "confirmatory", "decision": "run experiment"}],
    "evidence": [
        {"id": "ER-20261207-latency-01", "source": "exp/run1.csv", "source_type": "experiment artifact", "strength": "supported", "supports": ["C1"]},
        {"id": "ER-20261207-latency-02", "source": "doi:10.1/x", "source_type": "full paper", "strength": "supported", "supports": ["C1"]},
    ],
    "claims": [{
        "id": "C1", "text": "方法 A 比基线降低 20% 延迟", "question": "RQ1", "status": "candidate", "strength": "supported",
        "evidence": ["ER-20261207-latency-01"], "allowed_wording": "在测试集上降低约 20%", "forbidden_wording": "显著提升所有场景",
        "history": [{"on": "2026-12-07", "from": "observed", "to": "supported", "evidence": ["ER-20261207-latency-01"]}],
        "planned_evidence": [{"type": "实验", "criterion": "延迟降低 ≥ 15%", "section": "第 4 章", "available": True}],
    }],
}


class ClaimsTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.mod = load(CLAIMS)

    def tearDown(self):
        self.dir.cleanup()

    def problems(self, mutate):
        data = copy.deepcopy(GOOD)
        mutate(data)
        return self.mod.validate(data)

    def test_good_record_is_valid(self):
        self.assertEqual(self.mod.validate(GOOD), [])

    def test_silent_upgrade_is_caught(self):
        def m(d):
            d["claims"][0]["history"][0]["evidence"] = []
        self.assertTrue(any("gate 3" in p for p in self.problems(m)))

    def test_history_must_end_at_current_strength(self):
        def m(d):
            d["claims"][0]["history"][0]["to"] = "observed"
        self.assertTrue(any("gate 3" in p for p in self.problems(m)))

    def test_strong_needs_two_records(self):
        def m(d):
            d["claims"][0]["strength"] = "strong"
            d["claims"][0]["history"][0]["to"] = "strong"
            d["evidence"][0]["strength"] = "strong"
        self.assertTrue(any("gate 3" in p and "two or more" in p for p in self.problems(m)))

    def test_abstract_only_cannot_support(self):
        def m(d):
            d["evidence"][0].update(source_type="abstract-only")
        out = self.problems(m)
        self.assertTrue(any("can carry at most speculative" in p for p in out))
        self.assertTrue(any("gate 2" in p or "gate 3" in p for p in out))

    def test_candidate_without_evidence_or_wording_fails(self):
        def m(d):
            d["claims"][0]["evidence"] = []
            d["claims"][0]["forbidden_wording"] = ""
        out = " ".join(self.problems(m))
        self.assertIn("gate 1", out)
        self.assertIn("gate 4", out)

    def test_hypothesis_needs_no_evidence(self):
        def m(d):
            d["claims"][0].update(status="hypothesis", strength="speculative", evidence=[], history=[])
        self.assertEqual(self.problems(m), [])

    def test_contradicting_evidence_needs_uncertainty(self):
        def m(d):
            d["evidence"][1]["contradicts"] = ["C1"]
            d["evidence"][1].pop("supports")
        self.assertTrue(any("gate 5" in p for p in self.problems(m)))

    def test_formal_needs_user_confirmation(self):
        def m(d):
            d["claims"][0]["status"] = "formal"
        self.assertTrue(any("confirmed_by" in p for p in self.problems(m)))

    def test_bad_evidence_id_and_dangling_refs(self):
        def m(d):
            d["evidence"][0]["id"] = "E1"
            d["claims"][0]["evidence"] = ["missing"]
        out = " ".join(self.problems(m))
        self.assertIn("ER-YYYYMMDD", out)
        self.assertIn("does not exist", out)

    def test_design_check_and_cli(self):
        data = copy.deepcopy(GOOD)
        data["claims"][0]["planned_evidence"][0]["criterion"] = ""
        self.assertTrue(self.mod.design_check(data))
        path = self.tmp / "claims.json"
        path.write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(run(CLAIMS, "validate", str(path)).returncode, 0)
        self.assertEqual(run(CLAIMS, "gate", "C1", str(path)).returncode, 0)
        out = self.tmp / "claims.md"
        self.assertEqual(run(CLAIMS, "render", str(path), "--out", str(out)).returncode, 0)
        self.assertIn("方法 A 比基线降低 20% 延迟", out.read_text(encoding="utf-8"))
        bad = copy.deepcopy(GOOD)
        bad["claims"][0]["evidence"] = []
        path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(run(CLAIMS, "validate", str(path)).returncode, 1)


    def test_where_in_paper_accepts_a_string_or_a_list(self):
        self.assertEqual(self.mod.where("摘要；第 4.2 节"), "摘要；第 4.2 节")
        self.assertEqual(self.mod.where(["摘要", "第 4.2 节"]), "摘要、第 4.2 节")
        self.assertEqual(self.mod.where(None), "")


if __name__ == "__main__":
    unittest.main()
