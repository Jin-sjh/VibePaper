#!/usr/bin/env python3
"""Validate and render the template-intake checklist (.vp/rules/intake/checklist.json).

  python checklist.py validate <checklist.json>   check structure and the rules below
  python checklist.py render <checklist.json> [--out checklist.md]
                                                  Markdown for the user to confirm (grouped by layer,
                                                  with process items and confirmation state); --out writes UTF-8

Rules enforced by `validate` (exit 1 when any is broken):
  - every item has id, item, source, clause, method, layer, scope, status;
  - `source` names a source registered in `sources`, `clause` is a non-empty location;
    an item without provenance is only allowed with tag `default_not_school_confirmed`
    and then `source` must be "default";
  - method script => layer L1, and a numeric `threshold` with `unit` and `buffer`
    (default 0.10); a script item without a threshold must be method llm instead;
  - status is one of the allowed words; `pending` is the initial value before any check ran;
  - ids are unique;
  - process_items (admin milestones) need id, item, source, clause and a registered source;
  - the checklist is only `confirmed: true` when `confirmed_by` is "user" and `confirmed_on` is set.
Standard library only.
"""
import json
import sys

METHODS = {"script", "module", "llm", "manual"}
LAYERS = {"L1", "L2", "L3"}
STATUSES = {"pending", "PASS", "FAIL", "NEEDS-LLM", "MODULE", "MANUAL", "SKIP"}
REQUIRED = ("id", "item", "source", "clause", "method", "layer", "scope", "status")
DEFAULT_TAG = "default_not_school_confirmed"
# Higher priority first; used by humans/agents when resolving conflicts, listed here for reference.
SOURCE_PRIORITY = ["school_template", "advisor_requirement", "ministry_rule", "national_standard", "default"]


def validate(data: dict) -> list:
    errors = []
    sources = data.get("sources")
    if not isinstance(sources, list) or not all(isinstance(s, dict) and s.get("id") and s.get("kind") for s in sources):
        errors.append("sources: must be a list of {id, kind, path_or_url, date}")
        sources = []
    source_ids = {s["id"] for s in sources}
    for s in sources:
        if s["kind"] not in SOURCE_PRIORITY:
            errors.append(f"source {s['id']}: kind '{s['kind']}' not in {SOURCE_PRIORITY}")
    items = data.get("items")
    if not isinstance(items, list):
        return errors + ["items: must be a list"]
    seen = set()
    for index, item in enumerate(items):
        label = item.get("id", f"#{index}") if isinstance(item, dict) else f"#{index}"
        if not isinstance(item, dict):
            errors.append(f"{label}: not an object")
            continue
        for field in REQUIRED:
            if not item.get(field):
                errors.append(f"{label}: missing {field}")
        if item.get("id") in seen:
            errors.append(f"{label}: duplicate id")
        seen.add(item.get("id"))
        tags = item.get("tags") or []
        if item.get("method") not in METHODS:
            errors.append(f"{label}: method '{item.get('method')}' not in {sorted(METHODS)}")
        if item.get("layer") not in LAYERS:
            errors.append(f"{label}: layer '{item.get('layer')}' not in {sorted(LAYERS)}")
        if item.get("status") not in STATUSES:
            errors.append(f"{label}: status '{item.get('status')}' not in {sorted(STATUSES)}")
        if DEFAULT_TAG in tags:
            if item.get("source") != "default":
                errors.append(f"{label}: tag {DEFAULT_TAG} requires source 'default'")
        else:
            if item.get("source") not in source_ids:
                errors.append(f"{label}: source '{item.get('source')}' is not a registered source (no provenance, no rule)")
        method = item.get("method")
        if method == "script":
            if item.get("layer") != "L1":
                errors.append(f"{label}: method script must be layer L1")
            threshold = item.get("threshold")
            if not isinstance(threshold, dict) or not isinstance(threshold.get("value"), (int, float)) or not threshold.get("unit"):
                errors.append(f"{label}: method script needs threshold {{value:number, unit}}; without a threshold use method llm")
            elif threshold.get("buffer", 0.10) is None or not (0 <= threshold.get("buffer", 0.10) <= 1):
                errors.append(f"{label}: threshold.buffer must be between 0 and 1")
        elif item.get("layer") == "L1":
            errors.append(f"{label}: layer L1 is only for method script")
    seen_process = set()
    for index, process in enumerate(data.get("process_items") or []):
        label = process.get("id", f"process#{index}") if isinstance(process, dict) else f"process#{index}"
        if not isinstance(process, dict) or not all(process.get(f) for f in ("id", "item", "source", "clause")):
            errors.append(f"{label}: process item needs id, item, source, clause")
            continue
        if process["id"] in seen_process or process["id"] in seen:
            errors.append(f"{label}: duplicate id")
        seen_process.add(process["id"])
        if process["source"] not in source_ids:
            errors.append(f"{label}: source '{process['source']}' is not a registered source (no provenance, no rule)")
    if data.get("confirmed"):
        if data.get("confirmed_by") != "user" or not data.get("confirmed_on"):
            errors.append("confirmed: true requires confirmed_by: user and confirmed_on")
    return errors


