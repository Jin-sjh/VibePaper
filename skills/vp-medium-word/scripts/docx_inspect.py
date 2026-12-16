#!/usr/bin/env python3
"""Read-only inspection of a Word (.docx) paper. Never writes to the document.

Subcommands print JSON (UTF-8) unless noted:
  outline <docx>                    headings with level, style and section length
  styles <docx>                     paragraph styles in use with resolved font, size, spacing
  page <docx>                       sections: page size, margins, header/footer parts
  fields <docx>                     fields (TOC, REF, SEQ, reference-manager citations), comments, tracked changes
  comments <docx>                   review comments with author, date and the text they anchor to
  audit <docx>                      hidden-formatting risk flags (see references/audit-flags.md)
  mirror <docx> --out FILE          read-only Markdown mirror (pandoc if present, else built-in)
  snapshot <docx> --out FILE        frozen baseline: file hash, outline, page, fields
  diff-outline <a> <b>              compare headings of two docx or snapshot files
  check <docx> <checklist.json>     L1 checks for checklist items that carry a `metric`
  backup <docx> [--dir DIR]         timestamped copy, verified by hash

Standard library only (zipfile, xml.etree). The checks of pandoc and the heading-drift
comparison follow ideas from MIT-licensed projects listed in THIRD_PARTY_NOTICES.md.
"""
import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def q(tag, ns=W):
    return f"{{{ns}}}{tag}"


def attr(el, name):
    return el.get(q(name)) if el is not None else None


class Docx:
    def __init__(self, path):
        self.path = Path(path)
        try:
            self.zip = zipfile.ZipFile(self.path)
            self.doc = ET.fromstring(self.zip.read("word/document.xml"))
        except (zipfile.BadZipFile, KeyError, OSError) as error:
            raise SystemExit(f"error: {path} is not a readable .docx ({error.__class__.__name__})")
        self.body = self.doc.find(q("body"))
        self.styles = self._load_styles()

    def part(self, name):
        try:
            return ET.fromstring(self.zip.read(name))
        except KeyError:
            return None

    def _load_styles(self):
        root = self.part("word/styles.xml")
        styles, self.defaults, self._default_pstyle = {}, {}, None
        if root is None:
            return styles
        dd = root.find(q("docDefaults"))
        if dd is not None:
            self.defaults = {**props(dd.find(f"{q('pPrDefault')}/{q('pPr')}")), **props(dd.find(f"{q('rPrDefault')}/{q('rPr')}"))}
        for st in root.findall(q("style")):
            sid = attr(st, "styleId")
            if st.get(q("default")) in ("1", "true") and attr(st, "type") == "paragraph":
                self._default_pstyle = sid
            styles[sid] = {
                "id": sid,
                "type": attr(st, "type"),
                "name": attr(st.find(q("name")), "val") or sid,
                "based_on": attr(st.find(q("basedOn")), "val"),
                "props": {**props(st.find(q("pPr"))), **props(st.find(q("rPr")))},
                "num": st.find(f"{q('pPr')}/{q('numPr')}") is not None,
            }
        return styles

    def resolve(self, style_id, key):
        seen = set()
        while style_id and style_id in self.styles and style_id not in seen:
            seen.add(style_id)
            st = self.styles[style_id]
            if key in st["props"]:
                return st["props"][key]
            style_id = st["based_on"]
        return self.defaults.get(key)

    def style_has_num(self, style_id):
        seen = set()
        while style_id and style_id in self.styles and style_id not in seen:
            seen.add(style_id)
            if self.styles[style_id]["num"]:
                return True
            style_id = self.styles[style_id]["based_on"]
        return False

    def paragraphs(self, include_tables=False):
        """Body paragraphs in order. Table cell paragraphs only when asked."""
        for child in list(self.body):
            if child.tag == q("p"):
                yield self.describe(child, False)
            elif include_tables and child.tag == q("tbl"):
                for p in child.iter(q("p")):
                    yield self.describe(p, True)

    def describe(self, p, in_table):
        ppr = p.find(q("pPr"))
        sid = attr(ppr.find(q("pStyle")), "val") if ppr is not None and ppr.find(q("pStyle")) is not None else None
        direct = props(ppr)
        runs = [r for r in p.iter(q("r"))]
        run_props = [props(r.find(q("rPr"))) for r in runs if "".join(t.text or "" for t in r.iter(q("t")))]
        style = self.styles.get(sid or self.default_paragraph_style(), {})
        outline = direct.get("outline") if "outline" in direct else self.resolve(sid, "outline")
        level = None
        name = style.get("name", "")
        m = re.fullmatch(r"(?:heading|标题)\s*(\d)", name.strip(), re.I)
        if m:
            level = int(m.group(1))
        elif outline is not None and 0 <= outline <= 8:
            level = outline + 1
        return {
            "el": p,
            "style_id": sid or self.default_paragraph_style(),
            "style_name": name,
            "text": text_of(p),
            "level": level,
            "direct": direct,
            "run_props": run_props,
            "has_num": (ppr is not None and ppr.find(q("numPr")) is not None) or self.style_has_num(sid),
            "in_table": in_table,
        }

    def default_paragraph_style(self):
        return self._default_pstyle

    def effective(self, para, key):
        """Direct paragraph value, then the first text run's value, then the style chain."""
        if key in para["direct"]:
            return para["direct"][key]
        if key in ("size", "font_ea", "font_ascii", "bold") and para["run_props"] and key in para["run_props"][0]:
            return para["run_props"][0][key]
        return self.resolve(para["style_id"], key)


