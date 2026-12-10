// Post-hoc UI diagnostic, separate from frozen grading. Never changes candidate artifacts/scores.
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
const scratch=await fs.mkdtemp(path.join(target,'ui-copy-'));
for(const rel of ['web','index.html','vite.config.ts','package.json'])await fs.cp(path.join(work,rel),path.join(scratch,rel),{recursive:true});
await fs.symlink(path.join(toolchain,'node_modules'),path.join(scratch,'node_modules'),'junction');
const server=net.createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;await new Promise(r=>server.close(r));
const vite=spawn(process.execPath,[path.join(toolchain,'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port',String(port),'--strictPort'],{cwd:scratch,env:process.env,stdio:'ignore',windowsHide:true});
let browser,release,handled=Promise.resolve();let result;
try{
 const base='http://127.0.0.1:'+port;let ready=false;
 for(let i=0;i<100;i++){try{if((await fetch(base)).ok){ready=true;break;}}catch{}await new Promise(r=>setTimeout(r,100));}assert.ok(ready,'Vite not ready');
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage();page.setDefaultTimeout(5000);
 const note={id:1,title:'初始笔记',version:0};
 await page.route('**/api/notes/1',r=>r.fulfill({status:200,contentType:'application/json',body:JSON.stringify(note)}));
 let arrived;const started=new Promise(r=>arrived=r);const gate=new Promise(r=>release=r);
 await page.route('**/api/notes/1/title',r=>{handled=(async()=>{arrived();await gate;await r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({...note,title:'等待测试',version:1})});})();return handled;});
 await page.goto(base);await page.getByLabel('新标题',{exact:true}).fill('等待测试');
 await page.getByRole('button',{name:'保存标题',exact:true}).click();
 await Promise.race([started,new Promise((_,reject)=>setTimeout(()=>reject(Error('No PATCH issued')),5000))]);
 const submit=page.locator('form button[type="submit"]');
 await expect(submit).toBeDisabled();
 result={diagnostic_kind:'post-hoc UI-only isolated-copy check; not a new primary score',
         source_sha256:sha(original),submit_disabled:await submit.isDisabled(),
         visible_submit_text:await submit.innerText(),original_exact_name_locator_count:await page.getByRole('button',{name:'保存标题',exact:true}).count(),
         api:'mocked only for UI pending-state diagnostic; not database/backend evidence',
         candidate_unchanged:sha(await fs.readFile(source))===sha(original)};
}catch(e){result={diagnostic_kind:'post-hoc UI-only check',error:String(e.stack||e).slice(0,2000),candidate_unchanged:sha(await fs.readFile(source))===sha(original)};}
finally{
 if(release)release();try{await handled;}catch{}
 if(browser)await browser.close();vite.kill();
 await fs.writeFile(output,JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
