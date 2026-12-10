"""Append-only resumption of the frozen round-3 ablation, with routing preflight."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import types

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from status import status,coordinator_health,process_identity


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def historical_files(runtime,roots):
    """Protect actual trial artifacts, not linked/shared dependencies or build caches."""
    found={}
    for root in roots:
        for folder,dirs,names in os.walk(root/'runs',followlinks=False):
            parent=Path(folder)
            dirs[:]=[name for name in dirs if name not in {'node_modules','.git','dist','__pycache__'}
                     and not (parent/name).is_symlink()
                     and not (hasattr(parent/name,'is_junction') and (parent/name).is_junction())]
            for name in names:
                path=parent/name
                if path.is_symlink() or path.suffix in {'.pyc','.pyo'}:continue
                found[path.relative_to(runtime).as_posix()]=sha(path)
    return found


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(path)


def pending_jobs(runtime):
    report=status(runtime)
    for path in [runtime,*sorted((runtime/'recovery').glob('attempt-*'))]:
        if coordinator_health(path).get('alive') is not False:
            raise RuntimeError('Coordinator may still be alive; require process visibility before resuming')
    pending={r['id'] for r in report['pairs'] if r['state'] in {'queued','interrupted','infrastructure_error','unresponsive'}}
    return [j for j in json.loads((runtime/'schedule.json').read_text(encoding='utf-8')) if j['id'] in pending]


def validate_turn(result,stderr):
    if result['exit_code']!=0 or not result.get('message','').strip() or not result.get('session_id'):
        reason='workspace routing discovery failed' if 'workspace routing discovery failed' in stderr else 'CLI failed or returned no final response'
        raise RuntimeError(reason+'; preserved raw turn evidence, no JSON parsing attempted')


def cli_config(text,transport):
    if transport=='native':return text
    if transport!='http':raise ValueError('Unknown transport')
    return ('model_provider = "openai_http"\n'+text+'\n[model_providers.openai_http]\n'
            'name = "OpenAI HTTP transport"\nbase_url = "https://chatgpt.com/backend-api/codex"\n'
            'wire_api = "responses"\nrequires_openai_auth = true\nsupports_websockets = false\n')


def generate(source):
    old="registry=[{'id':f'pair-{i+1:02d}','case':c,'arm':a,'repeat':n} for i,(c,a,n) in enumerate(jobs)]"
    assert source.count(old)==1
    source=source.replace(old,'registry=recovery_registry')
    config_call="(home/'config.toml').write_text("
    assert source.count(config_call)==1
    source=source.replace(config_call,"write_cli_config(home/'config.toml',")
    start=source.index('        with concurrent.futures.ThreadPoolExecutor')
    end=source.index("        assert protocol['frozen_files']",start)
    source=source[:start]+'''        for job in registry:
            record=execute(job)
            completed.append(record);save(base/'results.json',completed)
            if record['status']=='infrastructure_error':
                raise RuntimeError('Infrastructure circuit open; remaining jobs not started')
'''+source[end:]
    return source


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--toolchain',type=Path,required=True)
    parser.add_argument('--probe-only',action='store_true')
    parser.add_argument('--transport',choices=['native','http'],default='native')
    args=parser.parse_args();runtime=args.runtime.resolve()
    if runtime.is_relative_to(ROOT):raise SystemExit('Private runtime must remain outside the repository')
    jobs=pending_jobs(runtime)
    if not jobs:print('All registered tasks already have terminal results; nothing repeated.');return
    protocol=json.loads((runtime/'protocol.json').read_text(encoding='utf-8'));frozen=runtime/'frozen'
    for rel,h in protocol['frozen_files'].items():
        if sha(frozen/rel)!=h:raise RuntimeError('Frozen file changed: '+rel)
    attempt_root=runtime/'recovery';attempt_root.mkdir(exist_ok=True)
    with (attempt_root/'launcher.lock').open('x',encoding='utf-8') as lock:lock.write(str(os.getpid()))
    try:
        number=max([int(p.name.split('-')[-1]) for p in attempt_root.glob('attempt-*')]+[0])+1
        attempt=attempt_root/f'attempt-{number:02d}';attempt.mkdir()
        previous_roots=[runtime,*[p for p in sorted(attempt_root.glob('attempt-*')) if p!=attempt]]
        history=historical_files(runtime,previous_roots)
        save(attempt/'recovery-plan.json',{'registered_at_epoch':time.time(),'reason':'User-authorized recovery after CLI routing failure',
            'selected_jobs':jobs,'selection':'Only missing/interrupted/infrastructure-error tasks; no retry of failed quality checks',
            'failed_attempt_policy':'Keep original files, fresh two-role sessions and fresh databases; first terminal non-infrastructure result retained',
            'prior_evidence_sha256':history,'integrity_scope':'All trial artifact files including source; exclude dependencies, junctions, git and generated dist/bytecode',
            'frozen_files':protocol['frozen_files'],'workers':1,
            'limitations':['Interrupted attempt repeated from fresh fixture; failure and resource usage remain separately reported',
                           'Recovery phase runs after main experiment; timing and resource conditions differ'],
            'recovery_code_sha256':sha(Path(__file__)),'transport':args.transport})
        sys.path.insert(0,str(ROOT/'evals'))
        from run_ab import isolated_env
        from feedback_run import turn
        origin=Path(os.environ.get('CODEX_HOME',str(Path.home()/'.codex')))
        home=attempt/'cli-home';home.mkdir()
        (home/'config.toml').write_text(cli_config((runtime/'cli-home/config.toml').read_text(encoding='utf-8'),args.transport),encoding='utf-8')
        probe=attempt/'routing-probe';probe.mkdir();env=isolated_env(os.environ);env['CODEX_HOME']=str(home)
        print('ROUTING PREFLIGHT '+str(attempt),flush=True)
        try:
            shutil.copy2(origin/'auth.json',home/'auth.json')
            with (probe/'events.jsonl').open('wb') as out,(probe/'stderr.log').open('wb') as err:
                result=subprocess.run(['codex','exec','--json','--skip-git-repo-check','-C',str(probe),'-o',str(probe/'response.txt'),'-'],
                    input='只回答 ROUTE_READY，不使用工具、不读写文件。'.encode('utf-8'),env=env,stdout=out,stderr=err,timeout=60)
            response=(probe/'response.txt').read_text(encoding='utf-8') if (probe/'response.txt').exists() else ''
            save(probe/'result.json',{'exit_code':result.returncode,'ready':response.strip()=='ROUTE_READY'})
            if result.returncode!=0 or response.strip()!='ROUTE_READY':raise RuntimeError('Routing probe failed; no task started')
            if args.probe_only:return
        finally:(home/'auth.json').unlink(missing_ok=True)
        print('ROUTING READY; selected '+str(len(jobs))+' tasks, original results untouched',flush=True)
        shutil.copy2(runtime/'protocol.json',attempt/'protocol.json');shutil.copy2(runtime/'calibration.json',attempt/'calibration.json')
        # Execute registered frozen behavior; only scheduler and failure handling are patched.
        source=generate((frozen/'harness/round3/run-ablation-generated.py').read_text(encoding='utf-8'))
        patched=attempt/'recovery-runner.py';patched.write_text(source,encoding='utf-8')
        module=types.ModuleType('registered_recovery');module.__file__=str(patched)
        exec(compile(source,str(patched),'exec'),module.__dict__)
        spec=importlib.util.spec_from_file_location('frozen_ablation',frozen/'harness/round3/ablation.py')
        ablation=importlib.util.module_from_spec(spec);spec.loader.exec_module(ablation)
        module.REPO=ROOT;module.ARMS=tuple(ablation.GROUPS);module.ablation_jobs=ablation.jobs
        module.freeze=lambda _:frozen;module.recovery_registry=jobs
        module.write_cli_config=lambda path,text,**options:path.write_text(cli_config(text,args.transport),**options)
        module.prepare_condition=lambda work,arm,runroot:ablation.prepare_condition(work,arm,runroot,frozen)
        state={'pid':os.getpid(),'process_identity':process_identity(os.getpid()),'state':'running','active_pairs':[]}
        guard=threading.Lock();stop=threading.Event()
        def heartbeat():
            while not stop.is_set():
                with guard:save(attempt/'coordinator.json',{**state,'heartbeat_epoch':time.time()})
                stop.wait(3)
        thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
        original_seed=module.seed_case;original_save=module.save
        def seed(work,*params):
            with guard:state['active_pairs']=[work.parent.name]
            return original_seed(work,*params)
        def recorded_save(path,value):
            original_save(path,value)
            if path.name=='result.json':
                with guard:state['active_pairs']=[]
        def checked_turn(*params,**kwargs):
            result=turn(*params,**kwargs)
            role,work,runroot,n=params[:4]
            save(runroot/f'{role}-{n}.turn-record.json',result)
            validate_turn(result,(runroot/f'{role}-{n}.stderr').read_text(encoding='utf-8',errors='replace'))
            return result
        module.seed_case=seed;module.save=recorded_save;module.turn=checked_turn
        save(attempt/'patch-registration.json',{'runner_sha256':sha(patched),'changes':['Original job IDs retained; only pending jobs selected',
            'Sequential original worker limit and stop-on-infrastructure-error','Nonzero or empty CLI turn checked before JSON parsing',
            'PID birth token and heartbeat; no task deadline added'],'grader_changed':False,'skills_changed':False,
            'transport':args.transport,'transport_config_source':'https://developers.openai.com/codex/config-reference/'})
        sys.argv=[str(patched),'--runtime',str(attempt),'--toolchain',str(args.toolchain),'--repeats','3','--workers','1']
        try:
            module.main()
            with guard:state['state']='verifying';state['active_pairs']=[]
        except BaseException:
            with guard:state['state']='failed'
            raise
        finally:
            stop.set();thread.join()
            try:
                for rel,h in history.items():
                    if sha(runtime/rel)!=h:raise RuntimeError('Historical evidence changed: '+rel)
                for rel,h in protocol['frozen_files'].items():
                    if sha(frozen/rel)!=h:raise RuntimeError('Frozen evidence changed: '+rel)
            except BaseException:
                state['state']='integrity_failed';raise
            finally:
                if state['state']=='verifying':state['state']='completed'
                save(attempt/'coordinator.json',{**state,'heartbeat_epoch':time.time()})
    finally:(attempt_root/'launcher.lock').unlink(missing_ok=True)


if __name__=='__main__':main()
