"""Generate reproducible, evidence-based indexes from the lock and installed Skills."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PHASES = {
    'beginner-fullstack': '流程入口与验收', 'research': '调研与技术核对',
    'domain-modeling': '需求、领域术语与规则', 'codebase-design': '设计、模块与边界',
    'frontend-design': '视觉设计', 'tailwind-design-system': '主题与组件',
    'vercel-react-best-practices': 'React 渲染与性能', 'nextjs-docs': 'Next 版本文档与实现',
    'vite': '独立应用构建', 'wxt-docs': '浏览器扩展',
    'nestjs': 'API 初始化与模块', 'nestjs-feature': 'HTTP 接口与校验',
    'nestjs-auth': '身份与权限', 'nestjs-data': 'Nest ORM 接入（先核对 ORM）',
    'supabase-postgres-best-practices': 'PostgreSQL、SQL 与数据隔离',
    'nestjs-testing': '后端测试', 'vitest': '单元与组件测试',
    'test-driven-development': '业务行为测试先行',
    'playwright-best-practices': '持久化 TypeScript E2E', 'playwright-cli': '交互浏览器（需对应 CLI）',
    'systematic-debugging': '复现与根因', 'code-review': '需求与工程复查',
    'web-design-guidelines': 'UI 与无障碍复查', 'nestjs-production': '生产准备',
    'verification-before-completion': '完成前验证', 'skill-judge': 'Skill 内容质量诊断',
    'skill-benchmark': 'Skill 任务性能对照',
}


def scalar(text: str, key: str) -> str:
    front = re.match(r'\A---\s*\n(.*?)\n---', text, re.S)
    if not front:
        raise ValueError('Missing frontmatter')
    lines = front[1].splitlines()
    for i, line in enumerate(lines):
        if not line.startswith(key+':'):
            continue
        value = line.split(':', 1)[1].strip()
        if value in {'>', '>-', '>+', '|', '|-', '|+'}:
            pieces=[]
            for following in lines[i+1:]:
                if following and not following[0].isspace():break
                pieces.append(following.strip())
            return ' '.join(pieces).strip()
        if value.startswith('"') and value.endswith('"'):
            return json.loads(value)
        if value.startswith("'") and value.endswith("'"):
            return value[1:-1].replace("''", "'")
        return value
    raise ValueError(f'Missing {key}')


def build_index(root: Path, lock: dict) -> dict:
    sources={}
    for source in lock['sources']:
        for item in source['skills']:
            folder=item['directory']
            if folder in sources:raise ValueError(f'Duplicate directory: {folder}')
            sources[folder]={'repo':source['repo'], 'ref':source['ref'], 'path':item['path'],
                             'expected_name':item['name'], 'upstream_name':item.get('upstream_name',item['name'])}
    for name in lock['local_skills']:
        if name in sources:raise ValueError(f'Duplicate local/source name: {name}')
        sources[name]={'repo':None,'ref':None,'path':None,'expected_name':name,'upstream_name':None}
    unregistered={p.parent.name for p in (root/'.agents/skills').glob('*/SKILL.md')}-set(sources)
    if unregistered:raise ValueError(f'Unregistered Skill directories: {sorted(unregistered)}')
    adapted={a['path'].split('/')[2] for a in lock.get('local_adaptations',[])}
    entries=[];seen={};fingerprints={}
    for folder,source in sorted(sources.items()):
        entry=root/'.agents/skills'/folder/'SKILL.md'
        body=entry.read_text(encoding='utf-8-sig');name=scalar(body,'name');description=scalar(body,'description')
        if name!=source['expected_name'] or name!=folder:raise ValueError(f'Name/directory mismatch: {folder} -> {name}')
        if name in seen:raise ValueError(f'Duplicate Skill name: {name}')
        if not description:raise ValueError(f'Empty description: {name}')
        seen[name]=folder
        files=[p for p in entry.parent.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        digest=hashlib.sha256(entry.read_bytes()).hexdigest();fingerprints.setdefault(digest,[]).append(name)
        entries.append({'name':name,'phase':PHASES.get(name,'未分类，需人工归档'),'description':description,
                        'entry':entry.relative_to(root).as_posix(), 'entry_sha256':digest,
                        'entry_bytes':entry.stat().st_size,'files':len(files),'bytes':sum(p.stat().st_size for p in files),
                        'adapted':folder in adapted, 'source':source})
    return {'format':1,'count':len(entries),'entries':entries,
            'identical_entry_groups':[v for v in fingerprints.values() if len(v)>1],
            'scope':'File inventory and routing metadata; not a performance certification'}


def markdown(index: dict, root: Path, output: Path) -> str:
    lines=['# Skills 索引','',f"实际登记 **{index['count']}** 个 Skills。依据锁定清单与已安装入口生成；修改后重新运行索引命令。",
           '', '按当前任务只选主责与必要参考；文件大小不是已加载上下文成本。名称唯一/入口相同检查不等于语义去重或性能证明。',
           '', '| Skill / 入口 | 阶段 | 来源与固定提交 | 本地适配 | 入口字节 / 文件数 |', '| --- | --- | --- | --- | --- |']
    for e in index['entries']:
        source=e['source'];link=Path(os.path.relpath(root/e['entry'],output.parent)).as_posix()
        origin=f"[{source['repo']}](https://github.com/{source['repo']}/tree/{source['ref']}/{source['path']}) `{source['ref'][:12]}`" if source['repo'] else '本地编写'
        lines.append(f"| [{e['name']}]({link}) | {e['phase']} | {origin} | {'是' if e['adapted'] else '—'} | {e['entry_bytes']} / {e['files']} |")
    lines+=['','## 名称与直接重复检查','',f"同名登记：0；入口逐字节完全相同组：{len(index['identical_entry_groups'])}。",
            '相邻能力保留职责区分：skill-judge 做内容诊断，skill-benchmark 做任务性能对照；playwright-cli 做交互操作，playwright-best-practices 做落盘 E2E。',
            '', '## 如何调用','', '```text','按此索引找到当前任务的 Skill，读取对应 SKILL.md。',
            '先核对项目规范、依赖版本和工具条件，再执行并报告实际验证。','```','']
    return '\n'.join(lines)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--lock',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args();root=args.root.resolve()
    lock_path=args.lock or root/'skills.lock.json';output=args.output or root/'docs/Skills索引.md'
    index=build_index(root,json.loads(lock_path.read_text(encoding='utf-8')))
    desired={output:markdown(index,root,output).encode('utf-8'),output.with_suffix('.json'):(json.dumps(index,ensure_ascii=False,indent=2)+'\n').encode('utf-8')}
    for p,data in desired.items():
        if args.check:
            if not p.is_file() or p.read_bytes()!=data:raise SystemExit(f'Stale/missing index: {p}')
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    print(f"{'Verified' if args.check else 'Indexed'} {index['count']} Skills; {len(index['identical_entry_groups'])} exact-entry duplicate groups.")


if __name__=='__main__':main()
