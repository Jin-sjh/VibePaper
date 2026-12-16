import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VER = ROOT / "skills" / "vp-version" / "scripts" / "version.py"
ARCHIVE = ROOT / "skills" / "vp-archive" / "scripts" / "archive.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


class Version(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name)
        self.w("thesis.md", "# 绪论\n正文一\n# 方法\n正文二\n")
        self.state("claims.json", {"claims": [{"id": "C1", "status": "formal", "text": "甲"}]})
        self.state("citations.json", {"entries": [{"key": "smith2020", "status": "verified"}]})

    def sh(self, *args, script=VER):
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=self.cwd)

    def ok(self, *args, **kw):
        r = self.sh(*args, **kw)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def w(self, name, text):
        p = self.cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def state(self, name, obj):
        self.w(f".vp/state/{name}", json.dumps(obj, ensure_ascii=False))

    def read(self, name):
        return (self.cwd / name).read_text(encoding="utf-8")

    def cut(self, name="v一", reason="requested", by="user"):
        args = ["cut", "--name", name, "--note", "说明", "--reason", reason, "--file", "thesis.md"]
        if by:
            args += ["--by", by]
        return self.sh(*args)

    def change(self, source, level="L2", kind="task", summary="改了第二章"):
        return self.ok("change", "add", "--source", source, "--summary", summary, "--level", level, "--kind", kind)

    # --- changes and reminders ---

    def test_change_needs_summary_and_is_not_duplicated(self):
        self.assertNotEqual(self.sh("change", "add", "--source", "t1", "--summary", " ").returncode, 0)
        self.change("t1")
        self.assertNotEqual(self.sh("change", "add", "--source", "t1", "--summary", "再记一次").returncode, 0)
        self.assertNotEqual(self.sh("change", "add", "--source", "t2", "--summary", "x", "--level", "L9").returncode, 0)

    def test_reminder_threshold_restructure_and_before(self):
        self.assertIn("no version needed", self.ok("remind"))
        self.change("t1", "L3")
        self.change("t2", "L3")
        self.assertIn("no version needed", self.ok("remind"))
        out = self.change("t3", "L4")
        self.assertIn("SUGGEST A VERSION", out)
        self.assertIn("3 L3+", out)
        self.assertIn("about to submit", self.ok("remind", "--before", "submit"))
        self.assertNotEqual(self.sh("remind", "--before", "lunch").returncode, 0)

    def test_restructure_triggers_and_threshold_is_configurable(self):
        out = self.change("r1", "L2", "restructure", "章节顺序调整")
        self.assertIn("restructure", out)
        self.ok("config", "--threshold", "1")
        self.assertIn("1 L3+", self.change("t1", "L3"))
        self.assertNotEqual(self.sh("config", "--threshold", "0").returncode, 0)

    def test_before_with_nothing_unreleased_is_quiet(self):
        self.assertIn("no version needed", self.ok("remind", "--before", "submit"))

    # --- cut ---

    def test_cut_requires_user_and_valid_reason(self):
        self.assertNotEqual(self.cut(by=None).returncode, 0)
        self.assertNotEqual(self.cut(reason="whenever").returncode, 0)
        self.assertNotEqual(self.sh("cut", "--name", " ", "--note", "x", "--reason", "large", "--by", "user", "--file", "thesis.md").returncode, 0)
        self.assertFalse((self.cwd / ".vp" / "versions").exists())

    def test_cut_snapshots_and_closes_changes(self):
        self.change("t1")
        self.change("t2")
        self.assertEqual(self.cut().returncode, 0)
        self.assertEqual(self.read(".vp/versions/v1/files/thesis.md"), self.read("thesis.md"))
        self.assertTrue((self.cwd / ".vp/versions/v1/state/claims.json").exists())
        self.assertFalse((self.cwd / ".vp/versions/v1/state/versions.json").exists())
        self.assertIn("no unreleased", self.ok("change", "list"))
        self.assertIn("[v1]", self.ok("change", "list", "--all"))
        self.assertIn("v一", self.ok("list"))
        self.assertIn("c1", self.ok("show", "v1"))
        self.change("t3")
        self.assertEqual(self.cut("v二", "large").returncode, 0)
        self.assertIn("v2", self.ok("list"))

    def test_cut_uses_manifest_main_file_and_rejects_outside_paths(self):
        self.w(".vp/manifest.json", json.dumps({"paper": {"mainFile": "thesis.md"}}))
        r = self.sh("cut", "--name", "a", "--note", "b", "--reason", "large", "--by", "user")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.sh("cut", "--name", "a", "--note", "b", "--reason", "large", "--by", "user", "--file", "../outside.md")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("outside the project", r.stderr)

    def test_cut_without_any_draft_file_fails(self):
        r = self.sh("cut", "--name", "a", "--note", "b", "--reason", "large", "--by", "user")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no draft file", r.stderr)

    def test_include_directory(self):
        self.w("figures/a.txt", "图")
        r = self.sh("cut", "--name", "a", "--note", "b", "--reason", "large", "--by", "user", "--file", "thesis.md", "--include", "figures")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.read(".vp/versions/v1/files/figures/a.txt"), "图")

    def test_latex_cut_takes_the_chapters_and_bib_and_diff_sees_them(self):
        self.w("main.tex", "\\documentclass{book}\n% \\input{ignored}\n\\input{chapters/ch1}\n\\include{chapters/ch2.tex}\n\\bibliography{refs}\n")
        self.w("chapters/ch1.tex", "\\chapter{一}\n\\input{chapters/part}\n")
        self.w("chapters/part.tex", "正文")
        self.w("chapters/ch2.tex", "\\chapter{二}")
        self.w("refs.bib", "@book{a, title={T}}")
        r = self.sh("cut", "--name", "a", "--note", "b", "--reason", "large", "--by", "user", "--file", "main.tex")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for rel in ("chapters/ch1.tex", "chapters/part.tex", "chapters/ch2.tex", "refs.bib"):
            self.assertTrue((self.cwd / ".vp/versions/v1/files" / rel).is_file(), rel)
        self.assertFalse((self.cwd / ".vp/versions/v1/files/ignored.tex").exists())
        self.w("chapters/ch2.tex", "\\chapter{二，改过}")
        out = self.ok("diff", "v1")
        self.assertIn("1 differ", out)
        self.assertIn("chapters/ch2.tex", out)
        self.ok("restore", "v1", "--by", "user")
        self.assertEqual(self.read("chapters/ch2.tex"), "\\chapter{二}")

    # --- diff ---

    def test_diff_claims_citations_and_headings(self):
        self.assertEqual(self.cut().returncode, 0)
        self.w("thesis.md", "# 绪论\n正文一\n# 结果\n正文三\n")
        self.state("claims.json", {"claims": [{"id": "C1", "status": "discarded", "text": "甲"}, {"id": "C2", "status": "candidate"}]})
        self.state("citations.json", {"entries": []})
        out = self.ok("diff", "v1")
        self.assertIn("claims: +1 -0 ~1", out)
        self.assertIn("added: C2", out)
        self.assertIn("changed: C1", out)
        self.assertIn("citations: +0 -1 ~0", out)
        self.assertIn("方法", out)
        self.assertIn("结果", out)
        self.assertIn("differs", out)

    def test_diff_between_two_versions(self):
        self.assertEqual(self.cut().returncode, 0)
        self.w("thesis.md", "# 绪论\n新\n")
        self.assertEqual(self.cut("v二").returncode, 0)
        out = self.ok("diff", "v1", "v2")
        self.assertIn("v1 -> v2", out)
        self.assertIn("方法", out)

    # --- restore ---

    def prepare_two_versions(self):
        self.change("t1")
        self.assertEqual(self.cut().returncode, 0)
        self.w("thesis.md", "# 绪论\n改后\n")
        self.state("claims.json", {"claims": [{"id": "C1", "status": "discarded"}, {"id": "C2", "status": "candidate"}]})
        self.w(".vp/state/forks.json", json.dumps({"forks": []}))
        self.change("t2", "L3", summary="第二轮改动")

    def test_restore_preview_changes_nothing(self):
        self.prepare_two_versions()
        out = self.ok("restore", "v1")
        self.assertIn("preview only", out)
        self.assertIn("t2", out)
        self.assertIn("C1", out)
        self.assertIn("改后", self.read("thesis.md"))

    def test_restore_requires_user(self):
        self.prepare_two_versions()
        self.assertNotEqual(self.sh("restore", "v1", "--by", "agent").returncode, 0)
        self.assertIn("改后", self.read("thesis.md"))

    def test_restore_brings_back_draft_and_state_with_safety_snapshot(self):
        self.prepare_two_versions()
        out = self.ok("restore", "v1", "--by", "user")
        self.assertIn("restored v1", out)
        self.assertIn("正文二", self.read("thesis.md"))
        self.assertEqual(json.loads(self.read(".vp/state/claims.json"))["claims"][0]["status"], "formal")
        self.assertFalse((self.cwd / ".vp/state/forks.json").exists())
        safeties = list((self.cwd / ".vp/versions/_safety").iterdir())
        self.assertEqual(len(safeties), 1)
        self.assertIn("改后", (safeties[0] / "files" / "thesis.md").read_text(encoding="utf-8"))
        self.assertTrue((safeties[0] / "state" / "forks.json").exists())
        data = json.loads(self.read(".vp/state/versions.json"))
        self.assertTrue(next(c for c in data["changes"] if c["source"] == "t2")["reverted"])
        self.assertEqual(data["base"], "v1")
        self.assertIn("no unreleased", self.ok("change", "list"))

    def test_restore_flags_and_gate(self):
        self.prepare_two_versions()
        self.ok("restore", "v1", "--by", "user")
        r = self.sh("gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("claim:C1", r.stdout)
        self.assertIn("claim:C2", r.stdout)
        self.assertNotEqual(self.sh("reverify", "done", "claim:C1", "--note", "重新核对", "--by", "agent").returncode, 0)
        self.assertNotEqual(self.sh("reverify", "done", "claim:C1", "--by", "user").returncode, 0)
        self.assertNotEqual(self.sh("reverify", "done", "C1", "--note", "x", "--by", "user").returncode, 0)
        self.ok("reverify", "done", "claim:C1", "--note", "重新核对证据", "--by", "user")
        self.assertEqual(self.sh("gate").returncode, 1)
        self.ok("reverify", "done", "claim:C2", "--note", "已不存在，确认", "--by", "user")
        self.assertEqual(self.sh("gate").returncode, 0)
        self.assertIn("nothing to re-verify", self.ok("reverify", "list"))

    def test_gate_passes_with_no_history(self):
        self.assertEqual(self.sh("gate").returncode, 0)

    def test_next_cut_after_restore_has_restored_parent(self):
        self.prepare_two_versions()
        self.assertEqual(self.cut("v二").returncode, 0)
        self.ok("restore", "v1", "--by", "user")
        self.change("t9")
        self.assertEqual(self.cut("v三").returncode, 0)
        data = json.loads(self.read(".vp/state/versions.json"))
        self.assertEqual(data["versions"][-1]["parent"], "v1")
        self.assertEqual(data["versions"][-1]["id"], "v3")

    def test_restore_unknown_version_and_missing_snapshot(self):
        self.assertNotEqual(self.sh("restore", "v9", "--by", "user").returncode, 0)
        self.assertEqual(self.cut().returncode, 0)
        (self.cwd / ".vp/versions/v1/files/thesis.md").unlink()
        self.w("thesis.md", "# 改\n")
        r = self.sh("restore", "v1", "--by", "user")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nothing was changed", r.stderr)
        self.assertEqual(self.read("thesis.md"), "# 改\n")

    # --- archive hook ---

    def test_archive_records_a_change(self):
        task = self.cwd / ".vp/tasks/my-task"
        task.mkdir(parents=True)
        (task / "task.json").write_text(json.dumps({"name": "my-task", "kind": "claim", "level": "L3", "targets": ["C1"], "stages": {"1": {}, "2": {}, "3": {}, "4": {}, "5": {}, "6": {}}}), encoding="utf-8")
        (task / "tasks.md").write_text("# 补充对照实验\n\n- [x] T1 做完\n", encoding="utf-8")
        (task / "knowledge.md").write_text("无\n", encoding="utf-8")
        r = self.sh("archive", "my-task", "--by", "user", script=ARCHIVE)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("recorded c1", r.stdout)
        data = json.loads(self.read(".vp/state/versions.json"))
        c = data["changes"][0]
        self.assertEqual((c["level"], c["claims"], c["summary"]), ("L3", ["C1"], "补充对照实验"))
        self.assertTrue(c["source"].endswith("my-task"))


if __name__ == "__main__":
    unittest.main()
