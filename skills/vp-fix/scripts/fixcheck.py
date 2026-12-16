#!/usr/bin/env python3
"""Small-fix checks (L0 and L1): did a language edit change anything it must not change?

  fixcheck.py invariants BEFORE AFTER [--terms a,b,c] [--terms-file FILE] [--modals FILE]
  fixcheck.py record --class mechanical|language|judgment --where WHERE --what TEXT --verify TEXT [--task T] [--escalated]

invariants compares two plain-text versions of the same passage (or file).
  Hard checks, any difference fails (exit 1): numbers with their units, citation markers and keys,
  cross-reference labels (figure, table, equation, \\ref), and every listed glossary term.
  Soft check, never fails: modal and reporting words (may, suggests, shows, 可能, 表明 ...). A change
  there prints SOFT and means: treat this edit as a judgment fix and ask whether the claim's strength moved.
record appends one line to .vp/state/fixes.json.

Standard library only. Text in, text out: for Word, take the passage from vp-medium-word's mirror
or from the user's change sheet. A pass means "none of these counted items changed", not "the meaning is unchanged".
The hard and soft split follows the design doc; the number, marker and word lists are ours.
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

UNITS = r"%|％|‰|°C|°|ms|μs|us|s|min|h|kg|g|mg|km|m|cm|mm|nm|μm|Hz|kHz|MHz|GHz|dB|V|mV|A|mA|W|kW|J|N|Pa|kPa|MPa|MB|GB|KB|TB|K|×|个|次|年|月|日|倍|项|种|条|组|例|篇|章|节|页|元|米|克|秒|分|人"
NUMBER = re.compile(rf"(?<![\w.])[-+−]?\d+(?:[.,]\d+)*(?:\s?\\?(?:{UNITS})(?![A-Za-z]))?")
CITE = [re.compile(r"[\[［]\s*\d+(?:\s*[-–—,，、]\s*\d+)*\s*[\]］]"), re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]*\}"),
        re.compile(r"\([A-Z][A-Za-z\-]+(?: et al\.| and [A-Z][A-Za-z\-]+| & [A-Z][A-Za-z\-]+)?,? \d{4}[a-z]?\)"), re.compile(r"（[^（）]{1,20}[，,]\s?\d{4}[a-z]?）")]
XREF = [re.compile(r"(?:图|表|公式|式)\s*[（(]?\s*\d+(?:[-.．]\d+)*\s*[）)]?"), re.compile(r"\b(?:Figure|Fig\.|Table|Eq\.|Equation)\s*\(?\d+(?:[-.]\d+)*\)?"),
        re.compile(r"\\(?:ref|eqref|autoref|cref)\{[^}]*\}")]
MODALS_EN = ["may", "might", "could", "can", "should", "would", "likely", "possibly", "perhaps", "suggest", "suggests", "indicate", "indicates", "show", "shows",
             "demonstrate", "demonstrates", "prove", "proves", "confirm", "confirms", "significantly", "clearly", "always", "never", "all", "only"]
MODALS_ZH = ["可能", "或许", "也许", "大概", "应当", "应该", "表明", "说明", "显示", "证明", "证实", "揭示", "显著", "明显", "一定", "必然", "总是", "所有", "唯一", "仅"]


def collect(text, patterns):
    found = Counter()
    for pat in patterns:
        for m in pat.finditer(text):
            found[re.sub(r"\s+", "", m.group(0)).replace("−", "-")] += 1
    return found


def numbers(text):
    found = Counter()
    for m in NUMBER.finditer(text):
        found[re.sub(r"\s+", "", m.group(0)).replace("−", "-").replace("％", "%").replace("\\", "")] += 1
    return found


def diff(before, after):
    removed = before - after
    added = after - before
    return sorted(removed.elements()), sorted(added.elements())


def modal_counts(text, extra=()):
    low = text.lower()
    out = Counter()
    for w in MODALS_EN + list(extra):
        if re.fullmatch(r"[a-z]+", w):
            n = len(re.findall(rf"\b{w}\b", low))
        else:
            n = text.count(w)
        if n:
            out[w] = n
    for w in MODALS_ZH:
        n = text.count(w)
        if n:
            out[w] += n
    return out


def check(before, after, terms=(), extra_modals=()):
    hard = []
    for label, b, a in (("number", numbers(before), numbers(after)), ("citation marker", collect(before, CITE), collect(after, CITE)),
                        ("cross-reference", collect(before, XREF), collect(after, XREF))):
        removed, added = diff(b, a)
        if removed or added:
            hard.append(f"{label} changed: removed {removed or 'none'}, added {added or 'none'}")
    for t in terms:
        nb, na = before.count(t), after.count(t)
        if nb != na:
            hard.append(f"glossary term '{t}' appears {nb} times before and {na} after")
    removed, added = diff(modal_counts(before, extra_modals), modal_counts(after, extra_modals))
    soft = [f"modal or reporting words changed: removed {removed or 'none'}, added {added or 'none'}; treat as a judgment fix"] if (removed or added) else []
    return hard, soft


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("invariants"); s.add_argument("before"); s.add_argument("after"); s.add_argument("--terms", default=""); s.add_argument("--terms-file"); s.add_argument("--modals")
    s = sub.add_parser("record")
    s.add_argument("--class", dest="klass", required=True, choices=["mechanical", "language", "judgment"])
    s.add_argument("--where", required=True); s.add_argument("--what", required=True); s.add_argument("--verify", required=True)
    s.add_argument("--task", default=""); s.add_argument("--escalated", action="store_true"); s.add_argument("--file", default=".vp/state/fixes.json")
    a = p.parse_args(argv)
    if a.cmd == "invariants":
        terms = [t.strip() for t in a.terms.split(",") if t.strip()]
        if a.terms_file:
            terms += [l.strip() for l in Path(a.terms_file).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
        extra = [l.strip() for l in Path(a.modals).read_text(encoding="utf-8").splitlines() if l.strip()] if a.modals else []
        before = Path(a.before).read_text(encoding="utf-8", errors="replace")
        after = Path(a.after).read_text(encoding="utf-8", errors="replace")
        hard, soft = check(before, after, terms, extra)
        for h in hard:
            print("FAIL " + h)
        for s_ in soft:
            print("SOFT " + s_)
        if not hard:
            print("ok: numbers, citation markers, cross-references and listed terms are unchanged" + ("" if soft else "; modal words unchanged"))
        return 1 if hard else 0
    path = Path(a.file)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"fixes": []}
    data["fixes"].append({"date": str(date.today()), "task": a.task, "class": a.klass, "where": a.where, "what": a.what, "verify": a.verify, "escalated": a.escalated})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"recorded fix #{len(data['fixes'])}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
