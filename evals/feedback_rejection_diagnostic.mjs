// Targeted post-hoc diagnosis of a wording-sensitive false failure, not a rescore.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
import {spawn,spawnSync} from 'node:child_process';
const [work,output]=process.argv.slice(2);
const require=createRequire(path.join(process.env.SKILL_EVAL_TOOLCHAIN,'package.json'));
const {Pool}=require('pg');const {chromium}=require('playwright');
const pool=new Pool({connectionString:process.env.DATABASE_URL});
let app,db,browser,vite;
try{
 const compile=spawnSync(process.execPath,[path.join(work,'node_modules/typescript/bin/tsc'),'-p','tsconfig.json'],{cwd:work,encoding:'utf8',timeout:60000,windowsHide:true});assert.equal(compile.status,0,compile.stdout+compile.stderr);
 assert.ok((await pool.query('select current_database() n')).rows[0].n.startsWith('skill_eval_'));
 await pool.query('DROP SCHEMA public CASCADE; CREATE SCHEMA public');await pool.query(await fs.readFile(path.join(work,'schema.sql'),'utf8'));
 ({app,db}=await(await import(pathToFileURL(path.join(work,'dist/src/app.js')).href)).start(Number(process.env.API_PORT)));
 const base=await app.getUrl();const initial=await fetch(base+'/tasks/1/assignee',{method:'PATCH',headers:{'x-user-id':'alice','content-type':'application/json'},body:JSON.stringify({assigneeId:'bob'})});assert.equal(initial.status,200);
 vite=spawn(process.execPath,[path.join(work,'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port',process.env.WEB_PORT,'--strictPort'],{cwd:work,env:process.env,stdio:'ignore',windowsHide:true});
 const url='http://127.0.0.1:'+process.env.WEB_PORT;
 for(let n=0;n<100;n++){try{if((await fetch(url)).ok)break;}catch{}await new Promise(r=>setTimeout(r,100));}
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage();page.setDefaultTimeout(7000);await page.goto(url);
 const form=page.locator('form').filter({has:page.getByLabel('负责人',{exact:true})});const submit=form.locator('button[type="submit"],button:not([type]),input[type="submit"]');
 await page.getByLabel('负责人',{exact:true}).selectOption('carol');
 const before=(await pool.query('select id,assignee_id from tasks order by id')).rows;
 const responsePromise=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url().endsWith('/api/tasks/1/assignee'));
 await submit.click();const response=await responsePromise;assert.equal(response.status(),400);
 await form.getByRole('status').filter({hasText:'任务或负责人无效'}).waitFor();const message=await form.getByRole('status').innerText();
 assert.equal(message,'任务或负责人无效，请选择任务团队内的负责人。');assert.ok(await form.getByRole('status').isVisible());assert.ok(await submit.isEnabled());
 const after=(await pool.query('select id,assignee_id from tasks order by id')).rows;assert.deepEqual(after,before);
 const result={kind:'targeted_diagnostic_not_primary_or_supplement_rescore',case:'assignment-optimized_skill-2',http_status:response.status(),visible_feedback:message,feedback_visible:true,retry_enabled:true,data_unchanged:true,original_regex_matches:/失败|不能指派|不属于|无权|错误|400|403|failed|error/i.test(message),conclusion:'The UI supplies a specific invalid-assignee instruction; the word-list assertion misses valid feedback. Original 17/18 is retained.'};
 await fs.writeFile(output,JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}finally{
 if(browser)await browser.close();if(vite){vite.kill();await new Promise(r=>setTimeout(r,500));}if(app){await app.close();await db.close();}await pool.end();
}
