"""Recompute published metrics and check evidence hashes; not a semantic review judge."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import statistics


def read(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify(root: Path) -> None:
    protocol=read(root/'protocol.json')
    for name,key in [('run_ab.py','runner_sha256'),('grader.mjs','grader_sha256'),
                     ('cases.json','cases_sha256'),('review_rubric.json','review_rubric_sha256')]:
        assert hashlib.sha256((root/'harness'/name).read_bytes()).hexdigest()==protocol[key],name
    for rel,expected in protocol['fixture_hashes'].items():
        assert hashlib.sha256((root/'harness/fixture'/rel).read_bytes()).hexdigest()==expected,rel
    cases=read(root/'harness/cases.json')
    expected={f'{case}-{arm}-{repeat}' for case in cases for arm in ['with_skill','without_skill']
              for repeat in range(1,protocol['repeats']+1)}
    rows=[read(root/name/'result.json') for name in sorted(expected)]
    assert {r['id'] for r in rows}==expected
    for r in rows:
        grade=r['grade']
        assert grade['passed']==sum(bool(c['passed']) for c in grade['checks']),r['id']
        assert grade['total']==len(grade['checks']),r['id']
        allowed=cases[r['case']]['allowed']
        violations=[p for p in r['changed_files'] if not any(p==a or a.endswith('/') and p.startswith(a) for a in allowed)]
        assert violations==r['scope_violations'],r['id']
        if r['arm']=='without_skill':assert not r['audit']['skill_paths_referenced_in_commands'],r['id']
        assert (root/r['id']/'candidate.patch').is_file(),r['id']
    for g in read(root/'summary.json')['groups']:
        data=[r for r in rows if r['case']==g['case'] and r['arm']==g['arm']]
        assert g['runs']==len(data)
        assert g['median_seconds']==statistics.median(r['duration_seconds'] for r in data)
        assert g['timeouts']==sum(r['timed_out'] for r in data)
        assert g['scope_clean_runs']==sum(not r['scope_violations'] for r in data)
        assert g['completed_in_budget_runs']==sum(not r['timed_out'] and r['exit_code']==0 for r in data)
        assert g['usage_observed_runs']==sum(bool(r['audit']['usage']) for r in data)
        for name in ['input_tokens','cached_input_tokens','output_tokens']:
            assert g[name]==sum(r['audit']['usage'].get(name,0) for r in data)
        if g['case']!='review':
            assert g['functional_all_pass_runs']==sum(r['grade']['passed']==r['grade']['total'] for r in data)
            assert g['successful_functional_runs']==sum(not r['timed_out'] and r['exit_code']==0 and not r['scope_violations'] and r['grade']['passed']==r['grade']['total'] for r in data)
    adjudication=read(root/'review-adjudication.json')
    known={d['id'] for d in read(root/'harness/review_rubric.json')['known_defects']}
    reviews={r['id'] for r in rows if r['case']=='review'}
    assert {r['id'] for r in adjudication['runs']}==reviews
    for r in adjudication['runs']:
        findings=read(root/r['id']/'review.json')['findings']
        assert set(r['known_defects'])==known
        for key,index in r['known_defects'].items():
            assert index is None or 0<=index<len(findings),(r['id'],key)
        for extra in r['additional_findings']:
            assert 0<=extra['finding_index']<len(findings)
        assert r['known_recall']==sum(i is not None for i in r['known_defects'].values())
    print(f'PASS: {len(rows)} run records, frozen harness hashes, metrics, scopes and review mappings consistent.')
    print('This checks arithmetic and traceability; semantic adjudication remains an explicitly documented assistant review.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    verify(parser.parse_args().results)
