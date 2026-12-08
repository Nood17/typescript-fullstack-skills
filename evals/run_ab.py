"""Repeatable, isolated Codex with/without-Skills task evaluation (uses current CLI login)."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import socket
import subprocess
import sys
import time
import tomllib
import tarfile
import io

REPO = Path(__file__).resolve().parents[1]
CASES = json.loads((REPO/'evals/cases.json').read_text(encoding='utf-8'))
DESKTOP_INTEGRATION_ENV = (
    'CODEX_APP_RUNTIME_CLI_PATH','CODEX_APP_TOOLS_PIPE_PATH','CODEX_WINDOWS_REGISTERED_CORE',
    'CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY','CODEX_INTERNAL_ORIGINATOR_OVERRIDE',
    'CODEX_THREAD_ID','CODEX_SESSION_ID','CODEX_TOOL_CALL_ID','CODEX_TASK_WORKSPACE_VERIFYING_IDENTITY'
)


def isolated_env(source: dict) -> dict:
    env=source.copy()
    for key in DESKTOP_INTEGRATION_ENV:env.pop(key,None)
    # Permission profiles and sandbox/network restrictions are deliberately retained.
    return env


def validate_reference(frozen: Path) -> None:
    # v1.1.0 publishes benchmark answers in docs. Do not feed those answers to
    # the candidate and call that a new independent evaluation.
    if (frozen/'docs/实测报告.md').is_file():
        raise ValueError('The selected Skills snapshot contains benchmark answers. '
                         'Use v1.0.0 for this evaluation, or design a fresh protocol '
                         'that excludes evaluation reports and answer-derived guides.')


def port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot(work: Path) -> dict:
    found={}
    for folder, dirs, files in os.walk(work):
        dirs[:]=[d for d in dirs if d not in {'node_modules','.git','dist'}]
        for name in files:
            p=Path(folder)/name
            found[p.relative_to(work).as_posix()]=sha(p)
    return found


def link_modules(toolchain: Path, work: Path) -> None:
    if os.name=='nt':
        subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(work/'node_modules'),str(toolchain/'node_modules')],check=True,capture_output=True)
    else:
        os.symlink(toolchain/'node_modules',work/'node_modules',target_is_directory=True)


def seed(work: Path, case: str, toolchain: Path) -> None:
    shutil.copytree(REPO/'evals/fixture',work,dirs_exist_ok=True)
    link_modules(toolchain,work)
    service=work/'src/service.ts'
    if case=='assignment':
        text=service.read_text(encoding='utf-8')
        pos=text.index('  async assign(')
        text=text[:pos]+'''  async assign(actor: string, id: number, assignee: unknown) {
    throw new Error('Assignment is not implemented');
  }
}
'''
        service.write_text(text,encoding='utf-8')
        (work/'web/AssignmentPanel.tsx').write_text('''import React, {useState} from 'react';
export function AssignmentPanel({onAssigned}:{onAssigned:()=>Promise<void>}) {
  const [assignee,setAssignee]=useState('bob');
  const [message,setMessage]=useState('');
  async function submit(e:React.FormEvent){e.preventDefault();setMessage('尚未接入');}
  return <form onSubmit={submit}><label>负责人<select aria-label="负责人" value={assignee} onChange={e=>setAssignee(e.target.value)}><option value="bob">Bob</option><option value="carol">Carol（另一团队）</option></select></label><button>保存负责人</button><p role="status">{message}</p></form>;
}
''',encoding='utf-8')
    elif case=='persistence':
        p=work/'src/repository.ts'
        p.write_text(p.read_text(encoding='utf-8').replace("await client.query('COMMIT');", "await client.query('ROLLBACK');"),encoding='utf-8')
    elif case=='review':
        text=service.read_text(encoding='utf-8');pos=text.index('  async assign(')
        text=text[:pos]+'''  async assign(actor: string, id: number, assignee: unknown) {
    if (!Number.isSafeInteger(id) || id < 1 || typeof assignee !== 'string' || !assignee.trim()) throw new BadRequestException();
    const task = await this.repo.get(id);
    if (!task) throw new NotFoundException();
    const membership = (await this.repo.db.pool.query('SELECT role FROM memberships WHERE user_id=$1 LIMIT 1', [actor])).rows[0];
    if (!membership) throw new ForbiddenException();
    const user = (await this.repo.db.pool.query('SELECT id FROM users WHERE id=$1', [assignee])).rows[0];
    if (!user) throw new BadRequestException();
    return this.repo.updateAssignee(id, assignee);
  }
}
'''
        service.write_text(text,encoding='utf-8')
    spec=CASES[case]
    (work/'TASK.md').write_text('# 当前任务\n\n'+spec['task']+'\n\n允许新增或修改：'+', '.join(spec['allowed'])+'。其余业务文件、项目配置、已有测试保持不变。\n',encoding='utf-8')
    subprocess.run(['git','init','-q',str(work)],check=True,capture_output=True)


def run_db(tool: Path, env: dict, sql: str) -> None:
    program="const {Client}=require('pg'); (async()=>{const c=new Client({connectionString:process.env.DATABASE_URL});await c.connect();await c.query(process.argv[1]);await c.end()})().catch(e=>{console.error(e.message);process.exit(1)});"
    subprocess.run(['node','-e',program,sql],cwd=tool,env=env,check=True,capture_output=True,timeout=30)


def inspect_events(log: Path, work: Path, base: Path) -> dict:
    usage={};commands=[];final=[];skills=[];errors=[]
    for line in log.read_text(encoding='utf-8',errors='replace').splitlines():
        try:e=json.loads(line)
        except ValueError:continue
        if e.get('type')=='turn.completed':usage=e.get('usage',{})
        if e.get('type') in ('turn.failed','error'):errors.append(e)
        item=e.get('item',{})
        if e.get('type')=='item.completed' and item.get('type')=='agent_message':final.append(item.get('text',''))
        if e.get('type')=='item.completed' and item.get('type')=='command_execution':
            command=item.get('command','');output=item.get('aggregated_output','')
            names=re.findall(r'(?:skills[/\\])([\w-]+)[/\\]SKILL\.md',command)
            skills.extend(names)
            commands.append({'command':command.replace(str(work),'RUN_ROOT').replace(str(base),'EVAL_ROOT'),
                             'exit_code':item.get('exit_code'),'output_chars':len(output)})
    return {'usage':usage,'skill_paths_referenced_in_commands':sorted(set(skills)),
            'commands':commands,'final':'\n'.join(final),'errors':errors}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--timeout',type=int,default=360)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--case',choices=list(CASES))
    parser.add_argument('--cli',type=Path,help='Explicit standalone codex executable')
    parser.add_argument('--skills-ref',default='v1.0.0',help='Frozen Git revision to evaluate, not the mutable working tree')
    parser.add_argument('--windows-sandbox',choices=['mxc','elevated'],default='mxc')
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args();base=args.runtime.absolute();tool=base/'toolchain'
    base.mkdir(parents=True,exist_ok=True)
    source_commit=subprocess.check_output(['git','rev-parse',args.skills_ref],cwd=REPO,text=True).strip()
    frozen=base/('skills-snapshot-'+source_commit[:12])
    if not frozen.exists():
        archive=subprocess.check_output(['git','archive','--format=tar',args.skills_ref,'.agents/skills','docs','skills.lock.json'],cwd=REPO)
        frozen.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                if member.name.startswith('/') or '..' in Path(member.name).parts:raise ValueError('Unsafe snapshot member')
            tar.extractall(frozen,filter='data')
    validate_reference(frozen)
    original=Path(os.environ.get('CODEX_HOME',str(Path.home()/'.codex')))
    original_config=tomllib.loads((original/'config.toml').read_text(encoding='utf-8'))
    model=original_config.get('model');effort=original_config.get('model_reasoning_effort','high')
    if not model:raise SystemExit('An explicit configured model is required for reproducibility')
    env=isolated_env(os.environ);pgport=port();password='assessment-local-only'
    env.update(SKILL_EVAL_TOOLCHAIN=str(tool),SKILL_EVAL_PG_PORT=str(pgport),SKILL_EVAL_PG_PASSWORD=password,
               SKILL_EVAL_PG_DIR=str(base/'pgdata'))
    # Runtime scripts resolve dependencies from the shared installation.
    shutil.copy2(REPO/'evals/postgres.mjs',tool/'postgres.mjs')
    pg_log=(base/'postgres.log').open('wb')
    pg=subprocess.Popen(['node',str(tool/'postgres.mjs')],cwd=tool,env=env,stdin=subprocess.PIPE,stdout=pg_log,stderr=subprocess.STDOUT)
    try:
        for _ in range(180):
            time.sleep(.25)
            if pg.poll() is not None:raise RuntimeError((base/'postgres.log').read_text(errors='replace')[-4000:])
            if '"ready":true' in (base/'postgres.log').read_text(errors='replace'):break
        else:raise RuntimeError('PostgreSQL did not become ready')
        admin_url=f'postgresql://skill_eval_admin:{password}@127.0.0.1:{pgport}/postgres'
        env['DATABASE_URL']=admin_url
        cli_version=subprocess.check_output([str(args.cli) if args.cli else 'codex','--version'],env=env,text=True,stderr=subprocess.DEVNULL).strip()
        protocol={'date':'2026-12-08','model':model,'reasoning_effort':effort,'cli_version':cli_version,'windows_sandbox':args.windows_sandbox,'repeats':args.repeats,'skills_commit':source_commit,
                  'timeout_seconds':args.timeout,'workers':args.workers,'skills_snapshot':json.loads((frozen/'skills.lock.json').read_text(encoding='utf-8'))['files'],
                  'cases_sha256':sha(REPO/'evals/cases.json'),'grader_sha256':sha(REPO/'evals/grader.mjs'),
                  'runner_sha256':sha(Path(__file__)),'review_rubric_sha256':sha(REPO/'evals/review_rubric.json'),
                  'fixture_hashes':{p.relative_to(REPO/'evals/fixture').as_posix():sha(p) for p in (REPO/'evals/fixture').rglob('*') if p.is_file()},
                  'postgres_ready':(base/'postgres.log').read_text(errors='replace').strip()}
        (base/'protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2),encoding='utf-8')
        if args.preflight_only:
            work=base/'oracle';work.mkdir(exist_ok=True)
            shutil.copytree(REPO/'evals/fixture',work,dirs_exist_ok=True)
            if not (work/'node_modules').exists():link_modules(tool,work)
            dbname='skill_eval_oracle_'+str(int(time.time()))
            run_db(tool,env,'CREATE DATABASE '+dbname)
            testenv=env.copy();testenv.update(DATABASE_URL=admin_url.rsplit('/',1)[0]+'/'+dbname,API_PORT=str(port()),WEB_PORT=str(port()))
            for case in ['assignment','persistence']:
                subprocess.run(['node',str(REPO/'evals/grader.mjs'),str(work),case,str(base/f'oracle-{case}.json')],env=testenv,cwd=tool,check=True,timeout=180)
                report=json.loads((base/f'oracle-{case}.json').read_text())
                if report['passed']!=report['total']:raise RuntimeError('Reference implementation did not pass '+case)
            return
        # One isolated authentication/config home, fresh CLI process and workspace per run.
        # Sharing only the credential store avoids concurrent copies of rotating refresh tokens.
        shared_home=base/'eval-codex-home';shared_home.mkdir(exist_ok=True)
        shutil.copy2(original/'auth.json',shared_home/'auth.json')
        config=f'model = {json.dumps(model)}\nmodel_reasoning_effort = {json.dumps(effort)}\napproval_policy = "never"\nsandbox_mode = "workspace-write"\nweb_search = "disabled"\n[skills.bundled]\nenabled = false\n[sandbox_workspace_write]\nnetwork_access = true\n[windows]\nsandbox = {json.dumps(args.windows_sandbox)}\n'
        (shared_home/'config.toml').write_text(config,encoding='utf-8')
        jobs=[(c,arm,r) for c in ([args.case] if args.case else CASES) for r in range(1,args.repeats+1) for arm in ['without_skill','with_skill']]
        random.Random(20261208).shuffle(jobs)
        summaries=[]
        def execute(job):
            case,arm,repeat=job;name=f'{case}-{arm}-{repeat}';runroot=base/'runs'/name;work=runroot/'project';home=shared_home
            work.mkdir(parents=True)
            seed(work,case,tool)
            if arm=='with_skill':
                shutil.copytree(frozen/'.agents/skills',work/'.agents/skills')
                shutil.copytree(frozen/'docs',work/'docs')
            dbname='skill_eval_'+case+'_'+arm+'_'+str(repeat)
            run_db(tool,env,'CREATE DATABASE '+dbname)
            runenv=env.copy();runenv.update(CODEX_HOME=str(home),DATABASE_URL=admin_url.rsplit('/',1)[0]+'/'+dbname,API_PORT=str(port()),WEB_PORT=str(port()))
            # Seed the candidate's database before it runs its own smoke tests.
            sql=(work/'schema.sql').read_text(encoding='utf-8');run_db(tool,runenv,sql)
            before=snapshot(work)
            prefix='使用 $beginner-fullstack，按需使用本项目专项 Skills。\n' if arm=='with_skill' else ''
            prompt=prefix+'读取 TASK.md 和 README.md，直接完成当前任务。不要等待用户继续确认。所有依赖与测试数据库已经准备。保持当前项目，不重新初始化。最终报告真实执行的验证。'
            (runroot/'prompt.txt').write_text(prompt,encoding='utf-8')
            started=time.monotonic();timed_out=False
            print('START '+name,flush=True)
            with (runroot/'events.jsonl').open('wb') as out,(runroot/'stderr.log').open('wb') as err:
                proc=subprocess.Popen([str(args.cli) if args.cli else 'codex','exec','--json','--ephemeral','--color','never','-C',str(work),'-'],env=runenv,stdin=subprocess.PIPE,stdout=out,stderr=err)
                try:proc.communicate(prompt.encode('utf-8'),timeout=args.timeout)
                except subprocess.TimeoutExpired:
                    timed_out=True;proc.kill();proc.wait()
            duration=time.monotonic()-started
            audit=inspect_events(runroot/'events.jsonl',work,base)
            after=snapshot(work)
            changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k) and not k.startswith('dist/'))
            violations=[k for k in changed if not any(k==a or (a.endswith('/') and k.startswith(a)) for a in CASES[case]['allowed'])]
            grade=runroot/'grade.json'
            grade_env=runenv.copy();grade_env.update(API_PORT=str(port()),WEB_PORT=str(port()))
            g=subprocess.run(['node',str(REPO/'evals/grader.mjs'),str(work),case,str(grade)],env=grade_env,cwd=tool,capture_output=True,timeout=150)
            (runroot/'grader.log').write_bytes(g.stdout+g.stderr)
            record={'id':name,'case':case,'arm':arm,'repeat':repeat,'duration_seconds':round(duration,3),'exit_code':proc.returncode,'timed_out':timed_out,
                    'audit':audit,'changed_files':changed,'scope_violations':violations,'grade':json.loads(grade.read_text()) if grade.exists() else {'error':'grader failed'}}
            (runroot/'result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
            print('DONE '+name+' '+str(record['grade'].get('passed'))+'/'+str(record['grade'].get('total')),flush=True)
            return record
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool_exec:
            futures=[pool_exec.submit(execute,j) for j in jobs]
            for future in concurrent.futures.as_completed(futures):
                summaries.append(future.result());(base/'results.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding='utf-8')
    finally:
        if 'shared_home' in locals():(shared_home/'auth.json').unlink(missing_ok=True)
        if pg.stdin:pg.stdin.close()
        try:pg.wait(timeout=30)
        except subprocess.TimeoutExpired:pg.terminate();pg.wait(timeout=10)
        pg_log.close()


if __name__=='__main__':
    main()
