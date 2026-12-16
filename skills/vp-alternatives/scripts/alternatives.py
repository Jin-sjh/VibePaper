#!/usr/bin/env python3
"""Forks and trade-offs: .vp/state/forks.json, decisions in .vp/artifacts/project/decisions.md

  alternatives.py open --id F1 --question Q --why WHY --scope paragraph|section|chapter --target "第3章 3.2"
                       --options "A=idea; B=idea[; C=idea]" [--task NAME]
  alternatives.py criteria F1 --set "evidence strength; fit with contributions; length; reader; advisor; cost"
                                       criteria are fixed BEFORE any variant is written
  alternatives.py variant F1 --label A --commitments "what this version promises; ..." (--file variants/F1-A.docx | --branch NAME)
  alternatives.py compare F1 COMPARE.md   check the comparison file; on pass it is recorded
  alternatives.py decide F1 --choice A|none --reason TEXT --by user
  alternatives.py merged F1 --evidence TEXT --by user      the chosen version is back in the main draft
  alternatives.py regress F1 --evidence FILE --by user     the whole-text consistency run after the merge
  alternatives.py archive F1              write the decision record, move the unchosen variants aside
  alternatives.py list [--open] | gate

--root is the project root. Standard library only. At most 3 variants per fork, scope limited to a
paragraph, a section or a chapter. The script holds the order (criteria before variants, comparison
before decision, decision before merge, regression before archive) and the record. It cannot judge
which version is better or whether the comparison is honest; the choice is the user's.
COMPARE.md format:
  ## <criterion text, as in criteria>
  - A: evidence for version A
  - B: evidence for version B
  ## 判断不了
  what the Agent cannot judge (and who could)
  ## 推荐
  推荐：A
  理由：...
"""
import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SCOPES = {"paragraph", "section", "chapter"}
MAX_VARIANTS = 3
MIN_CRITERIA = 3


def state_file(root):
    return Path(root) / ".vp" / "state" / "forks.json"


def load(root):
    p = state_file(root)
    if not p.exists():
        return {"forks": []}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {p} is not valid JSON: {error}")


