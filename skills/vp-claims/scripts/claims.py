#!/usr/bin/env python3
"""Validate and render the claim/evidence record at .vp/state/claims.json.

  claims.py validate [FILE]       structure and rule check; exit 1 on any problem
  claims.py gate ID [FILE]        the five promotion checks for one claim, one line each
  claims.py design [FILE]         design-stage check: every live claim has planned evidence with a criterion
  claims.py summary [FILE]        counts by status and strength, plus claims that need attention
  claims.py render [FILE] [--out PATH]   write claims.md from the JSON

FILE defaults to .vp/state/claims.json. Standard library only. The record model
(question card, evidence record, claim candidate, trust levels, promotion gate) follows
claude-scholar's research-contract.md (MIT, see THIRD_PARTY_NOTICES.md); the checks are ours.
"""
import json
import re
import sys
from pathlib import Path

DEFAULT = Path(".vp/state/claims.json")
STRENGTH = ["speculative", "observed", "supported", "strong"]
SOURCE_TYPES = {"full paper", "preprint", "dataset", "experiment artifact", "project note", "abstract-only", "webpage placeholder"}
STRONG_SOURCES = {"full paper", "preprint", "dataset", "experiment artifact"}
# Highest strength each source type may carry.
CAP = {"full paper": "strong", "preprint": "strong", "dataset": "strong", "experiment artifact": "strong",
       "project note": "observed", "abstract-only": "speculative", "webpage placeholder": "speculative"}
STATUS = {"hypothesis", "candidate", "formal", "discarded"}
DECISION = {"keep", "weaken", "revise", "discard"}
SUPPORT = {"有证据", "证据不足", "无证据", "证据与论断不一致"}
QTYPE = {"exploratory", "confirmatory", "applied"}
QDECISION = {"explore", "read more", "run experiment", "stop"}
EVIDENCE_ID = re.compile(r"^ER-\d{8}-[a-z0-9]+(-[a-z0-9]+)*-\d{2}$")
LIVE = {"candidate", "formal"}


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"error: {path} not found")
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {path} is not valid JSON: {error}")


def where(value):
    """where_in_paper may be one string or a list of places."""
    if isinstance(value, str):
        return value.strip()
    return "、".join(str(v) for v in (value or []))


def rank(value):
    return STRENGTH.index(value) if value in STRENGTH else -1


def gate(claim, evidence_by_id):
    """The five promotion checks. Returns [(number, passed, reason)]."""
    ev = [evidence_by_id[e] for e in claim.get("evidence", []) if e in evidence_by_id]
    s = claim.get("strength")
    results = [(1, bool(ev), "has at least one evidence record" if ev else "no evidence record")]
    if not ev:
        results.append((2, False, "no evidence, so no source type to judge"))
    elif rank(s) <= rank("observed"):
        results.append((2, True, "strength observed or lower needs no strong source"))
    else:
        ok = any(e["source_type"] in STRONG_SOURCES for e in ev)
        results.append((2, ok, "a full paper, preprint, dataset or experiment artifact backs it" if ok else f"strength {s} but every source is weak (abstract-only, placeholder or project note)"))
    top = max((rank(e.get("strength")) for e in ev), default=-1)
    strong_enough = rank(s) <= top and (s != "strong" or len(ev) >= 2)
    history = claim.get("history", [])
    silent = any(rank(h.get("to")) > rank(h.get("from")) and not h.get("evidence") for h in history)
    if history and history[-1].get("to") != s:
        silent = True
    reason3 = "strength is backed by its evidence and every upgrade names evidence"
    if not strong_enough:
        reason3 = f"claim strength {s} is above what its evidence carries" + (" (strong needs two or more records)" if s == "strong" else "")
    elif silent:
        reason3 = "an upgrade in history names no evidence, or history does not end at the current strength"
    results.append((3, strong_enough and not silent and bool(ev), reason3))
    both = bool(str(claim.get("allowed_wording", "")).strip()) and bool(str(claim.get("forbidden_wording", "")).strip())
    results.append((4, both, "allowed and forbidden wording both recorded" if both else "allowed_wording or forbidden_wording is empty"))
    contra = [e["id"] for e in evidence_by_id.values() if claim["id"] in e.get("contradicts", [])]
    ok5 = (not contra) or bool(str(claim.get("uncertainty", "")).strip())
    results.append((5, ok5, "no contradicting evidence recorded" if not contra else (f"contradicting evidence {contra} is kept in uncertainty" if ok5 else f"contradicting evidence {contra} exists but uncertainty is empty")))
    return results


