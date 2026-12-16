#!/usr/bin/env python3
"""Point-by-point response check for a revision task (reviews, advisor, committee comments).

  respond.py matrix NAME                       table of every triaged comment and where its response stands
  respond.py check NAME [--after FILE] [--before FILE]
                                                 check response.md against triage.json, and (with --after / --before)
                                                 against the revised text and the text before revision

Run from the project root, or pass --root. Standard library only.
It reads .vp/tasks/NAME/triage.json (vp-propose) and .vp/tasks/NAME/response.md (template in vp-archive).
--after / --before are plain-text mirrors (docx_inspect.py mirror, or the .tex / .md source).
The check keeps a letter from claiming a change the revised text does not contain. It cannot tell
whether a response is fair or whether a change really answers the comment. That stays with the user.
The ID scheme, point matrix and anchor idea follow shaishavmaisuria/research-paper-lifecycle-skills
write-rebuttal and pedrohcgs/claude-code-my-workflow respond-to-referees (Apache-2.0 / MIT);
the code and the checks are ours. See THIRD_PARTY_NOTICES.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PLACEHOLDER = "待填"
FIELDS = ["意见", "处理", "位置", "改前", "改后", "说明"]
ANCHOR = re.compile(r"第\s*[\d一二三四五六七八九十]+\s*[章节段页]|[\d]+(?:[.\-．][\d]+)+|[图表式]\s*[\d]|附录|摘要|结论|绪论|Sec\.?|Section|Table|Fig|Eq|Appendix|L\d+|line\s*\d+|行", re.I)
NONE_WORDS = {"", "无", "—", "-", "（无）", "(无)", "无。"}


def task_path(root, name, file):
    return Path(root) / ".vp" / "tasks" / name / file


def norm(text):
    return re.sub(r"\s+", "", text)


def load_triage(root, name):
    path = task_path(root, name, "triage.json")
    if not path.exists():
        raise SystemExit(f"error: no triage.json for task '{name}'")
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: triage.json is not valid JSON: {error}")
    return items


def load_response(root, name):
    path = task_path(root, name, "response.md")
    if not path.exists():
        raise SystemExit(f"error: no response.md for task '{name}'")
    return path.read_text(encoding="utf-8")


def sections(text):
    """Split response.md into {heading: body} by '## ' headings."""
    parts = re.split(r"^##\s+(.+?)\s*$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def fields(body):
    """Parse '- 字段：值' lines; a value may continue on following indented or non-bullet lines."""
    out, current = {}, None
    for line in body.splitlines():
        m = re.match(r"^-\s*(意见|处理|位置|改前|改后|说明)\s*[：:]\s*(.*)$", line)
        if m:
            current = m.group(1)
            out[current] = m.group(2).strip()
        elif current and line.strip() and not line.startswith("- "):
            out[current] += "\n" + line.strip()
        elif not line.strip():
            continue
        else:
            current = None
    return out


def quoted(value):
    """The text to look for in a document: the value without quote marks or a leading note."""
    value = value.strip()
    m = re.match(r"^[「“\"'](.+)[」”\"']$", value, re.S)
    return (m.group(1) if m else value).strip()


def evaluate(root, name, after=None, before=None):
    items = load_triage(root, name)
    text = load_response(root, name)
    secs = sections(text)
    after_n = norm(Path(after).read_text(encoding="utf-8")) if after else None
    before_n = norm(Path(before).read_text(encoding="utf-8")) if before else None
    results, rows = [], []

    def check(ok, message):
        results.append((bool(ok), message))

    letter = next((body for head, body in secs.items() if "说明" in head and not re.fullmatch(r"R\d+\.\d+", head)), None)
    check(bool(items), "triage.json has comments")
    for item in items:
        iid, kind = item["id"], item.get("triage")
        body = secs.get(iid)
        status = "未写"
        if body is None:
            check(False, f"{iid}: has no '## {iid}' section")
            rows.append((iid, kind, status, "", ""))
            continue
        f = fields(body)
        problems = []
        for field in FIELDS:
            value = f.get(field, "")
            if field in {"改前", "改后"}:
                continue
            if not value or PLACEHOLDER in value:
                problems.append(f"{field} is empty or still a placeholder")
        if PLACEHOLDER in f.get("改前", "") or PLACEHOLDER in f.get("改后", ""):
            problems.append("改前/改后 still a placeholder")
        if f.get("处理") and f["处理"].strip("（）() ") not in {"接受", "澄清", "反驳"}:
            problems.append(f"处理 must be 接受, 澄清 or 反驳, not '{f['处理']}'")
        elif f.get("处理") and f["处理"].strip("（）() ") != kind:
            problems.append(f"处理 '{f['处理']}' differs from the triage decision '{kind}' (change the triage with the user, not only the letter)")
        after_text, before_text = f.get("改后", "").strip(), f.get("改前", "").strip()
        if kind == "接受":
            if after_text in NONE_WORDS:
                problems.append("接受 needs 改后 (the changed text, copied from the paper)")
            if before_text in NONE_WORDS:
                problems.append("接受 needs 改前 (write 无（新增）only when the text is new)")
        if kind == "反驳":
            if after_text not in NONE_WORDS:
                problems.append("反驳 changes nothing, but 改后 is filled in: this is either an acceptance or a claimed change that was not made")
            if not ANCHOR.search(f.get("说明", "") + f.get("位置", "")):
                problems.append("反驳 must point at a place in the paper (章节、表、图、行) for its grounds")
        if kind == "澄清" and not ANCHOR.search(f.get("位置", "")):
            problems.append("澄清 must name the place where the clarification now stands")
        if after_n is not None and after_text not in NONE_WORDS and PLACEHOLDER not in after_text:
            probe = norm(quoted(after_text))
            if probe and probe not in after_n:
                problems.append("改后 text was not found in the revised text (--after): the change is claimed but not present")
        if before_n is not None and before_text not in NONE_WORDS and PLACEHOLDER not in before_text and not before_text.startswith("无"):
            probe = norm(quoted(before_text))
            if probe and probe not in before_n:
                problems.append("改前 text was not found in the text before revision (--before): copy it from the paper")
        if problems:
            check(False, f"{iid}: " + "; ".join(problems))
            status = "有问题"
        else:
            check(True, f"{iid}: {kind} response is complete")
            status = "完整"
        rows.append((iid, kind, status, f.get("位置", ""), f.get("说明", "")[:40].replace("\n", " ")))
    extra = [h for h in secs if re.fullmatch(r"R\d+\.\d+", h) and h not in {i["id"] for i in items}]
    check(not extra, "every response section matches a triaged comment" if not extra else f"sections with no triaged comment: {extra}")
    if letter is None or not letter.strip() or PLACEHOLDER in letter or letter.strip().startswith("用不超过"):
        check(False, "the note to the advisor or committee (## 给导师或委员会的说明) is written")
    else:
        check(True, "the note to the advisor or committee is written")
        declined = [i["id"] for i in items if i.get("triage") == "反驳"]
        missing = [i for i in declined if i not in letter]
        check(not missing, "every declined comment is named in the note" if not missing else f"declined comments not named in the note: {missing}")
    return results, rows


def cmd_check(args):
    results, _ = evaluate(args.root, args.name, args.after, args.before)
    for ok, message in results:
        print(("PASS " if ok else "FAIL ") + message)
    if not (args.after and args.before):
        missing = [flag for flag, v in (("--after", args.after), ("--before", args.before)) if not v]
        print(f"NOTE {' and '.join(missing)} not given: the claimed locations and quotes were not compared with the paper text")
    return 0 if all(ok for ok, _ in results) else 1


def cmd_matrix(args):
    _, rows = evaluate(args.root, args.name)
    print("| 编号 | 处理 | 响应状态 | 位置 | 说明（前 40 字） |")
    print("|---|---|---|---|---|")
    for iid, kind, status, where, note in rows:
        print(f"| {iid} | {kind} | {status} | {where.replace('|', '/')} | {note.replace('|', '/')} |")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("matrix")
    p.add_argument("name")
    p.set_defaults(fn=cmd_matrix)
    p = sub.add_parser("check")
    p.add_argument("name")
    p.add_argument("--after")
    p.add_argument("--before")
    p.set_defaults(fn=cmd_check)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