def save(root, data):
    p = state_file(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def split_list(text):
    return [x.strip() for x in re.split(r"[;；]", text or "") if x.strip()]


def find(data, fid):
    f = next((f for f in data["forks"] if f["id"] == fid), None)
    if f is None:
        raise SystemExit(f"error: no fork {fid}")
    return f


def need_user(by):
    if by != "user":
        raise SystemExit("error: record with --by user, after the user has said so")


def stage(f):
    if f.get("archived"):
        return "archived"
    if f.get("regression"):
        return "regressed"
    if f.get("merged"):
        return "merged"
    if f.get("decision"):
        return "decided"
    if f.get("compare"):
        return "compared"
    if f.get("variants"):
        return "variants"
    if f.get("criteria"):
        return "criteria"
    return "opened"


def check_compare(text, fork):
    """Return (problems, recommended_label)."""
    problems = []
    labels = [v["label"] for v in fork["variants"]]
    sections = re.split(r"^##\s+(.+?)\s*$", text, flags=re.M)
    body = {sections[i].strip(): sections[i + 1] for i in range(1, len(sections) - 1, 2)}
    for crit in fork["criteria"]:
        key = next((k for k in body if k == crit), None)
        if key is None:
            problems.append(f"criterion '{crit}' has no '## {crit}' section")
            continue
        for lab in labels:
            m = re.search(rf"^\s*[-*]\s*{re.escape(lab)}\s*[:：]\s*(.*)$", body[key], re.M)
            if not m or len(m.group(1).strip()) < 6:
                problems.append(f"criterion '{crit}': version {lab} has no evidence line ('- {lab}: ...')")
    unjudged = body.get("判断不了", "").strip()
    if not unjudged:
        problems.append("section '## 判断不了' is missing or empty: say what the Agent cannot judge, even if it is only 'who could'")
    elif re.fullmatch(r"[无没有。.\s]*", unjudged):
        problems.append("'## 判断不了' says nothing: a comparison of real alternatives always leaves something for the author or the advisor to judge")
    rec = body.get("推荐", "")
    pick = re.search(r"推荐\s*[:：]\s*([A-Za-z0-9_-]+)", rec)
    why = re.search(r"理由\s*[:：]\s*(\S.*)", rec)
    chosen = pick.group(1) if pick else None
    if not pick:
        problems.append("section '## 推荐' needs a line '推荐：<label>'")
    elif chosen not in labels:
        problems.append(f"recommended '{chosen}' is not one of the variants {labels}")
    if not why or len(why.group(1).strip()) < 8:
        problems.append("section '## 推荐' needs a line '理由：...' with a real reason")
    if re.search(r"待填|TODO|待补|XXX", text):
        problems.append("placeholder text left in the comparison")
    return problems, chosen


def decision_entry(f):
    d = f["decision"]
    lines = [f"## {f['id']} {f['question']}", "",
             f"- 日期：{d['date']}　范围：{f['scope']}（{f['target']}）" + (f"　任务：{f['task']}" if f.get("task") else ""),
             f"- 为什么要决定：{f['why']}",
             "- 候选：" + "；".join(f"{o['label']}={o['idea']}" for o in f["options"]),
             "- 判据：" + "；".join(f["criteria"])]
    for v in f["variants"]:
        where = v.get("file") or ("分支 " + v.get("branch", ""))
        lines.append(f"- 版本 {v['label']}（{where}）承诺：" + "；".join(v["commitments"]))
    lines += [f"- 比较文件：{f['compare']['file']}（Agent 推荐 {f['compare']['recommended']}）",
              f"- 结果：{d['choice'] if d['choice'] != 'none' else '都不采用，保持原稿'}（用户于 {d['date']} 确认）",
              f"- 理由：{d['reason']}", f"- 合并：{f.get('merged', {}).get('evidence', '无需合并')}",
              f"- 回归：{f['regression']['evidence']}", ""]
    return "\n".join(lines)


def cmd_open(a, data):
    if any(f["id"] == a.id for f in data["forks"]):
        raise SystemExit(f"error: fork {a.id} already exists")
    if a.scope not in SCOPES:
        raise SystemExit(f"error: --scope must be one of {sorted(SCOPES)}: whole-thesis forks are split into chapter-sized ones")
    options = []
    for item in split_list(a.options):
        m = re.fullmatch(r"([A-Za-z0-9_-]+)\s*=\s*(.+)", item)
        if not m:
            raise SystemExit(f"error: option '{item}' must be 'LABEL=idea'")
        options.append({"label": m.group(1), "idea": m.group(2).strip()})
    if not 2 <= len(options) <= MAX_VARIANTS or len({o["label"] for o in options}) != len(options):
        raise SystemExit(f"error: give 2 to {MAX_VARIANTS} options with different labels")
    if not (a.question.strip() and a.why.strip() and a.target.strip()):
        raise SystemExit("error: --question, --why and --target are required")
    data["forks"].append({"id": a.id, "question": a.question.strip(), "why": a.why.strip(), "scope": a.scope, "target": a.target.strip(),
                          "options": options, "task": a.task or "", "criteria": [], "variants": [], "opened": str(date.today())})
    print(f"opened {a.id} with {len(options)} options; next: criteria (before writing any version)")


def cmd_criteria(a, data):
    f = find(data, a.id)
    if f["variants"]:
        raise SystemExit("error: criteria are fixed before the first version is written and cannot change afterwards (open a new fork if the question changed)")
    items = split_list(a.set)
    if len(items) < MIN_CRITERIA or len(set(items)) != len(items):
        raise SystemExit(f"error: at least {MIN_CRITERIA} different criteria (evidence strength, fit with the contributions, length and readability, the reader's view, the advisor's preference, cost of change)")
    f["criteria"] = items
    print(f"{a.id}: {len(items)} criteria fixed")


def cmd_variant(a, data, root):
    f = find(data, a.id)
    if not f["criteria"]:
        raise SystemExit("error: fix the criteria first (criteria F --set ...): the standard comes before the versions")
    if f.get("compare"):
        raise SystemExit("error: the comparison is already recorded; a new version means a new comparison (open a new fork)")
    labels = [o["label"] for o in f["options"]]
    if a.label not in labels:
        raise SystemExit(f"error: --label must be one of the options {labels}")
    if any(v["label"] == a.label for v in f["variants"]):
        raise SystemExit(f"error: version {a.label} is already recorded")
    if bool(a.file) == bool(a.branch):
        raise SystemExit("error: give exactly one of --file (Word: a copy under variants/) or --branch (LaTeX: a git branch)")
    commitments = split_list(a.commitments)
    if not commitments:
        raise SystemExit("error: --commitments: what does this version promise the reader (a claim, a number, an order)?")
    entry = {"label": a.label, "commitments": commitments, "status": "待取舍"}
    if a.file:
        p = Path(root) / a.file
        if "variants" not in Path(a.file).parts:
            raise SystemExit("error: a Word variant lives in a 'variants/' folder, never in the main draft's place")
        if not p.exists() or p.stat().st_size == 0:
            raise SystemExit(f"error: {a.file} does not exist or is empty")
        entry["file"] = a.file.replace("\\", "/")
    else:
        if not re.fullmatch(r"[\w./-]+", a.branch):
            raise SystemExit("error: --branch is not a plain branch name")
        entry["branch"] = a.branch
    f["variants"].append(entry)
    print(f"{a.id}: version {a.label} recorded, marked 待取舍 ({len(f['variants'])} of {len(f['options'])})")


def cmd_compare(a, data, root):
    f = find(data, a.id)
    if len(f["variants"]) != len(f["options"]):
        raise SystemExit(f"error: {len(f['variants'])} of {len(f['options'])} versions are written; compare all of them, under the same criteria")
    path = Path(a.file)
    if not path.is_absolute():
        path = Path(root) / path
    problems, rec = check_compare(path.read_text(encoding="utf-8"), f)
    for p in problems:
        print("FAIL " + p)
    if problems:
        return 1
    f["compare"] = {"file": str(Path(a.file)).replace("\\", "/"), "recommended": rec}
    print(f"PASS comparison recorded; the Agent recommends {rec}, the user decides")
    return 0


def cmd_decide(a, data):
    need_user(a.by)
    f = find(data, a.id)
    if not f.get("compare"):
        raise SystemExit("error: no recorded comparison: compare first, then the user decides")
    labels = [v["label"] for v in f["variants"]]
    if a.choice != "none" and a.choice not in labels:
        raise SystemExit(f"error: --choice must be one of {labels} or 'none'")
    if len(a.reason.strip()) < 8:
        raise SystemExit("error: --reason: the user's reason, in a sentence")
    f["decision"] = {"choice": a.choice, "reason": a.reason.strip(), "by": "user", "date": str(date.today())}
    print(f"{a.id}: decided {a.choice}" + ("" if a.choice == "none" else "; next: merge it into the main draft, then merged, regress"))


def cmd_merged(a, data):
    need_user(a.by)
    f = find(data, a.id)
    if not f.get("decision"):
        raise SystemExit("error: nothing decided yet")
    if f["decision"]["choice"] == "none":
        raise SystemExit("error: 'none' was chosen: nothing to merge; go to regress")
    if not a.evidence.strip():
        raise SystemExit("error: --evidence: where the merged text is (backup path, commit, the location in the draft)")
    f["merged"] = {"evidence": a.evidence.strip(), "by": "user", "date": str(date.today())}
    print(f"{a.id}: merge recorded")


def cmd_regress(a, data, root):
    need_user(a.by)
    f = find(data, a.id)
    if not f.get("decision"):
        raise SystemExit("error: nothing decided yet")
    if f["decision"]["choice"] != "none" and not f.get("merged"):
        raise SystemExit("error: merge the chosen version into the main draft first (merged)")
    ev = Path(root) / a.evidence
    if not ev.exists() or ev.stat().st_size == 0:
        raise SystemExit(f"error: evidence file {a.evidence} is missing or empty (the consistency sweep output, a diff check, a signed list)")
    f["regression"] = {"evidence": a.evidence.replace("\\", "/"), "by": "user", "date": str(date.today())}
    print(f"{a.id}: regression recorded")


def cmd_archive(a, data, root):
    f = find(data, a.id)
    if f.get("archived"):
        raise SystemExit(f"error: {a.id} is already archived")
    if not f.get("regression"):
        raise SystemExit("error: archive needs the decision, the merge (unless 'none') and the regression record")
    chosen = f["decision"]["choice"]
    moved = []
    for v in f["variants"]:
        if v["label"] == chosen or "file" not in v:
            continue
        src = Path(root) / v["file"]
        if src.exists():
            dest = src.parent / "archive" / f["id"] / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))
            v["file"] = str(dest.relative_to(root)).replace("\\", "/")
            moved.append(v["file"])
        v["status"] = "归档"
    for v in f["variants"]:
        if v["label"] == chosen:
            v["status"] = "采用"
    log = Path(root) / ".vp" / "artifacts" / "project" / "decisions.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    head = "" if log.exists() and log.stat().st_size else "# 决策记录（分叉与取舍）\n\n由 `alternatives.py archive` 追加；每条：问题、候选、判据、结果、理由。\n\n"
    with log.open("a", encoding="utf-8") as fh:
        fh.write(head + decision_entry(f) + "\n")
    f["archived"] = str(date.today())
    print(f"{a.id}: archived; decision written to {log.relative_to(root)}; moved {len(moved)} unchosen variant file(s)")
    for m in moved:
        print("  " + m)
    print("NOTE unchosen LaTeX branches are not deleted by this script: keep or delete them yourself, after the decision is safe in decisions.md")


