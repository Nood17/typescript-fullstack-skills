"""Uniform post-hoc semantic-submit locator check; never changes primary results."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from run_ab import REPO, isolated_env, port, run_db, link_modules


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--calibrate-only',action='store_true')
    parser.add_argument('--active-server',action='store_true')
    parser.add_argument('--diagnostic-rejection',action='store_true')
    args=parser.parse_args();base=args.runtime.absolute();tool=base/'toolchain';out=base/'supplement';out.mkdir(exist_ok=True)
    registration=json.loads((base/'supplement-protocol.json').read_text(encoding='utf-8'))
    grader=REPO/'evals/feedback_semantic_grader.mjs'
    assert hashlib.sha256(grader.read_bytes()).hexdigest()==registration['sha256']
    env=isolated_env(os.environ);env['SKILL_EVAL_TOOLCHAIN']=str(tool);pg=None;pglog=None
    try:
        if args.active_server:
            p=json.loads((base/'protocol-feedback.json').read_text(encoding='utf-8'));pgport=json.loads(p['postgres_ready'])['port']
        else:
            pgport=port();env.update(SKILL_EVAL_PG_PORT=str(pgport),SKILL_EVAL_PG_PASSWORD='assessment-local-only',SKILL_EVAL_PG_DIR=str(base/'pgdata'))
            pglog=(base/'supplement-postgres.log').open('wb')
            pg=subprocess.Popen(['node',str(tool/'postgres.mjs')],cwd=tool,env=env,stdin=subprocess.PIPE,stdout=pglog,stderr=subprocess.STDOUT)
            for _ in range(180):
                time.sleep(.25)
                if pg.poll() is not None:raise RuntimeError('Supplement PostgreSQL startup failed')
                if '"ready":true' in (base/'supplement-postgres.log').read_text(errors='replace'):break
            else:raise RuntimeError('Supplement PostgreSQL not ready')
        admin=f'postgresql://skill_eval_admin:assessment-local-only@127.0.0.1:{pgport}/postgres';env['DATABASE_URL']=admin
        def assess(work,source,output,include_task=True):
            name='skill_eval_supplement_'+str(int(time.time()*1000));run_db(tool,env,'CREATE DATABASE '+name)
            e=env.copy();e.update(DATABASE_URL=admin.rsplit('/',1)[0]+'/'+name,API_PORT=str(port()),WEB_PORT=str(port()))
            command=['node',str(source),str(work)]+(['assignment'] if include_task else [])+[str(output)]
            subprocess.run(command,env=e,cwd=tool,check=True,capture_output=True,timeout=180)
            return json.loads(output.read_text(encoding='utf-8'))
        if args.diagnostic_rejection:
            diagnostic=REPO/'evals/feedback_rejection_diagnostic.mjs'
            registration={'kind':'post_hoc_targeted_diagnostic','case':'assignment-optimized_skill-2',
                'reason':'Semantic-locator supplement returns 17/18; rejection text is specific but lacks the old regex keywords.',
                'source':'evals/feedback_rejection_diagnostic.mjs','sha256':hashlib.sha256(diagnostic.read_bytes()).hexdigest(),
                'primary_and_supplement_scores_unchanged':True,'assertions':['HTTP 400','visible specific error instruction','submit enabled for retry','database data unchanged','original regex mismatch']}
            (out/'rejection-diagnostic-protocol.json').write_text(json.dumps(registration,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
            result=assess(base/'runs/assignment-optimized_skill-2/executor',diagnostic,out/'rejection-diagnostic.json',include_task=False)
            assert result['http_status']==400 and result['feedback_visible'] and result['data_unchanged'] and not result['original_regex_matches']
            print('PASS focused diagnosis: HTTP 400, visible invalid-assignee guidance, retry enabled, data unchanged; original regex mismatch confirmed')
            return
        if not (out/'calibration-supplement.json').is_file():
            work=base/'supplement-calibration';work.mkdir(exist_ok=True);shutil.copytree(REPO/'evals/fixture',work,dirs_exist_ok=True)
            if not (work/'node_modules').exists():link_modules(tool,work)
            p=work/'web/AssignmentPanel.tsx';text=p.read_text(encoding='utf-8');needle='return <form onSubmit={submit}>'
            assert needle in text;p.write_text(text.replace(needle,needle+'<button type="button">刷新任务</button>',1),encoding='utf-8',newline='')
            primary=assess(work,REPO/'evals/grader.mjs',out/'calibration-primary.json')
            revised=assess(work,grader,out/'calibration-supplement.json')
            assert primary['passed']==14 and primary['total']==18,primary
            assert revised['passed']==revised['total']==18,revised
            print('PASS: same healthy two-button reference; original locator 14/18, semantic submit locator 18/18',flush=True)
        if args.calibrate_only:return
        rows=json.loads((base/'results-feedback.json').read_text(encoding='utf-8'));results=[]
        for r in sorted(rows,key=lambda r:r['id']):
            if r['case']!='assignment':continue
            report=assess(base/'runs'/r['id']/'executor',grader,out/(r['id']+'.json'))
            results.append({'id':r['id'],'grade':report})
            print('SUPPLEMENT '+r['id']+f" {report['passed']}/{report['total']}",flush=True)
        (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
    finally:
        if pg:
            pg.stdin.close()
            try:pg.wait(timeout=30)
            except subprocess.TimeoutExpired:pg.terminate();pg.wait(timeout=10)
        if pglog:pglog.close()


if __name__=='__main__':main()
