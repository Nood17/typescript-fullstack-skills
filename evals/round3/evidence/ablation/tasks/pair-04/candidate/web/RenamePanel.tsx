import React, { useEffect, useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const inFlight = useRef(false);
  useEffect(() => { setTitle(note.title); }, [note.id, note.title, note.version]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (inFlight.current) return;
    const trimmedTitle = title.trim();
    if ([...trimmedTitle].length < 1 || [...trimmedTitle].length > 80) {
      setMessage('请输入 1–80 个字符的标题');
      return;
    }
    inFlight.current = true;
    setSaving(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: trimmedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被修改。已保留你的输入，请刷新并核对后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage('保存失败，请检查权限和标题后重试');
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
      setMessage('网络错误，已保留输入，可以重试保存');
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }
  return <form onSubmit={submit}><label>新标题<input aria-label="新标题" value={title} disabled={saving} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={saving} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={saving}>保存标题</button><p role="status" aria-live="polite">{message}</p></form>;
}
