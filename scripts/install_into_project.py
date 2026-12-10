"""Preview or install the bundled skills into an existing project; preserve conflicting files."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from kit_files import bundle_files

ROOT = Path(__file__).resolve().parents[1]
MARKER = "<!-- typescript-fullstack-skills -->"


def plan(source: Path, target: Path) -> tuple[dict[Path, bytes], list[str]]:
    source, target = source.resolve(), target.resolve()
    if source == target:
        return {}, []
    if target == Path(target.anchor):
        raise ValueError("Choose a project directory, not a drive/filesystem root.")
    if not target.is_dir():
        raise ValueError("Target project directory must already exist.")
    desired = {}
    for p in bundle_files(source):
        rel = p.relative_to(source)
        # Benchmarks and published candidate outputs belong to the toolkit,
        # not to an existing team's production project.
        if rel.parts[0] == 'evals':
            continue
        if rel.parts[0] == 'scripts' and rel.as_posix() not in {
            'scripts/workspace_skills.py', 'scripts/configure_workspace_skills.py',
            'scripts/tests/test_workspace_skills.py', 'scripts/skill_index.py'
        }:
            continue
        if len(rel.parts) == 1:
            if p.name == 'AGENTS.md':
                rel = Path('AGENTS.skills-kit.md')
            elif p.name in {'LICENSE', 'THIRD_PARTY_NOTICES.md'}:
                rel = Path('LICENSE.skills-kit' if p.name == 'LICENSE' else 'THIRD_PARTY_NOTICES.skills-kit.md')
            elif p.name != 'skills.lock.json':
                continue
        # Existing real project progress remains the source of truth.
        if rel.as_posix() == 'docs/progress.md' and (target / rel).exists():
            continue
        desired[target / rel] = p.read_bytes()
    conflicts = []
    for p, data in desired.items():
        if p.is_symlink() or not p.resolve().is_relative_to(target):
            conflicts.append(str(p))
        elif p.exists() and (not p.is_file() or p.read_bytes() != data):
            conflicts.append(str(p))
        for parent in p.parents:
            if parent == target:
                break
            if parent.exists() and not parent.is_dir():
                conflicts.append(str(parent))
    agent = target / 'AGENTS.md'
    attr = target / '.gitattributes'
    for p in (agent, attr):
        if p.is_symlink() or (p.exists() and not p.is_file()):
            conflicts.append(str(p))
        elif p.is_file():
            try:
                p.read_bytes().decode('utf-8-sig')
            except UnicodeDecodeError:
                conflicts.append(str(p) + ' (convert to UTF-8 before installation)')
    if conflicts:
        return {}, conflicts
    existing = agent.read_bytes() if agent.exists() else b''
    if MARKER.encode() not in existing:
        block = ('\n\n' + MARKER + '\n'
                 '使用本工具包开展阶段开发时，读取 AGENTS.skills-kit.md；已有项目约定与用户要求优先。\n')
        desired[agent] = existing + block.encode('utf-8')
    existing = attr.read_bytes() if attr.exists() else b''
    if MARKER.encode() not in existing:
        desired[attr] = existing + ('\n# ' + MARKER + '\n.agents/skills/** -text\n').encode()
    return desired, []


def install(source: Path, target: Path, apply: bool = False) -> int:
    desired, conflicts = plan(source, target)
    if conflicts:
        print("Conflicting local files; nothing was written. Review/merge them first:")
        for p in conflicts:
            print(p)
        return 1
    changed = {p: data for p, data in desired.items() if not p.exists() or p.read_bytes() != data}
    print(f"{'APPLY' if apply else 'PREVIEW'}: {len(changed)} files need writing in {target}")
    if apply:
        for p, data in changed.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        print("Installed. Open a new Codex chat in the target project.")
    else:
        print("No files changed. Repeat with --apply to install.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    return install(ROOT, args.project.absolute(), args.apply)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
