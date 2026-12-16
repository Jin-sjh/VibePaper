import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "skills" / "vp-onboard" / "scripts" / "manifest.py"
DETECT = ROOT / "skills" / "vp-onboard" / "scripts" / "detect_env.py"
CHECKLIST = ROOT / "skills" / "vp-rule-intake" / "scripts" / "checklist.py"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(script, *args, cwd=None, env=None):
    return subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=env)


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cwd = Path(self.dir.name)
        (self.cwd / ".vp").mkdir()
        (self.cwd / ".vp" / "manifest.json").write_text('{"targets": [], "paths": {}, "files": {}, "version": null}', encoding="utf-8")
        (self.cwd / "a.md").write_text("one\r\ntwo\r\n", encoding="utf-8", newline="")

    def tearDown(self):
        self.dir.cleanup()

    def test_progress_flags_a_record_behind_the_artifacts(self):
        (self.cwd / ".vp" / "state").mkdir()
        (self.cwd / ".vp" / "state" / "workflow-state.md").write_text("接入完成，待前置阶段\n", encoding="utf-8")
        self.assertEqual(run(MANIFEST, "progress", cwd=self.cwd).returncode, 0)
        (self.cwd / ".vp" / "state" / "claims.json").write_text("{}", encoding="utf-8")
        out = run(MANIFEST, "progress", cwd=self.cwd)
        self.assertEqual(out.returncode, 1)
        self.assertIn("MISMATCH", out.stdout)

    def test_record_verify_changed_missing(self):
        self.assertEqual(run(MANIFEST, "record", "a.md", cwd=self.cwd).returncode, 0)
        self.assertEqual(run(MANIFEST, "verify", cwd=self.cwd).returncode, 0)
        (self.cwd / "a.md").write_text("one\ntwo\n", encoding="utf-8", newline="")  # LF checkout is not a change
        self.assertEqual(run(MANIFEST, "verify", cwd=self.cwd).returncode, 0)
        (self.cwd / "a.md").write_text("changed\n", encoding="utf-8")
        out = run(MANIFEST, "verify", cwd=self.cwd)
        self.assertEqual(out.returncode, 1)
        self.assertIn("CHANGED", out.stdout)
        (self.cwd / "a.md").unlink()
        self.assertIn("MISSING", run(MANIFEST, "verify", cwd=self.cwd).stdout)

    def test_entry_block_hash_ignores_outside_text(self):
        entry = self.cwd / "CLAUDE.md"
        entry.write_text("user text\n<!-- vp:begin -->\nrule\n<!-- vp:end -->\nmore\n", encoding="utf-8")
        run(MANIFEST, "record", "CLAUDE.md#vp", cwd=self.cwd)
        entry.write_text("different user text\n<!-- vp:begin -->\nrule\n<!-- vp:end -->\n", encoding="utf-8")
        self.assertEqual(run(MANIFEST, "verify", cwd=self.cwd).returncode, 0)
        entry.write_text("<!-- vp:begin -->\nrule2\n<!-- vp:end -->\n", encoding="utf-8")
        self.assertEqual(run(MANIFEST, "verify", cwd=self.cwd).returncode, 1)

    def test_block_coexists_with_code_version_block(self):
        entry = self.cwd / "CLAUDE.md"
        entry.write_text("<!-- viberigor:begin -->\ncode rules\n<!-- viberigor:end -->\n<!-- vp:begin -->\npaper rules\n<!-- vp:end -->\n", encoding="utf-8")
        run(MANIFEST, "record", "CLAUDE.md#vp", cwd=self.cwd)
        entry.write_text("<!-- viberigor:begin -->\nCHANGED code rules\n<!-- viberigor:end -->\n<!-- vp:begin -->\npaper rules\n<!-- vp:end -->\n", encoding="utf-8")
        self.assertEqual(run(MANIFEST, "verify", cwd=self.cwd).returncode, 0)

    def test_version_steps(self):
        module = load(MANIFEST)
        self.assertEqual(module.step(None, "0.1.0"), "major")
        self.assertEqual(module.step("0.1.0", "0.1.0"), "none")
        self.assertEqual(module.step("0.1.0", "0.1.1"), "patch")
        self.assertEqual(module.step("0.1.0", "0.2.0"), "minor")
        self.assertEqual(module.step("0.1.5", "1.0.0"), "major")
        self.assertEqual(module.step("0.2.0", "0.1.9"), "downgrade")

    def test_stamp_and_version(self):
        self.assertEqual(run(MANIFEST, "stamp", cwd=self.cwd).returncode, 0)
        out = run(MANIFEST, "version", cwd=self.cwd)
        self.assertIn("step       none", out.stdout)


