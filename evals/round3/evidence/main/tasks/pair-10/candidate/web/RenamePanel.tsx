import React, { useEffect, useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const submitting = useRef(false);
  useEffect(() => { setTitle(note.title); }, [note.id, note.title, note.version]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被其他人修改。已保留输入，请先核对最新内容后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage(response.status === 403 ? '没有修改权限，输入已保留。' : `保存失败（${response.status}），输入已保留，请检查后重试。`);
        return;
      }
      const saved = await response.json();
      setTitle(saved.title);
      try {
        await onSaved();
        setMessage('标题已保存。');
      } catch {
        setMessage('标题已保存，但刷新显示失败，请刷新页面查看最新内容。');
      }
    } catch {
      setMessage('网络错误，输入已保留，请重试。');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }
  return <form onSubmit={submit} aria-busy={pending}><label>新标题<input aria-label="新标题" value={title} disabled={pending} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={pending} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={pending}>保存标题</button><p role="status">{message}</p></form>;
}
