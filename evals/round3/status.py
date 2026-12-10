"""Read live round-3 progress without printing prompts, credentials or task answers."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import time
import threading


class Coordinator:
    """Explicit ownership and heartbeat for new runs; results stay authoritative."""
    def __init__(self,runtime:Path):
        self.path=runtime/'coordinator.json';self.lock=threading.Lock();self.stop=threading.Event()
        self.active=set();self.state='running';self.identity=process_identity(os.getpid())
        self.thread=threading.Thread(target=self._loop,daemon=True)
        self.thread.start()

    def _write(self):
        with self.lock:
            value={'pid':os.getpid(),'process_identity':self.identity,'state':self.state,
                   'active_pairs':sorted(self.active),'heartbeat_epoch':time.time()}
            tmp=self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(value),encoding='utf-8');tmp.replace(self.path)

    def _loop(self):
        while not self.stop.is_set():self._write();self.stop.wait(3)

    def activate(self,pair):
        with self.lock:self.active.add(pair)
        self._write()

    def finish(self,pair):
        with self.lock:self.active.discard(pair)
        self._write()

    def close(self):
        self.stop.set();self.thread.join()
        if self.state=='running':self.state='stopped'
        self._write()


def process_identity(pid:int)->str|None:
    """Read a process birth token; never use os.kill on Windows to probe a PID."""
    if not isinstance(pid,int) or pid<=0:return None
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
        kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.OpenProcess(0x1000,False,pid)
        if not handle:
            if ctypes.get_last_error()==5:raise PermissionError('Process visibility denied')
            return None
        try:
            exit_code=wintypes.DWORD()
            if not kernel.GetExitCodeProcess(handle,ctypes.byref(exit_code)) or exit_code.value!=259:return None
            birth=wintypes.FILETIME();exit_time=wintypes.FILETIME();system=wintypes.FILETIME();user=wintypes.FILETIME()
            if not kernel.GetProcessTimes(handle,*[ctypes.byref(t) for t in [birth,exit_time,system,user]]):return None
            return str((birth.dwHighDateTime<<32)|birth.dwLowDateTime)
        finally:kernel.CloseHandle(handle)
    try:
        fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
        return fields[19] if fields[0]!='Z' else None
    except PermissionError:raise
    except OSError:return None


def coordinator_health(runtime:Path)->dict:
    path=runtime/'coordinator.json'
    if not path.exists():return {'alive':False,'reason':'no coordinator record'}
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        identity=process_identity(data.get('pid',0))
        alive=identity is not None and identity==data.get('process_identity')
        age=max(0,time.time()-data.get('heartbeat_epoch',0))
        return {**data,'alive':alive,'heartbeat_age_seconds':round(age,1),
                'healthy':alive and data.get('state')=='running' and age<30}
    except PermissionError:return {'alive':None,'reason':'process visibility denied; recheck with read permission'}
    except (ValueError,OSError):return {'alive':None,'reason':'unreadable coordinator record'}


def attempts(runtime:Path,job:dict)->list[Path]:
    found=[runtime]
    for attempt in sorted((runtime/'recovery').glob('attempt-*')):
        schedule=attempt/'schedule.json'
        if schedule.is_file() and any(x['id']==job['id'] for x in json.loads(schedule.read_text(encoding='utf-8'))):
            found.append(attempt)
    return found


def read_events(path:Path):
    for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
        try:yield json.loads(line)
        except ValueError:continue


def status(runtime:Path)->dict:
    protocol=json.loads((runtime/'protocol.json').read_text(encoding='utf-8'))
    schedule=json.loads((runtime/'schedule.json').read_text(encoding='utf-8'))
    rows=[];sessions=set();turns=0;historical_errors=0;historical_interruptions=0
    for job in schedule:
        roots=attempts(runtime,job);latest=roots[-1]
        folder=latest/'runs'/job['id'];result=folder/'result.json'
        history=[]
        for root in roots:
            old=root/'runs'/job['id'];rp=old/'result.json'
            if rp.is_file():
                state=json.loads(rp.read_text(encoding='utf-8'))['status']
                historical_errors+=state=='infrastructure_error'
                history.append({'path':old.relative_to(runtime).as_posix(),'state':state})
            elif old.exists():
                health=coordinator_health(root)
                state=('running' if health.get('alive') and health.get('state')=='running' else
                       'unknown' if health.get('alive') is None else 'interrupted')
                historical_interruptions+=state=='interrupted'
                history.append({'path':old.relative_to(runtime).as_posix(),'state':state})
            for log in old.glob('*.jsonl') if old.exists() else []:
                turns+=1
                for event in read_events(log):
                    if event.get('type')=='thread.started':sessions.add(event['thread_id'])
        common={**job,'attempt_count':len(history),'attempts':history,'result_directory':folder.relative_to(runtime).as_posix()}
        if result.exists():
            r=json.loads(result.read_text(encoding='utf-8'))
            rows.append({**common,'state':r['status'],'passed':r.get('grade',{}).get('passed'),
                         'total':r.get('grade',{}).get('total'),'executor_seconds':r.get('executor_seconds')})
        elif folder.exists():
            logs=list(folder.glob('*.jsonl'));phases=sorted(p.stem for p in logs)
            health=coordinator_health(latest)
            active=job['id'] in health.get('active_pairs',[])
            state=('unknown' if health.get('alive') is None else
                   'running' if health.get('healthy') and active else
                   'waiting' if health.get('healthy') else
                   'unresponsive' if health.get('alive') and health.get('state')=='running' else 'interrupted')
            rows.append({**common,'state':state,'turn_logs':phases,'coordinator':health,
                         'latest_log_age_seconds':round(max(0,time.time()-max(p.stat().st_mtime for p in logs)),1) if logs else None,
                         'activity_note':'Log silence is observation only, not an AI task deadline or proof of failure'})
        else:rows.append({**common,'state':'queued'})
    counts=dict(Counter(r['state'] for r in rows))
    complete=sum(counts.get(k,0) for k in counts if k not in {'running','queued','interrupted','unresponsive','unknown','waiting'})
    return {'format':2,'model':protocol['model'],'reasoning_effort':protocol['reasoning_effort'],
            'ai_execution_budget_seconds':protocol['ai_execution_budget_seconds'],
            'planned_pairs':len(schedule),'finished_pairs':complete,'state_counts':counts,
            'historical_infrastructure_errors':historical_errors,'historical_interruptions':historical_interruptions,
            'distinct_role_sessions_started':len(sessions),'role_turn_logs':turns,'pairs':rows,
            'conclusion':'No performance conclusion until evidence is complete and verified'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(status(args.runtime),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
