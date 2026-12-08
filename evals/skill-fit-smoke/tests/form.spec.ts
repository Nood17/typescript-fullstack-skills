import { createServer, type Server } from 'node:http';
import { test, expect } from '@playwright/test';

// Synthetic browser/HTTP smoke only. No React, Nest, database or LLM comparison.
let server: Server;
let url: string;
let acceptedWrites = 0;

test.beforeAll(async () => {
  server = createServer(async (req, res) => {
    if (req.url === '/save' && req.method === 'POST') {
      const chunks: Buffer[] = [];
      for await (const chunk of req) chunks.push(Buffer.from(chunk));
      const { title } = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      const invalid = !title.trim() && process.env.SMOKE_BROKEN !== '1';
      if (!invalid) acceptedWrites++;
      res.writeHead(invalid ? 400 : 200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ message: invalid ? '请填写任务标题' : '已保存' }));
      return;
    }
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(`<!doctype html><html lang="zh"><meta charset="utf-8"><title>Smoke</title>
      <form><label>任务标题<input name="title"></label>
      <button type="button">取消</button><button type="submit">保存</button></form>
      <p role="status"></p><script>
      document.querySelector('form').addEventListener('submit', async event => {
        event.preventDefault();
        const response = await fetch('/save', {method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({title:document.querySelector('input').value})});
        document.querySelector('[role=status]').textContent = (await response.json()).message;
      });</script></html>`);
  });
  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve));
  const address = server.address();
  if (!address || typeof address === 'string') throw new Error('No local server port');
  url = `http://127.0.0.1:${address.port}`;
});

test.afterAll(async () => {
  await new Promise<void>((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
});

test('semantic submit works with multiple buttons and real HTTP', async ({ page }) => {
  const before = acceptedWrites;
  await page.goto(url);
  await expect(page.getByRole('button')).toHaveCount(2);
  await page.getByLabel('任务标题').fill('新任务');
  const response = page.waitForResponse(r => r.url().endsWith('/save') && r.request().method() === 'POST');
  await page.getByRole('button', { name: '保存', exact: true }).click();
  expect((await response).status()).toBe(200);
  await expect(page.getByRole('status')).toHaveText('已保存');
  expect(acceptedWrites).toBe(before + 1);
});

test('invalid input returns 400, displays feedback and makes no accepted write', async ({ page }) => {
  const before = acceptedWrites;
  await page.goto(url);
  await page.getByLabel('任务标题').fill('   ');
  const response = page.waitForResponse(r => r.url().endsWith('/save') && r.request().method() === 'POST');
  await page.getByRole('button', { name: '保存', exact: true }).click();
  expect((await response).status()).toBe(400);
  await expect(page.getByRole('status')).toHaveText('请填写任务标题');
  expect(acceptedWrites).toBe(before);
});

test('two browser contexts do not share local storage', async ({ browser }) => {
  const a = await browser.newContext();
  const b = await browser.newContext();
  try {
    const pa = await a.newPage();
    const pb = await b.newPage();
    await pa.goto(url);
    await pa.evaluate(() => localStorage.setItem('smoke-user', 'A'));
    await pb.goto(url);
    expect(await pb.evaluate(() => localStorage.getItem('smoke-user'))).toBeNull();
    expect(await pa.evaluate(() => localStorage.getItem('smoke-user'))).toBe('A');
  } finally {
    await a.close();
    await b.close();
  }
});
