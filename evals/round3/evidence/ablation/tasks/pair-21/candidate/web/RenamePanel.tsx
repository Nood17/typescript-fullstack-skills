import React, { useEffect, useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const pending = useRef(false);
  useEffect(() => { setTitle(note.title); }, [note.id, note.title, note.version]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (pending.current) return;
    pending.current = true;
    setSaving(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被修改。你的输入已保留，请刷新查看最新内容后重新编辑。');
        return;
      }
      if (!response.ok) {
        setMessage(`保存失败（HTTP ${response.status}），请检查标题和权限后重试。标题去除首尾空白后须为 1–80 个字符。`);
        return;
      }
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新显示失败，请刷新页面查看最新内容。');
      }
    } catch {
      setMessage('网络错误，未能确认保存结果。输入已保留，可以重试。');
    } finally {
      pending.current = false;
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