def _table(items) -> list:
    lines = ["| ID | 内容 | 条款 | 来源 | 检查方式 | 范围 | 状态 | 备注 |", "|---|---|---|---|---|---|---|---|"]
    for item in items:
        note = []
        threshold = item.get("threshold")
        if threshold:
            note.append(f"阈值 {threshold.get('value')}{threshold.get('unit')} ±{int(round(threshold.get('buffer', 0.10) * 100))}%")
        tags = item.get("tags") or []
        if DEFAULT_TAG in tags:
            note.append("默认值，学校未确认")
        for tag in ("needs_confirmation", "layout_review"):
            if tag in tags:
                note.append(tag)
        lines.append(
            f"| {item.get('id')} | {item.get('item')} | {item.get('clause')} | {item.get('source')} | "
            f"{item.get('method')} | {item.get('scope')} | {item.get('status')} | {'；'.join(note)} |"
        )
    return lines


def render(data: dict) -> str:
    """Markdown for the user to confirm: state first, L1 then L2 then L3, default-valued items marked, then process items."""
    if data.get("confirmed"):
        state = f"已确认（{data.get('confirmed_by')}，{data.get('confirmed_on')}）"
    else:
        state = "未确认"
    out = ["# 规则清单", "", f"确认状态：{state}", "", "来源：" + "；".join(f"{s['id']}={s.get('path_or_url', '')}（{s['kind']}）" for s in data.get("sources", []))]
    items = data.get("items", [])
    defaults = [i for i in items if DEFAULT_TAG in (i.get("tags") or [])]
    if defaults:
        out += ["", f"注意：{len(defaults)} 条是默认值，没有学校确认：" + "、".join(i["id"] for i in defaults)]
    for layer, title in (("L1", "L1 脚本检查"), ("L2", "L2 章节规则"), ("L3", "L3 全局与专题")):
        group = [i for i in items if i.get("layer") == layer]
        if group:
            out += ["", f"## {title}（{len(group)} 条）", ""] + _table(group)
    process = data.get("process_items") or []
    if process:
        out += ["", f"## 流程节点（{len(process)} 条）", "", "| ID | 节点 | 条款 | 来源 | 时间 | 材料 | 状态 |", "|---|---|---|---|---|---|---|"]
        for p in process:
            out.append(f"| {p.get('id')} | {p.get('item')} | {p.get('clause')} | {p.get('source')} | {p.get('when', '')} | {'、'.join(p.get('materials') or [])} | {p.get('status', 'pending')} |")
    return "\n".join(out)


def main(argv) -> int:
    out_path = None
    if "--out" in argv:
        index = argv.index("--out")
        out_path = argv[index + 1] if index + 1 < len(argv) else None
        argv = argv[:index] + argv[index + 2:]
        if out_path is None:
            print(__doc__, file=sys.stderr)
            return 2
    if len(argv) != 2 or argv[0] not in ("validate", "render"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if argv[0] == "render":
        text = render(data)
        if out_path:
            with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text + "\n")
            print(f"wrote {out_path}")
        else:
            print(text)
        return 0
    errors = validate(data)
    for error in errors:
        print(error)
    print(f"{len(errors)} problem(s)." if errors else f"OK: {len(data.get('items', []))} item(s), {len(data.get('sources', []))} source(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
