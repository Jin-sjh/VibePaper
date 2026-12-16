#!/usr/bin/env python3
"""Record and verify sha256 hashes of managed files in .vp/manifest.json.

Content is normalized to LF before hashing so a CRLF checkout does not look like a
user edit. Also compares the version of the installed skills with the version the
project was last set up with. Standard library only.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

USAGE = """Usage (run from the project root):
  python manifest.py hash <key>...     print the hash of each key
  python manifest.py record <key>...   write the current hash of each key into the manifest
  python manifest.py forget <key>...   remove keys from the manifest
  python manifest.py verify            compare every recorded key with the file on disk
  python manifest.py progress          compare the preparation-phase record in .vp/state/workflow-state.md with the artifacts on disk
  python manifest.py version           compare the installed skill version with the one in the manifest
  python manifest.py stamp             write the installed skill version into the manifest

A key is a project-relative path. "<entry file>#vp" means only the managed block of
that file: the lines between the vp:begin and vp:end markers.
"version" prints three lines: installed, recorded, and step, which is one of
none, patch, minor, major (also when nothing is recorded) or downgrade.
Set VP_MANIFEST to use a manifest path other than .vp/manifest.json."""

BLOCK = "#vp"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"


class ManifestError(Exception):
    pass


def manifest_path() -> Path:
    return Path(os.environ.get("VP_MANIFEST", ".vp/manifest.json")).resolve()


def installed_version() -> str:
    if not VERSION_FILE.exists():
        raise ManifestError(f"{VERSION_FILE} not found; reinstall the skills")
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not VERSION_RE.match(version):
        raise ManifestError(f'{VERSION_FILE}: "{version}" is not a major.minor.patch version')
    return version


def step(recorded, installed: str) -> str:
    """Which part of the version differs decides how much an upgrade has to do."""
    if recorded is None:
        return "major"
    if not VERSION_RE.match(recorded):
        raise ManifestError(f'manifest version "{recorded}" is not a major.minor.patch version')
    old = [int(p) for p in recorded.split(".")]
    new = [int(p) for p in installed.split(".")]
    for index, (a, b) in enumerate(zip(old, new)):
        if a != b:
            return "downgrade" if b < a else ["major", "minor", "patch"][index]
    return "none"


def content(key: str):
    is_block = key.endswith(BLOCK)
    file = Path(key[: -len(BLOCK)] if is_block else key)
    if not file.exists():
        return None
    text = file.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not is_block:
        return text
    lines = text.split("\n")
    begin = next((i for i, l in enumerate(lines) if "vp:begin" in l), -1)
    end = next((i for i, l in enumerate(lines) if "vp:end" in l), -1)
    if begin == -1 or end <= begin:
        raise ManifestError(f"{file}: managed block markers not found or out of order")
    return "\n".join(lines[begin + 1 : end]) + "\n"


def file_hash(key: str):
    text = content(key)
    if text is None:
        return None
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_manifest() -> dict:
    path = manifest_path()
    if not path.exists():
        raise ManifestError(f"{path} not found; create it from the manifest template first")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest.setdefault("files", {})
    return manifest


def save_manifest(manifest: dict) -> None:
    manifest_path().write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


PREP = {
    "inventory": [".vp/artifacts/project/inventory.md"],
    "diagnosis": [".vp/artifacts/project/diagnosis.md"],
    "baseline": [".vp/artifacts/project/baseline.md", ".vp/artifacts/project/baseline.json"],
    "claims": [".vp/state/claims.json"],
}


def progress() -> int:
    """The agent writes workflow-state.md by hand and can leave it behind the artifacts. List both, flag a mismatch."""
    state = Path(".vp/state/workflow-state.md")
    record = state.read_text(encoding="utf-8", errors="replace") if state.is_file() else ""
    waiting = "待前置阶段" in record
    present = {k: [p for p in paths if Path(p).is_file()] for k, paths in PREP.items()}
    for k, found in present.items():
        print(f"{'found' if found else 'absent':<8}{k:<10}{', '.join(found)}")
    print(f"record   {'says the preparation phase has not started (待前置阶段)' if waiting else 'does not say it has not started' if record else 'workflow-state.md is missing'}")
    done = [k for k, f in present.items() if f]
    if waiting and done:
        print(f"MISMATCH the record still says 待前置阶段 but these artifacts exist: {done}. Read them, then correct the record before going on.")
        return 1
    if not waiting and record and len(done) < len(PREP):
        print(f"MISMATCH the record does not say the preparation phase is pending, but these have no artifact: {[k for k in PREP if k not in done]}.")
        return 1
    print("The record and the artifacts agree.")
    return 0


def main(argv) -> int:
    command, keys = (argv[0] if argv else None), argv[1:]
    try:
        if command == "hash" and keys:
            for key in keys:
                print(f"{file_hash(key) or 'MISSING'}  {key}")
        elif command == "record" and keys:
            manifest = load_manifest()
            for key in keys:
                value = file_hash(key)
                if value is None:
                    raise ManifestError(f"{key}: file not found")
                manifest["files"][key] = value
                print(f"recorded  {key}")
            save_manifest(manifest)
        elif command == "forget" and keys:
            manifest = load_manifest()
            for key in keys:
                manifest["files"].pop(key, None)
            save_manifest(manifest)
        elif command == "verify" and not keys:
            files = load_manifest()["files"]
            problems = 0
            for key, recorded in files.items():
                current = file_hash(key)
                state = "MISSING" if current is None else "ok" if current == recorded else "CHANGED"
                if state != "ok":
                    problems += 1
                print(f"{state:<8}{key}")
            print(f"{problems} file(s) differ from the manifest." if problems else "All managed files match the manifest.")
            return 1 if problems else 0
        elif command == "progress" and not keys:
            return progress()
        elif command == "version" and not keys:
            installed = installed_version()
            recorded = load_manifest().get("version")
            print(f"installed  {installed}")
            print(f"recorded   {recorded or 'none'}")
            print(f"step       {step(recorded, installed)}")
        elif command == "stamp" and not keys:
            manifest = load_manifest()
            manifest["version"] = installed_version()
            save_manifest(manifest)
            print(f"stamped   {manifest['version']}")
        else:
            print(USAGE, file=sys.stderr)
            return 2
    except (ManifestError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
