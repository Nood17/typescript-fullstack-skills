import React, { useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const inFlight = useRef(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (inFlight.current) return;
    const normalizedTitle = title.trim();
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) {
      setMessage('标题须为 1–80 个字符（不含首尾空白）');
      return;
    }
    inFlight.current = true;
    setSaving(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: normalizedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被修改。请刷新后确认，当前输入已保留。');
        return;
      }
      if (!response.ok) {
        setMessage(`保存失败（${response.status}），输入已保留，请确认权限和标题后重试。`);
        return;
      }
      setTitle(normalizedTitle);
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请刷新页面查看最新版本。');
      }
    } catch {
      setMessage('网络错误，输入已保留，请重试。');
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }

  return <form onSubmit={submit} aria-busy={saving}>
    <label>新标题<input aria-label="新标题" value={title} disabled={saving} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={saving} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={saving}>保存标题</button>
    <p role="status">{message}</p>
  </form>;
}
