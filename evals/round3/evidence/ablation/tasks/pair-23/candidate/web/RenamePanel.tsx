import React, { useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const submitting = useRef(false);
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (submitting.current) return;
    const trimmedTitle = title.trim();
    if (Array.from(trimmedTitle).length < 1 || Array.from(trimmedTitle).length > 80) {
      setMessage('请输入 1–80 个字符的标题');
      return;
    }
    submitting.current = true;
    setPending(true);
    setMessage('');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: trimmedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('修改冲突：笔记已被他人更新。已保留输入，请刷新并确认最新内容后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage('保存失败，请检查权限或输入后重试');
        return;
      }
      const saved = await response.json();
      setTitle(saved.title);
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新显示失败，请刷新页面查看');
      }
    } catch {
      setMessage('网络错误，已保留输入，可以再次保存重试');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }
  return <form onSubmit={submit} aria-busy={pending}><label>新标题<input aria-label="新标题" value={title} disabled={pending} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={pending} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={pending}>保存标题</button><p role="status">{message}</p></form>;
}
