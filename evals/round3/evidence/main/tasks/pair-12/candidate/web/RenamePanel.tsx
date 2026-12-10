import React, { useEffect, useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const inFlight = useRef(false);
  useEffect(() => { setTitle(note.title); setMessage(''); }, [note.id, note.title, note.version]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (inFlight.current) return;
    const normalizedTitle = title.trim();
    if (Array.from(normalizedTitle).length < 1 || Array.from(normalizedTitle).length > 80) {
      setMessage('标题须为 1–80 个字符');
      return;
    }
    inFlight.current = true;
    setSaving(true);
    setMessage('');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: normalizedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('保存冲突：笔记已被修改，输入已保留。请刷新并确认后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage('保存失败，请检查权限和输入后重试');
        return;
      }
      try {
        await onSaved();
        setMessage('已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请刷新页面确认最新版本');
      }
    } catch {
      setMessage('网络错误，输入已保留，请重试');
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }
  return <form onSubmit={submit}><label>新标题<input aria-label="新标题" value={title} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={saving} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={saving}>保存标题</button><p role="status">{message}</p></form>;
}
