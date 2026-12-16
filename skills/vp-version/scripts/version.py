#!/usr/bin/env python3
"""Release-style version management: .vp/state/versions.json, snapshots in .vp/versions/

  version.py change add --source NAME --summary TEXT [--kind task|fix|restructure|other] [--level L0..L4]
                        [--claims C1,C2] [--citations k1,k2]       record one change under the current (unreleased) version
  version.py change list [--all]                                   unreleased changes (--all: every change, with its version)
  version.py from-task DIR                                          record a change from an archived task directory (archive.py calls this)
  version.py remind [--before submit|respond|defense]              say whether to suggest cutting a version; never cuts one
  version.py config [--threshold N]                                 show or set how many L3+ changes trigger the reminder (default 3)
  version.py cut --name TEXT --note TEXT --reason large|requested --by user [--file PATH] [--include PATH ...]
                                                                    snapshot the draft and .vp/state, close the unreleased changes into the next version
  version.py list | show ID
  version.py diff A [B]                                            claim- and citation-level difference, headings summary; B defaults to the live state
  version.py restore ID [--by user]                                without --by user: preview only (what would be discarded or re-flagged)
  version.py reverify list | done KEY --note TEXT --by user         items flagged by a restore; the gate fails until each is cleared
  version.py gate                                                  passes when nothing flagged by a restore is still open

--root is the project root. Standard library only. A version is a release, not a save point: it is cut
only when the user confirms (the reminder is advice, `cut` needs --by user). Changes are metadata only.
Restore brings the draft AND the .vp/state files back together, keeps an unnamed safety snapshot of what
it replaced, lists the changes it discards, and flags every claim and citation that differed from that
version for re-verification so the citation hard gate cannot pass on state that no longer matches the draft.
It never compares .docx text character by character, never branches or merges, and cannot tell whether
--by user was really the user's word.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, date
from pathlib import Path

KINDS = {"task", "fix", "restructure", "other"}
LEVELS = {"L0", "L1", "L2", "L3", "L4"}
HEAVY = {"L3", "L4"}
BEFORE = {"submit", "respond", "defense"}
DEFAULT_THRESHOLD = 3
HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent


# ---------- paths and state ----------

def vp(root):
    return Path(root) / ".vp"


def state_file(root):
    return vp(root) / "state" / "versions.json"


def versions_dir(root):
    return vp(root) / "versions"


def load(root):
    p = state_file(root)
    if not p.exists():
        return {"threshold": DEFAULT_THRESHOLD, "base": None, "versions": [], "changes": [], "reverify": [], "safety": []}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"error: {p} is not valid JSON: {error}")
    for key, default in (("threshold", DEFAULT_THRESHOLD), ("base", None), ("versions", []), ("changes", []), ("reverify", []), ("safety", [])):
        data.setdefault(key, default)
    return data


def save(root, data):
    p = state_file(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def need_user(by):
    if by != "user":
        raise SystemExit("error: record with --by user, after the user has said so")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def split(text):
    return [x.strip() for x in re.split(r"[,，;；]", text or "") if x.strip()]


def find_version(data, vid):
    v = next((v for v in data["versions"] if v["id"] == vid), None)
    if v is None:
        raise SystemExit(f"error: no version {vid}")
    return v


def main_file(root, given):
    if given:
        return given
    manifest = vp(root) / "manifest.json"
    if manifest.exists():
        try:
            mf = json.loads(manifest.read_text(encoding="utf-8")).get("paper", {}).get("mainFile")
        except json.JSONDecodeError:
            mf = None
        if mf:
            return mf
    raise SystemExit("error: no draft file: pass --file or set paper.mainFile in .vp/manifest.json")


def inside(root, rel):
    """A project-relative path that stays inside the project."""
    p = (Path(root) / rel).resolve()
    try:
        p.relative_to(Path(root).resolve())
    except ValueError:
        raise SystemExit(f"error: {rel} is outside the project")
    return p


# ---------- fingerprints of claims and citations ----------

def fingerprint(root):
    out = {"claims": {}, "citations": {}}
    for name, key, bucket, ident in (("claims.json", "claims", "claims", "id"), ("citations.json", "entries", "citations", "key")):
        p = vp(root) / "state" / name
        if not p.exists():
            continue
        try:
            items = json.loads(p.read_text(encoding="utf-8")).get(key, [])
        except (json.JSONDecodeError, AttributeError):
            continue
        for item in items:
            if isinstance(item, dict) and item.get(ident):
                out[bucket][str(item[ident])] = hashlib.sha256(json.dumps(item, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return out


def compare(old, new):
    result = {}
    for bucket in ("claims", "citations"):
        a, b = old.get(bucket, {}), new.get(bucket, {})
        result[bucket] = {
            "added": sorted(set(b) - set(a)),
            "removed": sorted(set(a) - set(b)),
            "changed": sorted(k for k in set(a) & set(b) if a[k] != b[k]),
        }
    return result


# ---------- changes ----------

def next_change_id(data):
    nums = [int(c["id"][1:]) for c in data["changes"] if re.fullmatch(r"c\d+", c["id"])]
    return f"c{max(nums, default=0) + 1}"


def add_change(root, source, summary, kind="task", level=None, claims=(), citations=()):
    if kind not in KINDS:
        raise SystemExit(f"error: kind must be one of {sorted(KINDS)}")
    if level is not None and level not in LEVELS:
        raise SystemExit(f"error: level must be one of {sorted(LEVELS)}")
    if not summary or not summary.strip():
        raise SystemExit("error: a change needs a summary: what changed")
    data = load(root)
    if any(c["source"] == source and c.get("version") is None and not c.get("reverted") for c in data["changes"]):
        raise SystemExit(f"error: change from {source} is already recorded under the current version")
    change = {"id": next_change_id(data), "date": str(date.today()), "source": source, "kind": kind, "level": level,
              "summary": summary.strip(), "claims": list(claims), "citations": list(citations), "version": None}
    data["changes"].append(change)
    save(root, data)
    return change


def unreleased(data):
    return [c for c in data["changes"] if c.get("version") is None and not c.get("reverted")]


def cmd_change(args):
    if args.action == "add":
        c = add_change(args.root, args.source, args.summary, args.kind, args.level, split(args.claims), split(args.citations))
        print(f"recorded {c['id']}: {c['source']}")
        show_reminder(args.root)
        return 0
    data = load(args.root)
    rows = data["changes"] if args.all else unreleased(data)
    if not rows:
        print("no changes" if args.all else "no unreleased changes")
    for c in rows:
        where = c.get("version") or ("reverted" if c.get("reverted") else "unreleased")
        print(f"{c['id']} [{where}] {c['date']} {c['kind']}{'/' + c['level'] if c.get('level') else ''} {c['source']}: {c['summary']}")
    return 0


def cmd_from_task(args):
    d = Path(args.dir)
    tj = d / "task.json"
    if not tj.exists():
        raise SystemExit(f"error: {tj} not found")
    task = json.loads(tj.read_text(encoding="utf-8"))
    kind = "task"
    summary = task.get("title") or ""
    if not summary:
        tasks_md = d / "tasks.md"
        if tasks_md.exists():
            m = re.search(r"^#\s+(.+)$", tasks_md.read_text(encoding="utf-8"), re.M)
            summary = m.group(1).strip() if m else ""
    summary = summary or f"{task.get('kind', 'task')} task {task.get('name', d.name)} archived"
    c = add_change(args.root, d.name, summary, kind, task.get("level"), task.get("targets", []), [])
    print(f"recorded {c['id']}: {c['source']}")
    show_reminder(args.root)
    return 0


# ---------- reminder ----------

def reminder(root, before=None):
    data = load(root)
    open_changes = unreleased(data)
    reasons = []
    if any(c["kind"] == "restructure" for c in open_changes):
        reasons.append("a restructure was done since the last version")
    heavy = [c for c in open_changes if c.get("level") in HEAVY]
    if len(heavy) >= data["threshold"]:
        reasons.append(f"{len(heavy)} L3+ changes since the last version (threshold {data['threshold']})")
    if before and open_changes:
        reasons.append(f"about to {before} with {len(open_changes)} unreleased change(s)")
    return reasons


def show_reminder(root, before=None):
    reasons = reminder(root, before)
    if reasons:
        print("SUGGEST A VERSION: " + "; ".join(reasons) + ". Ask the user; cut only after they say yes.")
    return reasons


def cmd_remind(args):
    if args.before and args.before not in BEFORE:
        raise SystemExit(f"error: --before must be one of {sorted(BEFORE)}")
    if not show_reminder(args.root, args.before):
        print("no version needed yet")
    return 0


def cmd_config(args):
    data = load(args.root)
    if args.threshold is not None:
        if args.threshold < 1:
            raise SystemExit("error: threshold must be at least 1")
        data["threshold"] = args.threshold
        save(args.root, data)
    print(f"threshold: {data['threshold']} L3+ changes")
    return 0


# ---------- snapshots ----------

def copy_tree(src, dst):
    src, dst = Path(src), Path(dst)
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


TEX_INCLUDE = re.compile(r"\\(?:input|include|subfile)\s*\{([^}]+)\}")
TEX_BIB = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\{([^}]+)\}")


def tex_sources(root, draft):
    """Files a LaTeX main file pulls in (\\input, \\include, \\subfile, .bib), project-relative, without the draft itself.

    A thesis split into chapters is not saved by copying main.tex alone. Only files that exist
    inside the project are returned; comments are ignored.
    """
    if not str(draft).lower().endswith(".tex"):
        return []
    root = Path(root).resolve()
    base = (root / draft).parent
    found, queue, seen = [], [root / draft], set()
    while queue:
        path = queue.pop()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = re.sub(r"(?<!\\)%.*", "", path.read_text(encoding="utf-8", errors="replace"))
        names = [(n.strip(), ".tex") for m in TEX_INCLUDE.finditer(text) for n in [m.group(1)]]
        names += [(n.strip(), ".bib") for m in TEX_BIB.finditer(text) for n in m.group(1).split(",")]
        for name, ext in names:
            if not name:
                continue
            for cand in ([base / name] if Path(name).suffix else [base / (name + ext), base / name]):
                cand = cand.resolve()
                try:
                    rel = cand.relative_to(root).as_posix()
                except ValueError:
                    continue
                if cand.is_file():
                    if rel not in found and rel != Path(draft).as_posix():
                        found.append(rel)
                    if cand.suffix.lower() == ".tex":
                        queue.append(cand)
                    break
    return sorted(found)


def take_snapshot(root, target, draft, include):
    """Copy the draft, the includes and .vp/state (except versions.json) into target. Returns the file hash record."""
    target = Path(target)
    target.mkdir(parents=True, exist_ok=False)
    files = {}
    for rel in [draft, *include]:
        src = inside(root, rel)
        if not src.exists():
            raise SystemExit(f"error: {rel} does not exist")
        try:
            copy_tree(src, target / "files" / rel)
        except PermissionError:
            raise SystemExit(f"error: cannot read {rel}; close it in Word or the editor and retry")
        if src.is_file():
            if sha256(src) != sha256(target / "files" / rel):
                raise SystemExit(f"error: snapshot hash differs from {rel}")
            files[rel] = sha256(src)
        else:
            files[rel] = "directory"
    state = vp(root) / "state"
    if state.exists():
        for f in sorted(state.glob("*.json")):
            if f.name != "versions.json":
                (target / "state").mkdir(exist_ok=True)
                shutil.copy2(f, target / "state" / f.name)
    return files


def cmd_cut(args):
    need_user(args.by)
    if args.reason not in {"large", "requested"}:
        raise SystemExit("error: --reason is large or requested")
    if not args.name.strip() or not args.note.strip():
        raise SystemExit("error: a version needs a name and a note, in the user's words")
    data = load(args.root)
    draft = main_file(args.root, args.file)
    vid = f"v{max([int(v['id'][1:]) for v in data['versions']], default=0) + 1}"
    open_changes = unreleased(data)
    include = list(args.include or [])
    covered = [Path(i).as_posix().rstrip("/") for i in include]
    sources = [r for r in tex_sources(args.root, draft) if not any(r == c or r.startswith(c + "/") for c in covered)]
    files = take_snapshot(args.root, versions_dir(args.root) / vid, draft, include + sources)
    if sources:
        print(f"LaTeX: also snapshotted {len(sources)} file(s) that {draft} pulls in: {', '.join(sources)}")
    for c in open_changes:
        c["version"] = vid
    data["versions"].append({
        "id": vid, "name": args.name.strip(), "note": args.note.strip(), "reason": args.reason, "created": str(date.today()),
        "by": "user", "parent": data["base"], "draft": draft, "files": files, "fingerprint": fingerprint(args.root),
        "changes": [c["id"] for c in open_changes],
    })
    data["base"] = vid
    save(args.root, data)
    print(f"cut {vid} \"{args.name.strip()}\": {len(open_changes)} change(s) closed, snapshot in .vp/versions/{vid}/")
    return 0


def cmd_list(args):
    data = load(args.root)
    if not data["versions"]:
        print("no versions yet")
    for v in data["versions"]:
        mark = " (base)" if v["id"] == data["base"] else ""
        print(f"{v['id']}{mark} {v['created']} \"{v['name']}\" [{v['reason']}] {len(v['changes'])} change(s): {v['note']}")
    n = len(unreleased(data))
    print(f"unreleased: {n} change(s) on top of {data['base'] or 'nothing'}")
    return 0


def cmd_show(args):
    data = load(args.root)
    v = find_version(data, args.id)
    print(f"{v['id']} \"{v['name']}\" ({v['created']}, {v['reason']}), parent {v['parent'] or 'none'}")
    print(f"note: {v['note']}")
    for rel, h in v["files"].items():
        print(f"  file {rel} {h[:12] if h != 'directory' else h}")
    for cid in v["changes"]:
        c = next((c for c in data["changes"] if c["id"] == cid), None)
        if c:
            print(f"  {c['id']} {c['kind']}{'/' + c['level'] if c.get('level') else ''} {c['source']}: {c['summary']}{' [reverted]' if c.get('reverted') else ''}")
    return 0


# ---------- diff ----------

def headings_of(path):
    p = Path(path)
    if p.suffix.lower() in {".md", ".tex", ".txt"}:
        out = []
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line.strip()) or re.match(r"^\\(?:chapter|section|subsection)\*?\{(.+)\}", line.strip())
            if m:
                out.append(m.group(1))
        return out
    return None


def heading_summary(root, a_file, b_file):
    ha, hb = headings_of(a_file), headings_of(b_file)
    if ha is not None and hb is not None:
        return {"removed": [h for h in ha if h not in hb], "added": [h for h in hb if h not in ha]}
    script = SKILLS / "vp-medium-word" / "scripts" / "docx_inspect.py"
    if script.exists() and str(a_file).lower().endswith(".docx") and str(b_file).lower().endswith(".docx"):
        r = subprocess.run([sys.executable, str(script), "diff-outline", str(a_file), str(b_file)], capture_output=True, text=True, encoding="utf-8")
        if r.returncode == 0:
            try:
                return json.loads(r.stdout)
            except json.JSONDecodeError:
                pass
    return None


def snapshot_draft(root, v):
    return versions_dir(root) / v["id"] / "files" / v["draft"]


def cmd_diff(args):
    data = load(args.root)
    a = find_version(data, args.a)
    if args.b:
        b = find_version(data, args.b)
        fb, label_b, b_file = b["fingerprint"], b["id"], snapshot_draft(args.root, b)
    else:
        fb, label_b, b_file = fingerprint(args.root), "live", inside(args.root, a["draft"])
    diff = compare(a["fingerprint"], fb)
    print(f"{a['id']} -> {label_b}")
    for bucket in ("claims", "citations"):
        d = diff[bucket]
        print(f"{bucket}: +{len(d['added'])} -{len(d['removed'])} ~{len(d['changed'])}")
        for k in ("added", "removed", "changed"):
            if d[k]:
                print(f"  {k}: {', '.join(d[k])}")
    a_file = snapshot_draft(args.root, a)
    if b_file.exists() and a_file.exists():
        hs = heading_summary(args.root, a_file, b_file)
        if hs is None:
            print("headings: not compared (no docx_inspect or unsupported file type)")
        else:
            print(f"headings: {json.dumps(hs, ensure_ascii=False)}")
        if a_file.is_file() and b_file.is_file():
            print("draft file: " + ("identical" if sha256(a_file) == sha256(b_file) else "differs"))
    # The other snapshotted files (chapters, .bib, included files): the draft alone says little for a split thesis.
    b_root = (versions_dir(args.root) / b["id"] / "files") if args.b else Path(args.root)
    others = [rel for rel, digest in a["files"].items() if rel != a["draft"] and digest != "directory"]
    if others:
        changed = [rel for rel in others if not (b_root / rel).is_file() or sha256(b_root / rel) != a["files"][rel]]
        print(f"other snapshotted files: {len(others) - len(changed)} identical, {len(changed)} differ or are gone" + (": " + ", ".join(changed) if changed else ""))
    if not args.b:
        later = {v["id"] for v in data["versions"] if int(v["id"][1:]) > int(a["id"][1:])}
        for c in data["changes"]:
            if (c.get("version") in later or c.get("version") is None) and not c.get("reverted"):
                print(f"  {c['id']} [{c.get('version') or 'unreleased'}] {c['source']}: {c['summary']}")
    return 0


# ---------- restore ----------

def restore_plan(root, data, v):
    discarded = [c for c in data["changes"] if not c.get("reverted") and (c.get("version") is None or int(c["version"][1:]) > int(v["id"][1:]))]
    flagged = compare(v["fingerprint"], fingerprint(root))
    return discarded, flagged


def open_task_names(root):
    base = vp(root) / "tasks"
    if not base.exists():
        return []
    return sorted(p.name for p in base.iterdir() if p.is_dir() and p.name != "archive")


def cmd_restore(args):
    data = load(args.root)
    v = find_version(data, args.id)
    discarded, flagged = restore_plan(args.root, data, v)
    print(f"restore {v['id']} \"{v['name']}\": the draft and .vp/state go back to {v['created']}")
    print(f"changes that would be discarded ({len(discarded)}):")
    for c in discarded:
        print(f"  {c['id']} [{c.get('version') or 'unreleased'}] {c['source']}: {c['summary']}")
    for bucket in ("claims", "citations"):
        items = sorted(set(flagged[bucket]["added"] + flagged[bucket]["removed"] + flagged[bucket]["changed"]))
        print(f"{bucket} to re-verify after restoring ({len(items)}): {', '.join(items) or 'none'}")
    opens = open_task_names(args.root)
    if opens:
        print(f"open tasks that were started against the later state: {', '.join(opens)}; review them after the restore")
    if args.by is None:
        print("preview only: nothing changed. Run again with --by user after the user confirms.")
        return 0
    need_user(args.by)
    draft = v["draft"]
    live = inside(args.root, draft)
    if not live.exists():
        raise SystemExit(f"error: the live draft {draft} is missing; restore it by hand first")
    snap = versions_dir(args.root) / v["id"]
    for rel in v["files"]:
        if not (snap / "files" / rel).exists():
            raise SystemExit(f"error: snapshot is missing {rel}; nothing was changed")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    safety = versions_dir(args.root) / "_safety" / stamp
    safety_files = take_snapshot(args.root, safety, draft, [r for r in v["files"] if r != draft and inside(args.root, r).exists()])
    # Replace the draft and the includes, then the state files.
    for rel in v["files"]:
        src, dst = snap / "files" / rel, inside(args.root, rel)
        try:
            if src.is_dir():
                shutil.rmtree(dst, ignore_errors=True)
            copy_tree(src, dst)
        except PermissionError:
            raise SystemExit(f"error: cannot write {rel}; close it in Word or the editor and retry (the safety snapshot is in .vp/versions/_safety/{stamp}/)")
        if src.is_file() and sha256(src) != sha256(dst):
            raise SystemExit(f"error: restored {rel} does not match the snapshot")
    state = vp(args.root) / "state"
    removed = []
    if (snap / "state").exists():
        for f in state.glob("*.json"):
            if f.name != "versions.json" and not (snap / "state" / f.name).exists():
                f.unlink()
                removed.append(f.name)
        for f in (snap / "state").glob("*.json"):
            shutil.copy2(f, state / f.name)
    for c in discarded:
        c["reverted"] = True
        c["reverted_on"] = str(date.today())
        c["reverted_to"] = v["id"]
    for bucket, kind in (("claims", "claim"), ("citations", "citation")):
        for key in sorted(set(flagged[bucket]["added"] + flagged[bucket]["removed"] + flagged[bucket]["changed"])):
            if not any(r["kind"] == kind and r["id"] == key and not r.get("cleared") for r in data["reverify"]):
                data["reverify"].append({"kind": kind, "id": key, "why": f"differed from {v['id']} when it was restored", "restored_to": v["id"], "cleared": False})
    data["base"] = v["id"]
    data["safety"].append({"at": stamp, "before_restore_to": v["id"], "dir": f".vp/versions/_safety/{stamp}", "files": safety_files})
    save(args.root, data)
    print(f"restored {v['id']}. Safety snapshot of what was replaced: .vp/versions/_safety/{stamp}/")
    if removed:
        print(f"removed state files that did not exist at {v['id']}: {', '.join(removed)} (kept in the safety snapshot)")
    pending = [r for r in data["reverify"] if not r.get("cleared")]
    print(f"{len(pending)} item(s) flagged for re-verification; run `version.py reverify list`. The gate fails until each is cleared.")
    return 0


# ---------- re-verification flags and the gate ----------

def cmd_reverify(args):
    data = load(args.root)
    if args.action == "list":
        rows = [r for r in data["reverify"] if not r.get("cleared")]
        if not rows:
            print("nothing to re-verify")
        for r in rows:
            print(f"{r['kind']}:{r['id']} {r['why']}")
        return 0
    need_user(args.by)
    kind, _, ident = (args.key or "").partition(":")
    if not ident:
        raise SystemExit("error: the key is kind:id, e.g. claim:C3 or citation:smith2020")
    row = next((r for r in data["reverify"] if r["kind"] == kind and r["id"] == ident and not r.get("cleared")), None)
    if row is None:
        raise SystemExit(f"error: {args.key} is not flagged")
    if not args.note or not args.note.strip():
        raise SystemExit("error: say what was re-checked and how (--note)")
    row.update({"cleared": True, "cleared_on": str(date.today()), "note": args.note.strip(), "cleared_by": "user"})
    save(args.root, data)
    print(f"cleared {args.key}")
    return 0


def cmd_gate(args):
    data = load(args.root)
    pending = [f"{r['kind']}:{r['id']}" for r in data["reverify"] if not r.get("cleared")]
    if pending:
        print(f"FAIL items flagged by a restore are not re-verified: {', '.join(pending)}")
        return 1
    print("PASS nothing flagged by a restore is still open (or no restore happened)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("change")
    p.add_argument("action", choices=["add", "list"])
    p.add_argument("--source"); p.add_argument("--summary"); p.add_argument("--kind", default="task"); p.add_argument("--level")
    p.add_argument("--claims"); p.add_argument("--citations"); p.add_argument("--all", action="store_true")
    p.set_defaults(fn=cmd_change)
    p = sub.add_parser("from-task"); p.add_argument("dir"); p.set_defaults(fn=cmd_from_task)
    p = sub.add_parser("remind"); p.add_argument("--before"); p.set_defaults(fn=cmd_remind)
    p = sub.add_parser("config"); p.add_argument("--threshold", type=int); p.set_defaults(fn=cmd_config)
    p = sub.add_parser("cut"); p.add_argument("--name", required=True); p.add_argument("--note", required=True); p.add_argument("--reason", required=True)
    p.add_argument("--by"); p.add_argument("--file"); p.add_argument("--include", action="append"); p.set_defaults(fn=cmd_cut)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    p = sub.add_parser("show"); p.add_argument("id"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("diff"); p.add_argument("a"); p.add_argument("b", nargs="?"); p.set_defaults(fn=cmd_diff)
    p = sub.add_parser("restore"); p.add_argument("id"); p.add_argument("--by"); p.set_defaults(fn=cmd_restore)
    p = sub.add_parser("reverify"); p.add_argument("action", choices=["list", "done"]); p.add_argument("key", nargs="?")
    p.add_argument("--note"); p.add_argument("--by"); p.set_defaults(fn=cmd_reverify)
    sub.add_parser("gate").set_defaults(fn=cmd_gate)
    args = ap.parse_args(argv)
    if args.cmd == "change" and args.action == "add" and not (args.source and args.summary):
        raise SystemExit("error: change add needs --source and --summary")
    return args.fn(args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a Chinese Windows console is GBK; agents read UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
