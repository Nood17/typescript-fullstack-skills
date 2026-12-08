"""Export scrubbed evidence from a completed A/B batch; never copy auth or databases."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics

from run_ab import CASES, REPO, seed


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True,help='A new empty directory; never overwrite published evidence')
    args=parser.parse_args();base=args.runtime.absolute();out=args.out.absolute()
    rows=json.loads((base/'results.json').read_text(encoding='utf-8'))
    protocol=json.loads((base/'protocol.json').read_text(encoding='utf-8'))
    expected=3*2*protocol['repeats']
    if len(rows)!=expected:raise SystemExit(f'Expected {expected} completed runs, got {len(rows)}')
    if out.exists() and any(out.iterdir()):
        raise SystemExit('Output directory is not empty; choose a new evidence directory.')
    out.mkdir(parents=True,exist_ok=True)
    def scrub(text):
        for old in [str(base).replace('\\','\\\\'),str(base),base.as_posix()]:text=text.replace(old,'EVAL_ROOT')
        text=re.sub(r'postgres(?:ql)?://[^\s\"\']+', 'postgresql://REDACTED_TEST_CONNECTION',text)
        if re.search(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}\b',text):
            raise ValueError('Credential-like text in export; inspect privately before publication')
        return text
    def save(p,obj):p.write_text(scrub(json.dumps(obj,ensure_ascii=False,indent=2)+'\n'),encoding='utf-8')
    save(out/'protocol.json',protocol)
    # Preserve exactly what produced the scores before any later harness changes.
    harness=out/'harness';harness.mkdir(exist_ok=True)
    for rel,key in [('run_ab.py','runner_sha256'),('grader.mjs','grader_sha256'),
                    ('cases.json','cases_sha256'),('review_rubric.json','review_rubric_sha256')]:
        src=REPO/'evals'/rel
        if hashlib.sha256(src.read_bytes()).hexdigest()!=protocol[key]:
            raise ValueError('Harness changed during batch: '+rel)
        shutil.copy2(src,harness/rel)
    for rel,expected_hash in protocol['fixture_hashes'].items():
        src=REPO/'evals/fixture'/rel
        if hashlib.sha256(src.read_bytes()).hexdigest()!=expected_hash:
            raise ValueError('Fixture changed during batch: '+rel)
        dest=harness/'fixture'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    for name in ['oracle-assignment.json','oracle-persistence.json','exploratory-findings.json']:
        if (base/name).is_file():save(out/name,json.loads((base/name).read_text(encoding='utf-8')))
    baselines={}
    for case in CASES:
        p=base/'export-seeds'/case
        if not (p/'TASK.md').exists():
            p.mkdir(parents=True,exist_ok=True);seed(p,case,base/'toolchain')
        baselines[case]=p
    for row in sorted(rows,key=lambda r:r['id']):
        folder=out/row['id'];folder.mkdir(exist_ok=True)
        # CLI command display can double Windows separators. Normalize path extraction
        # in analysis without changing any experimental prompt, task or grading rule.
        original_paths=row['audit']['skill_paths_referenced_in_commands']
        paths=sorted({name for c in row['audit']['commands'] for name in re.findall(r'skills[/\\]+([\w-]+)[/\\]+SKILL\.md',c['command'])})
        if paths!=original_paths:row['audit']['original_path_parser_result']=original_paths
        row['audit']['skill_paths_referenced_in_commands']=paths
        save(folder/'result.json',row)
        (folder/'final.md').write_text(scrub(row['audit']['final'])+'\n',encoding='utf-8')
        work=base/'runs'/row['id']/'project'
        if (work/'review.json').is_file():
            (folder/'review.json').write_text(scrub((work/'review.json').read_text(encoding='utf-8')),encoding='utf-8')
        patch=[]
        omitted=[]
        for rel in row['changed_files']:
            if not (rel.startswith(('src/','web/','tests/')) or rel=='review.json'):continue
            if rel.startswith('tests/.vite/'):
                omitted.append(rel);continue
            before=baselines[row['case']]/rel;after=work/rel
            a=before.read_text(encoding='utf-8').splitlines(True) if before.is_file() else []
            b=after.read_text(encoding='utf-8').splitlines(True) if after.is_file() else []
            patch.extend(difflib.unified_diff(a,b,fromfile='before/'+rel,tofile='after/'+rel))
        (folder/'candidate.patch').write_text(scrub(''.join(patch)),encoding='utf-8')
        if omitted:save(folder/'omitted_generated_files.json',{'reason':'Vite generated cache omitted from code patch; full path list remains in result.json','files':omitted})
    groups=[]
    for case in CASES:
        for arm in ['without_skill','with_skill']:
            data=[r for r in rows if r['case']==case and r['arm']==arm]
            groups.append({'case':case,'arm':arm,'runs':len(data),
                'median_seconds':statistics.median(r['duration_seconds'] for r in data),
                'timeouts':sum(r['timed_out'] for r in data),
                'completed_in_budget_runs':sum(not r['timed_out'] and r['exit_code']==0 for r in data),
                'scope_clean_runs':sum(not r['scope_violations'] for r in data),
                'usage_observed_runs':sum(bool(r['audit']['usage']) for r in data),
                'functional_all_pass_runs':sum(r['grade'].get('passed')==r['grade'].get('total') for r in data) if case!='review' else None,
                'successful_functional_runs':sum(not r['timed_out'] and r['exit_code']==0 and not r['scope_violations'] and r['grade'].get('passed')==r['grade'].get('total') for r in data) if case!='review' else None,
                'input_tokens':sum(r['audit']['usage'].get('input_tokens',0) for r in data),
                'cached_input_tokens':sum(r['audit']['usage'].get('cached_input_tokens',0) for r in data),
                'output_tokens':sum(r['audit']['usage'].get('output_tokens',0) for r in data),
                'skill_paths_referenced':sorted({s for r in data for s in r['audit']['skill_paths_referenced_in_commands']})})
    save(out/'summary.json',{'protocol':{k:protocol[k] for k in ['date','model','reasoning_effort','cli_version','windows_sandbox','skills_commit','timeout_seconds','workers']},'groups':groups,'review_adjudication':'Requires separate evidence-based classification against review_rubric.json; seed checks are not recall scores.'})
    print('Exported',len(rows),'runs to',out)


if __name__=='__main__':main()
