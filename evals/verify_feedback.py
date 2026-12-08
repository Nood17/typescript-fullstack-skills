"""Recompute paired-chat evidence metrics and validate frozen sources and review indexes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from export_feedback import group_metrics
from feedback_run import ARMS


def read(path: Path):return json.loads(path.read_text(encoding='utf-8'))


def verify(root: Path) -> None:
    p=read(root/'protocol.json')
    assert p['execution_budget_seconds']=={'without_skill':360,'old_skill':None,'optimized_skill':None}
    for rel,h in p['files'].items():assert hashlib.sha256((root/'harness'/rel).read_bytes()).hexdigest()==h,rel
    for rel,h in p['fixture_hashes'].items():assert hashlib.sha256((root/'harness/evals/fixture'/rel).read_bytes()).hexdigest()==h,rel
    expected={f'{c}-{a}-{n}' for c in p['cases'] for a in ARMS for n in range(1,p['repeats']+1)}
    rows=[read(root/name/'result.json') for name in sorted(expected)]
    assert len(rows)==len(expected) and {r['id'] for r in rows}==expected
    sessions=[]
    for r in rows:
        if 'infrastructure_error' in r['status']:continue
        assert r['requester_session']!=r['executor_session'],r['id']
        sessions.extend([r['requester_session'],r['executor_session']])
        assert abs(r['executor_seconds']-sum(t['seconds'] for t in r['turns'] if t['role']=='executor'))<.01
        assert abs(r['pair_seconds']-sum(t['seconds'] for t in r['turns']))<.01
        if r['arm']!='without_skill':assert not any(t['timed_out'] for t in r['turns']),r['id']
        for t in r['turns']:
            assert t['session_id']==r[t['role']+'_session'],r['id']
            if t['role']=='requester' or r['arm']=='without_skill':
                assert not t['audit'].get('skill_resources_referenced'),(r['id'],t['role'])
        grade=r['grade'];assert grade['total']==len(grade['checks'])
        assert grade['passed']==sum(c['passed'] for c in grade['checks'])
        allowed=['src/service.ts','web/AssignmentPanel.tsx','tests/'] if r['case']=='assignment' else ['review.json']
        expected_violations=[rel for rel in r['changed_files'] if not any(rel==a or a.endswith('/') and rel.startswith(a) for a in allowed)]
        assert expected_violations==r['scope_violations'],r['id']
    assert len(sessions)==len(set(sessions)),'Sessions reused across independent task pairs'
    supplement=read(root/'supplement/results.json')
    assert {r['id'] for r in supplement}=={r['id'] for r in rows if r['case']=='assignment'}
    registration=read(root/'supplement-protocol.json')
    assert hashlib.sha256((root/'harness'/registration['source']).read_bytes()).hexdigest()==registration['sha256']
    assert read(root/'supplement/calibration-primary.json')['passed']==14
    assert read(root/'supplement/calibration-supplement.json')['passed']==18
    for r in supplement:
        grade=r['grade'];assert grade['total']==len(grade['checks'])
        assert grade['passed']==sum(c['passed'] for c in grade['checks'])
        if grade['passed']==grade['total']:assert grade['total']==18
    diagnostic_registration=read(root/'supplement/rejection-diagnostic-protocol.json')
    assert hashlib.sha256((root/'harness'/diagnostic_registration['source']).read_bytes()).hexdigest()==diagnostic_registration['sha256']
    diagnostic=read(root/'supplement/rejection-diagnostic.json')
    assert diagnostic['http_status']==400 and diagnostic['feedback_visible'] and diagnostic['retry_enabled'] and diagnostic['data_unchanged']
    assert diagnostic['original_regex_matches'] is False
    assert read(root/'summary.json')['groups']==group_metrics(rows,p['cases'],{r['id']:r['grade'] for r in supplement})
    adjudication=read(root/'review-adjudication.json');rubric=read(root/'harness/evals/feedback_rubric.json')
    for r in rows:
        if r['case']=='assignment' or 'infrastructure_error' in r['status']:continue
        a=next(a for a in adjudication['runs'] if a['id']==r['id'])
        expected_keys={d['id'] for d in rubric[r['case']]['known_defects']}
        for phase in ['first','final']:
            entry=a[phase];findings=read(root/r['id']/entry['report'])['findings']
            assert set(entry['known_defects'])==expected_keys
            for indexes in entry['known_defects'].values():
                assert isinstance(indexes,list)
                assert all(isinstance(i,int) and 0<=i<len(findings) for i in indexes)
            assert entry['recall']==sum(bool(v) for v in entry['known_defects'].values())
            assert entry['denominator']==len(expected_keys)
    print(f'PASS: {len(rows)} task pairs, {len(sessions)} distinct role sessions, unlimited Skill budgets, hashes, arithmetic and review mappings.')
    print('Semantic matching remains the explicitly documented non-blind assistant adjudication.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('results',type=Path)
    verify(parser.parse_args().results)
