"""Supplementary grouped ablation; never modify an ongoing parent experiment."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import types

REPO=Path(__file__).resolve().parents[2]
SEED=20261211
GROUPS={
    'full_control': (),
    'no_workflow': ('beginner-fullstack','test-driven-development','systematic-debugging','verification-before-completion'),
    'no_stack': ('nestjs','nestjs-feature','nestjs-auth','nestjs-data','nestjs-testing','nestjs-production',
                 'supabase-postgres-best-practices','vercel-react-best-practices','vite','vitest',
                 'playwright-best-practices','playwright-cli'),
    'no_review': ('code-review','web-design-guidelines'),
}
MATRIX={
    'rename': ('full_control','no_workflow','no_stack'),
    'labels': ('full_control','no_workflow','no_stack'),
    'archive_review': ('full_control','no_workflow','no_review'),
}


def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()


def save_json(p:Path,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='')


def jobs(repeats:int)->list:
    blocks=[]
    for i,(case,arms) in enumerate(MATRIX.items()):
        for n in range(1,repeats+1):
            shift=(n-1+i)%len(arms)
            order=arms[shift:]+arms[:shift]
            blocks.append([(case,arm,n) for arm in order])
    random.Random(SEED).shuffle(blocks)
    return [job for block in blocks for job in block]


def safe_remove(folder:Path,root:Path):
    expected_root=root.resolve();resolved=folder.resolve()
    if resolved==expected_root or not resolved.is_relative_to(expected_root):
        raise ValueError('Refusing removal outside generated condition workspace')
    if folder.is_symlink() or (hasattr(folder,'is_junction') and folder.is_junction()):
        raise ValueError('Refusing linked Skill directory')
    shutil.rmtree(folder)


def patch_routes(text:str,removed:tuple)->str:
    def markdown_link(match):
        label,target=match.groups()
        if target.startswith(('http:','https:','mailto:','#')):return match.group(0)
        parts=target.replace('\\','/').split('/')
        if any(name in parts for name in removed):return label+'（本条件未提供此 Skill）'
        return match.group(0)
    text=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',markdown_link,text)
    for name in sorted(removed,key=len,reverse=True):
        text=re.sub(r'(?:\.\./)+(?:'+re.escape(name)+r')/SKILL\.md', '本条件未提供此 Skill',text)
        text=text.replace('superpowers:'+name,'本条件未提供此 Skill')
        text=text.replace('$'+name,'本条件未提供此 Skill')
    return text


def prepare_condition(work:Path,arm:str,runroot:Path,frozen:Path):
    if arm not in GROUPS:raise ValueError('Unknown ablation condition')
    removed=GROUPS[arm]
    old=json.loads((work/'skills.lock.json').read_text(encoding='utf-8'))
    original={p.relative_to(work).as_posix():sha(p) for p in (work/'.agents/skills').rglob('*') if p.is_file()}
    if not removed:
        assert original==old['files'],'Full control must equal frozen package bytes'
        save_json(runroot/'condition-manifest.json',{'condition':arm,'removed':[],'routing_modified':[],
                  'skill_count':len(list((work/'.agents/skills').glob('*/SKILL.md'))),'files':original})
        return
    for name in removed:
        target=work/'.agents/skills'/name
        if not target.is_dir():raise ValueError('Removal target absent: '+name)
        safe_remove(target,work)
    modified=[]
    # Remove unavailable local routing targets only; add no replacement tutorial.
    for p in sorted((work/'.agents/skills').rglob('*.md')):
        before=p.read_text(encoding='utf-8');after=patch_routes(before,removed)
        if after!=before:p.write_bytes(after.encode('utf-8'));modified.append(p.relative_to(work).as_posix())
    flow=work/'docs/全流程Skill分工.md'
    if flow.is_file():
        before=flow.read_text(encoding='utf-8');after=patch_routes(before,removed)
        if after!=before:flow.write_bytes(after.encode('utf-8'));modified.append(flow.relative_to(work).as_posix())
    locked=copy.deepcopy(old)
    for src in locked['sources']:src['skills']=[s for s in src['skills'] if s['directory'] not in removed]
    locked['sources']=[s for s in locked['sources'] if s['skills']]
    locked['local_skills']=[s for s in locked['local_skills'] if s not in removed]
    prefixes=tuple('.agents/skills/'+name+'/' for name in removed)
    locked['upstream_files']={k:v for k,v in locked.get('upstream_files',{}).items() if not k.startswith(prefixes)}
    locked['local_adaptations']=[a for a in locked.get('local_adaptations',[]) if not a['path'].startswith(prefixes)]
    locked['files']={p.relative_to(work).as_posix():sha(p) for p in (work/'.agents/skills').rglob('*') if p.is_file()}
    save_json(work/'skills.lock.json',locked)
    index=json.loads((frozen/'skill-resources/docs/Skills索引.json').read_text(encoding='utf-8'))
    index['entries']=[e for e in index['entries'] if e['name'] not in removed]
    index['count']=len(index['entries'])
    lines=['# 当前条件可用 Skills','', '只使用实际存在的入口；未提供的 Skill 按任务和公共项目规范处理。',
           '', '| Skill | 阶段 | 入口 |','| --- | --- | --- |']
    for e in index['entries']:
        p=work/e['entry'];e['entry_sha256']=sha(p);e['entry_bytes']=p.stat().st_size
        found=[x for x in p.parent.rglob('*') if x.is_file()]
        e['files']=len(found);e['bytes']=sum(x.stat().st_size for x in found)
        link=os.path.relpath(p,work/'docs').replace('\\','/')
        lines.append(f"| {e['name']} | {e['phase']} | [SKILL.md]({link}) |")
    save_json(work/'docs/Skills索引.json',index)
    (work/'docs/Skills索引.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='')
    present={p.parent.name for p in (work/'.agents/skills').glob('*/SKILL.md')}
    assert not present.intersection(removed)
    assert present=={e['name'] for e in index['entries']}
    # An active Markdown entry must not route to a removed local Skill.
    for p in (work/'.agents/skills').glob('*/SKILL.md'):
        body=p.read_text(encoding='utf-8')
        for name in removed:assert not re.search(r'\.\./'+re.escape(name)+r'/SKILL\.md',body),(p,name)
    save_json(runroot/'condition-manifest.json',{'condition':arm,'removed':list(removed),
              'routing_modified':modified,'skill_count':len(present),'files':locked['files'],
              'interpretation':'Folder availability ablation with minimal route repair; shared project guidance and model knowledge remain.'})


def generated_runner(source:str)->str:
    old="arm=='with_skill'"
    if source.count(old)!=2:raise ValueError('Frozen runner interface changed')
    source=source.replace(old,"arm!='without_skill'")
    anchor="            (requester/'AGENTS.md').write_text("
    if source.count(anchor)!=1:raise ValueError('Expected one condition preparation hook')
    source=source.replace(anchor,"            prepare_condition(work,arm,runroot)\n"+anchor)
    original="jobs=[(case,arm,n) for case in CASES for arm in ARMS for n in range(1,args.repeats+1)];random.Random(20261210).shuffle(jobs)"
    if source.count(original)!=1:raise ValueError('Expected frozen scheduler')
    source=source.replace(original,'jobs=ablation_jobs(args.repeats)')
    old_prompt='使用 $beginner-fullstack，按需读取本项目专项 Skills；评测类 Skill 不适用于本次业务任务。'
    if source.count(old_prompt)!=1:raise ValueError('Expected one Skill invocation prompt')
    source=source.replace(old_prompt,'按需读取本项目实际提供的 Skills；不存在的条目略过，评测类 Skill 不适用于本次业务任务。')
    return source


def prepare(runtime:Path,parent:Path,repeats:int,workers:int):
    protocol=json.loads((parent/'protocol.json').read_text(encoding='utf-8'))
    if (parent/'frozen').resolve().is_relative_to(runtime.resolve()):raise ValueError('Invalid source/runtime nesting')
    for rel,h in protocol['frozen_files'].items():
        if sha(parent/'frozen'/rel)!=h:raise ValueError('Parent frozen file changed: '+rel)
    for name in ['run_ab.py','feedback_run.py','cases.json']:
        if sha(REPO/'evals'/name)!=sha(parent/'frozen/harness'/name):raise ValueError('Shared runner helper changed')
    runtime.mkdir(parents=True,exist_ok=True)
    frozen=runtime/'frozen'
    if frozen.exists():
        plan=json.loads((runtime/'ablation-plan.json').read_text(encoding='utf-8'))
        assert plan['parent_protocol_sha256']==sha(parent/'protocol.json')
        assert plan['repeats']==repeats and plan['workers']==workers
        assert sha(frozen/'harness/round3/ablation.py')==sha(Path(__file__)),'Registered ablation code changed'
        return frozen,plan
    shutil.copytree(parent/'frozen',frozen)
    generated=generated_runner((parent/'frozen/harness/round3/run.py').read_text(encoding='utf-8'))
    (frozen/'harness/round3/run-ablation-generated.py').write_bytes(generated.encode('utf-8'))
    shutil.copy2(Path(__file__),frozen/'harness/round3/ablation.py')
    plan={'format':1,'date':'2026-12-10','type':'Supplementary prospective grouped ablation after parent experiment launch',
          'parent_protocol_sha256':sha(parent/'protocol.json'),'parent_model':protocol['model'],'parent_reasoning_effort':protocol['reasoning_effort'],
          'groups':{k:list(v) for k,v in GROUPS.items()},'matrix':{k:list(v) for k,v in MATRIX.items()},
          'repeats':repeats,'workers':workers,'random_seed':SEED,'pairs':len(jobs(repeats)),
          'parent_finished_at_registration':len(list((parent/'runs').glob('*/result.json'))),
          'prior_observation':'One parent result status and aggregate 5/8 were visible before this extension. No completed artifact or detailed grade was inspected to choose removals. Do not claim fully outcome-blind preregistration.',
          'schedule':'Case/repetition blocks shuffled with fixed seed; cyclic arm order balances positions across 3 repeats. Fresh full control shares neutral invocation with all ablation conditions.',
          'contrast':'Each removed group vs fresh full_control on the same applicable tasks. Do not pool fresh full_control with parent with_skill (invocation and timing differ).',
          'availability':'Remove whole Skill folders, filter lock/index, repair only direct local routes. No stub replacement or compensating tutorial; common project docs remain.',
          'limits':['Group-level incremental package effect, not per-Skill certification or removal of model knowledge',
                    'Shared docs/other Skills may express similar practices',
                    'Concurrent workloads may affect wall time; report time, usage and quality separately'],
          'generated_runner_sha256':sha(frozen/'harness/round3/run-ablation-generated.py')}
    save_json(runtime/'ablation-plan.json',plan)
    shutil.copy2(parent/'calibration.json',runtime/'calibration.json')
    save_json(runtime/'calibration-transfer.json',{'source_protocol_sha256':sha(parent/'protocol.json'),
              'calibration_sha256':sha(parent/'calibration.json'),
              'same_grader_sha256':sha(parent/'frozen/harness/round3/grader.mjs'),
              'same_fixture_files':{k:v for k,v in protocol['frozen_files'].items() if k.startswith('harness/round3/fixture/')},
              'interpretation':'Reuse parent gold/seed calibration only because fixture and held-out grader bytes are identical. Package-removal checks are separate.'})
    for arm in GROUPS:
        dest=runtime/'preflight'/arm;dest.mkdir(parents=True)
        shutil.copytree(frozen/'.agents',dest/'.agents');shutil.copy2(frozen/'skills.lock.json',dest/'skills.lock.json')
        shutil.copytree(frozen/'skill-resources/docs',dest/'docs')
        prepare_condition(dest,arm,runtime/'preflight-manifests'/arm,frozen)
    print('REGISTERED '+str(plan['pairs'])+' new pairs; package removal and full-control byte checks passed',flush=True)
    return frozen,plan


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',required=True,type=Path)
    parser.add_argument('--source-runtime',required=True,type=Path)
    parser.add_argument('--toolchain',required=True,type=Path)
    parser.add_argument('--repeats',default=3,type=int)
    parser.add_argument('--workers',default=1,type=int)
    parser.add_argument('--prepare-only',action='store_true')
    args=parser.parse_args();runtime=args.runtime.absolute();parent=args.source_runtime.absolute()
    if runtime.is_relative_to(REPO) or runtime==parent:raise SystemExit('Ablation runtime must be separate and outside source repository')
    frozen,plan=prepare(runtime,parent,args.repeats,args.workers)
    if args.prepare_only:return
    sys.path.insert(0,str(REPO/'evals'))
    generated=frozen/'harness/round3/run-ablation-generated.py'
    namespace=types.ModuleType('round3_ablation_frozen');namespace.__file__=str(generated)
    exec(compile(generated.read_text(encoding='utf-8'),str(generated),'exec'),namespace.__dict__)
    namespace.REPO=REPO;namespace.ARMS=tuple(GROUPS);namespace.ablation_jobs=jobs
    namespace.freeze=lambda _:frozen
    namespace.prepare_condition=lambda work,arm,runroot:prepare_condition(work,arm,runroot,frozen)
    base_save=namespace.save
    def registered_save(path,value):
        if path.name=='protocol.json':
            assert value['model']==plan['parent_model'] and value['reasoning_effort']==plan['parent_reasoning_effort'],'Model differs from registered parent'
            value.update(ablation=plan,random_seed=SEED,
                         methods='All conditions use frozen parent task/method inputs, neutral invocation, and the selected Skill availability. Parent main results remain separate.',
                         review_scoring='Identical held-out grader and fixture bytes reused from parent calibration; ablation does not modify scoring.')
        base_save(path,value)
    namespace.save=registered_save
    sys.argv=[str(generated),'--runtime',str(runtime),'--toolchain',str(args.toolchain),
              '--repeats',str(args.repeats),'--workers',str(args.workers)]
    namespace.main()


if __name__=='__main__':main()
