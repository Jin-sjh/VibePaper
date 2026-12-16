#!/usr/bin/env python3
"""Read-only checks for a LaTeX thesis, plus a safe compile wrapper. Standard library only.

  latex_inspect.py backup MAIN.tex [--root DIR]        zip of the source tree into .vp/backup/ with a hash check
  latex_inspect.py outline MAIN.tex                    headings through \\input/\\include, words per section
  latex_inspect.py labels MAIN.tex                     \\ref to missing \\label, duplicate and unused labels
  latex_inspect.py cites MAIN.tex                      \\cite keys missing from the .bib files, unused entries
  latex_inspect.py audit MAIN.tex                      risk flags (shell-escape, outside includes, hand-typed numbers ...)
  latex_inspect.py mirror MAIN.tex --out FILE          read-only text, includes expanded (lossy, for reading only)
  latex_inspect.py snapshot MAIN.tex --out FILE.json   hashes, outline, counts: the baseline
  latex_inspect.py diff-outline BASE.json|MAIN.tex MAIN.tex   headings removed, added, renamed, re-levelled
  latex_inspect.py compile MAIN.tex [--engine auto|latexmk|xelatex|pdflatex|lualatex] [--dry-run]

Everything reads. Nothing edits the thesis sources. compile never turns shell-escape on, refuses a
project whose sources include files outside the project folder or ask for \\write18, writes only to
.vp/build/, and exits 2 (degraded, not failed) when no TeX compiler is installed.
The scripts see source text, not typeset output: page breaks, float placement and what a macro finally
prints are not visible here. The compile-wrapper rules and the 'write only content, never touch the
class' idea come from the design notes (ideas only, no code taken from any project).
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

LEVELS = ["part", "chapter", "section", "subsection", "subsubsection", "paragraph"]
HEADING = re.compile(r"\\(part|chapter|section|subsection|subsubsection)(\*?)\s*(?:\[[^\]]*\])?\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
INCLUDE = re.compile(r"\\(input|include)\s*\{([^}]*)\}")
LABEL = re.compile(r"\\label\s*\{([^}]*)\}")
REF = re.compile(r"\\(?:ref|eqref|pageref|autoref|cref|Cref|vref|nameref)\*?\s*\{([^}]*)\}")
CITE = re.compile(r"\\(?:cite|citep|citet|citealp|citeauthor|citeyear|parencite|textcite|autocite|footcite|nocite)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}")
BIBRES = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
BIBKEY = re.compile(r"^\s*@(\w+)\s*[{(]\s*([^,\s]+)\s*,", re.M)
HARDREF = re.compile(r"(图|表|式|Figure|Fig\.|Table|Eq\.|Equation)\s*~?\s*\(?\d+([-.]\d+)?\)?")


def strip_comments(text):
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def read(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


class Project:
    """The main file plus everything it \\inputs inside the project folder."""

    def __init__(self, main):
        self.main = Path(main).resolve()
        self.root = self.main.parent
        self.files = []  # (path, stripped text, raw text) in reading order
        self.problems = []  # (kind, message)
        self._seen = set()
        self._walk(self.main)

    def _walk(self, path):
        if path in self._seen:
            self.problems.append(("include_cycle", f"{path.name} is included twice or in a loop"))
            return
        self._seen.add(path)
        raw = read(path)
        text = strip_comments(raw)
        self.files.append((path, text, raw))
        for m in INCLUDE.finditer(text):
            target = m.group(2).strip()
            if re.match(r"^([A-Za-z]:|/|\\|~)", target):
                self.problems.append(("outside_include", f"{path.name}: absolute include '{target}'"))
                continue
            cand = (self.root / target)
            cand = cand if cand.suffix == ".tex" else cand.with_suffix(".tex") if not cand.exists() else cand
            cand = cand.resolve()
            try:
                cand.relative_to(self.root)
            except ValueError:
                self.problems.append(("outside_include", f"{path.name}: '{target}' resolves outside the project folder"))
                continue
            if not cand.exists():
                self.problems.append(("missing_include", f"{path.name}: '{target}' not found"))
                continue
            self._walk(cand)

    def all_text(self):
        return "\n".join(t for _, t, _ in self.files)

    def rel(self, p):
        return str(Path(p).relative_to(self.root)).replace("\\", "/")


def count_words(text):
    text = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?", " ", text)
    text = re.sub(r"\$[^$]*\$|[{}\\]", " ", text)
    return len(re.findall(r"[一-鿿]", text)) + len(re.findall(r"[A-Za-z0-9]+(?:['\-][A-Za-z0-9]+)*", text))


def outline(proj):
    rows = []
    for path, text, _ in proj.files:
        marks = list(HEADING.finditer(text))
        if not marks:
            continue
        for i, m in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            rows.append({"level": LEVELS.index(m.group(1)), "kind": m.group(1), "title": re.sub(r"\s+", " ", m.group(3)).strip(),
                         "numbered": not m.group(2), "file": proj.rel(path), "words": count_words(text[m.end():end])})
    return rows


def labels(proj):
    text = proj.all_text()
    defined = LABEL.findall(text)
    used = [k.strip() for g in REF.findall(text) for k in g.split(",")]
    out = []
    dup = sorted({k for k in defined if defined.count(k) > 1})
    missing = sorted({k for k in used if k not in defined})
    unused = sorted({k for k in defined if k not in used})
    return {"defined": len(set(defined)), "refs": len(used), "duplicate": dup, "missing": missing, "unused": unused}


def bib_files(proj):
    names = [n.strip() for m in BIBRES.finditer(proj.all_text()) for n in m.group(1).split(",") if n.strip()]
    files, absent = [], []
    for n in names:
        p = (proj.root / n)
        if not p.suffix:
            p = p.with_suffix(".bib")
        (files if p.exists() else absent).append(p if p.exists() else n)
    return files, absent


def cites(proj):
    text = proj.all_text()
    used, nocite_all = [], False
    for g in CITE.findall(text):
        for k in (x.strip() for x in g.split(",") if x.strip()):
            if k == "*":
                nocite_all = True
            else:
                used.append(k)
    files, absent = bib_files(proj)
    keys = []
    for f in files:
        keys += [m.group(2) for m in BIBKEY.finditer(strip_comments(read(f))) if m.group(1).lower() not in {"comment", "string", "preamble"}]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    return {"cited": len(set(used)), "entries": len(set(keys)), "bib_files": [Path(f).name for f in files], "bib_missing_files": absent,
            "missing_in_bib": sorted({k for k in used if k not in keys}), "duplicate_keys": dup,
            "unused_entries": [] if nocite_all else sorted({k for k in keys if k not in used})}


def audit(proj):
    text = proj.all_text()
    raw = "\n".join(r for _, _, r in proj.files)
    flags = [(k, m) for k, m in proj.problems]
    if re.search(r"\\(?:immediate\s*)?\\?write18|\\input\s*\{?\|", text):
        flags.append(("shell_escape", "source calls \\write18 or pipes into \\input: needs shell-escape, which this flow never switches on"))
    if re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b(minted|pythontex|gnuplottex)\b", text):
        flags.append(("shell_escape", "a package that normally needs shell-escape (minted, pythontex, gnuplottex) is loaded: compile it yourself if you accept that"))
    for name in (".latexmkrc", "latexmkrc"):
        p = proj.root / name
        if p.exists() and re.search(r"shell-escape|\$pdflatex|\$xelatex", read(p)):
            flags.append(("shell_escape", f"{name} sets compiler options: check it does not enable shell-escape"))
    if re.search(r"^%\s*!TEX\s+.*shell-escape", raw, re.M | re.I):
        flags.append(("shell_escape", "a '% !TEX' magic comment asks for shell-escape"))
    hard = HARDREF.findall(text)
    if hard:
        flags.append(("hardcoded_ref", f"{len(hard)} hand-typed figure/table/equation number(s) in the text (use \\ref): they go stale when anything moves"))
    redef = re.findall(r"\\(renewcommand|def|let|providecommand|patchcmd)\b", text)
    if redef:
        flags.append(("macro_redefinition", f"{len(redef)} macro (re)definition(s) in the body files: what the text prints may differ from what it says"))
    todo = re.findall(r"(TODO|FIXME|待补|待填|XXX)", raw)
    if todo:
        flags.append(("todo", f"{len(todo)} TODO-like marker(s), counting comments"))
    if re.search(r"\\(newpage|clearpage|vspace|hspace|\\\[)", text) and len(re.findall(r"\\(vspace|hspace)", text)) > 5:
        flags.append(("manual_spacing", "many \\vspace/\\hspace: layout is being forced by hand"))
    if re.search(r"\\documentclass", raw) is None:
        flags.append(("no_documentclass", "no \\documentclass in the main file"))
    lab = labels(proj)
    if lab["missing"]:
        flags.append(("undefined_ref", f"{len(lab['missing'])} \\ref target(s) have no \\label: {lab['missing'][:8]}"))
    if lab["duplicate"]:
        flags.append(("duplicate_label", f"duplicate labels: {lab['duplicate'][:8]}"))
    c = cites(proj)
    if c["missing_in_bib"]:
        flags.append(("undefined_cite", f"{len(c['missing_in_bib'])} cited key(s) not in the .bib: {c['missing_in_bib'][:8]}"))
    if c["bib_missing_files"]:
        flags.append(("missing_bib", f"bibliography file(s) not found: {c['bib_missing_files']}"))
    return flags


def mirror(proj):
    out = ["% 只读文本镜像，由 latex_inspect.py mirror 生成。已展开 \\input/\\include，注释已去掉。",
           "% 丢失：公式内容（写作 [公式]）、浮动体位置、宏展开结果、条件编译、自定义环境的含义、颜色与版式。只用于阅读和定位，不要改了当论文。", ""]
    for path, text, _ in proj.files:
        out.append(f"%%FILE {proj.rel(path)}")
        t = text
        t = re.sub(r"\\begin\{(equation|align|gather|multline|eqnarray)\*?\}.*?\\end\{\1\*?\}", "[公式]", t, flags=re.S)
        t = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]", "[公式]", t, flags=re.S)
        t = re.sub(r"\$[^$\n]+\$", "[公式]", t)
        t = re.sub(r"\\begin\{(figure|table)\*?\}.*?\\end\{\1\*?\}", lambda m: f"[{'图' if m.group(1) == 'figure' else '表'}: " + (re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{((?:[^{}]|\{[^{}]*\})*)\}", m.group(0)) or [None, "无题注"])[1] + "]", t, flags=re.S)
        t = HEADING.sub(lambda m: "\n" + "#" * (LEVELS.index(m.group(1)) + 1) + " " + m.group(3) + "\n", t)
        t = CITE.sub(lambda m: "[引:" + m.group(1) + "]", t)
        t = REF.sub(lambda m: "[见:" + m.group(1) + "]", t)
        t = re.sub(r"\\(?:footnote)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", r" (脚注: \1)", t)
        t = re.sub(r"\\(?:textbf|textit|emph|underline|texttt|textsc)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1", t)
        t = re.sub(r"\\(begin|end)\{[^}]*\}|\\label\{[^}]*\}|\\(?:usepackage|documentclass|input|include|bibliography|addbibresource|bibliographystyle)(\[[^\]]*\])?\{[^}]*\}", "", t)
        t = re.sub(r"\\[A-Za-z]+\*?", "", t)
        t = re.sub(r"[ \t]+", " ", t.replace("{", "").replace("}", ""))
        out.append(re.sub(r"\n{3,}", "\n\n", t).strip() + "\n")
    return "\n".join(out)


def tree_hash(proj):
    return {proj.rel(p): hashlib.sha256(r.encode("utf-8")).hexdigest() for p, _, r in proj.files}


def snapshot(proj):
    lab, c = labels(proj), cites(proj)
    return {"main": proj.main.name, "taken": datetime.now().isoformat(timespec="seconds"), "files": tree_hash(proj), "outline": outline(proj),
            "labels": lab["defined"], "refs": lab["refs"], "cited": c["cited"], "bib_entries": c["entries"]}


def diff_outline(base_rows, now_rows):
    def key(r):
        return r["title"]
    base, now = {key(r): r for r in base_rows}, {key(r): r for r in now_rows}
    out = []
    for t, r in base.items():
        if t not in now:
            out.append(("REMOVED", f"{r['kind']} '{t}' ({r['file']})"))
        elif now[t]["level"] != r["level"]:
            out.append(("RELEVEL", f"'{t}' {r['kind']} -> {now[t]['kind']}"))
    for t, r in now.items():
        if t not in base:
            out.append(("ADDED", f"{r['kind']} '{t}' ({r['file']})"))
    bo = [r["title"] for r in base_rows if r["title"] in now]
    no = [r["title"] for r in now_rows if r["title"] in base]
    if bo != no:
        out.append(("REORDERED", "common headings appear in a different order"))
    return out


def backup(proj, root):
    dest = Path(root or proj.root) / ".vp" / "backup"
    dest.mkdir(parents=True, exist_ok=True)
    name = dest / f"{proj.main.stem}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    files = {p for p, _, _ in proj.files}
    files |= {p for p in proj.root.glob("*.bib")} | {p for p in proj.root.glob("*.cls")} | {p for p in proj.root.glob("*.sty")} | {p for p in proj.root.glob("*.bst")}
    for n in (".latexmkrc", "latexmkrc"):
        if (proj.root / n).exists():
            files.add(proj.root / n)
    with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files):
            z.write(f, str(f.relative_to(proj.root)).replace("\\", "/"))
    with zipfile.ZipFile(name) as z:
        bad = [i.filename for i in z.infolist() if hashlib.sha256(z.read(i)).hexdigest() != hashlib.sha256((proj.root / i.filename).read_bytes()).hexdigest()]
    if bad:
        raise SystemExit(f"error: backup verification failed for {bad}")
    return name, len(files)


def compile_cmd(proj, engine, out):
    if engine == "auto":
        engine = "latexmk" if shutil.which("latexmk") else next((e for e in ("xelatex", "lualatex", "pdflatex") if shutil.which(e)), None)
    if engine is None or not shutil.which(engine):
        return None, engine
    flags = ["-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out}"]
    cmd = ["latexmk", "-pdf", *flags, str(proj.main)] if engine == "latexmk" else [engine, *flags, str(proj.main)]
    return cmd, engine


def cmd_compile(proj, engine, dry, root):
    blockers = [m for k, m in audit(proj) if k in {"shell_escape", "outside_include", "missing_include"}]
    for b in blockers:
        print("REFUSE " + b)
    if blockers:
        print("not compiled: fix these, or compile by hand if you accept the risk")
        return 1
    out = Path(root or proj.root).resolve() / ".vp" / "build"
    cmd, engine = compile_cmd(proj, engine, out)
    if cmd is None:
        print(f"DEGRADED no TeX compiler found ({engine or 'none of latexmk/xelatex/lualatex/pdflatex'}): compile in your own editor and give me the log; the format checks fall back to a manual list")
        return 2
    print("RUN " + " ".join(cmd))
    if dry:
        return 0
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=proj.root)
    log = r.stdout + r.stderr
    errors = [l for l in log.splitlines() if l.startswith("!")]
    for l in errors[:10]:
        print("ERROR " + l)
    undef = len(re.findall(r"undefined (?:references|citations)|Citation `[^']*' .*undefined|Reference `[^']*' .*undefined", log))
    over = len(re.findall(r"Overfull \\[hv]box", log))
    print(f"INFO exit {r.returncode}; {len(errors)} error line(s); {undef} undefined reference/citation warning(s); {over} overfull box(es)")
    print("NOTE a clean compile says the source builds, not that the typeset thesis meets the school's format: look at the PDF")
    return 0 if r.returncode == 0 else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("backup", "outline", "labels", "cites", "audit", "mirror", "snapshot", "compile"):
        s = sub.add_parser(name); s.add_argument("main")
        if name in ("mirror", "snapshot"):
            s.add_argument("--out", required=True)
        if name in ("backup", "compile"):
            s.add_argument("--root")
        if name == "compile":
            s.add_argument("--engine", default="auto", choices=["auto", "latexmk", "xelatex", "pdflatex", "lualatex"]); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("diff-outline"); s.add_argument("base"); s.add_argument("main")
    a = ap.parse_args(argv)
    if not Path(a.main).exists():
        raise SystemExit(f"error: {a.main} not found")
    proj = Project(a.main)
    if a.cmd == "backup":
        n, c = backup(proj, a.root)
        print(f"backup {n} ({c} files, hashes verified)")
    elif a.cmd == "outline":
        for r in outline(proj):
            print(f"{'  ' * r['level']}{r['kind']}{'' if r['numbered'] else '*'}  {r['title']}  [{r['words']} words, {r['file']}]")
    elif a.cmd == "labels":
        print(json.dumps(labels(proj), ensure_ascii=False, indent=2))
        l = labels(proj)
        return 1 if l["missing"] or l["duplicate"] else 0
    elif a.cmd == "cites":
        c = cites(proj)
        print(json.dumps(c, ensure_ascii=False, indent=2))
        return 1 if c["missing_in_bib"] or c["bib_missing_files"] else 0
    elif a.cmd == "audit":
        flags = audit(proj)
        for k, m in flags:
            print(f"FLAG {k}: {m}")
        print(f"{len(flags)} flag(s). Flags are risks to look at, not verdicts; the scripts read source, not the typeset PDF.")
        return 1 if flags else 0
    elif a.cmd == "mirror":
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(mirror(proj), encoding="utf-8")
        print(f"mirror written to {a.out}: lossy, read-only")
    elif a.cmd == "snapshot":
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(snapshot(proj), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"snapshot written to {a.out}")
    elif a.cmd == "diff-outline":
        base = Path(a.base)
        rows = json.loads(read(base))["outline"] if base.suffix == ".json" else outline(Project(base))
        d = diff_outline(rows, outline(proj))
        for k, m in d:
            print(f"{k} {m}")
        print("no heading change" if not d else f"{len(d)} heading change(s): each should match an item in the task list; if not, stop and ask")
        return 0
    elif a.cmd == "compile":
        return cmd_compile(proj, a.engine, a.dry_run, a.root)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