def cmd_list(a, data):
    for f in data["forks"]:
        if a.open and f.get("archived"):
            continue
        print(f"{f['id']}  {stage(f)}  {f['scope']}  {f['target']}  {f['question']}")


def gate(data):
    forks = data["forks"]
    if not forks:
        return [(True, "no fork opened: nothing was left undecided")]
    out = []
    for f in forks:
        s = stage(f)
        out.append((s == "archived", f"{f['id']} {f['question']}: " + ("decided, merged, regressed and archived" if s == "archived" else f"stopped at '{s}'")))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("open")
    for k in ("id", "question", "why", "scope", "target", "options"):
        s.add_argument("--" + k, required=True)
    s.add_argument("--task")
    s = sub.add_parser("criteria"); s.add_argument("id"); s.add_argument("--set", required=True)
    s = sub.add_parser("variant"); s.add_argument("id"); s.add_argument("--label", required=True); s.add_argument("--commitments", default=""); s.add_argument("--file"); s.add_argument("--branch")
    s = sub.add_parser("compare"); s.add_argument("id"); s.add_argument("file")
    s = sub.add_parser("decide"); s.add_argument("id"); s.add_argument("--choice", required=True); s.add_argument("--reason", default=""); s.add_argument("--by")
    s = sub.add_parser("merged"); s.add_argument("id"); s.add_argument("--evidence", default=""); s.add_argument("--by")
    s = sub.add_parser("regress"); s.add_argument("id"); s.add_argument("--evidence", required=True); s.add_argument("--by")
    s = sub.add_parser("archive"); s.add_argument("id")
    s = sub.add_parser("list"); s.add_argument("--open", action="store_true")
    sub.add_parser("gate")
    a = parser.parse_args(argv)
    data = load(a.root)
    code = 0
    if a.cmd == "open":
        cmd_open(a, data)
    elif a.cmd == "criteria":
        cmd_criteria(a, data)
    elif a.cmd == "variant":
        cmd_variant(a, data, a.root)
    elif a.cmd == "compare":
        code = cmd_compare(a, data, a.root)
    elif a.cmd == "decide":
        cmd_decide(a, data)
    elif a.cmd == "merged":
        cmd_merged(a, data)
    elif a.cmd == "regress":
        cmd_regress(a, data, a.root)
    elif a.cmd == "archive":
        cmd_archive(a, data, a.root)
    elif a.cmd == "list":
        cmd_list(a, data)
        return 0
    else:
        results = gate(data)
        for ok, message in results:
            print(("PASS " if ok else "FAIL ") + message)
        return 0 if all(ok for ok, _ in results) else 1
    save(a.root, data)
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
