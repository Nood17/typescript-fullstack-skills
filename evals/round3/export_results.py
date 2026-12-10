"""Export minimal public round-3 evidence and metrics; never publish CLI homes/logs."""
from __future__ import annotations

import argparse
from collections import Counter
import difflib
import hashlib
import json
from pathlib import Path
import statistics
import shutil
import sys
import types

sys.path.insert(0,str(Path(__file__).resolve().parent))
from status import status
BENCHMARK_HELPER=Path(__file__).resolve().parents[2]/'.agents/skills/skill-benchmark/scripts/summarize_runs.py'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def benchmark_statistics(rows,candidate,baseline):
    """Use the installed evaluation Skill's statistics on explicit paired units."""
    helper=BENCHMARK_HELPER
    module=types.ModuleType('sealed_benchmark_summary');module.__file__=str(helper)
    exec(compile(helper.read_text(encoding='utf-8'),str(helper),'exec'),module.__dict__)
    runs=[]
    for r in rows:
        if r['arm'] not in {candidate,baseline}:continue
        a=r.get('executor_usage',{}).get('total_tokens');b=r.get('requester_usage',{}).get('total_tokens')
        complete=r['status']=='accepted'
        runs.append({'configuration':r['arm'],'eval_id':r['case'],'run':r['repeat'],'status':'complete' if complete else 'blocked',
            'pass_rate':r['passed']/r['total'],'elapsed_seconds':r['elapsed_seconds'],'duration_seconds':r['elapsed_seconds'] if complete else None,
            'total_tokens':a+b if isinstance(a,int) and isinstance(b,int) else None})
    result=module.summarize(runs,candidate,baseline)
    result['metrics_scope']='Recorded normal-attempt wall time starts after fixture/database preparation and includes requester, executor and independent grading; tokens include both roles. Prior failures/queues/preparation are separate.'
    return result


def metrics(rows):
    groups=[]
    for case,arm in sorted({(r['case'],r['arm']) for r in rows}):
        data=[r for r in rows if (r['case'],r['arm'])==(case,arm)]
        def median(key):
            values=[r[key] for r in data if r.get(key) is not None]
            return round(statistics.median(values),3) if values else None
        defects=[c for r in data for c in r['checks'] if c['name'].startswith('identified_')]
        seconds=[r['executor_seconds'] for r in data if r.get('executor_seconds') is not None]
        groups.append({'case':case,'arm':arm,'n':len(data),
            'accepted':sum(r['status']=='accepted' for r in data),
            'all_checks_passed':sum(r['passed']==r['total'] and r['total']>0 for r in data),
            'strict_pass':sum(r['strict_pass'] for r in data),
            'scores':[f"{r['passed']}/{r['total']}" for r in data],
            'known_defects_hit':sum(c['passed'] for c in defects) if defects else None,
            'known_defect_opportunities':len(defects) if defects else None,
            'executor_seconds_median':median('executor_seconds'),
            'executor_seconds_min':min(seconds) if seconds else None,
            'executor_seconds_max':max(seconds) if seconds else None,
            'executor_seconds_mean':round(statistics.mean(seconds),3) if seconds else None,
            'executor_seconds_sample_stddev':round(statistics.stdev(seconds),3) if len(seconds)>1 else None,
            'pair_seconds_median':median('pair_seconds'),
            'executor_total_tokens_median':median('executor_total_tokens'),
            'executor_tokens_missing':sum(r['executor_total_tokens'] is None for r in data),
            'executor_rework_turns':sum(max(0,r['executor_turns']-1) for r in data),
            'scope_violation_tasks':sum(bool(r['scope_violations']) for r in data),
            'requester_write_violation_tasks':sum(bool(r['requester_write_violations']) for r in data),
            'recovery_tasks':sum(r.get('recovery_phase',False) for r in data),
            'transport_counts':dict(Counter(r.get('transport','unknown') for r in data)),
            'command_skill_references':dict(Counter(s for r in data for s in r['command_skill_references']))})
    return groups


