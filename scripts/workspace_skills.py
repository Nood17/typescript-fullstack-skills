"""Install pinned workspace skills with OpenAI's installer; verify the delivered files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "skills.lock.json"
DEST = ROOT / ".agents" / "skills"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_lock() -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))


def install(helper: Path) -> int:
    if not helper.is_file():
        raise SystemExit(f"Official installer not found: {helper}. Pass --helper with its path.")
    lock = read_lock()
    for source in lock["sources"]:
        missing = [s for s in source["skills"] if not (DEST / s["directory"]).exists()]
        if not missing:
            print(f"SKIP existing: {source['repo']}", flush=True)
            continue
        print(f"INSTALL {source['repo']} @ {source['ref'][:12]}", flush=True)
        ordinary = [s for s in missing if Path(s['path']).name == s['directory']]
        if ordinary:
            subprocess.run([sys.executable, str(helper), "--repo", source["repo"], "--ref", source["ref"],
                            "--path", *[s['path'] for s in ordinary], "--dest", str(DEST),
                            "--method", "download"], check=True)
        for skill in [s for s in missing if s not in ordinary]:
            subprocess.run([sys.executable, str(helper), "--repo", source["repo"], "--ref", source["ref"],
                            "--path", skill["path"], "--name", skill["directory"],
                            "--dest", str(DEST), "--method", "download"], check=True)
    from configure_workspace_skills import apply
    apply()
    return 0


def seal() -> int:
    lock = read_lock()
    lock["files"] = {p.relative_to(ROOT).as_posix(): digest(p)
                     for p in sorted(DEST.rglob("*")) if p.is_file()}
    LOCK.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded {len(lock['files'])} file hashes. Run verify next.")
    return 0


def verify() -> int:
    lock = read_lock()
    issues = []
    names = {}
    expected_dirs = {s["directory"] for src in lock["sources"] for s in src["skills"]}
    expected_dirs.update(lock["local_skills"])
    for folder in sorted(expected_dirs):
        p = DEST / folder / "SKILL.md"
        if not p.is_file():
            issues.append(f"Missing skill: {folder}")
            continue
        text = p.read_text(encoding="utf-8-sig")
        front = re.match(r"\A---\s*\n(.*?)\n---", text, re.S)
        if not front:
            issues.append(f"Invalid frontmatter: {folder}")
            continue
        name = re.search(r"^name:\s*(.+)$", front[1], re.M)
        desc = re.search(r"^description:\s*\S", front[1], re.M)
        if not name or not desc:
            issues.append(f"Missing name/description: {folder}")
            continue
        key = name[1].strip().strip('"\'')
        if key in names:
            issues.append(f"Duplicate name: {key}")
        names[key] = folder
    for rel, expected in lock.get("files", {}).items():
        p = ROOT / rel
        if not p.is_file() or digest(p) != expected:
            issues.append(f"Changed/missing file: {rel}")
    if not lock.get("files"):
        issues.append("No file hashes recorded")
    tracked = set(lock.get("files", {}))
    for folder in expected_dirs:
        for p in (DEST / folder).rglob("*"):
            if p.is_file() and p.relative_to(ROOT).as_posix() not in tracked:
                issues.append(f"Unrecorded file: {p.relative_to(ROOT)}")
    print(f"Skills: {len(names)}/{len(expected_dirs)}; hashed files: {len(tracked)}")
    if issues:
        for item in issues:
            print("FAIL " + item)
        return 1
    print("PASS: installed skill files match the delivery manifest. This is not an application test.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "verify", "list", "seal"))
    parser.add_argument("--helper", type=Path, default=Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) /
                        "skills/.system/skill-installer/scripts/install-skill-from-github.py")
    args = parser.parse_args()
    if args.command == "install":
        return install(args.helper)
    if args.command == "verify":
        return verify()
    if args.command == "seal":
        return seal()
    for source in read_lock()["sources"]:
        for s in source["skills"]:
            print(f"{s['name']}: {source['repo']} @ {source['ref'][:12]}")
    for name in read_lock()["local_skills"]:
        print(f"{name}: workspace-authored")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
