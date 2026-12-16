#!/usr/bin/env python3
"""Task directory and stage gates 1-4 for a paper task (.vp/tasks/<name>/).

  task.py new NAME --kind claim|revision --level L2|L3|L4 [--targets C1,C2] [--backup REF]
  task.py status [NAME]                 stage and confirmation state of one task or all open tasks
  task.py check-tasks NAME [--done]     validate tasks.md; --done also requires every task ticked
  task.py gate NAME STAGE               check the gate for stage 1-4, one line per check, exit 1 on failure
  task.py confirm NAME STAGE --by user  run the gate, then record the user's confirmation in task.json
  task.py advisor NAME --by user        record the advisor's confirmation (required for L4 before stage 1 is confirmed)

Run from the project root, or pass --root. Standard library only. Gates 5-7 live in
vp-verify (verify.py) and vp-archive (archive.py); they read and write the same task.json.
The script cannot tell who typed "--by user": it makes the confirmation visible and refuses to
skip a stage, it does not authenticate the user.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

LEVELS = {"L2", "L3", "L4"}
KINDS = {"claim", "revision"}
TRIAGE = {"接受", "澄清", "反驳"}
ITEM_ID = re.compile(r"^R\d+\.\d+$")
TASK_ID = re.compile(r"^T\d+$")
NAME = re.compile(r"^[\w][\w-]*$")
PLACEHOLDER = "待填"
HERE = Path(__file__).resolve().parent.parent


def tasks_dir(root):
    return Path(root) / ".vp" / "tasks"


def task_dir(root, name):
    return tasks_dir(root) / name


def load_task(root, name):
    path = task_dir(root, name) / "task.json"
    if not path.exists():
        raise SystemExit(f"error: no task '{name}' under {tasks_dir(root)}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_task(root, name, data):
    (task_dir(root, name) / "task.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read(path):
    return Path(path).read_text(encoding="utf-8") if Path(path).exists() else None


def load_claims(root):
    path = Path(root) / ".vp" / "state" / "claims.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def parse_tasks(text):
    """tasks.md: '- [ ] T1 title' followed by indented '- Files:', '- Steps:', '- Verify:', '- Depends:' lines."""
    tasks, current = [], None
    for line in text.splitlines():
        head = re.match(r"^- \[( |x|X)\]\s+(T\d+)\b\s*(.*)$", line)
        if head:
            current = {"id": head.group(2), "done": head.group(1).lower() == "x", "title": head.group(3).strip(), "files": "", "steps": "", "verify": "", "depends": []}
            tasks.append(current)
            continue
        if current is None:
            continue
        field = re.match(r"^\s+- (Files|Steps|Verify|Depends):\s*(.*)$", line)
        if field:
            key, value = field.group(1).lower(), field.group(2).strip()
            if key == "depends":
                current["depends"] = [d for d in re.split(r"[,\s，、]+", value) if d and d not in {"无", "-", "none"}]
            else:
                current[key] = value
        elif re.match(r"^\s+\S", line) and not line.strip().startswith("- "):
            pass
    return tasks


def tasks_problems(text, require_done=False):
    problems = []
    tasks = parse_tasks(text)
    if not tasks:
        return ["tasks.md has no task lines of the form '- [ ] T1 title'"]
    ids = [t["id"] for t in tasks]
    for dup in {i for i in ids if ids.count(i) > 1}:
        problems.append(f"{dup}: duplicate task id")
    for t in tasks:
        if not t["files"] or PLACEHOLDER in t["files"]:
            problems.append(f"{t['id']}: Files is empty (name the sections or files that change)")
        if not t["verify"] or PLACEHOLDER in t["verify"]:
            problems.append(f"{t['id']}: Verify is empty (name a concrete check)")
        for d in t["depends"]:
            if d not in ids:
                problems.append(f"{t['id']}: depends on unknown task {d}")
        if require_done and not t["done"]:
            problems.append(f"{t['id']}: not ticked")
    graph = {t["id"]: [d for d in t["depends"] if d in ids] for t in tasks}
    state = {}

    def visit(node, stack):
        state[node] = 1
        for nxt in graph[node]:
            if state.get(nxt) == 1:
                problems.append("dependency cycle: " + " -> ".join(stack + [node, nxt]))
            elif nxt not in state:
                visit(nxt, stack + [node])
        state[node] = 2

    for t in ids:
        if t not in state:
            visit(t, [])
    return problems


def triage_problems(root, name, proposal_text):
    path = task_dir(root, name) / "triage.json"
    if not path.exists():
        return ["triage.json is missing"]
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"triage.json is not valid JSON: {error}"]
    if not isinstance(items, list) or not items:
        return ["triage.json has no items"]
    problems, seen = [], set()
    for item in items:
        iid = item.get("id", "?")
        if not ITEM_ID.match(str(iid)):
            problems.append(f"{iid}: id must look like R1.2")
        if iid in seen:
            problems.append(f"{iid}: duplicate id")
        seen.add(iid)
        if not str(item.get("text", "")).strip():
            problems.append(f"{iid}: original comment text is empty")
        if item.get("triage") not in TRIAGE:
            problems.append(f"{iid}: triage must be one of {sorted(TRIAGE)}")
        if not str(item.get("anchor", "")).strip():
            problems.append(f"{iid}: anchor (section, table, figure or line) is empty")
        if item.get("checked") is not True:
            problems.append(f"{iid}: not checked against the paper's actual content (set checked: true only after checking)")
        if item.get("triage") in {"反驳", "澄清"} and not str(item.get("reason", "")).strip():
            problems.append(f"{iid}: {item.get('triage')} needs a reason that cites the paper")
        if proposal_text is not None and iid not in proposal_text:
            problems.append(f"{iid}: not mentioned in proposal.md")
    if not (task_dir(root, name) / "source").is_dir() or not any((task_dir(root, name) / "source").iterdir()):
        problems.append("source/ is empty: store the original comments verbatim")
    return problems


def claim_plan_problems(root, targets):
    data = load_claims(root)
    if data is None:
        return [".vp/state/claims.json is missing or invalid: record the target claims with vp-claims"]
    by_id = {c.get("id"): c for c in data.get("claims", [])}
    problems = []
    for target in targets:
        claim = by_id.get(target)
        if claim is None:
            problems.append(f"{target}: not in claims.json")
        elif claim.get("status") == "discarded":
            problems.append(f"{target}: status is discarded")
        elif not claim.get("evidence") and not claim.get("planned_evidence"):
            problems.append(f"{target}: no evidence record and no planned_evidence")
    return problems


def confirmed(task, stage):
    return str(stage) in task.get("stages", {})


def gate_checks(root, name, stage):
    """Return [(ok, message)] for stages 1-4."""
    task = load_task(root, name)
    base = task_dir(root, name)
    out = []

    def check(ok, message):
        out.append((bool(ok), message))

    if stage > 1:
        check(confirmed(task, stage - 1), f"stage {stage - 1} is confirmed by the user")
    if stage == 1:
        text = read(base / "proposal.md")
        check(text is not None, "proposal.md exists")
        if text is not None:
            check(PLACEHOLDER not in text, f"proposal.md has no '{PLACEHOLDER}' placeholder left")
        check(task["level"] in LEVELS, f"level {task['level']} is L2-L4 (L0 and L1 use the small-fix flow)")
        if task["level"] == "L4":
            check(bool(task.get("advisor_confirmed")), "L4: advisor confirmation recorded (task.py advisor)")
        if task["kind"] == "claim":
            check(bool(task.get("targets")), "target claim ids recorded")
        else:
            problems = triage_problems(root, name, text)
            check(not problems, "triage.json valid and covers the original comments" if not problems else "; ".join(problems))
    elif stage == 2:
        text = read(base / "design.md")
        check(text is not None, "design.md exists")
        if text is not None:
            check(PLACEHOLDER not in text, f"design.md has no '{PLACEHOLDER}' placeholder left")
    elif stage == 3:
        text = read(base / "tasks.md")
        check(text is not None, "tasks.md exists")
        if text is not None:
            problems = tasks_problems(text)
            check(not problems, "every task has Files and Verify, ids are unique, no dependency cycle" if not problems else "; ".join(problems))
            if task["kind"] == "revision":
                try:
                    items = json.loads(read(base / "triage.json") or "[]")
                except json.JSONDecodeError:
                    items = []
                missing = [i["id"] for i in items if i.get("triage") == "接受" and i["id"] not in text]
                check(not missing, "every accepted comment is covered by a task" if not missing else f"accepted comments not in any task: {missing}")
        targets = task.get("targets", [])
        if targets:
            problems = claim_plan_problems(root, targets)
            check(not problems, "every target claim has an evidence record or a plan" if not problems else "; ".join(problems))
        check(bool(str(task.get("backup", "")).strip()), "backup of the paper's main file recorded (task.json backup)")
        ref = str(task.get("backup", "")).strip()
        if ref and re.search(r"[\\/]", ref):
            check((Path(root) / ref).exists() or Path(ref).exists(), f"backup path exists: {ref}")
    elif stage == 4:
        text = read(base / "tasks.md")
        verification = read(base / "verification.md") or ""
        check(text is not None, "tasks.md exists")
        if text is not None:
            problems = tasks_problems(text, require_done=True)
            check(not problems, "every task is ticked" if not problems else "; ".join(problems))
            missing = [t["id"] for t in parse_tasks(text) if t["id"] not in verification]
            check(not missing, "every task has a line in verification.md" if not missing else f"tasks with no line in verification.md: {missing}")
    else:
        raise SystemExit("error: task.py handles stages 1-4; stage 5 is vp-verify (verify.py), stages 6-7 are vp-archive (archive.py)")
    return out


def cmd_new(args):
    root = Path(args.root)
    if args.level in {"L0", "L1"}:
        raise SystemExit("error: L0 and L1 do not use the task flow; use the small-fix flow (vp-fix)")
    if args.level not in LEVELS:
        raise SystemExit("error: --level must be L2, L3 or L4")
    if not NAME.match(args.name) or args.name == "archive":
        raise SystemExit("error: task name must be word characters and hyphens, and not 'archive'")
    base = task_dir(root, args.name)
    if base.exists():
        raise SystemExit(f"error: {base} already exists")
    targets = [t for t in re.split(r"[,\s]+", args.targets or "") if t]
    base.mkdir(parents=True)
    template = "proposal-revision-template.md" if args.kind == "revision" else "proposal-claim-template.md"
    for target, source in (("proposal.md", template), ("design.md", "design-template.md"), ("tasks.md", "tasks-template.md")):
        text = (HERE / "assets" / source).read_text(encoding="utf-8").replace("<任务名>", args.name)
        (base / target).write_text(text, encoding="utf-8")
    ver = root / ".vp" / "workflow" / "templates" / "verification-template.md"
    if ver.exists():
        (base / "verification.md").write_text(ver.read_text(encoding="utf-8").replace("<任务名>", args.name), encoding="utf-8")
    if args.kind == "revision":
        (base / "source").mkdir()
        (base / "triage.json").write_text("[]\n", encoding="utf-8")
    save_task(root, args.name, {
        "name": args.name, "kind": args.kind, "level": args.level, "created": str(date.today()),
        "targets": targets, "backup": args.backup or "", "stages": {},
    })
    manifest = root / ".vp" / "manifest.json"
    if manifest.exists():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if isinstance(data.get("paths"), dict) and not data["paths"].get("tasks"):
            data["paths"]["tasks"] = ".vp/tasks"
            manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"created {base}")
    if not ver.exists():
        print("note: .vp/workflow/templates/verification-template.md not found; verification.md not created (copy it from vp-workflow-setup/assets)")
    return 0


def cmd_status(args):
    root = Path(args.root)
    names = [args.name] if args.name else sorted(p.name for p in tasks_dir(root).glob("*") if p.is_dir() and p.name != "archive" and (p / "task.json").exists()) if tasks_dir(root).exists() else []
    if not names:
        print("no open tasks")
        return 0
    for name in names:
        task = load_task(root, name)
        done = sorted(int(s) for s in task["stages"])
        nxt = (done[-1] + 1) if done else 1
        state = "all stages confirmed" if len(done) >= 7 else f"next stage {nxt}"
        print(f"{name}: {task['kind']} {task['level']}, confirmed stages {done or 'none'}, {state}")
    return 0


def cmd_check_tasks(args):
    text = read(task_dir(args.root, args.name) / "tasks.md")
    if text is None:
        raise SystemExit("error: tasks.md not found")
    problems = tasks_problems(text, require_done=args.done)
    for p in problems:
        print(f"FAIL {p}")
    if not problems:
        print(f"ok: {len(parse_tasks(text))} tasks")
    return 1 if problems else 0


def cmd_gate(args):
    results = gate_checks(args.root, args.name, args.stage)
    for ok, message in results:
        print(("PASS " if ok else "FAIL ") + message)
    return 0 if all(ok for ok, _ in results) else 1


def cmd_confirm(args):
    if args.by != "user":
        raise SystemExit("error: confirmation must be recorded with --by user, after the user has said so in the stage summary")
    if args.stage not in range(1, 5):
        raise SystemExit("error: task.py confirms stages 1-4; use verify.py for 5 and archive.py for 6-7")
    results = gate_checks(args.root, args.name, args.stage)
    for ok, message in results:
        print(("PASS " if ok else "FAIL ") + message)
    if not all(ok for ok, _ in results):
        print("not recorded: the gate did not pass")
        return 1
    task = load_task(args.root, args.name)
    task["stages"][str(args.stage)] = {"confirmed_by": "user", "confirmed_on": str(date.today())}
    save_task(args.root, args.name, task)
    print(f"recorded: stage {args.stage} confirmed")
    return 0


def cmd_advisor(args):
    if args.by != "user":
        raise SystemExit("error: record with --by user, after the user reports the advisor's confirmation")
    task = load_task(args.root, args.name)
    task["advisor_confirmed"] = {"reported_by": "user", "on": str(date.today())}
    save_task(args.root, args.name, task)
    print("recorded: advisor confirmation")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("name")
    p.add_argument("--kind", required=True, choices=sorted(KINDS))
    p.add_argument("--level", required=True)
    p.add_argument("--targets")
    p.add_argument("--backup")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("status")
    p.add_argument("name", nargs="?")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("check-tasks")
    p.add_argument("name")
    p.add_argument("--done", action="store_true")
    p.set_defaults(fn=cmd_check_tasks)
    p = sub.add_parser("gate")
    p.add_argument("name")
    p.add_argument("stage", type=int)
    p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("confirm")
    p.add_argument("name")
    p.add_argument("stage", type=int)
    p.add_argument("--by")
    p.set_defaults(fn=cmd_confirm)
    p = sub.add_parser("advisor")
    p.add_argument("name")
    p.add_argument("--by")
    p.set_defaults(fn=cmd_advisor)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