def props(el):
    """Flatten the formatting properties we use from a pPr or rPr element."""
    out = {}
    if el is None:
        return out
    for child in el:
        tag = child.tag.split("}")[1] if "}" in child.tag else child.tag
        v = child.get(q("val"))
        if tag == "sz" and v:
            out["size"] = int(v) / 2
        elif tag == "rFonts":
            out["font_ea"] = child.get(q("eastAsia")) or out.get("font_ea")
            out["font_ascii"] = child.get(q("ascii")) or out.get("font_ascii")
        elif tag == "b":
            out["bold"] = v not in ("0", "false")
        elif tag == "spacing":
            for k, name in (("line", "line"), ("lineRule", "line_rule"), ("before", "before"), ("after", "after"),
                            ("beforeLines", "before_lines"), ("afterLines", "after_lines")):
                if child.get(q(k)) is not None:
                    out[name] = child.get(q(k)) if k == "lineRule" else int(child.get(q(k)))
        elif tag == "ind":
            for k, name in (("firstLine", "first_line"), ("firstLineChars", "first_line_chars"), ("hanging", "hanging"),
                            ("left", "left"), ("right", "right")):
                if child.get(q(k)) is not None:
                    out[name] = int(child.get(q(k)))
        elif tag == "outlineLvl" and v is not None:
            out["outline"] = int(v)
        elif tag == "jc" and v:
            out["align"] = v
    return out


def text_of(p):
    parts = []
    for node in p.iter():
        if node.tag == q("t") and node.text:
            parts.append(node.text)
        elif node.tag == q("tab"):
            parts.append("\t")
        elif node.tag == q("br") and node.get(q("type")) in (None, "textWrapping"):
            parts.append("\n")
    return "".join(parts)


def length(text):
    """Characters for a Chinese-language count: every non-space character."""
    return len(re.sub(r"\s", "", text))


def line_spacing(doc, para):
    line, rule = doc.effective(para, "line"), doc.effective(para, "line_rule")
    if line is None:
        return None
    if rule in (None, "auto"):
        return {"kind": "multiple", "value": round(line / 240, 3)}
    return {"kind": rule, "value_pt": round(line / 20, 2)}


# ---------------------------------------------------------------- subcommands

def cmd_outline(doc):
    rows, current = [], None
    for para in doc.paragraphs():
        if para["level"] and para["text"].strip():
            current = {"index": len(rows), "level": para["level"], "text": para["text"].strip(), "style": para["style_name"], "chars": 0}
            rows.append(current)
        elif current is not None:
            current["chars"] += length(para["text"])
    return {"headings": rows, "total_chars": sum(length(p["text"]) for p in doc.paragraphs(True))}


