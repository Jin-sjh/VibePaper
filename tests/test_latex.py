import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LX = ROOT / "skills" / "vp-medium-latex" / "scripts" / "latex_inspect.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")

MAIN = r"""\documentclass{ctexbook}
\begin{document}
\chapter{绪论}\label{ch:intro}
研究背景见图 3-1 和 \ref{ch:method}，参考 \cite{a,b}。% TODO later
\input{chap/method}
\bibliography{refs}
\end{document}
"""
METHOD = r"""\chapter{方法}\label{ch:method}
\section{设计}\label{sec:d} 公式 $x=1$ 与 \ref{sec:zz}。\cite{c}
\begin{figure}\caption{总图}\end{figure}
"""
BIB = "@article{a,title={A}}\n@book{b,title={B}}\n@misc{unused,title={U}}\n"


class Latex(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name) / "thesis"
        self.w("main.tex", MAIN); self.w("chap/method.tex", METHOD); self.w("refs.bib", BIB)

    def w(self, name, text):
        p = self.cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def sh(self, *args):
        return subprocess.run([sys.executable, str(LX), *args], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=self.cwd)

    def test_outline_follows_includes(self):
        r = self.sh("outline", "main.tex")
        self.assertIn("chapter  绪论", r.stdout)
        self.assertIn("section  设计  [", r.stdout)
        self.assertIn("chap/method.tex", r.stdout)

    def test_labels_and_cites(self):
        r = self.sh("labels", "main.tex")
        self.assertEqual(r.returncode, 1)
        d = json.loads(r.stdout)
        self.assertEqual(d["missing"], ["sec:zz"])
        self.assertIn("sec:d", d["unused"])
        r = self.sh("cites", "main.tex")
        self.assertEqual(r.returncode, 1)
        d = json.loads(r.stdout)
        self.assertEqual(d["missing_in_bib"], ["c"])
        self.assertEqual(d["unused_entries"], ["unused"])

    def test_clean_project_passes(self):
        self.w("main.tex", MAIN.replace("图 3-1 和 ", "图~\\ref{ch:method} 和 ").replace("\\cite{a,b}", "\\cite{a,b,unused}"))
        self.w("chap/method.tex", METHOD.replace("\\ref{sec:zz}", "\\ref{sec:d}").replace("\\cite{c}", "\\cite{a}"))
        self.assertEqual(self.sh("labels", "main.tex").returncode, 0)
        self.assertEqual(self.sh("cites", "main.tex").returncode, 0)

    def test_audit_exit_code_follows_the_flags(self):
        self.assertEqual(self.sh("audit", "main.tex").returncode, 1)
        self.w("main.tex", MAIN.replace("图 3-1 和 ", "图~\\ref{ch:method} 和 ").replace("\\cite{a,b}", "\\cite{a,b,unused}").replace("% TODO later", ""))
        self.w("chap/method.tex", METHOD.replace("\\ref{sec:zz}", "\\ref{sec:d}").replace("\\cite{c}", "\\cite{a}"))
        r = self.sh("audit", "main.tex")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_audit_flags(self):
        r = self.sh("audit", "main.tex").stdout
        for flag in ("hardcoded_ref", "todo", "undefined_ref", "undefined_cite"):
            self.assertIn(flag, r)
        self.w("chap/method.tex", METHOD + "\\input{../outside}\n\\immediate\\write18{ls}\n")
        r = self.sh("audit", "main.tex").stdout
        self.assertIn("outside_include", r)
        self.assertIn("shell_escape", r)

    def test_compile_refuses_unsafe_and_never_enables_shell_escape(self):
        self.w("chap/method.tex", METHOD + "\\immediate\\write18{ls}\n")
        r = self.sh("compile", "main.tex", "--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("REFUSE", r.stdout)
        self.w("chap/method.tex", METHOD)
        r = self.sh("compile", "main.tex", "--dry-run")
        if r.returncode == 2:
            self.assertIn("DEGRADED", r.stdout)
        else:
            self.assertEqual(r.returncode, 0)
            self.assertIn("-no-shell-escape", r.stdout)
            self.assertNotIn("-shell-escape ", r.stdout.replace("-no-shell-escape", ""))
            self.assertIn(".vp", r.stdout)

    def test_mirror_is_read_only_text(self):
        before = (self.cwd / "main.tex").read_text(encoding="utf-8")
        r = self.sh("mirror", "main.tex", "--out", "m.txt")
        self.assertEqual(r.returncode, 0)
        m = (self.cwd / "m.txt").read_text(encoding="utf-8")
        for needle in ("## 绪论", "### 设计", "[公式]", "[图: 总图]", "[引:a,b]", "[见:ch:method]", "只读文本镜像"):
            self.assertIn(needle, m)
        self.assertNotIn("TODO", m)
        self.assertEqual((self.cwd / "main.tex").read_text(encoding="utf-8"), before)

    def test_snapshot_and_diff_outline(self):
        self.assertEqual(self.sh("snapshot", "main.tex", "--out", "base.json").returncode, 0)
        self.assertIn("no heading change", self.sh("diff-outline", "base.json", "main.tex").stdout)
        self.w("chap/method.tex", METHOD.replace("设计", "总体设计") + "\\section{新增节}\n")
        out = self.sh("diff-outline", "base.json", "main.tex").stdout
        self.assertIn("REMOVED section '设计'", out)
        self.assertIn("ADDED section '总体设计'", out)
        self.assertIn("ADDED section '新增节'", out)

    def test_backup_contains_sources_and_verifies(self):
        self.w("style.cls", "% class")
        r = self.sh("backup", "main.tex")
        self.assertEqual(r.returncode, 0, r.stderr)
        z = next((self.cwd / ".vp" / "backup").glob("main-*.zip"))
        names = set(zipfile.ZipFile(z).namelist())
        self.assertTrue({"main.tex", "chap/method.tex", "refs.bib", "style.cls"} <= names)

    def test_include_loop_and_missing(self):
        self.w("chap/method.tex", METHOD + "\\input{missing}\n\\input{main}\n")
        r = self.sh("audit", "main.tex").stdout
        self.assertIn("missing_include", r)
        self.assertIn("include_cycle", r)


if __name__ == "__main__":
    unittest.main()
