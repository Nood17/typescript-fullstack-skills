"""Behavioral invariants for paired-chat evaluation isolation and budgets."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evals'))
from feedback_run import remaining_budget, select_method_docs, parse_decision


class FeedbackProtocolTests(unittest.TestCase):
    def test_both_skill_conditions_have_no_execution_time_limit(self):
        for arm in ['old_skill','optimized_skill']:
            self.assertIsNone(remaining_budget(arm,0))
            self.assertIsNone(remaining_budget(arm,100000))
        self.assertEqual(remaining_budget('without_skill',150),210)
        self.assertEqual(remaining_budget('without_skill',361),0)

    def test_only_method_documents_can_reach_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for rel in ['docs/技术与架构.md','docs/实测报告.md','docs/使用手册.md',
                        'docs/templates/功能规格.md','docs/results/answers.md']:
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture',encoding='utf-8')
            selected={p.relative_to(root).as_posix() for p in select_method_docs(root)}
            self.assertEqual(selected,{'docs/技术与架构.md','docs/templates/功能规格.md'})

    def test_feedback_requires_explicit_decision_and_message(self):
        self.assertEqual(parse_decision('{"decision":"request_changes","message":"缺少运行证据","acceptance_evidence":"未覆盖"}')['decision'],'request_changes')
        with self.assertRaises(ValueError):parse_decision('{"message":"已完成"}')
        with self.assertRaises(ValueError):parse_decision('{"decision":"accept","message":"","acceptance_evidence":""}')


if __name__=='__main__':unittest.main()
