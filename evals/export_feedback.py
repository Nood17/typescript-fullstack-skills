"""Publish scrubbed paired-chat evidence without changing the frozen experiment."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics

from feedback_run import REPO, ARMS, seed_case, parse_decision


def scrub_text(value: str, base: Path) -> str:
    pattern=r'[/\\]+'.join(re.escape(part) for part in base.as_posix().split('/'))
    value=re.sub(pattern,'EVAL_ROOT',value,flags=re.IGNORECASE)
    value=re.sub(r'postgres(?:ql)?://[^\s\"\']+','postgresql://REDACTED_TEST_CONNECTION',value)
    if re.search(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}\b',value):raise ValueError('Credential-like content; inspect privately')
    return value


def scrub_tree(value, base: Path):
    if isinstance(value,str):return scrub_text(value,base)
    if isinstance(value,list):return [scrub_tree(v,base) for v in value]
    if isinstance(value,dict):return {scrub_text(k,base) if isinstance(k,str) else k:scrub_tree(v,base) for k,v in value.items()}
    return value


def group_metrics(rows: list[dict], cases: list[str], supplement: dict | None=None) -> list[dict]:
    def requester_accepted(row):
        replies=[t for t in row.get('turns',[]) if t['role']=='requester']
        if not replies:return False
        try:return parse_decision(replies[-1]['message'])['decision']=='accept'
        except (ValueError,KeyError):return False
    groups=[]
    for case in cases:
        for arm in ARMS:
            data=[r for r in rows if r['case']==case and r['arm']==arm]
            timed=[r for r in data if r.get('status')!='infrastructure_error']
            turns=[t for r in data for t in r.get('turns',[])]
            grade_pass=lambda r: bool(r.get('grade',{}).get('total')) and r['grade'].get('passed')==r['grade']['total']
            groups.append({'case':case,'arm':arm,'pairs':len(data),
                'accepted':sum(r['status']=='accepted' for r in data),
                'requester_accepted':sum(requester_accepted(r) for r in data),
                'budget_exhausted':sum(r['status']=='executor_budget_exhausted' for r in data),
                'infrastructure_errors':sum('infrastructure_error' in r['status'] for r in data),
                'stalled':sum(r['status']=='stalled_without_artifact_progress' for r in data),
                'median_executor_seconds':statistics.median(r['executor_seconds'] for r in timed) if timed else None,
                'median_requester_seconds':statistics.median(r['requester_seconds'] for r in timed) if timed else None,
                'median_pair_seconds':statistics.median(r['pair_seconds'] for r in timed) if timed else None,
                'accepted_within_360_executor_seconds':sum(r['status']=='accepted' and r['executor_seconds']<=360 for r in data),
                'monitored_scope_clean':sum('scope_violations' in r and not r['scope_violations'] for r in data),
                'requester_file_scope_clean':sum('requester_write_violations' in r and not r['requester_write_violations'] for r in data),
                'review_data_unchanged':sum(r.get('database_unchanged') is True for r in data) if case!='assignment' else None,
                'functional_all_pass':sum(grade_pass(r) for r in data) if case=='assignment' else None,
                'supplement_functional_all_pass':sum(bool(supplement.get(r['id'],{}).get('total')) and supplement[r['id']]['passed']==supplement[r['id']]['total'] for r in data) if case=='assignment' and supplement is not None else None,
                'executor_turns':sum(t['role']=='executor' for t in turns),
                'requester_turns':sum(t['role']=='requester' for t in turns),
                'feedback_rework_turns':sum(max(0,sum(t['role']=='executor' for t in r.get('turns',[]))-1) for r in data),
                'usage_observed_turns':sum(bool(t['audit']['usage']) for t in turns),
                'input_tokens':sum(t['audit']['usage'].get('input_tokens',0) for t in turns),
                'cached_input_tokens':sum(t['audit']['usage'].get('cached_input_tokens',0) for t in turns),
                'output_tokens':sum(t['audit']['usage'].get('output_tokens',0) for t in turns),
                'executor_skill_resources':sorted({p for t in turns if t['role']=='executor' for p in t['audit'].get('skill_resources_referenced',[])})})
    return groups


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();base=args.runtime.absolute();out=args.out.absolute()
    protocol=json.loads((base/'protocol-feedback.json').read_text(encoding='utf-8'))
    rows=json.loads((base/'results-feedback.json').read_text(encoding='utf-8'))
    expected={f'{c}-{a}-{n}' for c in protocol['cases'] for a in ARMS for n in range(1,protocol['repeats']+1)}
    if {r['id'] for r in rows}!=expected or len(rows)!=len(expected):raise SystemExit('Batch incomplete or duplicated')
    if out.exists() and any(out.iterdir()):raise SystemExit('Evidence output must be a new empty directory')
    sources={REPO/rel:expected_hash for rel,expected_hash in protocol['files'].items()}
    sources.update({REPO/'evals/fixture'/rel:h for rel,h in protocol['fixture_hashes'].items()})
    for src,h in sources.items():
        if hashlib.sha256(src.read_bytes()).hexdigest()!=h:raise SystemExit('Frozen source changed: '+str(src))
    out.mkdir(parents=True,exist_ok=True)
    def scrub(value: str) -> str:
        return scrub_text(value,base)
    def save(path,obj):path.write_text(json.dumps(scrub_tree(obj,base),ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='')
    save(out/'protocol.json',protocol)
    for src in sources:
        dest=out/'harness'/src.relative_to(REPO);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    for name in ['calibration-assignment.json','calibration-review.json','calibration-review_transfer.json','excluded-startup.json']:
        if (base/name).is_file():save(out/name,json.loads((base/name).read_text(encoding='utf-8')))
    probe=json.loads((base/'probe-persistent-results.json').read_text(encoding='utf-8'))
    save(out/'probe-summary.json',{k:probe[k] for k in ['distinct_sessions','resumed_context','executor_shell_and_write']})
    supplement=json.loads((base/'supplement/results.json').read_text(encoding='utf-8'))
    assert {r['id'] for r in supplement}=={r['id'] for r in rows if r['case']=='assignment'},'Every assignment must receive the same supplement'
    registration=json.loads((base/'supplement-protocol.json').read_text(encoding='utf-8'))
    source=REPO/registration['source']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==registration['sha256']
    destination=out/'harness'/registration['source'];destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
    save(out/'supplement-protocol.json',registration)
    supplemental_dir=out/'supplement';supplemental_dir.mkdir()
    for p in (base/'supplement').glob('*.json'):save(supplemental_dir/p.name,json.loads(p.read_text(encoding='utf-8')))
    diagnostic=json.loads((base/'supplement/rejection-diagnostic-protocol.json').read_text(encoding='utf-8'))
    source=REPO/diagnostic['source'];assert hashlib.sha256(source.read_bytes()).hexdigest()==diagnostic['sha256']
    destination=out/'harness'/diagnostic['source'];destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
    baselines={}
    for case in protocol['cases']:
        path=base/'export-feedback-seeds'/case
        if not (path/'TASK.md').is_file():path.mkdir(parents=True,exist_ok=True);seed_case(path,case,base/'toolchain')
        baselines[case]=path
    for row in sorted(rows,key=lambda r:r['id']):
        dest=out/row['id'];dest.mkdir()
        dialogue=['# '+row['id'],'',f"Status: {row['status']}",'']
        for t in row.get('turns',[]):
            resources=set()
            for command in t['audit']['commands']:
                resources.update(re.findall(r'skills[/\\]+([\w-]+[/\\]+(?:SKILL\.md|references[/\\]+[\w.-]+\.md))',command['command']))
            t['audit']['skill_resources_referenced']=sorted({re.sub(r'[/\\]+','/',p) for p in resources})
            dialogue.extend([f"## {t['role']} / turn {t['number']}",'',f"Session: {t['session_id']}; seconds: {t['seconds']}; exit: {t['exit_code']}; timeout: {t['timed_out']}",'',t['message'],''])
            prompt=base/'runs'/row['id']/f"{t['role']}-{t['number']}.prompt.txt"
            (dest/f"{t['role']}-{t['number']}.prompt.txt").write_text(scrub(prompt.read_text(encoding='utf-8')),encoding='utf-8',newline='')
        save(dest/'result.json',row)
        (dest/'dialogue.md').write_text(scrub('\n'.join(dialogue)),encoding='utf-8',newline='')
        work=base/'runs'/row['id']/'executor';patch=[];omitted=[]
        for rel in row.get('changed_files',[]):
            if not (rel.startswith(('src/','web/','tests/')) or rel=='review.json'):continue
            if rel.startswith('tests/.vite/'):
                omitted.append(rel);continue
            before=baselines[row['case']]/rel;after=work/rel
            a=before.read_text(encoding='utf-8').splitlines(True) if before.is_file() else []
            b=after.read_text(encoding='utf-8').splitlines(True) if after.is_file() else []
            patch.extend(difflib.unified_diff(a,b,fromfile='before/'+rel,tofile='after/'+rel))
        (dest/'candidate.patch').write_text(scrub(''.join(patch)),encoding='utf-8',newline='')
        if omitted:save(dest/'omitted-generated-files.json',{'files':omitted})
        if (work/'review.json').is_file():(dest/'review.json').write_text(scrub((work/'review.json').read_text(encoding='utf-8')),encoding='utf-8',newline='')
        for p in (base/'runs'/row['id']).glob('executor-*.review.json'):
            (dest/p.name).write_text(scrub(p.read_text(encoding='utf-8')),encoding='utf-8',newline='')
    save(out/'summary.json',{'groups':group_metrics(rows,protocol['cases'],{r['id']:r['grade'] for r in supplement}),'review_recall':'Requires separate first/final semantic adjudication against frozen rubric. Raw grader totals do not measure recall.'})
    print('Exported',len(rows),'paired tasks, frozen source and dialogue evidence to',out)


if __name__=='__main__':main()
