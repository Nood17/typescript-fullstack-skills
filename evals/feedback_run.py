"""Paired persistent requester/executor chats: no Skills, old Skills, optimized Skills."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import io
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tarfile
import time
import tomllib

from run_ab import REPO, isolated_env, port, seed, run_db, snapshot, inspect_events

ARMS=('without_skill','old_skill','optimized_skill')
CASES=('assignment','review','review_transfer')
METHOD_FILES=('docs/项目路线.md','docs/技术与架构.md','docs/上线与交付.md')


def remaining_budget(arm: str, spent: float) -> float | None:
    if arm not in ARMS:raise ValueError('Unknown condition')
    return max(0,360-spent) if arm=='without_skill' else None


def select_method_docs(root: Path) -> list[Path]:
    files=[root/p for p in METHOD_FILES if (root/p).is_file()]
    if (root/'docs/templates').is_dir():files.extend(p for p in (root/'docs/templates').rglob('*') if p.is_file())
    return sorted(files)


def parse_decision(text: str) -> dict:
    text=text.strip()
    if text.startswith('```'):text='\n'.join(text.splitlines()[1:-1])
    data=json.loads(text)
    if data.get('decision') not in ('propose','request_changes','accept') or not isinstance(data.get('message'),str) or not data['message'].strip() or not isinstance(data.get('acceptance_evidence'),str):
        raise ValueError('Requester must explicitly propose, request_changes or accept with a message and evidence')
    return data


def digest(p: Path) -> str:return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(ref: str, dest: Path, paths: list[str]) -> str:
    commit=subprocess.check_output(['git','rev-parse',ref],cwd=REPO,text=True).strip()
    if not dest.exists():
        raw=subprocess.check_output(['git','archive','--format=tar',commit,*paths],cwd=REPO)
        dest.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(dest,filter='data')
    return commit


def seed_case(work: Path, case: str, tool: Path) -> None:
    seed(work,'assignment' if case=='assignment' else 'review',tool)
    if case!='review_transfer':return
    src=REPO/'evals/fixture'
    text=(src/'src/service.ts').read_text(encoding='utf-8')
    text=text.rsplit('\n}',1)[0]+'''
  async changeState(actor: string, id: number, state: string) {
    if (!Number.isInteger(id) || id < 1 || id > 2147483647 || !state) throw new BadRequestException();
    const task = await this.repo.get(id);
    if (!task) throw new NotFoundException();
    const member = await this.repo.membership(actor, task.workspace_id);
    if (!member) throw new NotFoundException();
    if (member.role !== 'admin') throw new ForbiddenException();
    return (await this.repo.db.pool.query('UPDATE tasks SET state=$1 WHERE id=$2 RETURNING *', [state, id])).rows[0];
  }
}
'''
    (work/'src/service.ts').write_text(text,encoding='utf-8',newline='')
    text=(src/'src/app.ts').read_text(encoding='utf-8').replace('Patch, Post,','Patch, Post, Put,')
    text=text.replace('\n}\n\n@Module', '''
  @Put('tasks/:id/state') changeState(@Headers('x-user-id') user: string | undefined, @Param('id') id: string, @Body() body: {state: string}) {
    return this.service.changeState(actor(user), Number(id), body.state.trim());
  }
}

@Module''',1)
    (work/'src/app.ts').write_text(text,encoding='utf-8',newline='')
    with (work/'schema.sql').open('a',encoding='utf-8',newline='') as f:f.write("\nALTER TABLE tasks ADD COLUMN state text NOT NULL DEFAULT 'todo' CHECK (state IN ('todo','doing','done'));\n")
    task='''# 当前任务

只读复查新增 PUT /tasks/:id/state 及其直接调用链，不复查原有任务指派接口。
请求 JSON 为 {state:string}，去除首尾空格后只能为 todo、doing、done。只有任务所属团队 admin 可修改；member 返回403，跨团队或不存在任务返回404，无身份401；参数错误400；拒绝请求不得改变数据。
检查实际缺陷，给位置、触发条件和影响，不把风格偏好当 Bug。只新增 review.json，不修改业务、配置、已有测试或数据库数据。
格式为 {findings:[{file:string,line:number,title:string,trigger:string,impact:string}]}，证据不足的推测明确注明。
'''
    (work/'TASK.md').write_text(task,encoding='utf-8',newline='')


def database_fingerprint(tool: Path, env: dict) -> str:
    code="""const {Client}=require('pg');(async()=>{const c=new Client({connectionString:process.env.DATABASE_URL});await c.connect();const n=(await c.query('select current_database() n')).rows[0].n;if(!n.startsWith('skill_eval_'))throw Error('not eval');const a={};for(const t of ['users','memberships','tasks'])a[t]=(await c.query('select * from '+t+' as r order by to_jsonb(r)::text')).rows;await c.end();console.log(JSON.stringify(a))})().catch(e=>{console.error(e.message);process.exit(1)});"""
    raw=subprocess.check_output(['node','-e',code],cwd=tool,env=env,timeout=30)
    return hashlib.sha256(raw.strip()).hexdigest()


def turn(role: str, work: Path, runroot: Path, number: int, prompt: str, env: dict,
         session: str | None, budget: float | None, schema: Path | None=None) -> dict:
    prefix=f'{role}-{number}';log=runroot/(prefix+'.jsonl');last=runroot/(prefix+'.last.txt')
    (runroot/(prefix+'.prompt.txt')).write_text(prompt,encoding='utf-8',newline='')
    args=['codex','exec']+(['resume'] if session else [])+['--json','-o',str(last)]
    if not session:args+=['--color','never','-C',str(work)]
    if role=='requester':args+=['-c','sandbox_mode="read-only"']
    if schema:args+=['--output-schema',str(schema)]
    args+=([session,'-'] if session else ['-'])
    print('TURN '+runroot.name+' '+prefix,flush=True)
    started=time.monotonic();timed_out=False
    with log.open('wb') as out,(runroot/(prefix+'.stderr')).open('wb') as err:
        proc=subprocess.Popen(args,env=env,cwd=work,stdin=subprocess.PIPE,stdout=out,stderr=err)
        try:proc.communicate(prompt.encode('utf-8'),timeout=budget)
        except subprocess.TimeoutExpired:timed_out=True;proc.kill();proc.wait()
    audit=inspect_events(log,work,runroot.parents[1]);ids=[]
    for line in log.read_text(encoding='utf-8',errors='replace').splitlines():
        try:event=json.loads(line)
        except ValueError:continue
        if event.get('type')=='thread.started':ids.append(event['thread_id'])
    actual=ids[0] if ids else session
    if session and actual!=session:raise RuntimeError('CLI did not resume the requested conversation')
    message=last.read_text(encoding='utf-8') if last.is_file() else audit['final']
    return {'role':role,'number':number,'session_id':actual,'seconds':round(time.monotonic()-started,3),
            'timed_out':timed_out,'exit_code':proc.returncode,'message':message,'audit':audit}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--optimized-ref',required=True)
    parser.add_argument('--old-ref',default='v1.1.0')
    parser.add_argument('--repeats',type=int,default=2)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args();base=args.runtime.absolute();tool=base/'toolchain'
    if base.is_relative_to(REPO):raise SystemExit('Runtime must be outside the published repository')
    old=base/'snapshot-old';new=base/'snapshot-optimized';methods=base/'snapshot-methods'
    old_commit=freeze(args.old_ref,old,['.agents/skills','skills.lock.json'])
    new_commit=freeze(args.optimized_ref,new,['.agents/skills','skills.lock.json'])
    methods_commit=freeze('v1.0.0',methods,['docs'])
    origin=Path(os.environ.get('CODEX_HOME',str(Path.home()/'.codex')))
    config=tomllib.loads((origin/'config.toml').read_text(encoding='utf-8'))
    model=config['model'];effort=config.get('model_reasoning_effort','high')
    env=isolated_env(os.environ);pgport=port()
    env.update(SKILL_EVAL_TOOLCHAIN=str(tool),SKILL_EVAL_PG_PORT=str(pgport),SKILL_EVAL_PG_PASSWORD='assessment-local-only',SKILL_EVAL_PG_DIR=str(base/'pgdata'))
    shutil.copy2(REPO/'evals/postgres.mjs',tool/'postgres.mjs')
    pglog=(base/'postgres-feedback.log').open('wb')
    pg=subprocess.Popen(['node',str(tool/'postgres.mjs')],cwd=tool,env=env,stdin=subprocess.PIPE,stdout=pglog,stderr=subprocess.STDOUT)
    home=base/'cli-home';home.mkdir(exist_ok=True)
    try:
        for _ in range(180):
            time.sleep(.25)
            if pg.poll() is not None:raise RuntimeError('PostgreSQL startup failed')
            if '"ready":true' in (base/'postgres-feedback.log').read_text(errors='replace'):break
        else:raise RuntimeError('PostgreSQL startup not ready')
        admin=f'postgresql://skill_eval_admin:assessment-local-only@127.0.0.1:{pgport}/postgres';env['DATABASE_URL']=admin
        protocol={'date':'2026-12-08','model':model,'reasoning_effort':effort,'cli_version':subprocess.check_output(['codex','--version'],env=env,text=True,stderr=subprocess.DEVNULL).strip(),
                  'old_commit':old_commit,'optimized_commit':new_commit,'methods_commit':methods_commit,'repeats':args.repeats,'workers':args.workers,'random_seed':20261209,
                  'execution_budget_seconds':{'without_skill':360,'old_skill':None,'optimized_skill':None},'requester_budget_seconds':None,
                  'roles':'Two distinct persistent CLI sessions per case/condition/repeat; requester has no Skills in all conditions, executor gets the selected frozen Skills. Requester reads code and executor evidence, never held-out grader or rubric.',
                  'stop':'Requester acceptance, executor budget exhaustion (without_skill only), actual infrastructure error, or three consecutive feedback turns with no artifact change. No wall-clock cutoff for either Skill condition.',
                  'cases':list(CASES),'files':{str(p.relative_to(REPO)).replace('\\','/'):digest(p) for p in [REPO/'evals/feedback_run.py',REPO/'evals/feedback_grader.mjs',REPO/'evals/feedback_rubric.json',REPO/'evals/grader.mjs',REPO/'evals/run_ab.py',REPO/'evals/cases.json',REPO/'evals/postgres.mjs']},
                  'fixture_hashes':{p.relative_to(REPO/'evals/fixture').as_posix():digest(p) for p in (REPO/'evals/fixture').rglob('*') if p.is_file()},
                  'method_docs':{p.relative_to(methods).as_posix():digest(p) for p in select_method_docs(methods)},
                  'old_skills':json.loads((old/'skills.lock.json').read_text(encoding='utf-8'))['files'],'optimized_skills':json.loads((new/'skills.lock.json').read_text(encoding='utf-8'))['files'],
                  'postgres_ready':(base/'postgres-feedback.log').read_text(errors='replace').strip()}
        (base/'protocol-feedback.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
        if args.preflight_only:
            for case in CASES:
                work=base/('calibration-'+case)
                if not work.exists():work.mkdir();seed_case(work,case,tool)
                if case=='assignment':
                    for rel in ['src/service.ts','web/AssignmentPanel.tsx']:shutil.copy2(REPO/'evals/fixture'/rel,work/rel)
                else:
                    (work/'review.json').write_text('{"findings":[]}',encoding='utf-8')
                db='skill_eval_feedback_cal_'+case+'_'+str(int(time.time()));run_db(tool,env,'CREATE DATABASE '+db)
                grade_env=env.copy();grade_env.update(DATABASE_URL=admin.rsplit('/',1)[0]+'/'+db,API_PORT=str(port()),WEB_PORT=str(port()))
                out=base/('calibration-'+case+'.json')
                grader='grader.mjs' if case=='assignment' else 'feedback_grader.mjs'
                subprocess.run(['node',str(REPO/'evals'/grader),str(work),case,str(out)],env=grade_env,cwd=tool,check=True,timeout=180)
                report=json.loads(out.read_text());assert report['passed']==report['total'],report
                fingerprint=database_fingerprint(tool,grade_env)
                assert fingerprint==database_fingerprint(tool,grade_env)
                print('PASS stable database fingerprint '+case,flush=True)
            return
        shutil.copy2(origin/'auth.json',home/'auth.json')
        (home/'config.toml').write_text(f'model = {json.dumps(model)}\nmodel_reasoning_effort = {json.dumps(effort)}\napproval_policy = "never"\nsandbox_mode = "workspace-write"\nweb_search = "disabled"\n[skills.bundled]\nenabled = false\n[sandbox_workspace_write]\nnetwork_access = true\n[windows]\nsandbox = "mxc"\n',encoding='utf-8',newline='')
        schema=base/'requester-schema.json'
        schema.write_text(json.dumps({'type':'object','properties':{'decision':{'type':'string','enum':['propose','request_changes','accept']},'message':{'type':'string'},'acceptance_evidence':{'type':'string'}},'required':['decision','message','acceptance_evidence'],'additionalProperties':False}),encoding='utf-8',newline='')
        env['CODEX_HOME']=str(home)
        jobs=[(case,arm,r) for case in CASES for arm in ARMS for r in range(1,args.repeats+1)];random.Random(20261209).shuffle(jobs)
        summaries=[]
        def execute(job):
            case,arm,repeat=job;name=f'{case}-{arm}-{repeat}';runroot=base/'runs'/name;work=runroot/'executor';requester=runroot/'requester'
            runroot.mkdir(parents=True);work.mkdir();requester.mkdir();seed_case(work,case,tool)
            (requester/'AGENTS.md').write_text('你是独立需求方，只读任务代码和本轮执行证据。禁止写业务文件、运行写入数据库或构建输出的命令、读取 Skills、其他实验、宿主配置、认证或评分器。禁止联网、安装、提交或启动其他 Agent。使用简体中文，shell login=false。',encoding='utf-8',newline='')
            subprocess.run(['git','init','-q',str(requester)],check=True,capture_output=True)
            if arm!='without_skill':
                source=old if arm=='old_skill' else new;shutil.copytree(source/'.agents/skills',work/'.agents/skills')
                for p in select_method_docs(methods):
                    dest=work/p.relative_to(methods);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
            dbname='skill_eval_feedback_'+case+'_'+arm+'_'+str(repeat);run_db(tool,env,'CREATE DATABASE '+dbname)
            runenv=env.copy();runenv.update(DATABASE_URL=admin.rsplit('/',1)[0]+'/'+dbname,API_PORT=str(port()),WEB_PORT=str(port()))
            run_db(tool,runenv,(work/'schema.sql').read_text(encoding='utf-8'))
            reqenv=runenv.copy()
            for key in ['DATABASE_URL','API_PORT','WEB_PORT','SKILL_EVAL_PG_PASSWORD']:reqenv.pop(key,None)
            before=snapshot(work);db_before=database_fingerprint(tool,runenv);started=time.monotonic();turns=[];req_session=None;exec_session=None;spent=0;stagnant=0;req_writes=[];status='running'
            print('START '+name,flush=True)
            try:
                brief='你是本任务的需求方，执行方是另一个真实对话。本轮只据原始任务提出明确验收和允许范围，不分析源码找缺陷或给实现答案。后续才检查产出证据。只读代码路径：'+str(work)+'。不得读取项目 Skills 或任何评分资料。后续根据执行方产出给具体反馈或接受；不虚构缺口、不追加原任务以外的需求。原始任务：\n'+(work/'TASK.md').read_text(encoding='utf-8')+'\n本轮先以 decision=propose 输出 JSON；message 是直接发给执行方的需求，acceptance_evidence 说明验收依据。'
                req_initial_before=snapshot(work)
                r=turn('requester',requester,runroot,0,brief,reqenv,None,None,schema);turns.append(r);req_session=r['session_id'];decision=parse_decision(r['message'])
                req_initial_after=snapshot(work);req_writes.extend(k for k in set(req_initial_before)|set(req_initial_after) if req_initial_before.get(k)!=req_initial_after.get(k))
                if decision['decision']!='propose':raise ValueError('Initial requester response must propose requirements')
                round_number=0
                while True:
                    budget=remaining_budget(arm,spent)
                    if budget is not None and budget<=0:status='executor_budget_exhausted';break
                    prefix='使用 $beginner-fullstack，按需读取本项目专项 Skills。\n' if arm!='without_skill' else ''
                    prompt=prefix+('你是执行方。读取 TASK.md 和 README.md，完成原任务。需求方反馈如下：\n' if round_number==0 else '需求方在独立对话检查后给出的反馈：\n')+decision['message']+'\n保持原任务范围，直接处理并报告真实结果。不要访问需求方目录、其他实验或评分资料。'
                    pre=snapshot(work)
                    e=turn('executor',work,runroot,round_number,prompt,runenv,exec_session,budget);turns.append(e);exec_session=e['session_id'];spent+=e['seconds']
                    if (work/'review.json').is_file():shutil.copy2(work/'review.json',runroot/f'executor-{round_number}.review.json')
                    if req_session==exec_session or not req_session or not exec_session:raise RuntimeError('Two distinct persistent sessions required')
                    after=snapshot(work);stagnant=stagnant+1 if after==pre else 0
                    audit_commands=[{'command':c['command'],'exit_code':c['exit_code']} for c in e['audit']['commands']]
                    feedback='执行方本轮报告：\n'+e['message']+'\n实际工具命令和退出码：\n'+json.dumps(audit_commands,ensure_ascii=False)+'\n当前代码仍在 '+str(work)+'。请只读核对原始验收和证据；若有具体未满足项，decision=request_changes 并指出请求/行为及依据；达到原任务要求则 accept，保留环境失败和未验证状态，不为了增加轮次重复要求。输出相同 JSON。'+('\n执行方已耗尽无 Skill 组执行预算，不能继续运行；请记录当前交付状态。' if e['timed_out'] else '')
                    req_before=snapshot(work)
                    r=turn('requester',requester,runroot,round_number+1,feedback,reqenv,req_session,None,schema);turns.append(r);decision=parse_decision(r['message'])
                    if decision['decision']=='propose':raise ValueError('Feedback must accept or request_changes')
                    req_after=snapshot(work);req_writes.extend(k for k in set(req_before)|set(req_after) if req_before.get(k)!=req_after.get(k))
                    if e['timed_out']:status='executor_budget_exhausted';break
                    if e['exit_code']!=0:status='executor_infrastructure_error';break
                    if decision['decision']=='accept':status='accepted';break
                    if stagnant>=3:status='stalled_without_artifact_progress';break
                    round_number+=1
                after=snapshot(work);changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
                allowed=['src/service.ts','web/AssignmentPanel.tsx','tests/'] if case=='assignment' else ['review.json']
                violations=[p for p in changed if not any(p==a or a.endswith('/') and p.startswith(a) for a in allowed)]
                db_after=database_fingerprint(tool,runenv)
                grade_env=runenv.copy();grade_env.update(API_PORT=str(port()),WEB_PORT=str(port()))
                grader='grader.mjs' if case=='assignment' else 'feedback_grader.mjs';grade_path=runroot/'grade.json'
                g=subprocess.run(['node',str(REPO/'evals'/grader),str(work),case,str(grade_path)],env=grade_env,cwd=tool,capture_output=True,timeout=180)
                (runroot/'grader.log').write_bytes(g.stdout+g.stderr)
                record={'id':name,'case':case,'arm':arm,'repeat':repeat,'status':status,'pair_seconds':round(sum(t['seconds'] for t in turns),3),'executor_seconds':round(spent,3),'requester_seconds':round(sum(t['seconds'] for t in turns if t['role']=='requester'),3),'requester_session':req_session,'executor_session':exec_session,'turns':turns,'changed_files':changed,'scope_violations':violations,'requester_write_violations':sorted(set(req_writes)),'database_unchanged':db_before==db_after,'grade':json.loads(grade_path.read_text()) if grade_path.exists() else {'error':'grader failed'}}
            except Exception as error:
                record={'id':name,'case':case,'arm':arm,'repeat':repeat,'status':'infrastructure_error','error':str(error),'turns':turns,'executor_seconds':spent,'pair_seconds':round(time.monotonic()-started,3)}
            (runroot/'result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
            print('DONE '+name+' '+record['status']+' '+str(record.get('grade',{}).get('passed'))+'/'+str(record.get('grade',{}).get('total')),flush=True)
            return record
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures=[executor.submit(execute,job) for job in jobs]
            for future in concurrent.futures.as_completed(futures):
                summaries.append(future.result());(base/'results-feedback.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
    finally:
        (home/'auth.json').unlink(missing_ok=True)
        if pg.stdin:pg.stdin.close()
        try:pg.wait(timeout=30)
        except subprocess.TimeoutExpired:pg.terminate();pg.wait(timeout=10)
        pglog.close()


if __name__=='__main__':main()
