"""Explicit release allowlist shared by the packager and project installer."""
from pathlib import Path

ROOT_FILES = {"README.md", "AGENTS.md", ".gitignore", ".gitattributes", "skills.lock.json",
              "LICENSE", "THIRD_PARTY_NOTICES.md", "VERSION"}
TREES = (".agents/skills", "docs", "scripts", "evals")


def bundle_files(root: Path) -> list[Path]:
    files = [root / name for name in ROOT_FILES if (root / name).is_file()]
    for prefix in TREES:
        files.extend(p for p in (root / prefix).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts
                     and p.suffix not in {".pyc", ".pyo"})
    for p in files:
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Refusing symlink or external file: {p}")
        if p.name.startswith('.env') and not p.name.endswith('.example'):
            raise ValueError(f"Environment data is not releasable: {p}")
    return sorted(set(files), key=lambda p: p.relative_to(root).as_posix())