def cmd_styles(doc):
    used = {}
    for para in doc.paragraphs():
        if not para["text"].strip():
            continue
        row = used.setdefault(para["style_id"], {"style": para["style_name"], "paragraphs": 0, "sample": para["text"].strip()[:40]})
        row["paragraphs"] += 1
        if row["paragraphs"] == 1:
            row.update(size_pt=doc.effective(para, "size"), font_east_asia=doc.effective(para, "font_ea"),
                       font_ascii=doc.effective(para, "font_ascii"), bold=doc.effective(para, "bold"),
                       line_spacing=line_spacing(doc, para), first_line_chars=doc.effective(para, "first_line_chars"),
                       align=doc.effective(para, "align"))
    return {"styles_in_use": used}


def twips_cm(v):
    return round(int(v) / 567.0, 2) if v is not None else None


def cmd_page(doc):
    rels = doc.part("word/_rels/document.xml.rels")
    targets = {r.get("Id"): r.get("Target") for r in rels} if rels is not None else {}
    sections = []
    for i, sect in enumerate(doc.doc.iter(q("sectPr"))):
        size, mar, num = sect.find(q("pgSz")), sect.find(q("pgMar")), sect.find(q("pgNumType"))
        sections.append({
            "index": i,
            "page_width_cm": twips_cm(attr(size, "w")), "page_height_cm": twips_cm(attr(size, "h")),
            "margin_top_cm": twips_cm(attr(mar, "top")), "margin_bottom_cm": twips_cm(attr(mar, "bottom")),
            "margin_left_cm": twips_cm(attr(mar, "left")), "margin_right_cm": twips_cm(attr(mar, "right")),
            "title_page": sect.find(q("titlePg")) is not None,
            "page_number": {k.split("}")[1]: v for k, v in num.attrib.items()} if num is not None else None,
            "headers": [targets.get(h.get(q("id", R)), "") for h in sect.findall(q("headerReference"))],
            "footers": [targets.get(f.get(q("id", R)), "") for f in sect.findall(q("footerReference"))],
        })
    return {"sections": sections}


def field_kinds(doc):
    kinds, stack = {}, []
    for node in doc.doc.iter():
        if node.tag == q("fldSimple"):
            kind = (node.get(q("instr")) or "").split()[:1]
            if kind:
                kinds[kind[0]] = kinds.get(kind[0], 0) + 1
        elif node.tag == q("fldChar"):
            t = node.get(q("fldCharType"))
            if t == "begin":
                stack.append([])
            elif t == "end" and stack:
                words = "".join(stack.pop()).split()
                if words:
                    name = words[0]
                    if name == "ADDIN" and len(words) > 1:
                        name = "ADDIN " + words[1]
                    kinds[name] = kinds.get(name, 0) + 1
        elif node.tag == q("instrText") and stack:
            stack[-1].append(node.text or "")
    return kinds


def cmd_fields(doc):
    notes = doc.part("word/footnotes.xml")
    footnotes = [n for n in notes.findall(q("footnote")) if n.get(q("type")) in (None, "normal")] if notes is not None else []
    comments = doc.part("word/comments.xml")
    return {
        "fields": field_kinds(doc),
        "tracked_insertions": len(list(doc.doc.iter(q("ins")))),
        "tracked_deletions": len(list(doc.doc.iter(q("del")))),
        "comments": len(comments.findall(q("comment"))) if comments is not None else 0,
        "footnotes": len(footnotes),
        "equations": len(list(doc.doc.iter(q("oMath", M)))),
        "text_boxes": len(list(doc.doc.iter(q("txbxContent")))),
        "images": len(list(doc.doc.iter(q("drawing")))),
        "tables": len(doc.body.findall(q("tbl"))),
        "note": "Fields named ADDIN <manager> are reference-manager citations (Zotero, EndNote, Mendeley); none means citations are plain text.",
    }


