"""Performance reporting must preserve unknown metrics and comparison direction."""
import importlib.util
from pathlib import Path
import unittest
import sys

sys.dont_write_bytecode = True

MODULE = Path(__file__).resolve().parents[2]/'.agents/skills/skill-benchmark/scripts/summarize_runs.py'
spec = importlib.util.spec_from_file_location('benchmark_summary', MODULE)
summary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary)


class BenchmarkSummaryTests(unittest.TestCase):
    def test_missing_tokens_are_not_inferred_from_output_characters(self):
        rows=[{'configuration':'with_skill','status':'complete','execution_metrics':{'output_chars':800}}]
        result=summary.summarize(rows,'with_skill','without_skill')
        self.assertIsNone(result['configurations']['with_skill']['total_tokens']['mean'])
        self.assertEqual(result['configurations']['with_skill']['total_tokens']['missing'],1)

    def test_delta_uses_named_conditions_not_input_order(self):
        rows=[{'configuration':'baseline','status':'complete','pass_rate':0.5,'duration_seconds':10,'total_tokens':100},
              {'configuration':'candidate','status':'complete','pass_rate':1,'duration_seconds':15,'total_tokens':120}]
        result=summary.summarize(rows,'candidate','baseline')
        self.assertEqual(result['delta_candidate_minus_baseline']['pass_rate'],0.5)
        self.assertEqual(result['delta_candidate_minus_baseline']['duration_seconds'],5)

    def test_timeout_is_retained_and_has_no_invented_completion_time(self):
        result=summary.summarize([{'configuration':'with_skill','status':'timeout','elapsed_seconds':360}], 'with_skill','without_skill')
        group=result['configurations']['with_skill']
        self.assertEqual(group['statuses'],{'timeout':1})
        self.assertIsNone(group['duration_seconds']['mean'])
        self.assertEqual(group['elapsed_seconds']['mean'],360)

    def test_invalid_rates_and_duplicate_runs_are_rejected(self):
        with self.assertRaises(ValueError):summary.summarize([{'configuration':'a','pass_rate':1.1}], 'a','b')
        with self.assertRaises(ValueError):summary.summarize([{'configuration':'a','eval_id':1,'run':1}]*2,'a','b')


if __name__=='__main__':unittest.main()
