#!/usr/bin/env python3
"""Stages 6 and 7 of the task flow: delivery gate, then archive the task directory.

  archive.py gate NAME 6|7           check the delivery gate (6) or the archive gate (7), one line per check
  archive.py confirm NAME 6 --by user   run gate 6, then record the user's confirmation
  archive.py archive NAME --by user  run gate 7, record stage 7, move the directory to .vp/tasks/archive/YYYY-MM-DD-NAME/

Archiving also records the task as a change under the current version (vp-version), when that skill is installed.
Run from the project root, or pass --root. Standard library only. It reads and writes the same
task.json as task.py (vp-propose) and verify.py (vp-verify).
The gate reads the claim record but does not decide whether a claim deserves to be formal:
run claims.py gate and validate (vp-claims) first, and let the user confirm.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

PLACEHOLDER = "待填"


def task_dir(root, name):
    return Path(root) / ".vp" / "tasks" / name


def load_task(root, name):
    path = task_dir(root, name) / "task.json"
    if not path.exists():
        raise SystemExit(f"error: no task '{name}'")
    return json.loads(path.read_text(encoding="utf-8"))


def save_task(root, name, task):
    (task_dir(root, name) / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read(path):
    return Path(path).read_text(encoding="utf-8") if Path(path).exists() else None


def unticked(text):
    return re.findall(r"^- \[ \]\s+(T\d+)\b", text, re.M)


def delivery_section(text):
    m = re.search(r"^##\s*交付\s*$([\s\S]*?)(?=^##\s|\Z)", text, re.M)
    return m.group(1) if m else None


def gate_checks(root, name, stage):
    task = load_task(root, name)
    base = task_dir(root, name)
    out = []

    def check(ok, message):
        out.append((bool(ok), message))

    check(str(stage - 1) in task.get("stages", {}), f"stage {stage - 1} is confirmed by the user")
    if stage == 6:
        tasks = read(base / "tasks.md")
        check(tasks is not None and not unticked(tasks), "every task in tasks.md is ticked")
        verification = read(base / "verification.md")
        section = delivery_section(verification) if verification else None
        if section is None:
            check(False, "verification.md has a '## 交付' section")
        else:
            empty = [line.strip() for line in section.splitlines() if re.match(r"^- .+[：:]\s*$", line)]
            check(not empty, "every line of the 交付 section is filled in (write 无 when it does not apply)" if not empty else f"empty 交付 lines: {empty}")
            check(PLACEHOLDER not in section, "no placeholder left in the 交付 section")
        issues_path = Path(root) / ".vp" / "state" / "issues.json"
        if issues_path.exists():
            try:
                pending = [i["id"] for i in json.loads(issues_path.read_text(encoding="utf-8")).get("issues", []) if i.get("task") == name and not i.get("decision")]
            except (json.JSONDecodeError, KeyError):
                pending = ["issues.json unreadable"]
            check(not pending, "every out-of-scope issue this task logged has a decision from the user" if not pending else f"issues without a user decision: {pending}")
        targets = task.get("targets", [])
        if task["kind"] == "claim" or targets:
            path = Path(root) / ".vp" / "state" / "claims.json"
            claims = {}
            if path.exists():
                try:
                    claims = {c.get("id"): c for c in json.loads(path.read_text(encoding="utf-8")).get("claims", [])}
                except json.JSONDecodeError:
                    pass
            bad = []
            for t in targets:
                c = claims.get(t)
                if c is None:
                    bad.append(f"{t}: not in claims.json")
                elif c.get("status") == "discarded":
                    continue
                elif c.get("status") != "formal" or c.get("confirmed_by") != "user" or not c.get("confirmed_on"):
                    bad.append(f"{t}: status {c.get('status')} (needs formal with confirmed_by user and confirmed_on, or discarded)")
            check(targets and not bad, "every target claim is formal and user-confirmed, or discarded" if targets and not bad else ("no target claims recorded" if not targets else "; ".join(bad)))
        if task["kind"] == "revision":
            response = read(base / "response.md")
            check(response is not None, "response.md exists (the point-by-point response)")
            if response is not None:
                check(PLACEHOLDER not in response, "response.md has no placeholder left")
                try:
                    items = json.loads(read(base / "triage.json") or "[]")
                except json.JSONDecodeError:
                    items = []
                missing = [i["id"] for i in items if i["id"] not in response]
                check(items and not missing, "every comment has a response" if items and not missing else (f"comments with no response: {missing}" if missing else "triage.json is empty"))
    elif stage == 7:
        text = read(base / "knowledge.md")
        check(text is not None and bool(text.strip()), "knowledge.md exists (the body may be just 无)")
        target = Path(root) / ".vp" / "tasks" / "archive" / f"{date.today()}-{name}"
        check(not target.exists(), f"archive target does not exist yet: {target.name}")
    else:
        raise SystemExit("error: archive.py handles stages 6 and 7")
    return out


def show(results):
    for ok, message in results:
        print(("PASS " if ok else "FAIL ") + message)
    return all(ok for ok, _ in results)


def cmd_gate(args):
    return 0 if show(gate_checks(args.root, args.name, args.stage)) else 1


def require_user(args):
    if args.by != "user":
        raise SystemExit("error: record with --by user, after the user has said so in the stage summary")


def cmd_confirm(args):
    require_user(args)
    if args.stage != 6:
        raise SystemExit("error: confirm handles stage 6; archiving records stage 7 itself")
    if not show(gate_checks(args.root, args.name, 6)):
        print("not recorded: the gate did not pass")
        return 1
    task = load_task(args.root, args.name)
    task["stages"]["6"] = {"confirmed_by": "user", "confirmed_on": str(date.today())}
    save_task(args.root, args.name, task)
    print("recorded: stage 6 confirmed")
    return 0


def record_change(root, target):
    """Record the archived task as a change under the current version (vp-version). Never blocks the archive."""
    script = Path(__file__).resolve().parent.parent.parent / "vp-version" / "scripts" / "version.py"
    if not script.exists():
        print("note: vp-version is not installed; the archived task was not recorded as a change")
        return
    result = subprocess.run([sys.executable, str(script), "--root", str(root), "from-task", str(target)], capture_output=True, text=True, encoding="utf-8")
    text = (result.stdout + result.stderr).strip()
    print(text if result.returncode == 0 else f"note: could not record the change ({text.splitlines()[-1] if text else 'failed'}); record it by hand with version.py change add")


def cmd_archive(args):
    require_user(args)
    if not show(gate_checks(args.root, args.name, 7)):
        print("not archived: the gate did not pass")
        return 1
    task = load_task(args.root, args.name)
    task["stages"]["7"] = {"confirmed_by": "user", "confirmed_on": str(date.today())}
    save_task(args.root, args.name, task)
    target = Path(args.root) / ".vp" / "tasks" / "archive" / f"{date.today()}-{args.name}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(task_dir(args.root, args.name)), str(target))
    print(f"archived to {target}")
    record_change(args.root, target)
    print("record the new directory in the execution record, then commit per the commit convention")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("gate")
    p.add_argument("name")
    p.add_argument("stage", type=int)
    p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("confirm")
    p.add_argument("name")
    p.add_argument("stage", type=int)
    p.add_argument("--by")
    p.set_defaults(fn=cmd_confirm)
    p = sub.add_parser("archive")
    p.add_argument("name")
    p.add_argument("--by")
    p.set_defaults(fn=cmd_archive)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
