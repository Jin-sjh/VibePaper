#!/usr/bin/env python3
"""Out-of-scope issue list: .vp/state/issues.json, rendered to .vp/issues.md

  issues.py add [--task T] --where WHERE --kind KIND --summary TEXT [--evidence TEXT]
  issues.py list [--open] [--task T]
  issues.py decide ID --as handled|deferred|dropped --by user [--note TEXT] [--handled-in TASK]
  issues.py gate [--task T]        fail while any issue (of that task) has no decision from the user
  issues.py render                 rewrite .vp/issues.md from the JSON (add and decide do this too)

--file defaults to .vp/state/issues.json, --root to the project root. Standard library only.
An issue is something found while doing task A that is not A's scope and not needed for A to pass.
Something that blocks the current task is a scope change: stop and ask the user, do not log it here.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

KINDS = {"mechanical": "机械", "language": "语言", "judgment": "判断", "new-contribution": "新贡献点", "structure": "结构", "other": "其他"}
DECISIONS = {"handled": "已处理", "deferred": "暂缓", "dropped": "放弃"}


def load(path):
    path = Path(path)
    if not path.exists():
        return {"issues": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {path} is not valid JSON: {error}")


def save(path, data, root):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = Path(root) / ".vp" / "issues.md"
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render(data), encoding="utf-8")


def render(data):
    out = ["# 范围外问题清单", "", "由 `.vp/state/issues.json` 生成，不要手改；用 `issues.py` 增改。", "",
           "| 编号 | 发现于任务 | 位置 | 类型 | 问题 | 状态 | 说明 |", "|---|---|---|---|---|---|---|"]
    for i in data.get("issues", []):
        status = DECISIONS.get(i.get("decision"), "待处理")
        note = (i.get("note", "") + (f"（见任务 {i['handled_in']}）" if i.get("handled_in") else "")).replace("|", "/")
        out.append(f"| {i['id']} | {i['task']} | {i['where']} | {KINDS.get(i['kind'], i['kind'])} | {i['summary'].replace('|', '/')} | {status} | {note} |")
    return "\n".join(out) + "\n"


def open_issues(data, task=None):
    return [i for i in data.get("issues", []) if not i.get("decision") and (task is None or i["task"] == task)]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=".vp/state/issues.json")
    p.add_argument("--root", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("--task", default="小问题"); s.add_argument("--where", required=True); s.add_argument("--kind", required=True)
    s.add_argument("--summary", required=True); s.add_argument("--evidence", default="")
    s = sub.add_parser("list"); s.add_argument("--open", action="store_true"); s.add_argument("--task")
    s = sub.add_parser("decide"); s.add_argument("id"); s.add_argument("--as", dest="decision", required=True); s.add_argument("--by")
    s.add_argument("--note", default=""); s.add_argument("--handled-in", default="")
    s = sub.add_parser("gate"); s.add_argument("--task")
    sub.add_parser("render")
    a = p.parse_args(argv)
    data = load(a.file)
    issues = data.setdefault("issues", [])

    if a.cmd == "add":
        if a.kind not in KINDS:
            raise SystemExit(f"error: kind must be one of {sorted(KINDS)}")
        iid = "I-%03d" % (max([int(i["id"].split("-")[1]) for i in issues] + [0]) + 1)
        issues.append({"id": iid, "date": str(date.today()), "task": a.task, "where": a.where, "kind": a.kind, "summary": a.summary,
                       "evidence": a.evidence, "decision": "", "decided_by": "", "decided_on": "", "note": "", "handled_in": ""})
        save(a.file, data, a.root)
        print(f"recorded {iid}; carry on with the current task")
        return 0
    if a.cmd == "decide":
        if a.by != "user":
            raise SystemExit("error: record with --by user, after the user has decided")
        if a.decision not in DECISIONS:
            raise SystemExit(f"error: --as must be one of {sorted(DECISIONS)}")
        item = next((i for i in issues if i["id"] == a.id), None) or sys.exit(f"error: no issue {a.id}")
        item.update(decision=a.decision, decided_by="user", decided_on=str(date.today()), note=a.note, handled_in=a.handled_in)
        save(a.file, data, a.root)
        print(f"recorded: {a.id} {a.decision}")
        return 0
    if a.cmd == "list":
        rows = open_issues(data, a.task) if a.open else [i for i in issues if a.task is None or i["task"] == a.task]
        for i in rows:
            print(f"{i['id']} [{i.get('decision') or 'open'}] {i['task']} @ {i['where']} ({i['kind']}): {i['summary']}")
        if not rows:
            print("none")
        return 0
    if a.cmd == "gate":
        pending = open_issues(data, a.task)
        for i in pending:
            print(f"FAIL {i['id']} has no decision from the user ({i['summary']})")
        if not pending:
            print("PASS every issue has a decision from the user")
        return 1 if pending else 0
    if a.cmd == "render":
        save(a.file, data, a.root)
        print("rendered .vp/issues.md")
        return 0
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
