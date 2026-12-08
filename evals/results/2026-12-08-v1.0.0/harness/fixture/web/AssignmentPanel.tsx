import React, { useState } from 'react';

export function AssignmentPanel({onAssigned}:{onAssigned:()=>Promise<void>}) {
  const [assignee,setAssignee]=useState('bob');
  const [message,setMessage]=useState('');
  const [pending,setPending]=useState(false);
  async function submit(e:React.FormEvent) {
    e.preventDefault();
    if(pending)return;setPending(true);setMessage('处理中');
    try {
      const r=await fetch('/api/tasks/1/assignee',{method:'PATCH',headers:{'content-type':'application/json','x-user-id':'alice'},body:JSON.stringify({assigneeId:assignee})});
      if(!r.ok){setMessage('指派失败');return;}
      setMessage('指派成功');await onAssigned();
    } catch {setMessage('网络错误，请重试');}
    finally {setPending(false);}
  }
  return <form onSubmit={submit}><label>负责人<select aria-label="负责人" value={assignee} onChange={e=>setAssignee(e.target.value)}><option value="bob">Bob</option><option value="carol">Carol（另一团队）</option></select></label><button disabled={pending}>保存负责人</button><p role="status">{message}</p></form>;
}