def cmd_comments(doc):
    root = doc.part("word/comments.xml")
    if root is None:
        return {"comments": []}
    found = {}
    for c in root.findall(q("comment")):
        cid = attr(c, "id")
        found[cid] = {"id": cid, "author": attr(c, "author"), "date": attr(c, "date"),
                      "text": "\n".join(text_of(p) for p in c.iter(q("p"))).strip(), "anchor": ""}
    active = set()
    for node in doc.doc.iter():
        if node.tag == q("commentRangeStart"):
            active.add(attr(node, "id"))
        elif node.tag == q("commentRangeEnd"):
            active.discard(attr(node, "id"))
        elif node.tag == q("t") and node.text:
            for cid in active:
                if cid in found:
                    found[cid]["anchor"] += node.text
    for row in found.values():
        row["anchor"] = row["anchor"][:200]
    return {"comments": list(found.values())}


FLAG_TEXT = {
    "heading_direct_indent": "Heading paragraph carries its own indent instead of the style's; fix in the style, not by hand.",
    "body_first_line_chars_direct": "Body paragraph sets first-line indent in characters directly; indent differs from the style.",
    "heading_double_numbering": "Heading is auto-numbered by its style AND its text starts with a number; shows twice or drifts.",
    "ref_field_multi_result": "A REF field result holds several runs; stale or duplicated cross-reference text is likely.",
    "empty_paragraph_spacing": "Two or more consecutive empty paragraphs used as spacing; page layout is fragile.",
    "heading_like_body": "A short paragraph that starts like a numbered heading (3.2 ..., 第三章 ...) but has no heading style; it is missing from the outline and the table of contents.",
    "direct_run_formatting": "Body paragraphs with direct font or size on runs differing from the style; the style does not control the look.",
}


HEADING_LIKE = re.compile(r"^(?:第\s*[一二三四五六七八九十百\d]+\s*[章节]|\d+(?:\.\d+){1,3}\s+\S)")


def cmd_audit(doc):
    flags = {k: [] for k in FLAG_TEXT}
    paras = list(doc.paragraphs())
    empty_run = 0
    for i, para in enumerate(paras):
        label = {"paragraph": i, "style": para["style_name"], "text": para["text"].strip()[:60]}
        d = para["direct"]
        if para["level"] and any(d.get(k) for k in ("first_line", "first_line_chars", "hanging")):
            flags["heading_direct_indent"].append(label)
        if not para["level"] and d.get("first_line_chars") not in (None, 0):
            flags["body_first_line_chars_direct"].append({**label, "first_line_chars": d["first_line_chars"]})
        if para["level"] and para["has_num"] and re.match(r"\s*(第[一二三四五六七八九十百]+[章节]|\d+(\.\d+)*[\s、.])", para["text"]):
            flags["heading_double_numbering"].append(label)
        if not para["text"].strip() and not para["el"].findall(f".//{q('drawing')}"):
            empty_run += 1
            if empty_run == 2:
                flags["empty_paragraph_spacing"].append({"paragraph": i})
        else:
            empty_run = 0
        if para["text"].strip() and not para["level"]:
            style_size, style_font = doc.resolve(para["style_id"], "size"), doc.resolve(para["style_id"], "font_ea")
            style_ascii = doc.resolve(para["style_id"], "font_ascii")
            for rp in para["run_props"]:  # every run: a paragraph often starts with an untouched one
                if (rp.get("size") not in (None, style_size)) or (rp.get("font_ea") not in (None, style_font)) or (rp.get("font_ascii") not in (None, style_ascii)):
                    flags["direct_run_formatting"].append(label)
                    break
            text = para["text"].strip()
            if not para["in_table"] and not re.match(r"(?i)toc\s*\d|目录\s*\d", para["style_name"] or "") and len(text) <= 40 and HEADING_LIKE.match(text) and not re.search(r"[。；;，,：:]$", text):
                flags["heading_like_body"].append(label)
    # REF fields with more than one result run
    for p in doc.body.iter(q("p")):
        state, runs = None, 0
        for r in p.findall(q("r")):
            instr = "".join(t.text or "" for t in r.iter(q("instrText")))
            if instr.strip().startswith("REF") and state is None:
                state = "instr"
            fld = r.find(q("fldChar"))
            if fld is not None:
                t = fld.get(q("fldCharType"))
                if t == "separate" and state == "instr":
                    state, runs = "result", 0
                elif t == "end" and state:
                    if state == "result" and runs > 1:
                        flags["ref_field_multi_result"].append({"text": text_of(p).strip()[:60], "result_runs": runs})
                    state = None
                continue
            if state == "result" and "".join(t.text or "" for t in r.iter(q("t"))):
                runs += 1
    return {"flags": {k: v for k, v in flags.items()}, "counts": {k: len(v) for k, v in flags.items()},
            "explain": FLAG_TEXT}