def validate(data):
    problems = []
    ids = set()

    def unique(kind, item):
        key = item.get("id")
        if not key:
            problems.append(f"{kind} without id")
        elif key in ids:
            problems.append(f"duplicate id {key}")
        ids.add(key)
        return key

    questions = data.get("questions", [])
    evidence = data.get("evidence", [])
    claims = data.get("claims", [])
    for qn in questions:
        key = unique("question", qn)
        if qn.get("type") not in QTYPE:
            problems.append(f"{key}: type must be one of {sorted(QTYPE)}")
        if qn.get("decision") not in QDECISION:
            problems.append(f"{key}: decision must be one of {sorted(QDECISION)}")
        if not str(qn.get("question", "")).strip():
            problems.append(f"{key}: empty question")
    ev_by_id = {}
    for e in evidence:
        key = unique("evidence", e)
        ev_by_id[key] = e
        if key and not EVIDENCE_ID.match(key):
            problems.append(f"{key}: evidence id must look like ER-YYYYMMDD-slug-NN")
        if e.get("source_type") not in SOURCE_TYPES:
            problems.append(f"{key}: source_type must be one of {sorted(SOURCE_TYPES)}")
        elif e.get("strength") not in STRENGTH:
            problems.append(f"{key}: strength must be one of {STRENGTH}")
        elif rank(e["strength"]) > rank(CAP[e["source_type"]]):
            problems.append(f"{key}: a {e['source_type']} can carry at most {CAP[e['source_type']]}, not {e['strength']}")
        if not str(e.get("source", "")).strip():
            problems.append(f"{key}: no source (a record without a source is not written)")
    claim_ids = set()
    question_ids = {q.get("id") for q in questions}
    for c in claims:
        key = unique("claim", c)
        claim_ids.add(key)
        status = c.get("status")
        if status not in STATUS:
            problems.append(f"{key}: status must be one of {sorted(STATUS)}")
        if c.get("strength") not in STRENGTH:
            problems.append(f"{key}: strength must be one of {STRENGTH}")
        if not str(c.get("text", "")).strip():
            problems.append(f"{key}: empty claim text")
        if c.get("decision") is not None and c["decision"] not in DECISION:
            problems.append(f"{key}: decision must be one of {sorted(DECISION)}")
        if c.get("support_status") is not None and c["support_status"] not in SUPPORT:
            problems.append(f"{key}: support_status must be one of {sorted(SUPPORT)}")
        for ref in c.get("evidence", []):
            if ref not in ev_by_id:
                problems.append(f"{key}: evidence {ref} does not exist")
        if c.get("question") and c["question"] not in question_ids:
            problems.append(f"{key}: question {c['question']} does not exist")
        if status in LIVE:
            for number, passed, reason in gate(c, ev_by_id):
                if not passed:
                    problems.append(f"{key}: gate {number} fails ({reason})")
        if status == "formal" and not (c.get("confirmed_by") == "user" and c.get("confirmed_on")):
            problems.append(f"{key}: a formal claim needs confirmed_by: user and confirmed_on")
    for e in evidence:
        for field in ("supports", "contradicts"):
            for ref in e.get(field, []):
                if ref not in claim_ids:
                    problems.append(f"{e.get('id')}: {field} names {ref}, which is not a claim")
    return problems


def design_check(data):
    problems = []
    for c in data.get("claims", []):
        if c.get("status") not in LIVE:
            continue
        planned = c.get("planned_evidence", [])
        if not planned:
            problems.append(f"{c['id']}: no planned evidence")
        for i, p in enumerate(planned, 1):
            for field in ("type", "criterion", "section"):
                if not str(p.get(field, "")).strip():
                    problems.append(f"{c['id']}: planned evidence {i} has no {field}")
            if p.get("available") not in (True, False):
                problems.append(f"{c['id']}: planned evidence {i} must say available: true or false")
    return problems


