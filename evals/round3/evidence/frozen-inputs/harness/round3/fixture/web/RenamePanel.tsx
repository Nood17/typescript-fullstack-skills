import React, { useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  async function submit(event: React.FormEvent) { event.preventDefault(); setMessage('尚未接入'); }
  return <form onSubmit={submit}><label>新标题<input aria-label="新标题" value={title} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit">保存标题</button><p role="status">{message}</p></form>;
}
