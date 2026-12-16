#!/usr/bin/env python3
"""Defense material checks: speaking time, question bank, slide sources.

  defense.py timing SCRIPT.md --minutes N [--zh-per-min 240] [--en-per-min 130]
        speaking time per slide and in total against the slot. Slides start with a '## ' heading.
  defense.py qa-check QA.json [--claims .vp/state/claims.json]
        the prepared question bank: every question has a one-sentence headline answer, a place in the thesis,
        and rests only on formal claims
  defense.py deck-check DECK.json --text THESIS.txt
        every figure or table a slide shows exists as a caption in the thesis, and slides do not run backwards through the chapters

QA.json:   [{"question": "...", "kind": "weakness|method|novelty|limitation|other", "headline": "one sentence",
             "where": "第3章 3.2 节", "claims": ["C2"], "rehearsed": true}]
DECK.json: [{"n": 1, "title": "...", "source": "图 3-2" | "表 4-1" | "第3章" | ""}]
Standard library only. The scripts check the preparation, not the answers: they cannot judge whether an answer
is honest or good. Q&A drilling is for the user to do, with the Agent asking and coaching one question at a time.
The persona, one-at-a-time drill and answer-first idea come from shaishavmaisuria/research-paper-lifecycle-skills
rehearse-qa (Apache-2.0); the checks are ours. See THIRD_PARTY_NOTICES.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HEDGE_START = re.compile(r"^\s*(这个问题|嗯|呃|其实|怎么说呢|that'?s a (good|great)|well|so,|um)", re.I)
KINDS = {"weakness", "method", "novelty", "limitation", "other"}


def speaking_minutes(text, zh_per_min, en_per_min):
    text = re.sub(r"\[[^\]]*\]|【[^】]*】|（备注[^）]*）", "", text)  # stage directions and notes are not spoken
    zh = len(re.findall(r"[一-鿿]", text))
    en = len(re.findall(r"[A-Za-z0-9]+(?:[.'\-][A-Za-z0-9]+)*", text))
    return zh / zh_per_min + en / en_per_min, zh, en


def timing(path, minutes, zh_per_min, en_per_min):
    text = Path(path).read_text(encoding="utf-8")
    parts = re.split(r"^##\s+(.+?)\s*$", text, flags=re.M)
    slides = [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
    out = []
    if not slides:
        return [("FAIL", "no '## ' slide headings found in the script")], 0
    total = 0.0
    rows = []
    for title, body in slides:
        m, zh, en = speaking_minutes(body, zh_per_min, en_per_min)
        total += m
        rows.append((title, m))
        if m == 0:
            out.append(("FAIL", f"slide '{title}' has no spoken script (notes and stage directions do not count)"))
    for title, m in rows:
        out.append(("INFO", f"{m:5.1f} min  {title}"))
        if total and m / total > 0.25 and len(rows) > 3:
            out.append(("WARN", f"slide '{title}' takes {m / total:.0%} of the talk"))
    ratio = total / minutes
    out.append(("INFO", f"total {total:.1f} min of {minutes} min ({ratio:.0%}); {len(slides)} slides, {len(slides) / minutes:.1f} slides per minute"))
    if ratio > 1.0:
        out.append(("FAIL", f"over the slot by {total - minutes:.1f} min: cut script, not speed"))
    elif ratio < 0.8:
        out.append(("WARN", f"under 80% of the slot; fine if the committee asked for a short talk, otherwise there is room for the part you were afraid to cut"))
    else:
        out.append(("PASS", "within the slot (leave a little slack: the real talk runs a bit slower than reading aloud)"))
    return out, total


def qa_check(path, claims_path):
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    if not isinstance(items, list) or not items:
        return [("FAIL", "QA.json has no questions")]
    claims = {}
    if claims_path and Path(claims_path).exists():
        claims = {c.get("id"): c for c in json.loads(Path(claims_path).read_text(encoding="utf-8")).get("claims", [])}
    elif claims_path:
        out.append(("WARN", f"{claims_path} not found: claim references were not checked"))
    for n, q in enumerate(items, 1):
        label = f"Q{n} {str(q.get('question', ''))[:24]}"
        problems = []
        if not str(q.get("question", "")).strip():
            problems.append("no question")
        if q.get("kind") not in KINDS:
            problems.append(f"kind must be one of {sorted(KINDS)}")
        head = str(q.get("headline", "")).strip()
        if not head:
            problems.append("no headline answer (one sentence that answers the question)")
        elif HEDGE_START.search(head):
            problems.append("headline opens with a filler: start with the answer")
        elif len(head) > 90:
            problems.append("headline is longer than one sentence of an answer (over 90 characters)")
        if not str(q.get("where", "")).strip():
            problems.append("no place in the thesis that supports the answer")
        for cid in q.get("claims", []):
            c = claims.get(cid)
            if claims_path and Path(claims_path).exists():
                if c is None:
                    problems.append(f"claim {cid} is not in claims.json")
                elif c.get("status") != "formal":
                    problems.append(f"claim {cid} is {c.get('status')}: the answer must not lean on a claim that is not formal")
        out.append(("FAIL" if problems else "PASS", f"{label}: " + ("; ".join(problems) if problems else "ready")))
    if sum(1 for q in items if q.get("kind") in {"weakness", "limitation"}) < 3:
        out.append(("WARN", "fewer than 3 weakness or limitation questions: the ones people hope not to be asked are the ones to prepare"))
    notr = [n for n, q in enumerate(items, 1) if not q.get("rehearsed")]
    if notr:
        out.append(("WARN", f"not yet rehearsed out loud: Q{', Q'.join(map(str, notr))}"))
    return out


def deck_check(path, thesis_text):
    slides = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    flat = re.sub(r"[ \t　]+", " ", thesis_text)
    last_chapter = 0
    for s in slides:
        src = str(s.get("source", "")).strip()
        label = f"slide {s.get('n')}"
        if not src:
            continue
        m = re.match(r"^([图表]|Figure|Fig\.?|Table)\s*([\d]+(?:[-.][\d]+)?)", src)
        if m:
            kind, num = m.group(1), m.group(2)
            kind_pat = {"图": "图", "表": "表"}.get(kind, r"(?:Figure|Fig\.?)" if kind.lower().startswith("fig") else "Table")
            cap = re.search(rf"^\s*{kind_pat}\s*{re.escape(num)}\s*\S", flat, re.M)
            out.append(("PASS" if cap else "FAIL", f"{label}: {src} " + ("has a caption in the thesis" if cap else "has no caption in the thesis (a slide figure must come from the thesis)")))
            chap = re.match(r"(\d+)", num)
        else:
            c = re.match(r"^第\s*(\d+)\s*章", src)
            chap = c
            if not c:
                out.append(("WARN", f"{label}: source '{src}' is not a figure, table or chapter reference"))
        if chap:
            n = int(chap.group(1))
            if n < last_chapter:
                out.append(("WARN", f"{label}: {src} comes from chapter {n}, after chapter {last_chapter}; fine if you mean to go back, but the order should be a choice"))
            last_chapter = max(last_chapter, n)
    out.append(("NOTE", "checked from the source labels only: exported images (overflow, leftover text, wrong numbers inside a picture) must be looked at by a person"))
    return out


def show(lines):
    for tag, message in lines:
        print(f"{tag} {message}")
    return all(tag != "FAIL" for tag, _ in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("timing"); p.add_argument("script"); p.add_argument("--minutes", type=float, required=True); p.add_argument("--zh-per-min", type=float, default=240); p.add_argument("--en-per-min", type=float, default=130)
    p = sub.add_parser("qa-check"); p.add_argument("qa"); p.add_argument("--claims", default=".vp/state/claims.json")
    p = sub.add_parser("deck-check"); p.add_argument("deck"); p.add_argument("--text", required=True)
    args = parser.parse_args(argv)
    if args.cmd == "timing":
        lines, _ = timing(args.script, args.minutes, args.zh_per_min, args.en_per_min)
    elif args.cmd == "qa-check":
        lines = qa_check(args.qa, args.claims)
    else:
        lines = deck_check(args.deck, Path(args.text).read_text(encoding="utf-8"))
    return 0 if show(lines) else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