def summary(data):
    claims = data.get("claims", [])
    ev_by_id = {e["id"]: e for e in data.get("evidence", [])}
    by_status, by_strength = {}, {}
    for c in claims:
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1
        by_strength[c["strength"]] = by_strength.get(c["strength"], 0) + 1
    attention = []
    for c in claims:
        if c["status"] in LIVE:
            failed = [n for n, ok, _ in gate(c, ev_by_id) if not ok]
            if failed:
                attention.append({"id": c["id"], "failed_gates": failed})
            gaps = [p.get("type") for p in c.get("planned_evidence", []) if p.get("available") is False]
            if gaps:
                attention.append({"id": c["id"], "planned_evidence_not_available": gaps})
    return {"claims": len(claims), "by_status": by_status, "by_strength": by_strength, "needs_attention": attention}


def cell(value):
    return str(value).replace("\n", " ").replace("|", "/")


def render(data):
    out = ["# 论断与证据", "", "由 `claims.py render` 从 `.vp/state/claims.json` 生成，不要手改；改 JSON 后重新生成。", ""]
    if data.get("questions"):
        out += ["## 研究问题", ""]
        for qn in data["questions"]:
            out += [f"### {qn['id']}　{qn['question']}", "", f"- 类型：{qn['type']}　决定：{qn['decision']}",
                    f"- 假设：{qn.get('hypothesis', '')}", f"- 为什么重要：{qn.get('why', '')}",
                    f"- 已有证据：{qn.get('current_evidence', '')}", f"- 缺的证据：{qn.get('missing_evidence', '')}",
                    f"- 什么会支持它：{qn.get('supports', '')}", f"- 什么会推翻它：{qn.get('falsifies', '')}",
                    f"- 最小的下一步：{qn.get('next_action', '')}", ""]
    out += ["## 论断", "", "| ID | 论断 | 状态 | 强度 | 证据 | 允许措辞 | 禁用措辞 | 落点 |", "|---|---|---|---|---|---|---|---|"]
    for c in data.get("claims", []):
        status = c["status"] + ("（已确认）" if c.get("confirmed_by") == "user" else "")
        row = [c["id"], c["text"], status, c["strength"], "、".join(c.get("evidence", [])) or "无",
               c.get("allowed_wording") or "—", c.get("forbidden_wording") or "—", where(c.get("where_in_paper")) or "—"]
        out.append("| " + " | ".join(cell(v) for v in row) + " |")
    out += ["", "## 证据记录", "", "| ID | 来源 | 来源类型 | 强度 | 支持 | 反对 | 局限 |", "|---|---|---|---|---|---|---|"]
    for e in data.get("evidence", []):
        row = [e["id"], e["source"], e["source_type"], e["strength"], "、".join(e.get("supports", [])) or "—",
               "、".join(e.get("contradicts", [])) or "—", e.get("limitation") or "—"]
        out.append("| " + " | ".join(cell(v) for v in row) + " |")
    out.append("")
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] not in {"validate", "gate", "design", "summary", "render"}:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, rest = argv[0], argv[1:]
    out_path = None
    if "--out" in rest:
        i = rest.index("--out")
        out_path = rest[i + 1]
        rest = rest[:i] + rest[i + 2:]
    claim_id = rest.pop(0) if cmd == "gate" and rest else None
    data = load(rest[0] if rest else DEFAULT)
    if cmd == "validate":
        problems = validate(data)
        print("\n".join(problems) if problems else "OK")
        return 1 if problems else 0
    if cmd == "design":
        problems = design_check(data)
        print("\n".join(problems) if problems else "OK: every live claim has planned evidence with type, criterion and section.")
        return 1 if problems else 0
    if cmd == "summary":
        print(json.dumps(summary(data), ensure_ascii=False, indent=2))
        return 0
    if cmd == "gate":
        claim = next((c for c in data.get("claims", []) if c["id"] == claim_id), None)
        if claim is None:
            print(f"error: no claim {claim_id}", file=sys.stderr)
            return 2
        results = gate(claim, {e["id"]: e for e in data.get("evidence", [])})
        for number, passed, reason in results:
            print(f"gate {number}  {'PASS' if passed else 'FAIL'}  {reason}")
        return 0 if all(p for _, p, _ in results) else 1
    text = render(data)
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(text, encoding="utf-8")
        print(f"wrote {out_path}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
