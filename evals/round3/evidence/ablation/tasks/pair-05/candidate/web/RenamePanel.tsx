import React, { useEffect, useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const pending = useRef(false);
  useEffect(() => {
    setTitle(note.title);
    setMessage('');
  }, [note.id, note.title, note.version]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (pending.current) return;
    pending.current = true;
    setSaving(true);
    setMessage('');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('保存冲突：笔记已被修改。输入已保留，请刷新并核对最新内容后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage(`保存失败（${response.status}），请检查输入或权限后重试。`);
        return;
      }
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请刷新页面查看最新内容。');
      }
    } catch {
      setMessage('网络错误，保存失败。输入已保留，可以重试。');
    } finally {
      pending.current = false;
      setSaving(false);
    }
  }
  return <form onSubmit={submit}><label>新标题<input aria-label="新标题" value={title} disabled={saving} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={saving} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={saving}>保存标题</button><p role="status" aria-live="polite">{message}</p></form>;
}
