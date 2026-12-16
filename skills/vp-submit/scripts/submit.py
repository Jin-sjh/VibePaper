#!/usr/bin/env python3
"""Administrative milestones and submission checks: .vp/state/milestones.json

  submit.py add --id ID --name NAME [--due YYYY-MM-DD] [--materials "a; b"] [--source TEXT]
  submit.py list [--open]                 every milestone with status and days to the due date
  submit.py set ID --status pending|in-progress|done|blocked [--evidence TEXT] [--reason TEXT] [--owner WHO] --by user
  submit.py gate                          every milestone has a status; done ones have evidence; blocked ones a reason and an owner
  submit.py blind-check TEXTFILE --terms "name; advisor; student id; lab"   identifying strings and a 致谢 section left in a blind-review copy
  submit.py render                        rewrite .vp/artifacts/project/delivery-status.md

--file defaults to .vp/state/milestones.json, --root to the project root. Standard library only.
Order, dates and materials come from the school's notice for the year: the entries here are what the
user told us or what the delivery checklist (vp-rule-intake) listed, never invented.
Nothing here submits anything. 'done' for a submission means the user did it and says so (--by user).
The script cannot tell whether --by user was really the user's word.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

STATUS = {"pending": "待办", "in-progress": "进行中", "done": "完成", "blocked": "受阻"}


def load(path):
    path = Path(path)
    if not path.exists():
        return {"milestones": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {path} is not valid JSON: {error}")


def render(data):
    out = ["# 行政节点状态", "", "由 `.vp/state/milestones.json` 生成，不要手改；用 `submit.py` 增改。", "",
           "| 编号 | 节点 | 截止 | 状态 | 材料 | 证据或原因 | 负责人 |", "|---|---|---|---|---|---|---|"]
    for m in data.get("milestones", []):
        why = m.get("evidence") if m.get("status") == "done" else m.get("reason", "")
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in (m["id"], m["name"], m.get("due", ""), STATUS.get(m["status"], m["status"]), "；".join(m.get("materials", [])), why or "", m.get("owner", ""))) + " |")
    return "\n".join(out) + "\n"


def save(path, data, root):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = Path(root) / ".vp" / "artifacts" / "project" / "delivery-status.md"
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render(data), encoding="utf-8")


def gate(data):
    out = []
    ms = data.get("milestones", [])
    if not ms:
        return [(False, "no milestones recorded (build them from the delivery checklist or from the school's notice)")]
    for m in ms:
        s = m.get("status")
        if s not in STATUS:
            out.append((False, f"{m['id']}: status must be one of {sorted(STATUS)}"))
        elif s == "done":
            ok = bool(str(m.get("evidence", "")).strip()) and m.get("confirmed_by") == "user"
            out.append((ok, f"{m['id']} {m['name']}: done with evidence, confirmed by the user" if ok else f"{m['id']} {m['name']}: done needs evidence and the user's confirmation"))
        elif s == "blocked":
            ok = bool(str(m.get("reason", "")).strip()) and bool(str(m.get("owner", "")).strip())
            out.append((ok, f"{m['id']} {m['name']}: blocked, reason and owner written" if ok else f"{m['id']} {m['name']}: blocked needs a reason and an owner"))
        else:
            out.append((False, f"{m['id']} {m['name']}: not finished ({STATUS[s]})"))
    return out


def blind_check(text, terms):
    problems = []
    for term in terms:
        hits = len(re.findall(re.escape(term), text, re.I))
        if hits:
            problems.append(f"'{term}' appears {hits} time(s)")
    if re.search(r"^\s*(#+\s*)?(致\s*谢|鸣\s*谢|Acknowledg(e)?ments?)\s*$", text, re.M | re.I):
        problems.append("a 致谢 / Acknowledgements heading is still present (most schools require it removed from the blind copy; check the school's notice)")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    parser.add_argument("--file")
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("--id", required=True); s.add_argument("--name", required=True); s.add_argument("--due"); s.add_argument("--materials", default=""); s.add_argument("--source", default="")
    s = sub.add_parser("list"); s.add_argument("--open", action="store_true")
    s = sub.add_parser("set")
    s.add_argument("id"); s.add_argument("--status", required=True); s.add_argument("--evidence", default=""); s.add_argument("--reason", default=""); s.add_argument("--owner", default=""); s.add_argument("--by")
    sub.add_parser("gate")
    s = sub.add_parser("blind-check"); s.add_argument("text"); s.add_argument("--terms", required=True)
    sub.add_parser("render")
    args = parser.parse_args(argv)
    path = Path(args.file) if args.file else Path(args.root) / ".vp" / "state" / "milestones.json"
    data = load(path)
    ms = data.setdefault("milestones", [])

    if args.cmd == "add":
        if any(m["id"] == args.id for m in ms):
            raise SystemExit(f"error: milestone {args.id} already exists")
        if args.due and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.due):
            raise SystemExit("error: --due must be YYYY-MM-DD")
        ms.append({"id": args.id, "name": args.name, "due": args.due or "", "materials": [x.strip() for x in args.materials.split(";") if x.strip()], "source": args.source, "status": "pending"})
        save(path, data, args.root)
        print(f"added {args.id}")
        return 0
    if args.cmd == "list":
        for m in ms:
            if args.open and m["status"] == "done":
                continue
            left = ""
            if m.get("due"):
                days = (date.fromisoformat(m["due"]) - date.today()).days
                left = f"  ({days} days left)" if days >= 0 else f"  (overdue by {-days} days)"
            print(f"{m['id']}  {STATUS.get(m['status'], m['status'])}  {m['name']}  due {m.get('due') or '-'}{left}")
        return 0
    if args.cmd == "set":
        if args.by != "user":
            raise SystemExit("error: record with --by user, after the user has said so")
        m = next((m for m in ms if m["id"] == args.id), None)
        if m is None:
            raise SystemExit(f"error: no milestone {args.id}")
        if args.status not in STATUS:
            raise SystemExit(f"error: --status must be one of {sorted(STATUS)}")
        if args.status == "done" and not args.evidence.strip():
            raise SystemExit("error: done needs --evidence (a receipt, a notice number, a file, the date the user submitted)")
        if args.status == "blocked" and not (args.reason.strip() and args.owner.strip()):
            raise SystemExit("error: blocked needs --reason and --owner")
        m.update(status=args.status, confirmed_by="user", confirmed_on=str(date.today()))
        for key in ("evidence", "reason", "owner"):
            if getattr(args, key).strip():
                m[key] = getattr(args, key).strip()
        save(path, data, args.root)
        print(f"{args.id}: {STATUS[args.status]}")
        return 0
    if args.cmd == "gate":
        results = gate(data)
        for ok, message in results:
            print(("PASS " if ok else "FAIL ") + message)
        return 0 if all(ok for ok, _ in results) else 1
    if args.cmd == "blind-check":
        terms = [t.strip() for t in args.terms.split(";") if t.strip()]
        problems = blind_check(Path(args.text).read_text(encoding="utf-8"), terms)
        for p in problems:
            print("FAIL " + p)
        print("NOTE text search only: names in headers, footers, document properties, comments, tracked changes and image text are not seen here; check those in Word")
        if not problems:
            print("PASS no listed term and no 致谢 heading found")
        return 1 if problems else 0
    if args.cmd == "render":
        save(path, data, args.root)
        return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
