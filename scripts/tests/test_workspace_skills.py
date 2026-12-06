"""Exercise integrity failures without changing the user's installed skills."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "workspace_skills.py"
spec = importlib.util.spec_from_file_location("workspace_skills", MODULE)
skills = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skills)


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.old = skills.ROOT, skills.LOCK, skills.DEST
        self.addCleanup(self.restore)
        root = Path(self.temp.name)
        skills.ROOT = root
        skills.LOCK = root / "skills.lock.json"
        skills.DEST = root / ".agents/skills"
        self.skill = skills.DEST / "example/SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("---\nname: example\ndescription: Validate example workflows.\n---\nInstructions.\n", encoding="utf-8")
        self.lock = {"sources": [], "local_skills": ["example"], "files": {
            ".agents/skills/example/SKILL.md": hashlib.sha256(self.skill.read_bytes()).hexdigest()}}
        self.save()

    def restore(self):
        skills.ROOT, skills.LOCK, skills.DEST = self.old

    def save(self):
        skills.LOCK.write_text(json.dumps(self.lock), encoding="utf-8")

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return skills.verify()

    def test_valid_installation(self):
        self.assertEqual(self.check(), 0)

    def test_missing_skill_fails(self):
        self.skill.unlink()
        self.assertEqual(self.check(), 1)

    def test_changed_instructions_fail(self):
        self.skill.write_text(self.skill.read_text(encoding="utf-8") + "Changed.\n", encoding="utf-8")
        self.assertEqual(self.check(), 1)

    def test_unrecorded_companion_file_fails(self):
        (self.skill.parent / "new.py").write_text("print('new')", encoding="utf-8")
        self.assertEqual(self.check(), 1)

    def test_duplicate_skill_names_fail(self):
        other = skills.DEST / "other/SKILL.md"
        other.parent.mkdir()
        other.write_bytes(self.skill.read_bytes())
        self.lock["local_skills"].append("other")
        self.lock["files"][".agents/skills/other/SKILL.md"] = hashlib.sha256(other.read_bytes()).hexdigest()
        self.save()
        self.assertEqual(self.check(), 1)


if __name__ == "__main__":
    unittest.main()
