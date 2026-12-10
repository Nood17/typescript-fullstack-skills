"""Ablation must preserve controls, remove real packages and repair routing safely."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('round3_ablation',ROOT/'evals/round3/ablation.py')
ablation=importlib.util.module_from_spec(spec);spec.loader.exec_module(ablation)


class AblationTests(unittest.TestCase):
    def test_targeted_matrix_and_balanced_positions(self):
        jobs=ablation.jobs(3)
        self.assertEqual(len(jobs),27)
        counts=Counter((c,a) for c,a,n in jobs)
        self.assertEqual(set(counts.values()),{3})
        self.assertNotIn(('archive_review','no_stack'),counts)
        self.assertNotIn(('rename','no_review'),counts)
        for case,arms in ablation.MATRIX.items():
            positions={arm:[] for arm in arms}
            for repeat in [1,2,3]:
                block=[a for c,a,n in jobs if c==case and n==repeat]
                for arm in arms:positions[arm].append(block.index(arm))
            self.assertTrue(all(sorted(v)==[0,1,2] for v in positions.values()))

    def test_generated_runner_compiles_and_rejects_changed_contract(self):
        source=(ROOT/'evals/round3/run.py').read_text(encoding='utf-8')
        generated=ablation.generated_runner(source)
        compile(generated,'generated.py','exec')
        self.assertNotIn('使用 $beginner-fullstack',generated)
        with self.assertRaises(ValueError):ablation.generated_runner(source.replace("arm=='with_skill'","arm=='different'"))

    def fixture(self,base):
        work=base/'work';frozen=base/'frozen';entries=[];hashes={}
        for name in ['beginner-fullstack','code-review','web-design-guidelines']:
            p=work/'.agents/skills'/name/'SKILL.md';p.parent.mkdir(parents=True)
            text=f'---\nname: {name}\ndescription: test\n---\n'
            if name=='beginner-fullstack':text+='Read [review](../code-review/SKILL.md) or ../web-design-guidelines/SKILL.md\n'
            p.write_bytes(text.encode());rel=p.relative_to(work).as_posix();hashes[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
            entries.append({'name':name,'phase':'test','entry':rel})
        locked={'sources':[{'repo':'example/skills','ref':'a'*40,'skills':[{'directory':n,'name':n,'path':'skills/'+n} for n in ['code-review','web-design-guidelines']]}],
                'local_skills':['beginner-fullstack'],'files':hashes}
        ablation.save_json(work/'skills.lock.json',locked)
        ablation.save_json(frozen/'skill-resources/docs/Skills索引.json',{'entries':entries,'count':3})
        return work,frozen,hashes

    def test_full_control_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);work,frozen,before=self.fixture(base)
            ablation.prepare_condition(work,'full_control',base/'record',frozen)
            after={p.relative_to(work).as_posix():ablation.sha(p) for p in (work/'.agents/skills').rglob('*') if p.is_file()}
            self.assertEqual(before,after)

    def test_review_packages_really_removed_and_routes_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);work,frozen,_=self.fixture(base)
            ablation.prepare_condition(work,'no_review',base/'record',frozen)
            self.assertFalse((work/'.agents/skills/code-review').exists())
            self.assertFalse((work/'.agents/skills/web-design-guidelines').exists())
            entry=(work/'.agents/skills/beginner-fullstack/SKILL.md').read_text(encoding='utf-8')
            self.assertNotIn('../code-review/SKILL.md',entry)
            self.assertNotIn('../web-design-guidelines/SKILL.md',entry)
            index=json.loads((work/'docs/Skills索引.json').read_text(encoding='utf-8'))
            self.assertEqual([e['name'] for e in index['entries']],['beginner-fullstack'])
            lock=json.loads((work/'skills.lock.json').read_text(encoding='utf-8'))
            self.assertFalse(lock['sources'])

    def test_removal_cannot_escape_condition_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=base/'root';root.mkdir();outside=base/'outside';outside.mkdir()
            with self.assertRaises(ValueError):ablation.safe_remove(outside,root)
            self.assertTrue(outside.is_dir())


if __name__=='__main__':unittest.main()
