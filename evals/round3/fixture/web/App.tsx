import React, { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { RenamePanel } from './RenamePanel.js';

type Note = { id: number; title: string; version: number };
function App() {
  const [note, setNote] = useState<Note | null>(null);
  const load = useCallback(async () => {
    const r = await fetch('/api/notes/1', { headers: { 'x-actor': 'anna' } });
    if (!r.ok) throw new Error('读取失败');
    setNote(await r.json());
  }, []);
  useEffect(() => { load().catch(() => {}); }, [load]);
  if (!note) return <p>加载中</p>;
  return <main><h1>笔记标题</h1><p data-testid="current-title">{note.title}</p>
    <p data-testid="current-version">{note.version}</p><RenamePanel note={note} onSaved={load}/></main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
