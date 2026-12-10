"""Regression coverage for stale progress and append-only recovery."""
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'evals/round3'))


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'evals/round3' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RecoveryTests(unittest.TestCase):
    def fixture(self, root):
        (root / 'protocol.json').write_text(json.dumps({'model': 'test', 'reasoning_effort': 'high', 'ai_execution_budget_seconds': {}}))
        jobs = [{'id': f'pair-{i:02}', 'case': 'labels', 'arm': 'full_control', 'repeat': i} for i in range(1, 4)]
        (root / 'schedule.json').write_text(json.dumps(jobs))
        first = root / 'runs/pair-01'; first.mkdir(parents=True)
        (first / 'result.json').write_text(json.dumps({'status': 'accepted', 'grade': {'passed': 25, 'total': 25}}))
        second = root / 'runs/pair-02'; second.mkdir()
        return jobs

    def test_directory_without_live_coordinator_is_interrupted(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.fixture(root)
            report = status.status(root)
            self.assertEqual(report['state_counts'], {'accepted': 1, 'interrupted': 1, 'queued': 1})
            self.assertEqual(report['finished_pairs'], 1)

    def test_dead_pid_cannot_be_made_running_by_fresh_heartbeat(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.fixture(root)
            (root / 'coordinator.json').write_text(json.dumps({'pid': 0, 'state': 'running', 'active_pairs': ['pair-02'], 'heartbeat_epoch': 99999999999}))
            self.assertEqual(status.status(root)['pairs'][1]['state'], 'interrupted')

    def test_completed_recovery_keeps_historical_failure_visible(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); jobs = self.fixture(root)
            (root/'runs/pair-02/result.json').write_text(json.dumps({'status':'infrastructure_error'}))
            attempt = root/'recovery/attempt-01'; attempt.mkdir(parents=True)
            (attempt/'schedule.json').write_text(json.dumps([jobs[1]]))
            p=attempt/'runs/pair-02';p.mkdir(parents=True)
            (p/'result.json').write_text(json.dumps({'status':'accepted','grade':{'passed':25,'total':25}}))
            report=status.status(root)
            self.assertEqual(report['pairs'][1]['state'],'accepted')
            self.assertEqual(report['pairs'][1]['attempt_count'],2)
            self.assertEqual(report['historical_infrastructure_errors'],1)

    def test_process_visibility_denied_is_unknown_not_interrupted(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'coordinator.json').write_text(json.dumps({'pid':123,'state':'running','process_identity':'born','active_pairs':['pair-02'],'heartbeat_epoch':99999999999}))
            with patch.object(status,'process_identity',side_effect=PermissionError('denied')):
                self.assertEqual(status.status(root)['pairs'][1]['state'],'unknown')

    def test_stale_heartbeat_is_unresponsive_even_with_live_process(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'coordinator.json').write_text(json.dumps({'pid':123,'state':'running','process_identity':'born','active_pairs':['pair-02'],'heartbeat_epoch':0}))
            with patch.object(status,'process_identity',return_value='born'):
                self.assertEqual(status.status(root)['pairs'][1]['state'],'unresponsive')

    def test_pid_reuse_does_not_count_as_running(self):
        status = load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'coordinator.json').write_text(json.dumps({'pid':123,'state':'running','process_identity':'old','active_pairs':['pair-02'],'heartbeat_epoch':99999999999}))
            with patch.object(status,'process_identity',return_value='new'):
                self.assertEqual(status.status(root)['pairs'][1]['state'],'interrupted')

    def test_new_coordinator_marks_live_and_closed_states(self):
        status=load('status')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            tracker=status.Coordinator(root)
            try:
                tracker.activate('pair-02')
                self.assertEqual(status.status(root)['pairs'][1]['state'],'running')
                tracker.finish('pair-02')
                self.assertEqual(status.status(root)['pairs'][1]['state'],'waiting')
            finally:tracker.close()
            self.assertEqual(status.status(root)['pairs'][1]['state'],'interrupted')

    def test_pending_selection_does_not_repeat_accepted_results(self):
        recovery = load('recover')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.fixture(root)
            self.assertEqual([j['id'] for j in recovery.pending_jobs(root)], ['pair-02','pair-03'])

    def test_failed_cli_response_checked_before_json_parsing(self):
        recovery = load('recover')
        with self.assertRaisesRegex(RuntimeError, 'routing'):
            recovery.validate_turn({'exit_code':1,'message':'','session_id':None}, 'workspace routing discovery failed')

    def test_new_main_runner_preserves_transport_error_before_json_parsing(self):
        runner=load('run')
        result={'exit_code':1,'message':'','session_id':None,'audit':{'errors':[{'message':'workspace routing discovery failed'}]}}
        with self.assertRaisesRegex(RuntimeError,'routing.*JSON parsing skipped'):
            runner.validate_cli_turn(result)

    def test_http_recovery_uses_same_official_endpoint_and_model(self):
        import tomllib
        recovery=load('recover')
        original='model = "gpt-6.1-sol"\nmodel_reasoning_effort = "high"\n'
        config=tomllib.loads(recovery.cli_config(original,'http'))
        self.assertEqual(config['model'],'gpt-6.1-sol')
        provider=config['model_providers'][config['model_provider']]
        self.assertEqual(provider['base_url'],'https://chatgpt.com/backend-api/codex')
        self.assertTrue(provider['requires_openai_auth'])
        self.assertFalse(provider['supports_websockets'])
        self.assertEqual(recovery.cli_config(original,'native'),original)

    def test_recovery_cannot_hide_quality_failure_by_selecting_it_again(self):
        recovery=load('recover')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'runs/pair-02/result.json').write_text(json.dumps({'status':'accepted','grade':{'passed':1,'total':25}}))
            self.assertEqual([j['id'] for j in recovery.pending_jobs(root)],['pair-03'])

    def test_probe_config_failure_does_not_leave_temporary_auth(self):
        recovery=load('recover')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'runtime';root.mkdir();self.fixture(root)
            (root/'protocol.json').write_text(json.dumps({'model':'test','reasoning_effort':'high','ai_execution_budget_seconds':{},'frozen_files':{}}))
            (root/'cli-home').mkdir();(root/'cli-home/config.toml').write_text('model = "test"\n')
            origin=Path(tmp)/'login';origin.mkdir();(origin/'auth.json').write_text('{"fixture":true}')
            original_write=Path.write_text
            def fail_config(path,*args,**kwargs):
                if path.name=='config.toml' and 'recovery' in path.parts:raise PermissionError('fixture config failure')
                return original_write(path,*args,**kwargs)
            with patch.object(recovery.sys,'argv',['recover','--runtime',str(root),'--toolchain',str(Path(tmp)/'unused')]),patch.dict(recovery.os.environ,{'CODEX_HOME':str(origin)}),patch.object(Path,'write_text',fail_config):
                with self.assertRaisesRegex(PermissionError,'fixture config failure'):recovery.main()
            self.assertEqual(list((root/'recovery').rglob('auth.json')),[])

    def test_new_freeze_excludes_published_answers_and_progress(self):
        runner=load('run')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'kit';base=Path(tmp)/'runtime';base.mkdir()
            sources={'evals/round3/fixture/package.json':'{}',
                'evals/round3/evidence/old-answer.txt':'previous answer',
                'evals/round3/progress-snapshots/status.json':'{}',
                '.agents/skills/example/SKILL.md':'example',
                'docs/templates/example.md':'template','docs/Skills索引.md':'index',
                'docs/Skills索引.json':'{}','docs/全流程Skill分工.md':'routing'}
            sources.update({'evals/'+n:'{}' for n in ['run_ab.py','feedback_run.py','cases.json','postgres.mjs']})
            sources.update({p:'method' for p in runner.METHODS})
            for rel,content in sources.items():
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content,encoding='utf-8')
            skill='.agents/skills/example/SKILL.md'
            (root/'skills.lock.json').write_text(json.dumps({'files':{skill:hashlib.sha256((root/skill).read_bytes()).hexdigest()}}))
            with patch.object(runner,'REPO',root):frozen=runner.freeze(base)
            self.assertTrue((frozen/'harness/round3/fixture/package.json').exists())
            self.assertFalse((frozen/'harness/round3/evidence').exists())
            self.assertFalse((frozen/'harness/round3/progress-snapshots').exists())

    def test_history_protects_source_but_ignores_dependency_cache(self):
        recovery=load('recover')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);work=root/'runs/pair-01/executor'
            source=work/'src/service.ts';cache=work/'node_modules/.vite/deps/_metadata.json'
            source.parent.mkdir(parents=True);cache.parent.mkdir(parents=True)
            source.write_text('original source');cache.write_text('old cache')
            before=recovery.historical_files(root,[root])
            self.assertIn('runs/pair-01/executor/src/service.ts',before)
            self.assertFalse(any('node_modules' in p for p in before))
            cache.write_text('refreshed cache')
            self.assertEqual(recovery.historical_files(root,[root]),before)
            source.write_text('changed source')
            self.assertNotEqual(recovery.historical_files(root,[root]),before)


if __name__ == '__main__':
    unittest.main()
