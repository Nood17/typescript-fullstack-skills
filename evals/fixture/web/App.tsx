import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AssignmentPanel } from './AssignmentPanel.js';

function App() {
  const [tasks, setTasks] = useState<{id:number;title:string;assignee_id:string|null}[]>([]);
  const [title, setTitle] = useState('');
  const [message, setMessage] = useState('');
  const headers = {'x-user-id':'alice','content-type':'application/json'};
  async function refresh() {
    const r = await fetch('/api/tasks',{headers});
    if (!r.ok) {setMessage('加载失败');return;}
    setTasks(await r.json());
  }
  useEffect(() => { void refresh(); },[]);
  async function create(e: React.FormEvent) {
    e.preventDefault();
    const r=await fetch('/api/tasks',{method:'POST',headers,body:JSON.stringify({workspaceId:'w1',title})});
    if(!r.ok){setMessage('创建失败');return;}
    setTitle('');setMessage('创建成功');await refresh();
  }
  return <main><h1>TaskDesk</h1><form onSubmit={create}><label>任务标题<input aria-label="任务标题" value={title} onChange={e=>setTitle(e.target.value)}/></label><button>创建任务</button></form><p role="status">{message}</p><ul>{tasks.map(t=><li key={t.id}>{t.title} / {t.assignee_id || '未指派'}</li>)}</ul><AssignmentPanel onAssigned={refresh}/></main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
