"""Final reports must not silently drop failures or invent missing metrics."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('round3_export',ROOT/'evals/round3/export_results.py')
export=importlib.util.module_from_spec(spec);spec.loader.exec_module(export)


class ExportTests(unittest.TestCase):
    def test_statistics_do_not_write_to_sealed_skill_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            helper=Path(tmp)/'scripts/summarize_runs.py';helper.parent.mkdir()
            helper.write_bytes(export.BENCHMARK_HELPER.read_bytes())
            before={p.relative_to(Path(tmp)).as_posix():p.read_bytes() for p in Path(tmp).rglob('*') if p.is_file()}
            with patch.object(export,'BENCHMARK_HELPER',helper):export.benchmark_statistics([],'with_skill','without_skill')
            after={p.relative_to(Path(tmp)).as_posix():p.read_bytes() for p in Path(tmp).rglob('*') if p.is_file()}
            self.assertEqual(set(before),set(after))

    def test_skill_statistics_use_both_roles_and_preserve_blocked_duration(self):
        rows=[{'arm':'with_skill','case':'labels','repeat':1,'status':'stalled_without_artifact_progress',
            'passed':1,'total':2,'elapsed_seconds':30,'executor_usage':{'total_tokens':10},'requester_usage':{'total_tokens':5}}]
        report=export.benchmark_statistics(rows,'with_skill','without_skill')
        group=report['configurations']['with_skill']
        self.assertEqual(group['statuses'],{'blocked':1})
        self.assertEqual(group['duration_seconds']['missing'],1)
        self.assertEqual(group['total_tokens']['median'],15)

    def test_incomplete_batch_cannot_be_exported_as_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'protocol.json').write_text(json.dumps({'model':'test','reasoning_effort':'high','ai_execution_budget_seconds':{}}))
            (root/'schedule.json').write_text(json.dumps([{'id':'pair-01','case':'rename','arm':'with_skill','repeat':1}]))
            with self.assertRaisesRegex(ValueError,'incomplete'):export.collect(root)

    def test_missing_tokens_and_scope_failures_remain_distinct(self):
        rows=[{'case':'archive_review','arm':'full_control','status':'accepted','passed':2,'total':2,
            'strict_pass':False,'checks':[{'name':'identified_role','passed':True},{'name':'identified_tenant','passed':True}],
            'executor_seconds':10,'pair_seconds':20,'executor_total_tokens':None,'executor_turns':1,
            'scope_violations':['extra.txt'],'requester_write_violations':[],'command_skill_references':['code-review']}]
        g=export.metrics(rows)[0]
        self.assertEqual(g['all_checks_passed'],1)
        self.assertEqual(g['strict_pass'],0)
        self.assertEqual(g['known_defects_hit'],2)
        self.assertIsNone(g['executor_total_tokens_median'])
        self.assertEqual(g['executor_tokens_missing'],1)

    def test_failed_turn_saved_before_raise_is_counted_in_failure_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);job={'id':'pair-01','case':'labels','arm':'full_control','repeat':1}
            def save(path,data):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data),encoding='utf-8')
            save(root/'protocol.json',{'model':'test','reasoning_effort':'high','ai_execution_budget_seconds':{},'frozen_files':{}})
            save(root/'schedule.json',[job])
            old=root/'runs/pair-01'
            save(old/'result.json',{'status':'infrastructure_error','turns':[]})
            save(old/'executor-0.turn-record.json',{'role':'executor','number':0,'seconds':42,'audit':{'usage':{}}})
            attempt=root/'recovery/attempt-01';save(attempt/'schedule.json',[job])
            folder=attempt/'runs/pair-01';grade={'passed':1,'total':1,'checks':[{'name':'test','passed':True}]}
            save(folder/'grade.json',grade)
            save(folder/'result.json',{**job,'status':'accepted','grade':grade,'grader_exit':0,
                'executor_seconds':10,'requester_seconds':5,'pair_seconds':15,'elapsed_seconds':16,
                'scope_violations':[],'requester_write_violations':[],'turns':[],
                'executor_usage':{'total_tokens':None},'requester_usage':{}})
            data=export.collect(root)
            self.assertEqual(data['prior_attempts'][0]['observed_executor_seconds'],42)
            self.assertFalse(data['prior_attempts'][0]['usage_complete'])
            self.assertTrue(data['rows'][0]['recovery_phase'])
            self.assertEqual(data['rows'][0]['source_result'],'recovery/attempt-01/runs/pair-01/result.json')


if __name__=='__main__':unittest.main()