def cmd_mirror(doc, out, builtin=False):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pandoc = None if builtin else shutil.which("pandoc")
    if pandoc:
        done = subprocess.run([pandoc, str(doc.path), "-f", "docx", "-t", "gfm", "--wrap=none", "--track-changes=all", "-o", str(out)],
                              capture_output=True, text=True, encoding="utf-8")
        if done.returncode == 0:
            return {"mirror": str(out), "engine": "pandoc", "warning": "Read-only. See references/pandoc-loss.md for what it drops."}
    lines, toc = [], 0
    for para in doc.paragraphs(True):
        t = para["text"].strip()
        if not t:
            continue
        if re.match(r"(?i)toc\s*\d|目录\s*\d", para["style_name"] or ""):  # entries of the table of contents repeat the headings
            toc += 1
            continue
        lines.append(("#" * para["level"] + " " + t) if para["level"] else t)
    out.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
    fields = cmd_fields(doc)
    warning = "Plain text and headings only. Table cells come out one per line; equations, notes and text boxes are dropped. Read-only."
    if toc:
        warning += f" {toc} table-of-contents line(s) left out."
    if fields.get("tracked_insertions") or fields.get("tracked_deletions"):
        warning += f" Tracked changes are flattened: {fields.get('tracked_insertions', 0)} insertion(s) read as accepted, {fields.get('tracked_deletions', 0)} deletion(s) dropped."
    return {"mirror": str(out), "engine": "builtin", "warning": warning}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def snapshot(doc):
    return {"source": doc.path.name, "sha256": sha256(doc.path), "taken_on": datetime.now().isoformat(timespec="seconds"),
            **cmd_outline(doc), **cmd_page(doc), **cmd_fields(doc)}


def norm(s):
    return re.sub(r"\s+", "", s)


def load_headings(path):
    p = Path(path)
    if p.suffix.lower() == ".json":
        return json.loads(p.read_text(encoding="utf-8"))["headings"]
    return cmd_outline(Docx(p))["headings"]


def cmd_diff_outline(a, b):
    ha, hb = load_headings(a), load_headings(b)
    ka, kb = [(h["level"], norm(h["text"])) for h in ha], [(h["level"], norm(h["text"])) for h in hb]
    out = {"removed": [], "added": [], "changed": []}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ka, b=kb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1:
            for x, y in zip(ha[i1:i2], hb[j1:j2]):
                out["changed"].append({"before": f"{x['level']}: {x['text']}", "after": f"{y['level']}: {y['text']}"})
            continue
        out["removed"] += [f"{h['level']}: {h['text']}" for h in ha[i1:i2]]
        out["added"] += [f"{h['level']}: {h['text']}" for h in hb[j1:j2]]
    out["identical"] = not any(out[k] for k in ("removed", "added", "changed"))
    return out


METRICS = {
    "body_font_size_pt": "size", "body_line_spacing": "line", "body_first_line_indent_chars": "first_line_chars",
    "heading1_size_pt": 1, "heading2_size_pt": 2, "heading3_size_pt": 3,
    "margin_top_cm": "margin_top_cm", "margin_bottom_cm": "margin_bottom_cm",
    "margin_left_cm": "margin_left_cm", "margin_right_cm": "margin_right_cm",
}


def body_paragraphs(doc):
    return [p for p in doc.paragraphs() if p["text"].strip() and not p["level"] and len(p["text"].strip()) >= 20]


