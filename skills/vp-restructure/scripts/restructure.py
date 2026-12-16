#!/usr/bin/env python3
"""Chapter and section restructuring checks.

  restructure.py headings FILE                     list headings from a text file (Markdown #, LaTeX \\section, or numbered lines)
  restructure.py check-plan PLAN.json FILE...      does the heading order of the FILE(s), read in the given order, match the outline the user confirmed?
  restructure.py paragraphs BEFORE AFTER           a pure move must keep every paragraph exactly once
  restructure.py gate DIR                          the restructure record in DIR is complete

DIR holds plan.json, reverse-outline.md, diagnosis.md, regression.md (and move-sheet.md for Word).
plan.json: {"name": "...", "backup": "path or commit", "changes_claims": false,
            "headings": ["1 绪论", "2 文献综述", ...], "confirmed_by": "user", "confirmed_on": "2026-12-07"}

Standard library only. FILE is plain text: for Word use vp-medium-word's mirror (or the outline command),
for LaTeX the .tex itself, or the mirror (a thesis in several .tex files: give the chapters in order, or the mirror). Matching ignores heading numbers. Moving paragraphs is judged by exact text
after whitespace is collapsed, so an edit during the move shows up as a removed plus an added paragraph.
The method (reverse outline, one paragraph one message) follows re-paper-writing reverse-outline-flow-check (MIT),
widened from paragraphs to chapters; the checks are ours. See THIRD_PARTY_NOTICES.md.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

PLACEHOLDER = "待填"
NUM = re.compile(r"^\s*(?:第\s*[一二三四五六七八九十百\d]+\s*[章节部分]|[\dA-Z]+(?:[.．\-]\d+)*[.．、)\s]|[（(][一二三四五六七八九十\d]+[）)]|[一二三四五六七八九十]+[、.．])\s*")


def strip_number(title):
    return re.sub(r"\s+", " ", NUM.sub("", title.strip())).strip()


def headings(text):
    out = []
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", s)
        if m:
            out.append((len(m.group(1)), m.group(2)))
            continue
        m = re.match(r"^\\(chapter|section|subsection|subsubsection)\*?(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})*)\}", s)
        if m:
            out.append(({"chapter": 1, "section": 2, "subsection": 3, "subsubsection": 4}[m.group(1)], m.group(2)))
    return out


def paragraphs(text):
    paras = []
    for block in re.split(r"\n\s*\n", text):
        t = re.sub(r"\s+", " ", block).strip()
        if t and not re.match(r"^(#{1,6}\s|\\(?:chapter|section|subsection))", t):
            paras.append(t)
    return paras


def check_plan(plan, text):
    want = [strip_number(h) for h in plan.get("headings", [])]
    have = [strip_number(t) for _, t in headings(text)]
    problems = []
    missing = [w for w in want if w not in have]
    extra = [h for h in have if h not in want]
    if missing:
        problems.append(f"headings in the plan but not in the file: {missing}")
    if extra:
        problems.append(f"headings in the file but not in the plan: {extra}")
    common_want = [w for w in want if w in have]
    common_have = [h for h in have if h in want]
    if not missing and not extra and want != have:
        problems.append("same headings, different order: " + " | ".join(have))
    elif common_want != common_have:
        problems.append("the headings both have appear in a different order")
    dup = [h for h, n in Counter(have).items() if n > 1]
    if dup:
        problems.append(f"duplicate headings in the file: {dup}")
    return problems


def compare_paragraphs(before, after):
    b, a = Counter(paragraphs(before)), Counter(paragraphs(after))
    return sorted((b - a).elements()), sorted((a - b).elements())


def gate(directory):
    d = Path(directory)
    out = []

    def check(ok, msg):
        out.append((bool(ok), msg))

    plan_path = d / "plan.json"
    if not plan_path.exists():
        return [(False, "plan.json exists")]
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    check(bool(str(plan.get("backup", "")).strip()), "backup of the main file recorded in plan.json before any move")
    check(plan.get("changes_claims") is False, "the restructure does not change any claim (true means upgrade to a revision task)")
    check(bool(plan.get("headings")), "the confirmed outline (headings) is recorded")
    check(plan.get("confirmed_by") == "user" and bool(plan.get("confirmed_on")), "the user confirmed the alternative outline before the move")
    for name in ("reverse-outline.md", "diagnosis.md", "regression.md"):
        f = d / name
        text = f.read_text(encoding="utf-8") if f.exists() else None
        check(text is not None and PLACEHOLDER not in text, f"{name} exists with no '{PLACEHOLDER}' left")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("headings"); s.add_argument("file")
    s = sub.add_parser("check-plan"); s.add_argument("plan"); s.add_argument("file", nargs="+")
    s = sub.add_parser("paragraphs"); s.add_argument("before"); s.add_argument("after")
    s = sub.add_parser("gate"); s.add_argument("dir")
    a = p.parse_args(argv)
    if a.cmd == "headings":
        for level, title in headings(Path(a.file).read_text(encoding="utf-8", errors="replace")):
            print("  " * (level - 1) + title)
        return 0
    if a.cmd == "check-plan":
        problems = check_plan(json.loads(Path(a.plan).read_text(encoding="utf-8")), "\n\n".join(Path(f).read_text(encoding="utf-8", errors="replace") for f in a.file))
        for q in problems:
            print("FAIL " + q)
        if not problems:
            print("ok: the heading order matches the confirmed outline")
        return 1 if problems else 0
    if a.cmd == "paragraphs":
        removed, added = compare_paragraphs(Path(a.before).read_text(encoding="utf-8", errors="replace"), Path(a.after).read_text(encoding="utf-8", errors="replace"))
        for r in removed:
            print("FAIL missing after the move: " + r[:80])
        for x in added:
            print("FAIL new or altered after the move: " + x[:80])
        if not removed and not added:
            print("ok: every paragraph is present exactly as before")
        else:
            print("a pure move keeps every paragraph; if you merged, split or rewrote on purpose, say so in regression.md and have the user confirm")
        return 1 if (removed or added) else 0
    ok = True
    for good, msg in gate(a.dir):
        print(("PASS " if good else "FAIL ") + msg)
        ok = ok and good
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
