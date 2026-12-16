#!/usr/bin/env python3
"""Repository self-check: skills, the Engine table, the upstream map and links must agree.

Run from anywhere: python tools/check.py. Exit code 1 when any problem is found.
Standard library only.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
# Written in this repo; every other skill must have a row in UPSTREAM.md.
OWN = {"vp-onboard", "vp-workflow-setup", "vp-rule-intake", "vp-medium-word", "vp-scope", "vp-literature", "vp-claims", "vp-study-design", "vp-inventory", "vp-propose", "vp-verify", "vp-archive", "vp-citation-check", "vp-ai-ledger", "vp-fix", "vp-restructure", "vp-issue-capture", "vp-respond", "vp-submit", "vp-defense", "vp-assemble", "vp-alternatives", "vp-medium-latex", "vp-version", "vp-grilling", "vp-brainstorming", "vp-verification-before-completion"}
# Wording that only works on one agent, or leaks the code edition's paths into the paper edition.
BANNED = [
    (re.compile(r"\bSkill tool\b"), 'agent-specific wording "Skill tool"'),
    (re.compile(r"\bAskUserQuestion\b"), 'agent-specific tool "AskUserQuestion"'),
    (re.compile(r"\bTodoWrite\b"), 'agent-specific tool "TodoWrite"'),
    (re.compile(r"\bsuperpowers:[a-z-]+"), 'upstream skill reference "superpowers:..."'),
    (re.compile(r"\.viberigor/"), 'code-edition path ".viberigor/" (paper edition uses ".vp/")'),
    (re.compile(r"`vr-[a-z0-9-]+`"), 'code-edition skill name "vr-..."'),
    (re.compile(r"viberigor:(begin|end)"), "code-edition managed block marker"),
]
# Files that legitimately mention code-edition names (the coexistence rules and tests).
BANNED_EXEMPT = {"skills/vp-onboard/references/project-contract.md", "skills/vp-onboard/SKILL.md", "skills/vp-onboard/references/installation.md"}

errors = []


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def fail(path: Path, message: str) -> None:
    errors.append(f"{rel(path)}: {message}")


def without_fences(text: str) -> str:
    return re.sub(r"^([ \t]*)(```|~~~)[\s\S]*?^\1\2[ \t]*$", "", text, flags=re.M)


def main() -> int:
    skill_dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    names = {p.name for p in skill_dirs}

    # 1. Directory name, frontmatter name and naming rules.
    for directory in skill_dirs:
        file = directory / "SKILL.md"
        if not file.exists():
            fail(directory, "missing SKILL.md")
            continue
        front = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", file.read_text(encoding="utf-8"))
        block = front.group(1) if front else ""
        match = re.search(r"^name:\s*(.+?)\s*$", block, re.M)
        name = match.group(1) if match else None
        if name != directory.name:
            fail(file, f'frontmatter name "{name}" does not match directory "{directory.name}"')
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", directory.name) or len(directory.name) > 64:
            fail(file, "name must be lowercase letters, digits and single hyphens, at most 64 characters")
        if not directory.name.startswith("vp-"):
            fail(file, 'skill name must start with "vp-"')
        if not re.search(r"^description:\s*\S", block, re.M):
            fail(file, "missing description")

    # 2. Engine table: every skill named exists iff its status is 可用; 待建 skills must not exist yet.
    engine = SKILLS / "vp-onboard" / "references" / "engine.md"
    rows = re.findall(r"^\| [^|]+ \| `(vp-[a-z0-9-]+)` \| (可用|待建 \d+) \|", engine.read_text(encoding="utf-8"), re.M)
    listed = {skill for skill, _ in rows}
    for skill, status in rows:
        if status == "可用" and skill not in names:
            fail(engine, f'"{skill}" is marked 可用 but is not in skills/')
        if status.startswith("待建") and skill in names:
            fail(engine, f'"{skill}" exists in skills/ but is marked {status}; mark it 可用')
    for skill in names - listed:
        fail(engine, f'skill "{skill}" is in skills/ but not in the Engine table')

    # 3. UPSTREAM.md lists exactly the vendored skills.
    upstream = ROOT / "UPSTREAM.md"
    mapped = set(re.findall(r"^\| `(vp-[a-z0-9-]+)` \|", upstream.read_text(encoding="utf-8"), re.M))
    for skill in names - OWN:
        if skill not in mapped:
            fail(upstream, f'vendored skill "{skill}" has no row')
    for skill in mapped - names:
        fail(upstream, f'row for "{skill}", which is not in skills/')

    # 4. Version file and the upgrade note for it.
    version_file = SKILLS / "vp-onboard" / "VERSION"
    version = version_file.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(version_file, f'"{version}" is not major.minor.patch')
    notes = (SKILLS / "vp-onboard" / "references" / "upgrade-notes.md").read_text(encoding="utf-8")
    if not re.search(rf"^## {re.escape(version)}\s*$", notes, re.M):
        fail(version_file, f"upgrade-notes.md has no section for {version}")

    # 5. Relative links, banned wording.
    for file in sorted(ROOT.rglob("*.md")):
        if any(part in {".git", "node_modules"} for part in file.parts) or rel(file).startswith("docs/"):
            continue
        text = without_fences(file.read_text(encoding="utf-8"))
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:|#", target):
                continue
            path = (file.parent / target.split("#")[0]).resolve()
            if not path.exists():
                fail(file, f"broken link: {target}")
        if rel(file).startswith("skills/") and rel(file) not in BANNED_EXEMPT:
            for pattern, message in BANNED:
                if pattern.search(text):
                    fail(file, message)

    # 7. Every script prints UTF-8: on a Chinese Windows console the default is GBK and agents read mojibake.
    for file in sorted(SKILLS.glob("*/scripts/*.py")):
        if 'reconfigure(encoding="utf-8")' not in file.read_text(encoding="utf-8"):
            fail(file, 'script does not set stdout to UTF-8 (sys.stdout.reconfigure(encoding="utf-8") in __main__)')

    # 6. Skills referenced by name in skill text must exist or be in the Engine table.
    for file in sorted(SKILLS.rglob("*.md")):
        text = without_fences(file.read_text(encoding="utf-8"))
        for skill in set(re.findall(r"`(vp-[a-z0-9-]+)`", text)):
            if skill not in names and skill not in listed:
                fail(file, f'references unknown skill "{skill}"')

    for error in errors:
        print(error)
    print(f"{len(errors)} problem(s)." if errors else f"OK: {len(names)} skill(s) checked.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
