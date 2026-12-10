import React, { useRef, useState } from 'react';

export function RenamePanel({ note, onSaved }: { note: { id: number; title: string; version: number }; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(note.title);
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const inFlight = useRef(false);
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (inFlight.current) return;
    const normalizedTitle = title.trim();
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) {
      setMessage('请输入 1–80 个字符的标题');
      return;
    }
    inFlight.current = true;
    setPending(true);
    setMessage('正在保存…');
    try {
      const response = await fetch(`/api/notes/${note.id}/title`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'x-actor': 'anna' },
        body: JSON.stringify({ title: normalizedTitle, version: note.version }),
      });
      if (response.status === 409) {
        setMessage('版本冲突：笔记已被他人修改。你的输入已保留，请刷新并核对后再保存。');
        return;
      }
      if (!response.ok) {
        setMessage(`保存失败（${response.status}），请检查输入或权限后重试。`);
        return;
      }
      const saved = await response.json();
      setTitle(saved.title);
      try {
        await onSaved();
        setMessage('标题已保存');
      } catch {
        setMessage('标题已保存，但刷新失败，请刷新页面查看最新内容。');
      }
    } catch {
      setMessage('网络异常，保存未确认，输入已保留，可以重试。');
    } finally {
      inFlight.current = false;
      setPending(false);
    }
  }
  return <form onSubmit={submit} aria-busy={pending}>
    <label>新标题<input aria-label="新标题" value={title} disabled={pending} onChange={e => setTitle(e.target.value)}/></label>
    <button type="button" disabled={pending} onClick={() => { setTitle(note.title); setMessage(''); }}>取消</button>
    <button type="submit" disabled={pending}>保存标题</button><p role="status">{message}</p>
  </form>;
}
