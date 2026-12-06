#!/usr/bin/env python3
"""Detect what the paper workflow can use and name the fallback for what is missing.

Prints one line per tool: name, status (found/missing), detail, and the degradation
that applies when it is missing. `--json` prints the same as JSON. Exit code is 0
always: a missing tool is a degradation to report, not an error. Standard library only.
"""
import json
import shutil
import socket
import subprocess
import sys

NETWORK_HOST = ("doi.org", 443)

DEGRADATION = {
    "python": "No scripts can run: every hard gate falls back to a human verification record (same format as human-confirmed citations: evidence file + confirmed_by: user).",
    "network": "Citation verification and number lookup cannot run online: citation gate needs a human verification record per citation.",
    "pandoc": "No text mirror: the agent reads the source file directly for diagnosis; precision drops, tell the user.",
    "latex": "No LaTeX compile: LaTeX automatic checks fall back to a manual checklist.",
    "word": "No Word automation: Word style/numbering audit falls back to a manual checklist.",
    "git": "No version history: backups rely on timestamped copies only.",
}


def which_any(*names):
    for name in names:
        path = shutil.which(name)
        if path:
            return name, path
    return None, None


def check_network() -> tuple:
    try:
        with socket.create_connection(NETWORK_HOST, timeout=4):
            return True, f"{NETWORK_HOST[0]}:{NETWORK_HOST[1]} reachable"
    except OSError as error:
        return False, f"{NETWORK_HOST[0]}:{NETWORK_HOST[1]} unreachable ({error.__class__.__name__})"


def check_word() -> tuple:
    if sys.platform != "win32":
        return False, "not Windows"
    try:
        import winreg  # type: ignore

        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CLSID"):
            return True, "Word.Application registered (COM automation available if Word is installed)"
    except OSError:
        return False, "Word.Application not registered"


def run_version(command) -> str:
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=10)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr).strip() else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def detect() -> list:
    results = []

    def add(name, found, detail):
        results.append(
            {"tool": name, "status": "found" if found else "missing", "detail": detail, "degradation": None if found else DEGRADATION[name]}
        )

    add("python", True, f"Python {sys.version.split()[0]}")
    ok, detail = check_network()
    add("network", ok, detail)
    name, path = which_any("pandoc")
    add("pandoc", bool(name), f"{run_version([path, '--version'])}" if name else "pandoc not on PATH")
    name, path = which_any("latexmk", "xelatex", "pdflatex", "lualatex")
    add("latex", bool(name), f"{name} at {path}" if name else "no latexmk/xelatex/pdflatex/lualatex on PATH")
    ok, detail = check_word()
    add("word", ok, detail)
    name, path = which_any("git")
    add("git", bool(name), run_version([path, "--version"]) if name else "git not on PATH")
    return results


def main(argv) -> int:
    results = detect()
    if "--json" in argv:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0
    for item in results:
        print(f"{item['tool']:<8}{item['status']:<9}{item['detail']}")
        if item["degradation"]:
            print(f"        fallback: {item['degradation']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
