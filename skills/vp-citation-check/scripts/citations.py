#!/usr/bin/env python3
"""Citation record and hard gate: .vp/state/citations.json

  citations.py import-bib FILE.bib        add entries from a BibTeX file (no status yet)
  citations.py add --key K --title T [--author "A; B"] [--year Y] [--doi D] [--arxiv ID] [--isbn I] [--number N] [--kind KIND]
  citations.py lookup [--keys a,b] [--offline] [--mailto ADDR]   query Crossref, DataCite, arXiv, doi.org; set each entry's status
  citations.py confirm KEY --evidence FILE --by user   human-confirmed: compare the evidence file with the entry, then record
  citations.py gate                       the hard gate: every entry verified or validly human-confirmed, none retracted
  citations.py reconcile TEXTFILE         in-text markers ([3], [2-4], \\cite{k}, the LaTeX mirror's [引:k]) against the entries
  citations.py report [--out PATH]        markdown table, with the human-confirmed list kept separate

FILE defaults to .vp/state/citations.json (override with --file). Standard library only.
Statuses: verified, human-confirmed, PAC, ID_INVALID, NOT_FOUND, IH, PH, unverified; "retracted" is a flag.
Only verified and a valid human-confirmed pass. The taxonomy (PAC, IH, PH, ID_INVALID, NOT_FOUND:
absence from the indexes is not proof of fabrication, unverified is never a pass, retraction read from
Crossref update notices) follows AlterLab-IEU/AlterLab-Academic-Skills alterlab-citation-verifier and
KalarisLabs/research-agent-skills citation-verification (both MIT); DataCite fallback and a gate that
reports PARTIAL instead of a clean pass when an index was unreachable follow KalarisLabs and
shaishavmaisuria/research-paper-lifecycle-skills verify-citations (Apache-2.0). The code is ours;
no upstream script was copied. See THIRD_PARTY_NOTICES.md.
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from datetime import date
from pathlib import Path

DEFAULT = Path(".vp/state/citations.json")
PASSING = {"verified", "human-confirmed"}
STATUSES = {"verified", "human-confirmed", "PAC", "ID_INVALID", "NOT_FOUND", "IH", "PH", "unverified"}
THRESHOLD = 0.70
PLACEHOLDER = re.compile(r"\[\s*citation needed\s*\]|\\cite\{\s*\}|\bTODO\b|\bTBD\b|et al\.,?\s*(?:YYYY|\?{2,}|XXXX)|\bforthcoming\b|\bin press\b|待补|待查", re.I)
RETRACTION_TYPES = {"retraction", "withdrawal", "removal"}
UA = "vp-citation-check/0.5 (research-integrity script)"


# ---------- records ----------

def load(path):
    path = Path(path)
    if not path.exists():
        return {"entries": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {path} is not valid JSON: {error}")


def save(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def new_entry(key, title="", authors=None, year="", doi="", arxiv="", isbn="", number=None, kind="other"):
    return {"key": key, "number": number, "title": title, "authors": authors or [], "year": str(year or ""), "doi": doi.strip(), "arxiv": arxiv.strip(),
            "isbn": isbn.strip(), "kind": kind, "status": "unverified", "detail": "not checked yet", "method": "", "checked_on": "", "retraction": "unknown",
            "evidence_file": "", "confirmed_by": "", "confirmed_on": ""}


def parse_bib(text):
    entries = []
    for match in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,([\s\S]*?)(?=\n@|\Z)", text):
        kind, key, body = match.groups()
        if kind.lower() in {"comment", "string", "preamble"}:
            continue
        fields = {}
        for f in re.finditer(r"(\w+)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\w+))", body):
            fields[f.group(1).lower()] = (f.group(2) or f.group(3) or f.group(4) or "").strip()
        authors = [a.strip() for a in re.split(r"\s+and\s+", fields.get("author", "")) if a.strip()]
        entries.append(new_entry(key, re.sub(r"[{}]", "", fields.get("title", "")), authors, fields.get("year", ""), fields.get("doi", ""),
                                 fields.get("eprint", "") if "arxiv" in fields.get("archiveprefix", "arxiv").lower() else "", fields.get("isbn", ""), kind=kind.lower()))
    return entries


# ---------- matching ----------

TEX_ACCENT = re.compile(r"\\[\"'`^~=.]\s*\{?\s*\\?([A-Za-z])\s*\}?|\\[uvHcdbkr]\s*\{\s*\\?([A-Za-z])\s*\}")
TEX_LETTERS = {"\\ss": "ss", "\\o": "o", "\\O": "O", "\\l": "l", "\\L": "L", "\\ae": "ae", "\\AE": "AE", "\\aa": "a", "\\AA": "A"}


def fold(text):
    """Plain letters for comparison: BibTeX accents (Sch{\\"u}tze) and Unicode diacritics (Schütze) both become Schutze."""
    text = TEX_ACCENT.sub(lambda m: m.group(1) or m.group(2), text or "")
    text = re.sub(r"\\(ss|ae|AE|aa|AA|o|O|l|L)(?![A-Za-z])", lambda m: TEX_LETTERS["\\" + m.group(1)], text)
    text = text.replace("ß", "ss").replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("Ł", "L").replace("æ", "ae").replace("Æ", "AE")
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))


