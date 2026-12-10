"""Index generation rejects ambiguous names and preserves source aliases."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import skill_index


class IndexTests(unittest.TestCase):
    def fixture(self, root, directory='local-name', name='local-name'):
        p=root/'.agents/skills'/directory/'SKILL.md';p.parent.mkdir(parents=True)
        p.write_text(f'---\nname: {name}\ndescription: >-\n  First line\n  second line\n---\nBody\n',encoding='utf-8')
        return {'sources':[{'repo':'example/skills','ref':'a'*40,'skills':[{'path':'skills/upstream-name','directory':directory,'name':name,'upstream_name':'upstream-name'}]}],'local_skills':[]}

    def test_index_records_alias_and_folded_description(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);lock=self.fixture(root)
            index=skill_index.build_index(root,lock)
            self.assertEqual(index['entries'][0]['description'],'First line second line')
            self.assertEqual(index['entries'][0]['source']['upstream_name'],'upstream-name')
            md=skill_index.markdown(index,root,root/'docs/Skills索引.md')
            self.assertIn('../.agents/skills/local-name/SKILL.md',md)

    def test_directory_name_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);lock=self.fixture(root,name='different')
            with self.assertRaises(ValueError):skill_index.build_index(root,lock)

    def test_duplicate_registration_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);lock=self.fixture(root);lock['local_skills']=['local-name']
            with self.assertRaises(ValueError):skill_index.build_index(root,lock)

    def test_unregistered_skill_is_not_silently_omitted(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);lock=self.fixture(root)
            other=root/'.agents/skills/unregistered/SKILL.md';other.parent.mkdir();other.write_text('unregistered')
            with self.assertRaises(ValueError):skill_index.build_index(root,lock)


if __name__=='__main__':unittest.main()
