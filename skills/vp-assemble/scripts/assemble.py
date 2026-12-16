#!/usr/bin/env python3
"""Final integrity gate for the closing stage: one command that runs every gate the project already has.

  assemble.py gate [--text FILE]          run all of the gates below, one line each; exit 1 if any fails
  assemble.py record NAME --evidence FILE --by user [--note TEXT]
        record a check that has no script: consistency, format, numbers, similarity, rules
  assemble.py confirm-disclosure --by user   record that the user reviewed and adopted the AI disclosure statement
  assemble.py status                      what is recorded in .vp/state/assemble.json

Run from the project root, or pass --root. Standard library only.
It calls the scripts of vp-claims, vp-citation-check, vp-ai-ledger, vp-issue-capture and vp-submit
(they must sit next to this skill, as in this repository) and reads the task directories.
It adds no judgement of its own: a gate passes only when the sibling script passes or the user has
recorded a check with an evidence file. It cannot tell whether an evidence file really shows what its name says,
or whether --by user was the user's own word.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent
MANUAL = {
    "consistency": "full-text consistency sweep (numbering, cross-references, terms, abbreviations, abstract against body)",
    "format": "format check against the school template (docx_inspect.py check, or the LaTeX build)",
    "numbers": "every number in the body traced to a verification record (the script only compares the abstract and conclusion with the body)",
    "similarity": "the school's similarity report, fetched by the user, and what was done with it",
    "rules": "the L1 checks of the project rules all pass",
}


def run(script, *args, root):
    path = SKILLS / script
    if not path.exists():
        return None, f"{script} not found"
    result = subprocess.run([sys.executable, str(path), *args], capture_output=True, text=True, encoding="utf-8", cwd=root,
                            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    return result.returncode, (result.stdout + result.stderr).strip()


def state_path(root):
    return Path(root) / ".vp" / "state" / "assemble.json"


def load_state(root):
    p = state_path(root)
    if not p.exists():
        return {"checks": {}, "disclosure": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def save_state(root, data):
    p = state_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def last_line(text, n=3):
    lines = [l for l in text.splitlines() if l.strip()]
    return " | ".join(lines[:n]) if lines else ""


def gate_lines(root, mirror=None):
    root = Path(root)
    out = []

    def add(ok, message):
        out.append((ok, message))

    # 1 claims
    code, text = run("vp-claims/scripts/claims.py", "validate", root=root)
    add(code == 0, "claims record validates" if code == 0 else f"claims record: {last_line(text) or 'validate failed'}")
    claims_file = root / ".vp" / "state" / "claims.json"
    if claims_file.exists():
        try:
            claims = json.loads(claims_file.read_text(encoding="utf-8")).get("claims", [])
        except json.JSONDecodeError:
            claims = []
        open_claims = [c.get("id") for c in claims if c.get("status") in {"hypothesis", "candidate"}]
        add(not open_claims, "no claim is left as hypothesis or candidate (each is formal or discarded)" if not open_claims else f"claims neither formal nor discarded: {open_claims}")
        unconfirmed = [c.get("id") for c in claims if c.get("status") == "formal" and (c.get("confirmed_by") != "user" or not c.get("confirmed_on"))]
        add(not unconfirmed, "every formal claim is confirmed by the user" if not unconfirmed else f"formal claims without the user's confirmation: {unconfirmed}")
    else:
        add(False, "no claims.json")
    # 2 tasks
    tasks_dir = root / ".vp" / "tasks"
    if tasks_dir.exists():
        live = [d.name for d in tasks_dir.iterdir() if d.is_dir() and d.name != "archive"]
        add(not live, "every task is archived" if not live else f"tasks still open: {live}")
        archived = [d for d in (tasks_dir / "archive").glob("*") if d.is_dir()] if (tasks_dir / "archive").exists() else []
        degraded = []
        for d in archived:
            v = d / "verdicts.json"
            if v.exists():
                try:
                    for c in json.loads(v.read_text(encoding="utf-8")).get("checks", []):
                        if c.get("result") == "degraded":
                            degraded.append(f"{d.name}:{c.get('name')}")
                except json.JSONDecodeError:
                    degraded.append(f"{d.name}: verdicts.json unreadable")
        add(True, f"{len(archived)} archived task(s); checks degraded to manual with the user's record: {degraded or 'none'}")
    else:
        add(False, "no .vp/tasks directory: no task has run")
    # 3 citations
    code, text = run("vp-citation-check/scripts/citations.py", "gate", root=root)
    add(code == 0, "citation gate passes" if code == 0 else f"citation gate: {last_line(text) or 'failed'}")
    info = [l for l in text.splitlines() if l.startswith("INFO")]
    if info:
        add(True, info[0].replace("INFO ", "", 1))
    # 4 ledger
    code, text = run("vp-ai-ledger/scripts/ledger.py", "gate", "--tasks", root=root)
    add(code == 0, "AI ledger gate passes (every started task has an entry or a none record)" if code == 0 else f"AI ledger: {last_line(text) or 'failed'}")
    # 5 issues
    code, text = run("vp-issue-capture/scripts/issues.py", "gate", root=root)
    add(code == 0, "no out-of-scope issue is left without the user's decision" if code == 0 else f"issues: {last_line(text) or 'failed'}")
    # 6 milestones
    code, text = run("vp-submit/scripts/submit.py", "gate", root=root)
    add(code == 0, "every administrative milestone is done (with evidence) or blocked (with reason and owner)" if code == 0 else f"milestones: {last_line(text, 4) or 'failed'}")
    # 6b forks
    code, text = run("vp-alternatives/scripts/alternatives.py", "gate", root=root)
    add(code == 0, "every fork is decided, merged, regressed and archived (or none was opened)" if code == 0 else f"forks: {last_line(text, 4) or 'failed'}")
    # 6c versions: anything a restore flagged for re-verification
    code, text = run("vp-version/scripts/version.py", "gate", root=root)
    add(code == 0, "nothing flagged by a version restore is still waiting for re-verification" if code == 0 else f"versions: {last_line(text, 4) or 'failed'}")
    # 6d full-text consistency: numbers of the abstract and conclusion, forbidden wording
    if not mirror:
        add(False, "full-text consistency: not run (pass --text FILE, the text mirror of the whole thesis)")
    elif not (root / mirror).is_file():
        add(False, f"full-text consistency: {mirror} not found")
    else:
        code, out_text = run("vp-verify/scripts/verify.py", "consistency", str(mirror), root=root)
        fails = [l for l in out_text.splitlines() if l.startswith("FAIL")]
        warns = sum(1 for l in out_text.splitlines() if l.startswith("WARN"))
        add(code == 0, f"full-text consistency passes ({warns} warning(s) to read: verify.py consistency {mirror})" if code == 0 else f"full-text consistency: {len(fails)} finding(s), first: {fails[0][:160] if fails else last_line(out_text)}")
    # 7 manual checks and disclosure
    state = load_state(root)
    for name, what in MANUAL.items():
        c = state.get("checks", {}).get(name)
        if not c:
            add(False, f"{name}: not recorded ({what})")
            continue
        ev = root / c["evidence"]
        ok = c.get("confirmed_by") == "user" and ev.exists() and ev.stat().st_size > 0
        add(ok, f"{name}: recorded with evidence {c['evidence']}" if ok else f"{name}: evidence file {c['evidence']} is missing or empty, or the user did not confirm")
    d = state.get("disclosure", {})
    draft = root / ".vp" / "artifacts" / "project" / "ai-disclosure-draft.md"
    add(draft.exists() and d.get("confirmed_by") == "user", "AI disclosure statement drafted and adopted by the user" if draft.exists() and d.get("confirmed_by") == "user" else "AI disclosure: the draft is missing or the user has not confirmed it (ledger.py disclosure, then confirm-disclosure)")
    return out


def cmd_gate(args):
    results = gate_lines(args.root, args.text)
    for ok, message in results:
        print(("PASS " if ok else "FAIL ") + message)
    bad = sum(1 for ok, _ in results if not ok)
    print(f"{'ALL GATES PASS' if not bad else str(bad) + ' gate(s) failed'}: this is the project's own record, not the school's acceptance")
    return 0 if not bad else 1


def cmd_record(args):
    if args.by != "user":
        raise SystemExit("error: record with --by user, after the user has looked at the evidence")
    if args.name not in MANUAL:
        raise SystemExit(f"error: NAME must be one of {sorted(MANUAL)}")
    ev = Path(args.root) / args.evidence
    if not ev.exists() or ev.stat().st_size == 0:
        raise SystemExit(f"error: evidence file {args.evidence} is missing or empty (a report, an output, a signed-off checklist)")
    state = load_state(args.root)
    state.setdefault("checks", {})[args.name] = {"evidence": args.evidence, "note": args.note or "", "confirmed_by": "user", "confirmed_on": str(date.today())}
    save_state(args.root, state)
    print(f"recorded {args.name}")
    return 0


def cmd_disclosure(args):
    if args.by != "user":
        raise SystemExit("error: confirm with --by user, after the user has read and edited the statement")
    draft = Path(args.root) / ".vp" / "artifacts" / "project" / "ai-disclosure-draft.md"
    if not draft.exists():
        raise SystemExit("error: no draft; run ledger.py disclosure --out .vp/artifacts/project/ai-disclosure-draft.md first")
    if re.search(r"待作者确认|待填", draft.read_text(encoding="utf-8")):
        raise SystemExit("error: the draft still has '待作者确认' or '待填' entries; the user reviews each one first")
    state = load_state(args.root)
    state["disclosure"] = {"confirmed_by": "user", "confirmed_on": str(date.today())}
    save_state(args.root, state)
    print("recorded: disclosure adopted by the user")
    return 0


def cmd_status(args):
    state = load_state(args.root)
    for name in MANUAL:
        c = state.get("checks", {}).get(name)
        print(f"{name}: " + (f"{c['evidence']} ({c['confirmed_on']})" if c else "not recorded"))
    d = state.get("disclosure", {})
    print("disclosure: " + (f"adopted {d['confirmed_on']}" if d else "not adopted"))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("gate"); p.add_argument("--text"); p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("record"); p.add_argument("name"); p.add_argument("--evidence", required=True); p.add_argument("--by"); p.add_argument("--note"); p.set_defaults(fn=cmd_record)
    p = sub.add_parser("confirm-disclosure"); p.add_argument("--by"); p.set_defaults(fn=cmd_disclosure)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
