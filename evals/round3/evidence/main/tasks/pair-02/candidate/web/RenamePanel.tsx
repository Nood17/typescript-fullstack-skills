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
    const normalizedTitle = title.trim();
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) {
      setMessage('请输入 1–80 个字符的标题');
      return;
    }
    submitting.current = true;
    setPending(true);
    setMessage('');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: normalizedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被他人修改。已保留你的输入，请重新读取并确认后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage('保存失败，请检查权限和输入后重试');
        return;
      }
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请重新加载笔记');
      }
    } catch {
      setMessage('网络错误，未能确认保存结果，请重试');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }
  return <form onSubmit={submit}><label>新标题<input aria-label="新标题" disabled={pending} value={title} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={pending} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={pending}>保存标题</button><p role="status" aria-live="polite">{message}</p></form>;
}