def measure(doc, metric):
    """Return (value, how it was measured) or (None, why not)."""
    if metric.startswith("margin_"):
        values = {s[metric] for s in cmd_page(doc)["sections"] if s.get(metric) is not None}
        return (values.pop(), "the margin of all sections") if len(values) == 1 else (None, f"sections differ: {sorted(values)}")
    if metric.startswith("heading"):
        sizes = {doc.effective(p, "size") for p in doc.paragraphs() if p["level"] == METRICS[metric] and p["text"].strip()}
        sizes.discard(None)
        return (sizes.pop(), "all headings of that level") if len(sizes) == 1 else (None, f"found sizes {sorted(sizes)}" if sizes else "no such heading")
    paras = body_paragraphs(doc)
    if not paras:
        return None, "no body paragraphs of 20+ characters"
    key = METRICS[metric]
    if key == "line":
        values = []
        for p in paras:
            ls = line_spacing(doc, p)
            values.append(None if ls is None else ls.get("value") if ls["kind"] == "multiple" else None)
        found = {v for v in values if v is not None}
    elif key == "first_line_chars":
        found = {(doc.effective(p, "first_line_chars") or 0) / 100 for p in paras}
    else:
        found = {doc.effective(p, key) for p in paras}
        found.discard(None)
    if len(found) == 1:
        return found.pop(), f"all {len(paras)} body paragraphs"
    return None, f"body paragraphs differ: {sorted(found)}" if found else "not set"


def cmd_check(doc, checklist_path):
    data = json.loads(Path(checklist_path).read_text(encoding="utf-8"))
    results = []
    for item in data.get("items", []):
        if item.get("method") != "script" or "metric" not in item:
            continue
        metric = item["metric"]
        row = {"id": item["id"], "item": item["item"], "metric": metric}
        if metric not in METRICS:
            row.update(status="NEEDS-LLM", note=f"unknown metric {metric}; known: {sorted(METRICS)}")
        else:
            value, how = measure(doc, metric)
            th = item["threshold"]
            if value is None:
                row.update(status="NEEDS-LLM", note=how)
            else:
                gap = abs(value - th["value"])
                limit = abs(th["value"]) * th.get("buffer", 0.1)
                if gap == 0:
                    row.update(status="PASS", measured=value, expected=th["value"], unit=th["unit"], note=how)
                elif gap <= limit:
                    row.update(status="PASS", measured=value, expected=th["value"], unit=th["unit"], note=f"near ({how}); inside the {th.get('buffer', 0.1):.0%} buffer, report as warning")
                else:
                    row.update(status="FAIL", measured=value, expected=th["value"], unit=th["unit"], note=how)
        results.append(row)
    return {"results": results, "not_checked": [i["id"] for i in data.get("items", []) if i.get("method") == "script" and "metric" not in i]}


def cmd_backup(path, directory):
    src = Path(path)
    dest_dir = Path(directory)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{src.stem}.{datetime.now():%Y%m%d-%H%M%S}{src.suffix}"
    shutil.copy2(src, dest)
    if sha256(src) != sha256(dest):
        raise SystemExit("error: backup hash differs from the source")
    zipfile.ZipFile(dest).testzip()
    return {"backup": str(dest), "sha256": sha256(dest)}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("outline", "styles", "page", "fields", "comments", "audit"):
        sub.add_parser(name).add_argument("docx")
    m = sub.add_parser("mirror"); m.add_argument("docx"); m.add_argument("--out", required=True); m.add_argument("--builtin", action="store_true")
    s = sub.add_parser("snapshot"); s.add_argument("docx"); s.add_argument("--out", required=True)
    d = sub.add_parser("diff-outline"); d.add_argument("a"); d.add_argument("b")
    c = sub.add_parser("check"); c.add_argument("docx"); c.add_argument("checklist")
    b = sub.add_parser("backup"); b.add_argument("docx"); b.add_argument("--dir", default=".vp/backup")
    args = ap.parse_args(argv)

    if args.cmd == "diff-outline":
        result = cmd_diff_outline(args.a, args.b)
    elif args.cmd == "backup":
        result = cmd_backup(args.docx, args.dir)
    else:
        doc = Docx(args.docx)
        if args.cmd == "mirror":
            result = cmd_mirror(doc, args.out, args.builtin)
        elif args.cmd == "snapshot":
            result = snapshot(doc)
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            result = {"snapshot": args.out, "sha256": result["sha256"], "headings": len(result["headings"])}
        elif args.cmd == "check":
            result = cmd_check(doc, args.checklist)
        else:
            result = globals()["cmd_" + args.cmd](doc)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.cmd == "check" and any(r["status"] == "FAIL" for r in result["results"]) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
