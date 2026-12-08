"""Validate nested-CLI environment isolation without touching real credentials."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evals'))
from run_ab import isolated_env, validate_reference


class IsolationTests(unittest.TestCase):
    def test_reference_with_published_answers_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen=Path(directory)
            validate_reference(frozen)
            (frozen/'docs').mkdir()
            (frozen/'docs/实测报告.md').write_text('Benchmark answers',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'benchmark answers'):
                validate_reference(frozen)

    def test_desktop_bridges_removed_but_permissions_retained(self):
        source={'CODEX_APP_RUNTIME_CLI_PATH':'desktop-runtime',
                'CODEX_APP_TOOLS_PIPE_PATH':'desktop-pipe',
                'CODEX_THREAD_ID':'parent-chat',
                'CODEX_PERMISSION_PROFILE':'managed-profile',
                'CODEX_SANDBOX_NETWORK_DISABLED':'1','PATH':'example-path'}
        result=isolated_env(source)
        self.assertNotIn('CODEX_APP_RUNTIME_CLI_PATH',result)
        self.assertNotIn('CODEX_APP_TOOLS_PIPE_PATH',result)
        self.assertNotIn('CODEX_THREAD_ID',result)
        self.assertEqual(result['CODEX_PERMISSION_PROFILE'],'managed-profile')
        self.assertEqual(result['CODEX_SANDBOX_NETWORK_DISABLED'],'1')
        self.assertEqual(result['PATH'],'example-path')
        self.assertIn('CODEX_THREAD_ID',source)


if __name__=='__main__':unittest.main()
