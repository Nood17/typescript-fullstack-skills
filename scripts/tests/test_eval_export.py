"""Public-evidence redaction must preserve valid JSON and handle Windows quoting."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evals'))
from export_feedback import scrub_tree, scrub_text


class ExportTests(unittest.TestCase):
    def test_redaction_preserves_json_quotes_and_repeated_windows_separators(self):
        base=Path('C:/eval-box-123')
        payload={'command':'echo "postgresql://test:dummy@localhost/testdb"',
                 'paths':[r'C:\eval-box-123\runs\case',r'C:\\eval-box-123\\runs\\case','C:/eval-box-123/runs/case']}
        cleaned=scrub_tree(payload,base)
        self.assertEqual(json.loads(json.dumps(cleaned)),cleaned)
        self.assertEqual(cleaned['command'],'echo "postgresql://REDACTED_TEST_CONNECTION"')
        self.assertTrue(all(p.startswith('EVAL_ROOT') for p in cleaned['paths']))
        self.assertNotIn('dummy',json.dumps(cleaned))

    def test_credential_like_values_are_rejected_before_publication(self):
        with self.assertRaises(ValueError):scrub_text('ghp_'+'a'*40,Path('C:/eval-box-123'))


if __name__=='__main__':unittest.main()
