#!/usr/bin/env python3
"""AI use ledger: .vp/state/ai-ledger.json

  ledger.py add [--task T] --kind K --where "第 3 章 3.2 节" --tool NAME --what TEXT --touches numbers,citations,claims|none
  ledger.py add --none --task T [--note TEXT]    record that no AI touched the text in this task
  ledger.py review ID --by user                   record that the user reviewed one entry
  ledger.py validate                              structure check
  ledger.py gate [--tasks]                        final gate: entries complete, risky ones reviewed, every started task has an entry
  ledger.py summary                               counts by kind and by section
  ledger.py disclosure [--out PATH]               a DRAFT disclosure statement built only from the ledger

--file defaults to .vp/state/ai-ledger.json, --root to the project root. Standard library only.
The ledger is a log kept by whoever edits; the script cannot see edits that were never logged.
The disclosure is a draft for the user to review and change: the agent does not declare on the user's behalf.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

KINDS = {"drafting": "撰写", "rewrite": "改写", "language": "语言润色", "translation": "翻译", "structure": "结构调整", "summary": "文献或材料摘要",
         "analysis": "数据分析或代码", "figure": "图表", "other": "其他"}
TOUCHES = {"numbers", "citations", "claims", "none"}
RISKY = {"numbers", "citations", "claims"}


def load(path):
    path = Path(path)
    if not path.exists():
        return {"entries": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {path} is not valid JSON: {error}")


def save(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate(data):
    problems, seen = [], set()
    for e in data.get("entries", []):
        eid = e.get("id", "?")
        if eid in seen:
            problems.append(f"{eid}: duplicate id")
        seen.add(eid)
        if e.get("none"):
            if not e.get("task"):
                problems.append(f"{eid}: a 'no AI used' entry needs a task")
            continue
        for field in ("date", "task", "kind", "where", "tool", "what"):
            if not str(e.get(field, "")).strip():
                problems.append(f"{eid}: {field} is empty")
        if e.get("kind") not in KINDS:
            problems.append(f"{eid}: kind must be one of {sorted(KINDS)}")
        touches = e.get("touches")
        if not isinstance(touches, list) or not touches or not set(touches) <= TOUCHES:
            problems.append(f"{eid}: touches must list some of {sorted(TOUCHES)} (write none explicitly)")
        elif "none" in touches and len(touches) > 1:
            problems.append(f"{eid}: touches cannot combine none with others")
    return problems


SMALL_FIX = "小问题"  # entries recorded without --task: fixes done in the small-fix flow


def started_tasks(root):
    names = set()
    base = Path(root) / ".vp" / "tasks"
    if not base.exists():
        return names
    for path in list(base.glob("*/task.json")) + list(base.glob("archive/*/task.json")):
        try:
            task = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if "3" in task.get("stages", {}):  # stage 4 (writing) begins once stage 3 is confirmed
            names.add(task.get("name", path.parent.name))
    return names


def gate(data, root=".", check_tasks=False):
    out, ok = [], True
    problems = validate(data)
    for p in problems:
        out.append(("FAIL", p))
        ok = False
    for e in data.get("entries", []):
        if e.get("none"):
            continue
        if set(e.get("touches", [])) & RISKY and not (e.get("reviewed_by") == "user" and e.get("reviewed_on")):
            out.append(("FAIL", f"{e['id']}: touches {sorted(set(e['touches']) & RISKY)} but the user has not reviewed it (ledger.py review {e['id']} --by user)"))
            ok = False
        elif e.get("reviewed_by") != "user":
            out.append(("WARN", f"{e['id']}: not reviewed by the user yet"))
    if check_tasks:
        logged = {e.get("task") for e in data.get("entries", [])}
        for t in sorted(started_tasks(root) - logged):
            out.append(("FAIL", f"task {t}: writing started but the ledger has no entry (record AI use, or add --none)"))
            ok = False
    out.append(("INFO", f"{sum(1 for e in data.get('entries', []) if not e.get('none'))} AI-use entries, {sum(1 for e in data.get('entries', []) if e.get('none'))} 'no AI' records"))
    return out, ok


def summary(data):
    kinds, where = {}, {}
    for e in data.get("entries", []):
        if e.get("none"):
            continue
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        where.setdefault(e["where"], set()).add(e["kind"])
    lines = ["按类型：" + (", ".join(f"{KINDS.get(k, k)} {n}" for k, n in sorted(kinds.items())) or "无")]
    lines += [f"- {w}：{'、'.join(KINDS.get(k, k) for k in sorted(v))}" for w, v in sorted(where.items())]
    return "\n".join(lines)


def disclosure(data):
    entries = [e for e in data.get("entries", []) if not e.get("none")]
    head = ["# AI 使用披露声明（草稿）", "", "> 这是据 AI 使用记录生成的草稿，只含记录里有的事实。须由作者审阅、修改并确认后才算数；Agent 不替作者声明。学校对格式和内容另有规定的，以学校规定为准。", ""]
    if not entries:
        return "\n".join(head + ["记录显示本论文写作中没有使用 AI 工具修改文本。（作者确认后保留，否则改写。）", ""])
    tools = sorted({e["tool"] for e in entries})
    kinds = sorted({KINDS.get(e["kind"], e["kind"]) for e in entries})
    head += [f"本论文写作过程中使用了 {'、'.join(tools)} 辅助完成：{'、'.join(kinds)}。具体范围如下。", "", "| 位置 | 类型 | 工具 | 内容 | 涉及数字、引用或论断 | 作者审阅 |", "|---|---|---|---|---|---|"]
    for e in entries:
        risky = sorted(set(e["touches"]) & RISKY)
        head.append(f"| {e['where']} | {KINDS.get(e['kind'], e['kind'])} | {e['tool']} | {e['what'].replace('|', '/')} | {'、'.join(risky) if risky else '否'} | {'已审阅 ' + e.get('reviewed_on', '') if e.get('reviewed_by') == 'user' else '（待作者确认）'} |")
    unreviewed = [e["id"] for e in entries if e.get("reviewed_by") != "user"]
    head += ["", "（作者补充：对 AI 产出的内容的审阅方式、对论断、数据和引用承担的责任，按学校要求的措辞填写。）", ""]
    if unreviewed:
        head += [f"注意：{len(unreviewed)} 条记录尚未经作者审阅：{', '.join(unreviewed)}。"]
    return "\n".join(head) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=".vp/state/ai-ledger.json")
    p.add_argument("--root", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("--task", default=""); s.add_argument("--none", action="store_true"); s.add_argument("--note", default="")
    s.add_argument("--kind"); s.add_argument("--where"); s.add_argument("--tool"); s.add_argument("--what"); s.add_argument("--touches")
    s = sub.add_parser("review"); s.add_argument("id"); s.add_argument("--by")
    sub.add_parser("validate")
    s = sub.add_parser("gate"); s.add_argument("--tasks", action="store_true")
    sub.add_parser("summary")
    s = sub.add_parser("disclosure"); s.add_argument("--out")
    a = p.parse_args(argv)
    data = load(a.file)
    entries = data.setdefault("entries", [])

    if a.cmd == "add":
        eid = "AI-%03d" % (max([int(re.sub(r"\D", "", e["id"]) or 0) for e in entries] + [0]) + 1)
        if a.none and not a.task:
            print("error: --none says no AI touched the text of a task: name the task with --task", file=sys.stderr)
            return 2
        a.task = a.task or SMALL_FIX  # a small fix (vp-fix) has no task directory
        if a.none:
            entry = {"id": eid, "none": True, "task": a.task, "date": str(date.today()), "note": a.note}
        else:
            entry = {"id": eid, "date": str(date.today()), "task": a.task, "kind": a.kind or "", "where": a.where or "", "tool": a.tool or "", "what": a.what or "",
                     "touches": [t.strip() for t in (a.touches or "").split(",") if t.strip()], "reviewed_by": "", "reviewed_on": ""}
        entries.append(entry)
        problems = validate({"entries": [entry]})
        if problems:
            for q in problems:
                print("FAIL " + q)
            print("not recorded")
            return 1
        save(a.file, data)
        print(f"recorded {eid}")
        return 0
    if a.cmd == "review":
        if a.by != "user":
            raise SystemExit("error: record with --by user, after the user has reviewed the change")
        e = next((x for x in entries if x["id"] == a.id), None) or sys.exit(f"error: no entry {a.id}")
        e.update(reviewed_by="user", reviewed_on=str(date.today()))
        save(a.file, data)
        print(f"recorded: {a.id} reviewed by the user")
        return 0
    if a.cmd == "validate":
        problems = validate(data)
        for q in problems:
            print("FAIL " + q)
        if not problems:
            print(f"ok: {len(entries)} entries")
        return 1 if problems else 0
    if a.cmd == "gate":
        lines, ok = gate(data, a.root, a.tasks)
        for level, msg in lines:
            print(f"{level} {msg}")
        print("GATE " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    if a.cmd == "summary":
        print(summary(data))
        return 0
    if a.cmd == "disclosure":
        text = disclosure(data)
        if a.out:
            Path(a.out).write_text(text, encoding="utf-8")
            print(f"wrote {a.out}")
        else:
            print(text)
        return 0
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