class DetectTests(unittest.TestCase):
    def test_json_has_every_tool_and_degradation_when_missing(self):
        out = run(DETECT, "--json")
        self.assertEqual(out.returncode, 0)
        data = json.loads(out.stdout)
        self.assertEqual({d["tool"] for d in data}, {"python", "network", "pandoc", "latex", "word", "git"})
        for item in data:
            if item["status"] == "missing":
                self.assertTrue(item["degradation"])
            else:
                self.assertIsNone(item["degradation"])


class ChecklistTests(unittest.TestCase):
    def base(self):
        return {
            "sources": [{"id": "S1", "kind": "school_template", "path_or_url": "source/guide.docx", "date": "2026-12-01"}],
            "items": [
                {"id": "FMT-001", "item": "正文小四", "source": "S1", "clause": "规范 3.2", "method": "script", "layer": "L1",
                 "scope": "全文", "status": "pending", "threshold": {"value": 12, "unit": "pt", "buffer": 0.1}},
                {"id": "STR-001", "item": "摘要不超过 500 字", "source": "S1", "clause": "规范 4.1", "method": "llm", "layer": "L2",
                 "scope": "摘要", "status": "NEEDS-LLM"},
            ],
        }

    def validate(self, data):
        return load(CHECKLIST).validate(data)

    def test_valid(self):
        self.assertEqual(self.validate(self.base()), [])

    def test_no_provenance_rejected(self):
        data = self.base()
        data["items"][1]["source"] = "S9"
        self.assertTrue(any("no provenance" in e for e in self.validate(data)))

    def test_default_requires_tag_and_default_source(self):
        data = self.base()
        data["items"][1].update(source="default", tags=["default_not_school_confirmed"])
        self.assertEqual(self.validate(data), [])
        data["items"][1].pop("tags")
        self.assertTrue(self.validate(data))

    def test_script_needs_threshold_and_l1(self):
        data = self.base()
        data["items"][0].pop("threshold")
        self.assertTrue(any("threshold" in e for e in self.validate(data)))
        data = self.base()
        data["items"][0]["layer"] = "L2"
        self.assertTrue(any("L1" in e for e in self.validate(data)))
        data = self.base()
        data["items"][1]["layer"] = "L1"
        self.assertTrue(any("only for method script" in e for e in self.validate(data)))

    def test_duplicate_id_and_bad_status(self):
        data = self.base()
        data["items"][1]["id"] = "FMT-001"
        data["items"][1]["status"] = "DONE"
        errors = self.validate(data)
        self.assertTrue(any("duplicate" in e for e in errors))
        self.assertTrue(any("status" in e for e in errors))

    def test_confirmation_requires_user(self):
        data = self.base()
        data["confirmed"] = True
        self.assertTrue(self.validate(data))
        data.update(confirmed_by="user", confirmed_on="2026-12-07")
        self.assertEqual(self.validate(data), [])

    def test_process_items_need_registered_source(self):
        data = self.base()
        data["process_items"] = [{"id": "PRC-001", "item": "中期检查", "source": "S1", "clause": "通知 2"}]
        self.assertEqual(self.validate(data), [])
        data["process_items"][0]["source"] = "S7"
        self.assertTrue(any("PRC-001" in e for e in self.validate(data)))

    def test_cli_exit_codes_and_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps(self.base()), encoding="utf-8")
            self.assertEqual(run(CHECKLIST, "validate", str(path)).returncode, 0)
            rendered = run(CHECKLIST, "render", str(path)).stdout
            self.assertIn("FMT-001", rendered)
            self.assertIn("±10%", rendered)
            self.assertIn("确认状态：未确认", rendered)
            self.assertLess(rendered.index("L1 脚本检查"), rendered.index("L2 章节规则"))
            out_file = Path(tmp) / "c.md"
            self.assertEqual(run(CHECKLIST, "render", str(path), "--out", str(out_file)).returncode, 0)
            self.assertIn("FMT-001", out_file.read_text(encoding="utf-8"))
            path.write_text("{bad", encoding="utf-8")
            self.assertEqual(run(CHECKLIST, "validate", str(path)).returncode, 2)


class RepoCheckTests(unittest.TestCase):
    def test_repo_self_check_passes(self):
        out = run(ROOT / "tools" / "check.py")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
