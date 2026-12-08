import assert from 'node:assert/strict';
import {start} from '../dist/src/app.js';
const {app,db}=await start(0);
try {
  const url=await app.getUrl();
  assert.equal((await fetch(url+'/health')).status,200);
  const r=await fetch(url+'/tasks',{headers:{'x-user-id':'alice'}});
  assert.equal(r.status,200);
  assert.ok(Array.isArray(await r.json()));
  console.log('PASS: health and list smoke checks only');
} finally {await app.close();await db.close();}