def norm(text):
    return re.sub(r"[\W_]+", "", fold(text).lower())


def title_ratio(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    short, long_ = sorted((a, b), key=len)
    if len(short) >= 12 and long_.startswith(short):
        ratio = max(ratio, 0.95)  # a record stored without its subtitle
    return ratio


def surname(name):
    name = name.strip()
    if not name:
        return ""
    if "," in name:
        return norm(name.split(",")[0])
    if re.search(r"[\u4e00-\u9fff]", name):
        return norm(name.replace(" ", ""))
    return norm(name.split()[-1])


def compare(entry, record):
    """Return (problems, notes) comparing a cited entry with a retrieved record."""
    problems, notes = [], []
    cited = [surname(a) for a in entry.get("authors", []) if surname(a) and surname(a) not in {"others", "etal"}]
    et_al = any(norm(a) in {"others", "etal"} for a in entry.get("authors", []))
    have = {norm(a) for a in record.get("authors", [])}
    if cited and have:
        if cited[0] not in have:
            problems.append(f"first author '{cited[0]}' is not among the record's authors")
        elif not et_al:
            extra = [c for c in cited[1:] if c not in have]
            if extra:
                problems.append(f"cited authors not in the record: {extra}")
    cited_year, rec_year = str(entry.get("year", "")).strip(), str(record.get("year", "")).strip()
    if cited_year.isdigit() and rec_year.isdigit():
        gap = abs(int(cited_year) - int(rec_year))
        if gap == 1:
            notes.append(f"year {cited_year} vs record {rec_year} (online versus print year?)")
        elif gap > 1:
            problems.append(f"year {cited_year} but the record says {rec_year}")
    return problems, notes


def classify(entry, got, threshold=THRESHOLD):
    """Pure decision. got = {"id_record": dict|None, "id_checked": bool, "doi_registered": bool|None,
    "search": [records], "answered": [source names], "failed": [source names]}. Returns (status, detail, retraction)."""
    text = " ".join([entry.get("title", "")] + [str(entry.get("raw", ""))])
    if PLACEHOLDER.search(text):
        return "PH", "placeholder text in the entry; complete it, or remove or replace the reference", "unknown"
    has_id = bool(entry.get("doi") or entry.get("arxiv"))
    title = entry.get("title", "")

    def retraction_of(record):
        types = {n.get("type") for n in record.get("notices", [])}
        if types & RETRACTION_TYPES:
            return "flagged"
        if "expression_of_concern" in types or "expression-of-concern" in types:
            return "concern"
        return "not_flagged" if "crossref" in record.get("source", "") else "unknown"

    def verdict(record, how):
        problems, notes = compare(entry, record)
        if title and title_ratio(title, record.get("title", "")) < threshold:
            problems.insert(0, f"title '{record.get('title', '')}' does not match")
        suffix = f" ({'; '.join(notes)})" if notes else ""
        if problems:
            return "PAC", f"found via {how} but " + "; ".join(problems), retraction_of(record)
        return "verified", f"matched via {how}: {record.get('title', '')}{suffix}", retraction_of(record)

    if got.get("id_record") is not None and has_id:
        rec = got["id_record"]
        if title and title_ratio(title, rec.get("title", "")) < threshold:
            return "IH", f"the identifier resolves to an unrelated work: '{rec.get('title', '')}'", retraction_of(rec)
        return verdict(rec, rec.get("source", "identifier"))
    if has_id and got.get("id_checked"):
        close = [r for r in got.get("search", []) if title and title_ratio(title, r.get("title", "")) >= threshold]
        if close:
            return "PAC", f"the cited identifier does not resolve; a record with this title exists (doi {close[0].get('doi', '?')})", "unknown"
        if got.get("doi_registered") is False or entry.get("arxiv") and not entry.get("doi"):
            return "ID_INVALID", "the identifier is not registered or does not exist; whether the work exists is undetermined", "unknown"
        return "unverified", "identifier registered but no index returned a record; check by hand", "unknown"
    if not title or not (entry.get("authors") or entry.get("year")):
        return "unverified", "entry has no identifier and lacks a title plus an author or year", "unknown"
    scored = sorted(got.get("search", []), key=lambda r: -title_ratio(title, r.get("title", "")))
    for rec in scored:
        if title_ratio(title, rec.get("title", "")) >= threshold:
            return verdict(rec, rec.get("source", "title search"))
    answered = set(got.get("answered", []))
    if "crossref" in answered and len(answered) >= 2:
        return "NOT_FOUND", f"no match in {sorted(answered)}; absence from indexes is not proof of fabrication (books, theses, regional venues): check by hand or use human-confirmed", "unknown"
    return "unverified", f"could not check enough sources (answered: {sorted(answered) or 'none'}; failed: {sorted(got.get('failed', []))})", "unknown"


# ---------- network ----------

_last = {}


def http_get(url, host_delay=1.0, timeout=20):
    host = urllib.parse.urlparse(url).netloc
    wait = host_delay - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, application/atom+xml"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        return error.code, ""
    except (urllib.error.URLError, TimeoutError, OSError):
        return None, ""


def crossref_record(item):
    year = ""
    for k in ("issued", "published-print", "published-online", "created"):
        parts = (item.get(k) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and parts[0][0]:
            year = str(parts[0][0])
            break
    notices = []
    for k in ("updated-by", "update-to"):
        for n in item.get(k, []) or []:
            notices.append({"type": str(n.get("type", "")).replace(" ", "_").lower(), "doi": n.get("DOI", "")})
    return {"title": (item.get("title") or [""])[0], "authors": [a.get("family", "") for a in item.get("author", []) if a.get("family")],
            "year": year, "doi": item.get("DOI", ""), "notices": notices, "source": "crossref"}


def fetch(entry, mailto="", fetcher=http_get):
    got = {"id_record": None, "id_checked": False, "doi_registered": None, "search": [], "answered": [], "failed": []}
    tail = f"&mailto={urllib.parse.quote(mailto)}" if mailto else ""

    def jget(url):
        status, body = fetcher(url)
        if status is None or status >= 500 or status == 429:
            return "error", None
        if status == 404 or not body:
            return "none", None
        try:
            return "ok", json.loads(body)
        except json.JSONDecodeError:
            return "error", None

    doi = entry.get("doi", "")
    if doi:
        q = urllib.parse.quote(doi, safe="/")
        state, data = jget(f"https://api.crossref.org/works/{q}" + (f"?mailto={urllib.parse.quote(mailto)}" if mailto else ""))
        (got["answered"] if state != "error" else got["failed"]).append("crossref")
        if state == "ok":
            got["id_record"] = crossref_record(data["message"])
        else:
            state2, data2 = jget(f"https://api.datacite.org/dois/{q}")
            (got["answered"] if state2 != "error" else got["failed"]).append("datacite")
            if state2 == "ok":
                a = data2.get("data", {}).get("attributes", {})
                got["id_record"] = {"title": ((a.get("titles") or [{}])[0]).get("title", ""), "year": str(a.get("publicationYear", "")),
                                    "authors": [(c.get("familyName") or c.get("name", "")) for c in a.get("creators", [])], "doi": doi, "notices": [], "source": "datacite"}
            elif state == "none" and state2 == "none":
                state3, data3 = jget(f"https://doi.org/api/handles/{q}")
                if state3 == "ok":
                    got["doi_registered"] = data3.get("responseCode") == 1
                    got["answered"].append("doi.org")
                elif state3 == "none":
                    got["doi_registered"] = False
                    got["answered"].append("doi.org")
                else:
                    got["failed"].append("doi.org")
        got["id_checked"] = got["id_record"] is not None or "crossref" in got["answered"]
    elif entry.get("arxiv"):
        status, body = fetcher(f"http://export.arxiv.org/api/query?id_list={urllib.parse.quote(entry['arxiv'])}")
        if status != 200:
            got["failed"].append("arxiv")
        else:
            got["answered"].append("arxiv")
            got["id_checked"] = True
            try:
                ns = {"a": "http://www.w3.org/2005/Atom"}
                item = ET.fromstring(body).find("a:entry", ns)
                if item is not None and item.find("a:title", ns) is not None and "Error" not in (item.findtext("a:title", "", ns)):
                    got["id_record"] = {"title": " ".join(item.findtext("a:title", "", ns).split()), "year": (item.findtext("a:published", "", ns) or "")[:4],
                                        "authors": [surname(a.findtext("a:name", "", ns)) for a in item.findall("a:author", ns)], "doi": "", "notices": [], "source": "arxiv"}
            except ET.ParseError:
                got["failed"].append("arxiv")
    if entry.get("title"):
        q = urllib.parse.quote(entry["title"] + " " + (entry.get("authors") or [""])[0])
        state, data = jget(f"https://api.crossref.org/works?query.bibliographic={q}&rows=5{tail}")
        if state == "error":
            got["failed"].append("crossref")
        else:
            if "crossref" not in got["answered"]:
                got["answered"].append("crossref")
            if state == "ok":
                got["search"] += [crossref_record(i) for i in data.get("message", {}).get("items", [])]
        if not doi:
            status, body = fetcher("http://export.arxiv.org/api/query?search_query=" + urllib.parse.quote('ti:"' + entry["title"] + '"') + "&max_results=3")
            if status == 200:
                got["answered"].append("arxiv")
                try:
                    ns = {"a": "http://www.w3.org/2005/Atom"}
                    for item in ET.fromstring(body).findall("a:entry", ns):
                        got["search"].append({"title": " ".join((item.findtext("a:title", "", ns) or "").split()), "year": (item.findtext("a:published", "", ns) or "")[:4],
                                              "authors": [surname(a.findtext("a:name", "", ns)) for a in item.findall("a:author", ns)], "doi": "", "notices": [], "source": "arxiv"})
                except ET.ParseError:
                    got["failed"].append("arxiv")
            else:
                got["failed"].append("arxiv")
    return got


def apply_lookup(entry, got):
    status, detail, retraction = classify(entry, got)
    entry.update(status=status, detail=detail, retraction=retraction, method="+".join(got.get("answered", [])) or "none", checked_on=str(date.today()))
    entry["confirmed_by"] = entry["confirmed_on"] = entry["evidence_file"] = ""


# ---------- evidence files ----------

def extract_text(path):
    path = Path(path)
    if not path.exists():
        return ""
    sidecar = path.with_suffix(path.suffix + ".txt")
    if path.suffix.lower() != ".pdf":
        return path.read_text(encoding="utf-8", errors="replace")
    if sidecar.exists():
        return sidecar.read_text(encoding="utf-8", errors="replace")
    if shutil.which("pdftotext"):
        try:
            return subprocess.run(["pdftotext", "-l", "3", str(path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            pass
    data = path.read_bytes()
    chunks = [data[:20000].decode("latin-1")]
    for m in re.finditer(rb"stream\r?\n([\s\S]*?)\r?\nendstream", data):
        try:
            chunks.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            continue
    pieces = []
    for chunk in chunks:
        pieces += re.findall(r"\(((?:[^()\\]|\\.)*)\)\s*T[Jj]", chunk) + re.findall(r"/(?:Title|Author)\s*\(([^)]*)\)", chunk)
    return " ".join(pieces)


def compare_evidence(entry, text):
    """The evidence file must contain the entry's title, first author and year."""
    problems = []
    n = norm(text[:60000])
    title = norm(entry.get("title", ""))
    if not title:
        problems.append("entry has no title to compare")
    elif title not in n:
        match = difflib.SequenceMatcher(None, title, n, autojunk=False).find_longest_match(0, len(title), 0, len(n))
        if match.size < 0.85 * len(title):
            problems.append("the evidence file does not contain the entry's title")
    authors = [surname(a) for a in entry.get("authors", []) if surname(a)]
    if authors and authors[0] not in n:
        problems.append(f"the evidence file does not contain the first author '{authors[0]}'")
    if entry.get("year") and str(entry["year"]) not in text:
        problems.append(f"the evidence file does not contain the year {entry['year']}")
    return problems


def human_confirmed_problems(entry, root="."):
    if entry.get("status") != "human-confirmed":
        return []
    problems = []
    if entry.get("confirmed_by") != "user" or not entry.get("confirmed_on"):
        problems.append("human-confirmed needs confirmed_by user and confirmed_on")
    ev = entry.get("evidence_file", "")
    path = Path(ev) if ev else None
    if not path or not (path.exists() or (Path(root) / ev).exists()):
        problems.append("evidence file missing")
        return problems
    path = path if path.exists() else Path(root) / ev
    text = extract_text(path)
    if not text.strip():
        problems.append("no text could be extracted from the evidence file (for a PDF, put a text excerpt of the title page next to it as <file>.pdf.txt)")
    else:
        problems += compare_evidence(entry, text)
    return problems


# ---------- gate, reconcile, report ----------

def gate(data, root="."):
    entries = data.get("entries", [])
    lines, ok = [], True
    if not entries:
        return [("FAIL", "no citation entries recorded")], False
    counts = {}
    for e in entries:
        counts[e["status"]] = counts.get(e["status"], 0) + 1
        if e["status"] not in STATUSES:
            lines.append(("FAIL", f"{e['key']}: unknown status {e['status']}"))
            ok = False
        elif e["status"] not in PASSING:
            lines.append(("FAIL", f"{e['key']}: {e['status']} - {e.get('detail', '')}"))
            ok = False
        for p in human_confirmed_problems(e, root):
            lines.append(("FAIL", f"{e['key']}: {p}"))
            ok = False
        if e.get("retraction") == "flagged":
            lines.append(("FAIL", f"{e['key']}: RETRACTED; do not cite as support, replace it or cite it as a retracted work"))
            ok = False
        elif e.get("retraction") == "concern":
            lines.append(("WARN", f"{e['key']}: expression of concern on record"))
        elif e["status"] == "verified" and e.get("retraction") == "unknown":
            lines.append(("WARN", f"{e['key']}: retraction status unknown (not checked is not the same as not retracted)"))
    manual = [e["key"] for e in entries if e["status"] == "human-confirmed"]
    lines.append(("INFO", f"{len(entries)} entries: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f"; human-confirmed list: {manual or 'none'}"))
    return lines, ok


def markers(text):
    nums, keys = set(), set()
    for m in re.finditer(r"[\[［]\s*(\d+(?:\s*[-–—,，、]\s*\d+)*)\s*[\]］]", text):
        for part in re.split(r"[,，、]", m.group(1)):
            span = re.split(r"[-–—]", part)
            if len(span) == 2 and span[0].strip().isdigit() and span[1].strip().isdigit() and int(span[1]) - int(span[0]) < 50:
                nums.update(range(int(span[0]), int(span[1]) + 1))
            elif part.strip().isdigit():
                nums.add(int(part))
    for m in re.finditer(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}", text):
        keys.update(k.strip() for k in m.group(1).split(",") if k.strip())
    # The LaTeX mirror (latex_inspect.py mirror) rewrites \cite{k} as [引:k].
    for m in re.finditer(r"[\[［]\s*引[:：]([^\]］]*)[\]］]", text):
        keys.update(k.strip() for k in m.group(1).split(",") if k.strip())
    return nums, keys


def reconcile(data, text):
    entries = data.get("entries", [])
    nums, keys = markers(text)
    by_num = {e["number"] for e in entries if e.get("number") is not None}
    by_key = {e["key"] for e in entries}
    problems = [f"marker [{n}] has no entry" for n in sorted(nums - by_num)] if by_num else []
    problems += [f"\\cite key '{k}' has no entry" for k in sorted(keys - by_key)]
    unused = [e["key"] for e in entries if (e.get("number") not in nums) and e["key"] not in keys] if (nums or keys) else []
    return problems, unused


def report(data):
    out = ["| 键 | 状态 | 撤稿 | 说明 |", "|---|---|---|---|"]
    for e in data.get("entries", []):
        out.append(f"| {e['key']} | {e['status']} | {e.get('retraction', '')} | {str(e.get('detail', '')).replace('|', '/')} |")
    manual = [e for e in data.get("entries", []) if e["status"] == "human-confirmed"]
    out += ["", f"人工确认条目：{len(manual)} 条"] + [f"- {e['key']}（证据文件 {e.get('evidence_file', '')}，{e.get('confirmed_on', '')}）" for e in manual]
    return "\n".join(out) + "\n"


# ---------- cli ----------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=str(DEFAULT))
    p.add_argument("--root", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("import-bib"); s.add_argument("bib")
    s = sub.add_parser("add")
    s.add_argument("--key", required=True); s.add_argument("--title", default=""); s.add_argument("--author", default=""); s.add_argument("--year", default="")
    s.add_argument("--doi", default=""); s.add_argument("--arxiv", default=""); s.add_argument("--isbn", default=""); s.add_argument("--number", type=int); s.add_argument("--kind", default="other")
    s = sub.add_parser("lookup"); s.add_argument("--keys"); s.add_argument("--offline", action="store_true"); s.add_argument("--mailto", default=os.environ.get("CROSSREF_MAILTO", ""))
    s = sub.add_parser("confirm"); s.add_argument("key"); s.add_argument("--evidence", required=True); s.add_argument("--by")
    sub.add_parser("gate")
    s = sub.add_parser("reconcile"); s.add_argument("text")
    s = sub.add_parser("report"); s.add_argument("--out")
    a = p.parse_args(argv)
    data = load(a.file)
    entries = data.setdefault("entries", [])
    by_key = {e["key"]: e for e in entries}

    if a.cmd == "import-bib":
        added = 0
        for e in parse_bib(Path(a.bib).read_text(encoding="utf-8", errors="replace")):
            if e["key"] not in by_key:
                entries.append(e)
                added += 1
        save(a.file, data)
        print(f"added {added} entries ({len(entries)} total); run lookup next")
        return 0
    if a.cmd == "add":
        if a.key in by_key:
            raise SystemExit(f"error: key {a.key} already exists")
        entries.append(new_entry(a.key, a.title, [x.strip() for x in a.author.split(";") if x.strip()], a.year, a.doi, a.arxiv, a.isbn, a.number, a.kind))
        save(a.file, data)
        print(f"added {a.key} (status unverified until lookup or confirm)")
        return 0
    if a.cmd == "lookup":
        wanted = set(a.keys.split(",")) if a.keys else None
        for e in entries:
            if wanted is not None and e["key"] not in wanted:
                continue
            if a.offline:
                got = {"id_record": None, "id_checked": False, "search": [], "answered": [], "failed": ["offline"]}
                if PLACEHOLDER.search(" ".join([e.get("title", ""), str(e.get("raw", ""))])):
                    apply_lookup(e, got)
                else:
                    e.update(status="unverified", detail="offline run: not checked", checked_on=str(date.today()))
            else:
                apply_lookup(e, fetch(e, a.mailto))
            print(f"{e['key']}: {e['status']} - {e['detail']}")
        save(a.file, data)
        return 0
    if a.cmd == "confirm":
        if a.by != "user":
            raise SystemExit("error: record with --by user, after the user has confirmed this entry in the stage summary")
        e = by_key.get(a.key) or sys.exit(f"error: no entry {a.key}")
        text = extract_text(a.evidence)
        problems = ["no text could be extracted from the evidence file (for a PDF, put a text excerpt of the title page next to it as <file>.pdf.txt)"] if not text.strip() else compare_evidence(e, text)
        if problems:
            for q in problems:
                print("FAIL " + q)
            print("not recorded")
            return 1
        e.update(status="human-confirmed", evidence_file=a.evidence, confirmed_by="user", confirmed_on=str(date.today()), detail="confirmed by the user against a local source", method="manual")
        save(a.file, data)
        print(f"recorded: {a.key} human-confirmed")
        return 0
    if a.cmd == "gate":
        lines, ok = gate(data, a.root)
        for level, msg in lines:
            print(f"{level} {msg}")
        print("GATE " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    if a.cmd == "reconcile":
        problems, unused = reconcile(data, Path(a.text).read_text(encoding="utf-8", errors="replace"))
        for q in problems:
            print("FAIL " + q)
        for k in unused:
            print(f"WARN entry {k} is never cited in the text")
        nums, keys = markers(Path(a.text).read_text(encoding="utf-8", errors="replace"))
        if not nums and not keys:
            print("FAIL no citation marker ([3], \\cite{key}, [引:key]) was found in this file: nothing was reconciled; pass the thesis text, or a file that keeps the markers")
            return 1
        if not problems:
            print(f"ok: every marker has an entry ({len(nums)} numbered, {len(keys)} keyed)")
        return 1 if problems else 0
    if a.cmd == "report":
        text = report(data)
        if a.out:
            Path(a.out).write_text(text, encoding="utf-8")
            print(f"wrote {a.out}")
        else:
            print(text)
        return 0
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
