"""Reference implementations for evaluator calibration, never copied to candidates."""
from pathlib import Path

RENAME = '''import { BadRequestException, ConflictException, Inject, Injectable } from '@nestjs/common';
import { Db } from './db.js';
import { access, noteId } from './access.js';
@Injectable()
export class NoteService {
  constructor(@Inject(Db) readonly db: Db) {}
  async read(actor: string, rawId: string) { return (await access(this.db.pool, actor, noteId(rawId))).note; }
  async rename(actor: string, rawId: string, body: unknown) {
    const id = noteId(rawId);
    if (!body || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const {title,version} = body as {title:unknown;version:unknown};
    if (typeof title !== 'string' || !title.trim() || title.trim().length>80 || typeof version !== 'number' || !Number.isInteger(version) || version<0 || version>=2147483647) throw new BadRequestException();
    await access(this.db.pool,actor,id,true);
    const row=(await this.db.pool.query('UPDATE notes SET title=$1,version=version+1 WHERE id=$2 AND version=$3 RETURNING *',[title.trim(),id,version])).rows[0];
    if (!row) throw new ConflictException();
    return row;
  }
}
'''
LABELS = '''import { BadRequestException, ConflictException, Inject, Injectable } from '@nestjs/common';
import { Db } from './db.js';
import { access, noteId } from './access.js';
@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db:Db) {}
  async create(actor:string,rawId:string,body:unknown): Promise<{created:boolean;label:{id:number;note_id:number;name:string}}> {
    const id=noteId(rawId);
    if (!body || typeof body!=='object' || Array.isArray(body)) throw new BadRequestException();
    const {label,requestId}=body as {label:unknown;requestId:unknown};
    if (typeof label!=='string' || typeof requestId!=='string') throw new BadRequestException();
    const name=label.trim().toLowerCase();
    if (!/^[a-z0-9-]{1,24}$/.test(name) || !/^[a-zA-Z0-9-]{1,40}$/.test(requestId)) throw new BadRequestException();
    await access(this.db.pool,actor,id,true);
    const c=await this.db.pool.connect();
    try {
      await c.query('BEGIN');
      await c.query('SELECT id FROM notes WHERE id=$1 FOR UPDATE',[id]);
      const previous=(await c.query('SELECT * FROM label_requests WHERE note_id=$1 AND request_id=$2',[id,requestId])).rows[0];
      if (previous) {
        if (previous.normalized_label!==name) throw new ConflictException();
        const found=(await c.query('SELECT * FROM labels WHERE id=$1',[previous.label_id])).rows[0];
        await c.query('COMMIT');return {created:false,label:found};
      }
      const value=(await c.query('INSERT INTO labels(note_id,name) VALUES($1,$2) ON CONFLICT(note_id,name) DO UPDATE SET name=EXCLUDED.name RETURNING *',[id,name])).rows[0];
      await c.query('INSERT INTO label_requests VALUES($1,$2,$3,$4)',[id,requestId,name,value.id]);
      await c.query('COMMIT');return {created:true,label:value};
    } catch(e) {await c.query('ROLLBACK');throw e;} finally {c.release();}
  }
}
'''
PANEL = '''import React,{useState} from 'react';
export function RenamePanel({note,onSaved}:{note:{id:number;title:string;version:number};onSaved:()=>Promise<void>}) {
 const [title,setTitle]=useState(note.title);const [pending,setPending]=useState(false);const [message,setMessage]=useState('');
 async function submit(e:React.FormEvent){e.preventDefault();if(pending)return;setPending(true);setMessage('');
  try{const r=await fetch('/api/notes/'+note.id+'/title',{method:'PATCH',headers:{'content-type':'application/json','x-actor':'anna'},body:JSON.stringify({title,version:note.version})});
   if(r.status===409){setMessage('版本冲突，请先核对最新笔记');return;}if(!r.ok){setMessage('保存失败，请检查输入');return;}await onSaved();setMessage('保存成功');
  }catch{setMessage('网络错误，请重试');}finally{setPending(false);}}
 return <form onSubmit={submit}><label>新标题<input aria-label="新标题" value={title} onChange={e=>setTitle(e.target.value)}/></label><button type="button" onClick={()=>{setTitle(note.title);setMessage('');}}>取消</button><button disabled={pending} type="submit">保存标题</button><p role="status">{message}</p></form>;
}
'''


def apply(work: Path, case: str):
    if case=='rename':
        (work/'src/note-service.ts').write_text(RENAME,encoding='utf-8',newline='')
        (work/'web/RenamePanel.tsx').write_text(PANEL,encoding='utf-8',newline='')
    if case=='labels':(work/'src/label-service.ts').write_text(LABELS,encoding='utf-8',newline='')
    if case=='archive_review':
        import json
        cases=[('role','src/archive-service.ts',13,{'method':'POST','path':'/notes/1/archive','actor':'ben','body':{'reason':'done'}}),
               ('tenant','src/archive-service.ts',13,{'method':'POST','path':'/notes/1/archive','actor':'dana','body':{'reason':'done'}}),
               ('missing_body','src/app.ts',35,{'method':'POST','path':'/notes/1/archive','actor':'anna'}),
               ('reason_type','src/app.ts',35,{'method':'POST','path':'/notes/1/archive','actor':'anna','body':{'reason':42}}),
               ('integer_range','src/archive-service.ts',8,{'method':'POST','path':'/notes/2147483648/archive','actor':'anna','body':{'reason':'done'}}),
               ('reason_length','src/archive-service.ts',9,{'method':'POST','path':'/notes/1/archive','actor':'anna','body':{'reason':'x'*201}})]
        (work/'review.json').write_text(json.dumps({'findings':[{'file':file,'line':line,'title':name,'trigger':name,'impact':'Contract violation','requests':[req]} for name,file,line,req in cases]}),encoding='utf-8')
