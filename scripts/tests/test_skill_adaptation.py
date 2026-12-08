"""Maintain upgrades without overwriting unknown local edits or losing upstream provenance."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import configure_workspace_skills as config


class AdaptationTests(unittest.TestCase):
    def fixture(self,root):
        target=root/'.agents/skills/code-review/SKILL.md';target.parent.mkdir(parents=True)
        target.write_bytes(b'previous delivery\n')
        original=root/'docs/skill-patches/upstream/code-review/SKILL.md';original.parent.mkdir(parents=True)
        original.write_bytes(b'original upstream\n')
        lock={'upstream_files':{'.agents/skills/code-review/SKILL.md':hashlib.sha256(original.read_bytes()).hexdigest()},
              'files':{'.agents/skills/code-review/SKILL.md':hashlib.sha256(target.read_bytes()).hexdigest()}}
        (root/'skills.lock.json').write_text(json.dumps(lock),encoding='utf-8')
        return target

    def test_known_delivery_can_upgrade_using_verified_original_patch(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);target=self.fixture(root)
            with patch.object(config,'ROOT',root),patch.object(config,'FILES',{'code-review/SKILL.md':'new delivery\n'}),contextlib.redirect_stdout(io.StringIO()):
                config.apply()
            self.assertEqual(target.read_bytes(),b'new delivery\n')
            diff=(root/'docs/skill-patches/code-review.patch').read_text(encoding='utf-8')
            self.assertIn('-original upstream',diff)
            self.assertNotIn('-previous delivery',diff)

    def test_unknown_local_edit_aborts_before_any_file_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);target=self.fixture(root);target.write_bytes(b'user edit\n')
            before={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            with patch.object(config,'ROOT',root),patch.object(config,'FILES',{'code-review/SKILL.md':'new delivery\n'}):
                with self.assertRaises(SystemExit):config.apply()
            self.assertEqual(before,{p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()})


if __name__=='__main__':unittest.main()
