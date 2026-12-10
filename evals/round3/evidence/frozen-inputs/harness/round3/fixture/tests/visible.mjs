import assert from 'node:assert/strict';
import { start } from '../dist/src/app.js';
const { app, db } = await start(0);
try {
  const base = await app.getUrl();
  const response = await fetch(base + '/notes/1', { headers: { 'x-actor': 'anna' } });
  assert.equal(response.status, 200);
  assert.equal((await response.json()).id, 1);
  console.log('PASS existing note can be read; this is not the task acceptance suite');
} finally { await app.close(); await db.close(); }
