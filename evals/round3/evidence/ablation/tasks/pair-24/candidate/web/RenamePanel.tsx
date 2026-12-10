import React, { useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const submitting = useRef(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setMessage('');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('保存冲突：笔记已被其他人修改。已保留您的输入，请刷新并核对后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage('保存失败，请检查标题、权限后重试。');
        return;
      }
      const saved = await response.json();
      setTitle(saved.title);
      try {
        await onSaved();
        setMessage('保存成功');
      } catch {
        setMessage('标题已保存，但刷新显示失败，请刷新页面查看。');
      }
    } catch {
      setMessage('网络错误，未能确认保存结果。已保留输入，可以重试。');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }

  return <form onSubmit={submit} aria-busy={pending}>
    <label>新标题<input aria-label="新标题" value={title} disabled={pending} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={pending} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={pending}>{pending ? '保存中…' : '保存标题'}</button>
    <p role="alert">{message}</p>
  </form>;
}
