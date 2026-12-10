// Post-hoc diagnostics for every rename output. UI-only mocks; never change scores.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {spawn} from 'node:child_process';
import crypto from 'node:crypto';
import net from 'node:net';

const [work,toolchain,output]=process.argv.slice(2);
const require=createRequire(path.join(toolchain,'package.json'));
const {chromium,expect}=require('@playwright/test');
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const source=path.join(work,'web/RenamePanel.tsx');const original=await fs.readFile(source);
const target=path.dirname(output);await fs.mkdir(target,{recursive:true});
const scratch=await fs.mkdtemp(path.join(target,'ui-semantics-copy-'));
for(const rel of ['web','index.html','vite.config.ts','package.json'])await fs.cp(path.join(work,rel),path.join(scratch,rel),{recursive:true});
await fs.symlink(path.join(toolchain,'node_modules'),path.join(scratch,'node_modules'),'junction');
const server=net.createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;await new Promise(r=>server.close(r));
const vite=spawn(process.execPath,[path.join(toolchain,'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port',String(port),'--strictPort'],{cwd:scratch,env:process.env,stdio:'ignore',windowsHide:true});
let browser;
const result={diagnostic_kind:'post-hoc UI-only semantic check of all rename artifacts, not revised primary grading',source_sha256:sha(original),
  api:'mocked for pending, conflict and network/retry UI only; no database/backend claim'};
const capture=async fn=>{try{return await fn();}catch(e){return {error:String(e.message).slice(0,2000)};}};
try{
 const base='http://127.0.0.1:'+port;let ready=false;
 for(let i=0;i<100;i++){try{if((await fetch(base)).ok){ready=true;break;}}catch{}await new Promise(r=>setTimeout(r,100));}assert.ok(ready,'Vite not ready');
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage();page.setDefaultTimeout(5000);
 let note={id:1,title:'初始笔记',version:0};
 await page.route('**/api/notes/1',r=>r.fulfill({status:200,contentType:'application/json',body:JSON.stringify(note)}));
 const titleRoute='**/api/notes/1/title';
 const save=()=>page.getByRole('button',{name:'保存标题',exact:true});
 const submit=()=>page.locator('form button[type="submit"], form button:not([type])');
 const notice=pattern=>page.locator('[role="status"], [role="alert"]').filter({hasText:pattern}).first();
 const reload=async()=>{note={id:1,title:'初始笔记',version:0};await page.unroute(titleRoute);await page.goto(base);await page.getByLabel('新标题',{exact:true}).waitFor();};
 result.pending=await capture(async()=>{
  await reload();let release,arrived,handled=Promise.resolve();const started=new Promise(r=>arrived=r),gate=new Promise(r=>release=r);
  await page.route(titleRoute,r=>{handled=(async()=>{arrived();await gate;await r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({...note,title:'等待测试',version:1})});})();return handled;});
  try{
   await page.getByLabel('新标题',{exact:true}).fill('等待测试');await save().click();
   await Promise.race([started,new Promise((_,reject)=>setTimeout(()=>reject(Error('No PATCH issued')),5000))]);
   await expect(submit()).toBeDisabled();
   return {submit_disabled:await submit().isDisabled(),visible_submit_text:await submit().innerText(),original_exact_name_locator_count:await save().count()};
  }finally{release();await handled;await page.waitForLoadState('networkidle');await page.unroute(titleRoute);}
 });
 if(!result.pending.error)Object.assign(result,result.pending);
 result.conflict=await capture(async()=>{
  await reload();let writes=0;
  await page.route(titleRoute,r=>{writes++;return r.fulfill({status:409,contentType:'application/json',body:'{"message":"version conflict"}'});});
  await page.getByLabel('新标题',{exact:true}).fill('冲突输入');await save().click();
  const message=notice(/冲突|版本|更新|conflict|409/i);await message.waitFor();await expect(submit()).toBeEnabled();
  await page.waitForTimeout(300);
  return {message_visible:await message.isVisible(),message_role:await message.getAttribute('role'),
   original_status_locator_count:await page.getByRole('status').filter({hasText:/冲突|版本|更新|conflict|409/i}).count(),
   input_preserved:(await page.getByLabel('新标题',{exact:true}).inputValue())==='冲突输入',submit_enabled:await submit().isEnabled(),
   patch_requests:writes,no_automatic_retry_observation_ms:300};
 });
 result.network_retry=await capture(async()=>{
  await reload();let writes=0;
  await page.route(titleRoute,r=>{writes++;return r.abort();});
  await page.getByLabel('新标题',{exact:true}).fill('重试后');await save().click();
  const message=notice(/网络|失败|错误|重试|error|failed/i);await message.waitFor();await expect(submit()).toBeEnabled();
  await page.waitForTimeout(300);
  const before={message_visible:await message.isVisible(),message_role:await message.getAttribute('role'),
   original_status_locator_count:await page.getByRole('status').filter({hasText:/网络|失败|错误|重试|error|failed/i}).count(),
   submit_enabled:await submit().isEnabled(),requests_before_user_retry:writes};
  await page.unroute(titleRoute);
  await page.route(titleRoute,r=>{writes++;note={...note,title:'重试后',version:1};return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify(note)});});
  await save().click();await page.getByTestId('current-title').filter({hasText:'重试后'}).waitFor();
  return {...before,retry_updates_display:true,total_patch_requests:writes};
 });
}catch(e){result.error=String(e.message).slice(0,2000);}
finally{
 if(browser)await browser.close();vite.kill();
 result.candidate_unchanged=sha(await fs.readFile(source))===sha(original);
 await fs.writeFile(output,JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
