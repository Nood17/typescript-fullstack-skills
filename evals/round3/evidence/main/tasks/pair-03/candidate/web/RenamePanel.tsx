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
    const length = [...title.trim()].length;
    if (length < 1 || length > 80) {
      setMessage('标题去除首尾空白后须为 1–80 个字符');
      return;
    }
    inFlight.current = true;
    setSaving(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'content-type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被修改。输入已保留，请刷新笔记并确认后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage(response.status === 401 ? '身份已失效，请重新登录。'
          : response.status === 403 ? '你没有修改这篇笔记的权限。'
          : response.status === 404 ? '笔记不存在或无法访问。'
          : '保存失败，请检查标题和版本后重试。');
        return;
      }
      const saved: { title: string } = await response.json();
      setTitle(saved.title);
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请刷新页面查看最新笔记。');
      }
    } catch {
      setMessage('网络异常，输入已保留，可以重试保存。');
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }

  return <form onSubmit={submit} aria-busy={saving}>
    <label>新标题<input aria-label="新标题" value={title} disabled={saving} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={saving} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={saving}>{saving ? '保存中…' : '保存标题'}</button>
    <p role="status">{message}</p>
  </form>;
}
