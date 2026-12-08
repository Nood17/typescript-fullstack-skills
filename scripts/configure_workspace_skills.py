"""Apply the documented local skill adaptations without overwriting unknown edits."""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Reviewable source files also travel with project installations.
LOCAL_SOURCE = ROOT / "docs/skill-patches/local"
FILES = {p.relative_to(LOCAL_SOURCE).as_posix(): p.read_text(encoding="utf-8")
         for p in sorted(LOCAL_SOURCE.rglob("*")) if p.is_file()}
if not FILES:
    raise RuntimeError("Missing maintained local skill sources: docs/skill-patches/local")



def apply() -> None:
    lock_path = ROOT / "skills.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    upstream = lock["upstream_files"]
    adaptations = []
    # Check all targets before changing any of them.
    for rel, body in FILES.items():
        target = ROOT / ".agents/skills" / rel
        if target.exists() and target.read_bytes() != body.encode("utf-8"):
            key = target.relative_to(ROOT).as_posix()
            if hashlib.sha256(target.read_bytes()).hexdigest() not in {upstream.get(key), lock.get("files", {}).get(key)}:
                raise SystemExit(f"Refusing to overwrite locally edited file: {target}")
    for rel, body in FILES.items():
        target = ROOT / ".agents/skills" / rel
        key = target.relative_to(ROOT).as_posix()
        if key in upstream:
            if target.read_bytes() != body.encode("utf-8"):
                original = ROOT / "docs/skill-patches/upstream" / rel
                source = original if original.is_file() else target
                if hashlib.sha256(source.read_bytes()).hexdigest() != upstream[key]:
                    raise SystemExit(f"Missing verified upstream original for patch: {rel}")
                patch = ''.join(difflib.unified_diff(source.read_text(encoding="utf-8").splitlines(True),
                                                    body.splitlines(True), fromfile="upstream/" + rel,
                                                    tofile="workspace/" + rel))
                p = ROOT / "docs/skill-patches" / (rel.split('/')[0] + ".patch")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(patch, encoding="utf-8")
            adaptations.append({"path": key, "upstream_sha256": upstream[key],
                                "reason": "Scoped lifecycle routing, version-aware references, risk-based checks and optional tools/services; see docs/research/Skills选型更新-2026-12-08.md"})
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="")
    lock["local_adaptations"] = adaptations
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Configured {len(FILES)} local skill files; {len(adaptations)} upstream adaptations.")


if __name__ == "__main__":
    apply()
