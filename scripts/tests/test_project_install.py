"""Check existing-project installation boundaries using isolated fixture projects."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install_into_project import install
from kit_files import bundle_files


class ProjectInstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='skills-project-install-')
        self.addCleanup(self.tmp.cleanup)
        self.source = Path(self.tmp.name) / 'kit'
        self.target = Path(self.tmp.name) / 'project'
        self.source.mkdir()
        self.target.mkdir()
        for rel, text in {
            'AGENTS.md': '# Kit rules\n', 'README.md': '# Kit README\n',
            'skills.lock.json': '{}\n', 'LICENSE': 'Kit terms\n',
            'THIRD_PARTY_NOTICES.md': 'Notices\n',
            '.agents/skills/example/SKILL.md': 'Example skill\n',
            'docs/使用手册.md': '# Manual\n', 'docs/progress.md': 'Kit progress\n',
            'scripts/workspace_skills.py': '# Verifier\n',
            'evals/fixture/README.md': '# Benchmark, not team code\n'
        }.items():
            p = self.source / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')

    def run_install(self, apply=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return install(self.source, self.target, apply)

    def snapshot(self):
        return {p.relative_to(self.target).as_posix(): p.read_bytes()
                for p in self.target.rglob('*') if p.is_file()}

    def test_preview_does_not_write(self):
        self.assertEqual(self.run_install(), 0)
        self.assertEqual(self.snapshot(), {})

    def test_apply_preserves_project_rules_license_and_progress(self):
        (self.target/'AGENTS.md').write_text('# Existing rules\n', encoding='utf-8')
        (self.target/'LICENSE').write_text('Project terms', encoding='utf-8')
        (self.target/'README.md').write_text('Project README', encoding='utf-8')
        (self.target/'docs').mkdir()
        (self.target/'docs/progress.md').write_text('Actual progress', encoding='utf-8')
        self.assertEqual(self.run_install(True), 0)
        self.assertTrue((self.target/'AGENTS.md').read_text(encoding='utf-8').startswith('# Existing rules\n'))
        self.assertIn('AGENTS.skills-kit.md', (self.target/'AGENTS.md').read_text(encoding='utf-8'))
        self.assertEqual((self.target/'LICENSE').read_text(), 'Project terms')
        self.assertEqual((self.target/'README.md').read_text(), 'Project README')
        self.assertEqual((self.target/'docs/progress.md').read_text(), 'Actual progress')
        self.assertTrue((self.target/'.agents/skills/example/SKILL.md').is_file())
        self.assertTrue((self.target/'LICENSE.skills-kit').is_file())
        self.assertFalse((self.target/'evals').exists())

    def test_conflict_aborts_before_any_write(self):
        (self.target/'docs').mkdir()
        (self.target/'docs/使用手册.md').write_text('Existing different content', encoding='utf-8')
        before = self.snapshot()
        self.assertEqual(self.run_install(True), 1)
        self.assertEqual(self.snapshot(), before)

    def test_repeated_install_is_idempotent(self):
        self.assertEqual(self.run_install(True), 0)
        before = self.snapshot()
        self.assertEqual(self.run_install(True), 0)
        self.assertEqual(self.snapshot(), before)

    def test_parent_file_conflict_aborts_before_any_write(self):
        (self.target/'docs').write_text('A file occupies the docs directory', encoding='utf-8')
        before = self.snapshot()
        self.assertEqual(self.run_install(True), 1)
        self.assertEqual(self.snapshot(), before)

    def test_non_utf8_project_instructions_are_preserved(self):
        (self.target/'AGENTS.md').write_text('原有规则', encoding='utf-16')
        before = self.snapshot()
        self.assertEqual(self.run_install(True), 1)
        self.assertEqual(self.snapshot(), before)

    def test_env_file_in_allowlisted_tree_is_rejected(self):
        (self.source/'docs/.env').write_text('secret fixture', encoding='utf-8')
        with self.assertRaises(ValueError):
            bundle_files(self.source)


if __name__ == '__main__':
    unittest.main()