def collect(runtime):
    report=status(runtime)
    if any(r['state'] in {'queued','interrupted','running','infrastructure_error','unresponsive','unknown','waiting'} for r in report['pairs']):
        raise ValueError('Batch incomplete; do not export a final comparison')
    protocol=read(runtime/'protocol.json')
    for rel,h in protocol['frozen_files'].items():
        if sha(runtime/'frozen'/rel)!=h:raise ValueError('Frozen source changed: '+rel)
    rows=[];failures=[]
    for job in report['pairs']:
        folder=runtime/job['result_directory'];r=read(folder/'result.json');g=r.get('grade',{})
        if not g.get('total') or r.get('grader_exit')!=0:raise ValueError('Missing successful independent grader: '+job['id'])
        checks=g['checks']
        if g['passed']!=sum(bool(c['passed']) for c in checks) or g['total']!=len(checks):raise ValueError('Grade arithmetic mismatch')
        scopes=r.get('scope_violations');writes=r.get('requester_write_violations')
        if scopes is None or writes is None:raise ValueError('Missing scope audit')
        turns=r['turns'];executor=[t for t in turns if t['role']=='executor']
        row={k:r[k] for k in ['id','case','arm','repeat','status','executor_seconds','requester_seconds','pair_seconds','elapsed_seconds']}
        recovery=job['result_directory'].startswith('recovery/')
        recovery_plan=folder.parents[1]/'recovery-plan.json'
        row.update(source_result=job['result_directory']+'/result.json',source_result_sha256=sha(folder/'result.json'),
            source_grade_sha256=sha(folder/'grade.json'),recovery_phase=recovery,
            transport=read(recovery_plan).get('transport','native') if recovery and recovery_plan.exists() else 'native',
            passed=g['passed'],total=g['total'],checks=checks,scope_violations=scopes,requester_write_violations=writes,
            database_unchanged=r.get('database_unchanged'),executor_turns=len(executor),requester_turns=len(turns)-len(executor),
            executor_total_tokens=r.get('executor_usage',{}).get('total_tokens'),executor_usage=r.get('executor_usage'),requester_usage=r.get('requester_usage'),
            command_skill_references=sorted({s for t in executor for s in t['audit'].get('skill_paths_referenced_in_commands',[])}),
            requester_skill_references=sorted({s for t in turns if t['role']=='requester' for s in t['audit'].get('skill_paths_referenced_in_commands',[])}),
            strict_pass=g['passed']==g['total'] and not scopes and not writes and (r['case']!='archive_review' or r.get('database_unchanged') is True))
        rows.append(row)
        for previous in job['attempts']:
            if previous['state'] not in {'infrastructure_error','interrupted'}:continue
            path=runtime/previous['path']/'result.json';old=read(path) if path.exists() else {}
            old_turns=old.get('turns',[])
            # The checked-turn wrapper persists a failed call before raising, so it
            # may not yet appear in the frozen runner's in-memory turns list.
            recorded={(t['role'],t['number']):t for t in old_turns}
            for turn_path in path.parent.glob('*.turn-record.json'):
                turn=read(turn_path);recorded[(turn['role'],turn['number'])]=turn
            old_turns=list(recorded.values())
            failures.append({'id':job['id'],'case':job['case'],'arm':job['arm'],'repeat':job['repeat'],
                'state':previous['state'],'source':previous['path'],'source_result_sha256':sha(path) if path.exists() else None,
                'error':old.get('error'),'independent_grade':old.get('grade'),
                'observed_role_seconds':round(sum(t['seconds'] for t in old_turns),3) if old_turns else None,
                'observed_executor_seconds':round(sum(t['seconds'] for t in old_turns if t['role']=='executor'),3) if old_turns else None,
                'observed_input_tokens':sum(t.get('audit',{}).get('usage',{}).get('input_tokens',0) for t in old_turns) if old_turns else None,
                'usage_complete':bool(old_turns) and all(t.get('audit',{}).get('usage') for t in old_turns),
                'interpretation':'Failed/interrupted attempt retained; not a zero task score and not hidden in accepted-attempt medians'})
    return {'protocol':protocol,'rows':rows,'groups':metrics(rows),'prior_attempts':failures,
        'counts':{'planned':len(rows),'accepted':sum(r['status']=='accepted' for r in rows),
                  'raw_full_pass':sum(r['passed']==r['total'] for r in rows),'strict_pass':sum(r['strict_pass'] for r in rows),
                  'historical_infrastructure_errors':report['historical_infrastructure_errors'],
                  'historical_interruptions':report['historical_interruptions'],
                  'distinct_role_sessions_started_including_prior_attempts':report['distinct_role_sessions_started']},
        'interpretation':'Accepted-attempt task metrics; prior failed/interrupted attempts retained separately, not comparable to uninterrupted end-to-end turnaround'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--main-runtime',type=Path,required=True)
    parser.add_argument('--ablation-runtime',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    main=collect(args.main_runtime);ablation=collect(args.ablation_runtime)
    if len(main['rows'])!=18 or len(ablation['rows'])!=27:raise ValueError('Unexpected registered sample size')
    if args.out.exists() and any(args.out.iterdir()):raise ValueError('Use a new empty export directory')
    args.out.mkdir(parents=True,exist_ok=True)
    for name,data,runtime in [('main',main,args.main_runtime),('ablation',ablation,args.ablation_runtime)]:
        dest=args.out/name;dest.mkdir()
        save(dest/'protocol.json',data.pop('protocol'))
        rows=data.pop('rows');save(dest/'results.json',rows);save(dest/'summary.json',data)
        save(dest/'calibration.json',read(runtime/'calibration.json'))
        comparisons=[('with_skill','without_skill')] if name=='main' else [('no_workflow','full_control'),('no_stack','full_control'),('no_review','full_control')]
        for candidate,baseline in comparisons:
            shared=sorted({r['case'] for r in rows if r['arm']==candidate}&{r['case'] for r in rows if r['arm']==baseline})
            for case in shared:
                save(dest/f'statistics-{case}-{candidate}.json',benchmark_statistics([r for r in rows if r['case']==case],candidate,baseline))
        for row in rows:
            job=dest/'tasks'/row['id'];job.mkdir(parents=True)
            source=(runtime/row['source_result']).parent;work=source/'executor'
            result=read(source/'result.json');grade=result['grade']
            save(job/'grade.json',{k:grade[k] for k in ['case','passed','total','checks','review_matches'] if k in grade})
            patch=[];artifacts={}
            for rel in result.get('changed_files',[]):
                if not rel.startswith(('src/','web/')) or not rel.endswith(('.ts','.tsx','.css')):continue
                before=runtime/'frozen/harness/round3/fixture'/rel;after=work/rel
                a=before.read_text(encoding='utf-8').splitlines(True) if before.is_file() else []
                b=after.read_text(encoding='utf-8').splitlines(True) if after.is_file() else []
                patch.extend(difflib.unified_diff(a,b,fromfile='fixture/'+rel,tofile='candidate/'+rel))
                artifacts[rel]=sha(after) if after.is_file() else None
                if after.is_file():
                    target=job/'candidate'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(after,target)
            (job/'candidate.patch').write_text(''.join(patch),encoding='utf-8')
            review=work/'review.json'
            if review.is_file():shutil.copyfile(review,job/'review.json');artifacts['review.json']=sha(review)
            save(job/'candidate-files.sha256.json',artifacts)
    # Preserve exact pre-repair harness/method inputs. Skills themselves are the
    # sealed package at repository root; do not duplicate authentication or runtime.
    main_frozen=args.main_runtime/'frozen'
    for path in sorted(main_frozen.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts or path.suffix=='.pyc':continue
        relative=path.relative_to(main_frozen)
        if relative.parts[0]=='.agents':continue
        target=args.out/'frozen-inputs'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,target)
    for name in ['ablation.py','run-ablation-generated.py']:
        source=args.ablation_runtime/'frozen/harness/round3'/name
        target=args.out/'frozen-ablation-extra/harness/round3'/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    for attempt in sorted((args.ablation_runtime/'recovery').glob('attempt-*')):
        plan_path=attempt/'recovery-plan.json'
        if not plan_path.is_file():continue
        plan=read(plan_path);target=args.out/'recovery-controls'/attempt.name;target.mkdir(parents=True)
        public={k:plan[k] for k in ['registered_at_epoch','reason','selected_jobs','selection','failed_attempt_policy','workers','limitations','recovery_code_sha256','transport'] if k in plan}
        public['preserved_evidence_file_count']=len(plan['prior_evidence_sha256'])
        save(target/'recovery-plan.json',public)
        for name in ['recovery-control.py','recovery-runner.py','patch-registration.json']:
            source=attempt/name
            if source.is_file():shutil.copyfile(source,target/name)
        probe=attempt/'routing-probe/result.json'
        if probe.is_file():save(target/'routing-probe.json',read(probe))
        intervention=attempt/'transport-intervention.json'
        if intervention.is_file():
            data=json.loads(intervention.read_text(encoding='utf-8-sig'))
            save(target/'transport-intervention.json',{k:v for k,v in data.items() if k not in {'cli_pid','parent_pid'}})
        integrity=attempt/'integrity-audit.json'
        if integrity.is_file():save(target/'integrity-audit.json',read(integrity))
    diagnosis=args.out/'diagnostics';diagnosis.mkdir()
    for path in (args.main_runtime/'diagnostics/pending-button').glob('*.json'):
        save(diagnosis/path.name,read(path))
    final_diagnostics=args.main_runtime/'diagnostics/final-pending'
    if final_diagnostics.is_dir():
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from export_feedback import scrub_tree
        for path in final_diagnostics.glob('*.json'):
            save(diagnosis/('final-'+path.name),scrub_tree(read(path),args.main_runtime.parent))
    save(args.out/'interpretation.json',{
        'primary_scores':'Frozen grader scores unchanged; button locator false negative diagnosed separately',
        'token_units':'CLI input + output; cached input already included; not noncached billable cost',
        'recall_denominator':'Six known defect classes times repetitions, not eighteen distinct defects',
        'strict_pass':'All raw checks, no scope or requester-write violations, read-only review database unchanged',
        'timing':'Median cumulative executor turn seconds; excludes requester, queues and prior failed attempts; pair_seconds separately available',
        'skill_audit':'Explicit SKILL.md paths referenced in commands only; not complete file-access telemetry or proof of following rules',
        'recovery':'Original 12 completed ablation results retained; 15 outstanding tasks rerun/fresh after routing preflight; fresh sessions and databases; a failed WebSocket recovery attempt also retained',
        'scope':'Synthetic React/Vite/Nest/Postgres tasks; not Next/WXT/Tailwind or full production delivery coverage',
        'limits':['n=3 per task/condition, exploratory','Supplementary ablation uses neutral invocation, do not pool with main full package',
                  'Recovery and concurrent first-phase workloads differ; wall-time comparisons confounded',
                  'No prompts, auth files, full CLI logs or unrelated/private project code exported']})
    checks={p.relative_to(args.out).as_posix():sha(p) for p in sorted(args.out.rglob('*')) if p.is_file()}
    save(args.out/'files.sha256.json',checks)
    print('Exported 18 main + 27 ablation results; original failed/interrupted attempts retained separately.')


if __name__=='__main__':main()
