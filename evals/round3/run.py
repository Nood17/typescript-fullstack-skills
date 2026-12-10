"""Round 3: new tasks, frozen working-tree Skills, symmetric unlimited paired chats."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
import tomllib

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'evals'))
from run_ab import isolated_env, link_modules, port, run_db, snapshot
from feedback_run import turn, parse_decision
from status import Coordinator

ARMS=('without_skill','with_skill')
CASES=('rename','labels','archive_review')
METHODS=('docs/技术与架构.md','docs/项目路线.md','docs/上线与交付.md')


def digest(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()


def files(root:Path)->dict:
    return {p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}


def save(p:Path,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='')
    tmp.replace(p)


def freeze(base:Path):
    frozen=base/'frozen'
    if frozen.exists():return frozen
    frozen.mkdir()
    shutil.copytree(REPO/'evals/round3',frozen/'harness/round3',ignore=shutil.ignore_patterns('__pycache__','*.pyc','evidence','progress-snapshots'))
    for name in ['run_ab.py','feedback_run.py','cases.json','postgres.mjs']:
        shutil.copy2(REPO/'evals'/name,frozen/'harness'/name)
    shutil.copytree(REPO/'.agents/skills',frozen/'.agents/skills',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(REPO/'skills.lock.json',frozen/'skills.lock.json')
    lock=json.loads((frozen/'skills.lock.json').read_text(encoding='utf-8'))
    for rel,h in lock['files'].items():
        if digest(frozen/rel)!=h:raise RuntimeError('Unsealed Skill changes: '+rel)
    for rel in METHODS:
        dest=frozen/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(REPO/rel,dest)
    shutil.copytree(REPO/'docs/templates',frozen/'docs/templates')
    for rel in ['docs/Skills索引.md','docs/Skills索引.json','docs/全流程Skill分工.md']:
        target=frozen/'skill-resources'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(REPO/rel,target)
    return frozen


def seed_case(work:Path,case:str,frozen:Path,tool:Path):
    shutil.copytree(frozen/'harness/round3/fixture',work,dirs_exist_ok=True)
    link_modules(tool,work)
    specs=json.loads((frozen/'harness/round3/cases.json').read_text(encoding='utf-8'));spec=specs[case]
    (work/'TASK.md').write_text('# 本轮任务\n\n'+spec['task']+'\n\n允许修改：'+', '.join(spec['allowed'])+'。tests/ 仅允许新增，已有测试保持原样。其余业务、配置、schema 和依赖不变。\n',encoding='utf-8',newline='')
    (work/'AGENTS.md').write_text('按 TASK.md 限定范围完成任务，用简体中文。先检查已有结构和脚本，沿用已安装依赖。禁止联网安装、提交、推送、部署、启动其他 Agent 或读取宿主配置/认证、其他实验、评分器、历史答案。只操作当前专用实验数据库。测试使用隔离测试数据并恢复；复查仅写 review.json，不写库。shell 使用 login=false；服务进程不要作为一次性命令无限等待。没有 AI 总截止时间，但同一环境障碍无变化不重复重试，结果与限制如实报告。\n',encoding='utf-8',newline='')
    for p in (frozen/'docs').rglob('*'):
        if p.is_file():dest=work/p.relative_to(frozen);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    subprocess.run(['git','init','-q',str(work)],check=True,capture_output=True)


def fingerprint(tool:Path,env:dict)->str:
    js="""const {Client}=require('pg');(async()=>{const c=new Client({connectionString:process.env.DATABASE_URL});await c.connect();if(!(await c.query('select current_database() n')).rows[0].n.startsWith('skill_eval_'))throw Error('Not eval');const a={};for(const t of ['memberships','notes','labels','label_requests'])a[t]=(await c.query('select * from '+t+' r order by to_jsonb(r)::text')).rows;await c.end();console.log(JSON.stringify(a))})().catch(e=>{console.error(e.message);process.exit(1)});"""
    return hashlib.sha256(subprocess.check_output(['node','-e',js],cwd=tool,env=env,timeout=30).strip()).hexdigest()


def usage(turns:list)->dict:
    values=[t.get('audit',{}).get('usage',{}) for t in turns]
    complete=bool(values) and all(isinstance(u.get('input_tokens'),int) and isinstance(u.get('output_tokens'),int) for u in values)
    return {'input_tokens':sum(u['input_tokens'] for u in values) if complete else None,
            'output_tokens':sum(u['output_tokens'] for u in values) if complete else None,
            'cached_input_tokens':sum(u.get('cached_input_tokens',0) for u in values) if complete else None,
            'total_tokens':sum(u['input_tokens']+u['output_tokens'] for u in values) if complete else None,
            'turns_with_usage':sum(bool(u) for u in values),'turns':len(turns)}


def allowed_changes(before:dict,after:dict,allowed:list)->tuple[list,list]:
    changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
    violations=[]
    for name in changed:
        ok=any(name==a or a.endswith('/') and name.startswith(a) for a in allowed)
        if name.startswith('tests/') and name in before:ok=False
        if not ok:violations.append(name)
    return changed,violations


def validate_cli_turn(result:dict):
    if result.get('exit_code')!=0 or not result.get('session_id') or not result.get('message','').strip():
        errors=json.dumps(result.get('audit',{}).get('errors',[]))
        reason='workspace routing discovery failed' if 'workspace routing discovery failed' in errors else 'CLI failed or returned no final response'
        raise RuntimeError(reason+'; inspect preserved turn logs; JSON parsing skipped')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--toolchain',type=Path,required=True)
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--preflight-only',action='store_true')
    parser.add_argument('--probe-cli-only',action='store_true')
    args=parser.parse_args();base=args.runtime.absolute()
    if base.is_relative_to(REPO):raise SystemExit('Runtime must be outside source repository')
    base.mkdir(parents=True,exist_ok=True);frozen=freeze(base)
    tool=base/'toolchain';tool.mkdir(exist_ok=True)
    for name in ['package.json','package-lock.json']:
        if (args.toolchain/name).is_file():shutil.copy2(args.toolchain/name,tool/name)
    if not (tool/'node_modules').exists():link_modules(args.toolchain,tool)
    shutil.copy2(frozen/'harness/postgres.mjs',tool/'postgres.mjs')
    origin=Path(os.environ.get('CODEX_HOME',str(Path.home()/'.codex')))
    config=tomllib.loads((origin/'config.toml').read_text(encoding='utf-8'))
    model=config['model'];effort=config.get('model_reasoning_effort','high')
    env=isolated_env(os.environ);env['PYTHONDONTWRITEBYTECODE']='1'
    env.update(SKILL_EVAL_TOOLCHAIN=str(tool),SKILL_EVAL_PG_PORT=str(port()),SKILL_EVAL_PG_PASSWORD='assessment-local-only',SKILL_EVAL_PG_DIR=str(base/'pgdata'))
    pglog=(base/'postgres.log').open('wb');pg=subprocess.Popen(['node',str(tool/'postgres.mjs')],cwd=tool,env=env,stdin=subprocess.PIPE,stdout=pglog,stderr=subprocess.STDOUT)
    home=base/'cli-home';home.mkdir(exist_ok=True)
    tracker=Coordinator(base)
    admin=''
    try:
        for _ in range(180):
            time.sleep(.25)
            if pg.poll() is not None:raise RuntimeError('PostgreSQL startup failed; inspect local postgres.log')
            if '"ready":true' in (base/'postgres.log').read_text(errors='replace'):break
        else:raise RuntimeError('PostgreSQL did not become ready')
        admin=f"postgresql://skill_eval_admin:assessment-local-only@127.0.0.1:{env['SKILL_EVAL_PG_PORT']}/postgres";env['DATABASE_URL']=admin
        protocol_path=base/'protocol.json'
        if protocol_path.exists():
            protocol=json.loads(protocol_path.read_text(encoding='utf-8'))
            assert protocol['frozen_files']==files(frozen),'Frozen inputs changed'
            assert protocol['model']==model and protocol['reasoning_effort']==effort
        else:
            versions={name:json.loads((tool/'node_modules'/name/'package.json').read_text(encoding='utf-8'))['version']
                      for name in ['@nestjs/core','typescript','react','vite','@playwright/test','pg','embedded-postgres']}
            protocol={'format':1,'date':'2026-12-10','model':model,'reasoning_effort':effort,
                      'cli':subprocess.check_output(['codex','--version'],env=env,text=True,stderr=subprocess.DEVNULL).strip(),
                      'versions':versions,'node':subprocess.check_output(['node','--version'],text=True).strip(),'kit_version':'1.4.0-working-tree','frozen_files':files(frozen),
                      'cases':list(CASES),'arms':list(ARMS),'repeats':args.repeats,'workers':args.workers,'random_seed':20261210,
                      'ai_execution_budget_seconds':{a:None for a in ARMS},'requester_budget_seconds':None,
                      'methods':'Identical architecture/method/template whitelist in both conditions; with-Skill executors additionally receive the frozen Skills, source lock, routing index and lifecycle map. No benchmark reports or answers.',
                      'roles':'Distinct persistent requester/executor CLI sessions per task pair. Requesters never load Skills or held-out graders; grader results are not feedback.',
                      'stopping':'Requester accepts, infrastructure failure, or 3 consecutive rejected executor turns without artifact changes. No wall-clock AI task cap.',
                      'review_scoring':'Executable reported HTTP triggers + actual status + real in-scope file/line; automated mapping of 6 seeded defect classes, not independent human semantic review.',
                      'interpretation':'Small controlled exploratory sample; all arms unlimited. Do not directly compare old asymmetric-budget success rates.'}
            save(protocol_path,protocol)
        def make_env(dbname):
            run_db(tool,env,'CREATE DATABASE '+dbname)
            out=env.copy();out.update(DATABASE_URL=admin.rsplit('/',1)[0]+'/'+dbname,API_PORT=str(port()),WEB_PORT=str(port()))
            return out
        grader=frozen/'harness/round3/grader.mjs'
        if args.preflight_only:
            sys.path.insert(0,str(frozen/'harness/round3'));from golden import apply
            calibration=[]
            for case in CASES:
                for mode in ['seed','reference']:
                    work=base/'calibration'/f'{case}-{mode}';work.mkdir(parents=True,exist_ok=False);seed_case(work,case,frozen,tool)
                    if mode=='reference':apply(work,case)
                    elif case=='archive_review':(work/'review.json').write_text('{"findings":[]}',encoding='utf-8')
                    ge=make_env('skill_eval_round3_cal_'+case+'_'+mode+'_'+str(int(time.time())))
                    out=base/'calibration'/f'{case}-{mode}.json'
                    subprocess.run(['node',str(grader),str(work),case,str(out)],env=ge,cwd=tool,check=True,timeout=180)
                    grade=json.loads(out.read_text(encoding='utf-8'));calibration.append({'case':case,'mode':mode,'passed':grade['passed'],'total':grade['total']})
                    if mode=='reference':assert grade['passed']==grade['total'],grade
                    else:assert grade['passed']<grade['total'],grade
                    print('CALIBRATION '+case+' '+mode+' '+str(grade['passed'])+'/'+str(grade['total']),flush=True)
            save(base/'calibration.json',calibration);return
        if not (base/'calibration.json').is_file():raise RuntimeError('Run preflight calibration first')
        shutil.copy2(origin/'auth.json',home/'auth.json')
        (home/'config.toml').write_text(f'model = {json.dumps(model)}\nmodel_reasoning_effort = {json.dumps(effort)}\napproval_policy = "never"\nsandbox_mode = "workspace-write"\nweb_search = "disabled"\n[skills.bundled]\nenabled = false\n[sandbox_workspace_write]\nnetwork_access = true\n[windows]\nsandbox = "mxc"\n',encoding='utf-8',newline='')
        env['CODEX_HOME']=str(home)
        schema=base/'requester-schema.json';save(schema,{'type':'object','properties':{'decision':{'type':'string','enum':['propose','request_changes','accept']},'message':{'type':'string'},'acceptance_evidence':{'type':'string'}},'required':['decision','message','acceptance_evidence'],'additionalProperties':False})
        if args.probe_cli_only:
            work=base/'cli-probe';work.mkdir(exist_ok=False)
            subprocess.run(['git','init','-q',str(work)],check=True,capture_output=True)
            probe=turn('requester',work,base,0,'只返回 JSON：decision 为 propose，message 为 CLI ready，acceptance_evidence 为 infrastructure probe。不要读文件、运行命令或使用工具。',env,None,None,schema)
            save(base/'cli-probe.json',probe)
            assert probe['exit_code']==0 and probe['session_id'] and parse_decision(probe['message'])['decision']=='propose',probe['message']
            print('CLI PROBE PASSED; excluded from experimental tasks',flush=True);return
        specs=json.loads((frozen/'harness/round3/cases.json').read_text(encoding='utf-8'))
        jobs=[(case,arm,n) for case in CASES for arm in ARMS for n in range(1,args.repeats+1)];random.Random(20261210).shuffle(jobs)
        # Every run gets a fresh opaque workspace name; role prompts do not announce condition labels.
        registry=[{'id':f'pair-{i+1:02d}','case':c,'arm':a,'repeat':n} for i,(c,a,n) in enumerate(jobs)]
        save(base/'schedule.json',registry)
        def execute(job):
            name=job['id'];case=job['case'];arm=job['arm'];runroot=base/'runs'/name
            runroot.mkdir(parents=True,exist_ok=False);work=runroot/'executor';requester=runroot/'requester';work.mkdir();requester.mkdir()
            tracker.activate(name)
            seed_case(work,case,frozen,tool)
            if arm=='with_skill':
                shutil.copytree(frozen/'.agents/skills',work/'.agents/skills');shutil.copy2(frozen/'skills.lock.json',work/'skills.lock.json')
                for p in (frozen/'skill-resources').rglob('*'):
                    if p.is_file():dest=work/p.relative_to(frozen/'skill-resources');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
            (requester/'AGENTS.md').write_text('你是只读需求方，执行方是独立真实对话。只读指定任务代码及本轮产出/运行证据。禁止读取 Skills、宿主认证、评分器、历史报告、其他实验或联网。禁止写业务文件、运行构建输出/写库、安装、提交或启动其他 Agent。用简体中文，shell login=false。验收不明确的证据写未验证，不虚构缺口也不只凭口头完成接受。',encoding='utf-8',newline='')
            subprocess.run(['git','init','-q',str(requester)],check=True,capture_output=True)
            re=make_env('skill_eval_round3_'+name.replace('-','_'));run_db(tool,re,(work/'schema.sql').read_text(encoding='utf-8'))
            reqenv=re.copy()
            for key in ['DATABASE_URL','API_PORT','WEB_PORT','SKILL_EVAL_PG_PASSWORD']:reqenv.pop(key,None)
            before=snapshot(work);db_before=fingerprint(tool,re);turns=[];req_session=None;exec_session=None;stagnant=0;req_writes=[];started=time.monotonic();status='running'
            print('START '+name+' '+case+' '+arm+' '+str(job['repeat']),flush=True)
            try:
                initial='你是需求方，执行方是另一个真实对话。只根据下面原始任务提出验收与允许范围，本轮不分析源码给实现答案。代码位于 '+str(work)+'。后续只读核对产物与证据，接受或提出具体缺口；不追加原需求外的条件，不读取 Skills 或任何评分资料。原始任务：\n'+(work/'TASK.md').read_text(encoding='utf-8')+'\n输出 JSON，decision=propose；message 为转交执行方的完整需求；acceptance_evidence 写验收依据。'
                pre=snapshot(work);t=turn('requester',requester,runroot,0,initial,reqenv,None,None,schema);turns.append(t);req_session=t['session_id'];validate_cli_turn(t);decision=parse_decision(t['message'])
                post=snapshot(work);req_writes.extend(k for k in set(pre)|set(post) if pre.get(k)!=post.get(k))
                if t['exit_code']!=0 or not req_session or decision['decision']!='propose':raise RuntimeError('Requester initialization failed')
                number=0
                while True:
                    prefix='使用 $beginner-fullstack，按需读取本项目专项 Skills；评测类 Skill 不适用于本次业务任务。\n' if arm=='with_skill' else ''
                    prompt=prefix+('你是执行方。先读 TASK.md、README.md，完成原任务。需求方要求：\n' if number==0 else '需求方核对后反馈如下，请仅补齐对应原任务缺口：\n')+decision['message']+'\n不要读取其他实验、宿主配置/认证、评分器或需求方目录；报告实际产物、命令、限制。'
                    pre=snapshot(work);t=turn('executor',work,runroot,number,prompt,re,exec_session,None);turns.append(t);exec_session=t['session_id']
                    validate_cli_turn(t)
                    if not exec_session or exec_session==req_session:raise RuntimeError('Two distinct sessions required')
                    if (work/'review.json').is_file():shutil.copy2(work/'review.json',runroot/f'executor-{number}.review.json')
                    post=snapshot(work);stagnant=stagnant+1 if post==pre else 0
                    feedback='执行方本轮报告：\n'+t['message']+'\n实际工具命令/退出码：\n'+json.dumps(t['audit']['commands'],ensure_ascii=False)+'\n当前代码仍位于 '+str(work)+'。请只读按原验收核对结果：具体缺口则 request_changes，并给行为与依据；满足则 accept，列未验证项。不要为增加轮次重复要求，不把缺少环境证据写成通过。不运行写库或构建命令。输出相同 JSON。'
                    pre=snapshot(work);q=turn('requester',requester,runroot,number+1,feedback,reqenv,req_session,None,schema);turns.append(q);validate_cli_turn(q);decision=parse_decision(q['message'])
                    post=snapshot(work);req_writes.extend(k for k in set(pre)|set(post) if pre.get(k)!=post.get(k))
                    if t['exit_code']!=0 or q['exit_code']!=0:status='infrastructure_error';break
                    if decision['decision']=='accept':status='accepted';break
                    if decision['decision']!='request_changes':raise RuntimeError('Feedback must accept or request changes')
                    if stagnant>=3:status='stalled_without_artifact_progress';break
                    number+=1
                changed,violations=allowed_changes(before,snapshot(work),specs[case]['allowed'])
                db_after=fingerprint(tool,re)
                ge=make_env('skill_eval_round3_grade_'+name.replace('-','_'));out=runroot/'grade.json'
                g=subprocess.run(['node',str(grader),str(work),case,str(out)],env=ge,cwd=tool,capture_output=True,timeout=180)
                (runroot/'grader.log').write_bytes(g.stdout+g.stderr)
                grade=json.loads(out.read_text(encoding='utf-8')) if out.exists() else {'passed':0,'total':0,'error':'grader did not produce output'}
                record={**job,'status':status,'requester_session':req_session,'executor_session':exec_session,
                        'executor_seconds':round(sum(x['seconds'] for x in turns if x['role']=='executor'),3),
                        'requester_seconds':round(sum(x['seconds'] for x in turns if x['role']=='requester'),3),
                        'pair_seconds':round(sum(x['seconds'] for x in turns),3),'elapsed_seconds':round(time.monotonic()-started,3),
                        'executor_usage':usage([x for x in turns if x['role']=='executor']),'requester_usage':usage([x for x in turns if x['role']=='requester']),
                        'turns':turns,'changed_files':changed,'scope_violations':violations,'requester_write_violations':sorted(set(req_writes)),
                        'database_unchanged':db_before==db_after,'requester_final':decision,'grade':grade,'grader_exit':g.returncode}
            except Exception as e:
                record={**job,'status':'infrastructure_error','error':str(e),'requester_session':req_session,'executor_session':exec_session,'turns':turns,'elapsed_seconds':round(time.monotonic()-started,3)}
            save(runroot/'result.json',record)
            tracker.finish(name)
            print('DONE '+name+' '+record['status']+' '+str(record.get('grade',{}).get('passed'))+'/'+str(record.get('grade',{}).get('total')),flush=True)
            return record
        completed=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures=[executor.submit(execute,job) for job in registry]
            for future in concurrent.futures.as_completed(futures):
                completed.append(future.result());save(base/'results.json',completed)
        assert protocol['frozen_files']==files(frozen),'Frozen inputs drifted during execution'
        tracker.state='completed'
        print('EXPERIMENT COMPLETE '+str(len(completed))+' pairs',flush=True)
    finally:
        tracker.close()
        (home/'auth.json').unlink(missing_ok=True)
        if pg.stdin:pg.stdin.close()
        try:pg.wait(timeout=30)
        except subprocess.TimeoutExpired:pg.terminate();pg.wait(timeout=10)
        pglog.close()


if __name__=='__main__':main()
