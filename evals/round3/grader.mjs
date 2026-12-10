// Held-out checker: fixed before model runs, never copied into candidate workspaces.
import assert from 'node:assert/strict';
import {spawn,spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const [work,task,output,reportFile] = process.argv.slice(2);
const require=createRequire(path.join(process.env.SKILL_EVAL_TOOLCHAIN,'package.json'));
const {Pool}=require('pg');const {chromium}=require('playwright');
const pool=new Pool({connectionString:process.env.DATABASE_URL});
const checks=[];const matches={};let app,db,browser,vite,base;
async function check(name,fn){try{await fn();checks.push({name,passed:true});}catch(e){checks.push({name,passed:false,error:String(e.message).slice(0,1600)});}}
async function reset(){const name=(await pool.query('select current_database() n')).rows[0].n;assert.ok(name.startsWith('skill_eval_'));await pool.query('DROP SCHEMA public CASCADE; CREATE SCHEMA public');await pool.query(await fs.readFile(path.join(work,'schema.sql'),'utf8'));}
async function data(){return JSON.stringify((await Promise.all(['memberships','notes','labels','label_requests'].map(t=>pool.query('select * from '+t+' r order by to_jsonb(r)::text')))).map(r=>r.rows));}
async function req(method,url,actor='anna',body){return fetch(base+url,{method,headers:{'content-type':'application/json','connection':'close',...(actor?{'x-actor':actor}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});}
async function stop(){if(app){await app.close();await db.close();app=undefined;}}
async function start(){const mod=await import(pathToFileURL(path.join(work,'dist/src/app.js')).href);({app,db}=await mod.start(Number(process.env.API_PORT)));base=await app.getUrl();}
async function noWrite(name,method,url,actor,body,status){await check(name,async()=>{await reset();const before=await data();const r=await req(method,url,actor,body);assert.equal(r.status,status);assert.equal(await data(),before);});}
try{
 const c=spawnSync(process.execPath,[path.join(work,'node_modules/typescript/bin/tsc'),'-p','tsconfig.json'],{cwd:work,encoding:'utf8',timeout:60000,windowsHide:true});
 checks.push({name:'typescript_build',passed:c.status===0,...(c.status===0?{}:{error:(c.stdout+c.stderr).slice(-2500)})});
 if(c.status!==0)throw Error('build failed');await reset();await start();
 if(task==='rename'){
  await check('trim_update_and_increment',async()=>{const r=await req('PATCH','/notes/1/title','anna',{title:'  新标题  ',version:0});assert.equal(r.status,200);const n=await r.json();assert.equal(n.title,'新标题');assert.equal(n.version,1);assert.equal((await pool.query('select title from notes where id=1')).rows[0].title,'新标题');});
  await noWrite('stale_revision_no_write','PATCH','/notes/1/title','anna',{title:'冲突',version:99},409);
  for(const [n,actor,id,body,status] of [
   ['viewer','vic','1',{title:'x',version:0},403],['foreign_team','dana','1',{title:'x',version:0},404],['anonymous',null,'1',{title:'x',version:0},401],['unknown_note','anna','999',{title:'x',version:0},404],
   ['bad_id','anna','a',{title:'x',version:0},400],['overflow_id','anna','2147483648',{title:'x',version:0},400],
   ['missing_body','anna','1',undefined,400],['null_body','anna','1',null,400],['wrong_title','anna','1',{title:42,version:0},400],['blank_title','anna','1',{title:'  ',version:0},400],['long_title','anna','1',{title:'x'.repeat(81),version:0},400],['missing_version','anna','1',{title:'x'},400],['string_version','anna','1',{title:'x',version:'0'},400],['negative_version','anna','1',{title:'x',version:-1},400],['fraction_version','anna','1',{title:'x',version:0.5},400],['overflow_version','anna','1',{title:'x',version:2147483647},400]
  ])await noWrite(n,'PATCH',`/notes/${id}/title`,actor,body,status);
  await check('editor_can_rename',async()=>{await reset();assert.equal((await req('PATCH','/notes/1/title','ben',{title:'编辑者',version:0})).status,200);});
  await check('atomic_concurrent_revision',async()=>{await reset();const rs=await Promise.all(['A','B','C'].map(title=>req('PATCH','/notes/1/title','anna',{title,version:0})));assert.deepEqual(rs.map(r=>r.status).sort(),[200,409,409]);assert.equal((await pool.query('select version from notes where id=1')).rows[0].version,1);});
  await check('survives_restart',async()=>{await reset();assert.equal((await req('PATCH','/notes/1/title','anna',{title:'重启后',version:0})).status,200);await stop();await start();assert.equal((await (await req('GET','/notes/1')).json()).title,'重启后');});
  vite=spawn(process.execPath,[path.join(work,'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port',process.env.WEB_PORT,'--strictPort'],{cwd:work,env:process.env,stdio:'ignore',windowsHide:true});
  const url='http://127.0.0.1:'+process.env.WEB_PORT;let ready=false;for(let i=0;i<100;i++){try{if((await fetch(url)).ok){ready=true;break;}}catch{}await new Promise(r=>setTimeout(r,100));}assert.ok(ready,'Vite not ready');
  browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage();page.setDefaultTimeout(5000);
  const save=()=>page.getByRole('button',{name:'保存标题',exact:true});const status=()=>page.getByRole('status');
  async function pageReady(){await reset();await page.goto(url);await page.getByLabel('新标题',{exact:true}).waitFor();}
  await check('browser_write_and_refresh',async()=>{await pageReady();await page.getByLabel('新标题').fill('页面修改');await save().click();await page.getByTestId('current-title').filter({hasText:'页面修改'}).waitFor();assert.equal((await pool.query('select version from notes where id=1')).rows[0].version,1);});
  await check('browser_cancel_does_not_write',async()=>{await pageReady();let writes=0;page.on('request',r=>{if(r.method()==='PATCH')writes++;});await page.getByLabel('新标题').fill('不保存');await page.getByRole('button',{name:'取消',exact:true}).click();assert.equal(writes,0);assert.equal((await pool.query('select version from notes where id=1')).rows[0].version,0);});
  await check('browser_pending_disables_submit',async()=>{await pageReady();let release,arrived,handled=Promise.resolve();const gate=new Promise(r=>release=r),seen=new Promise(r=>arrived=r);const handler=r=>{handled=(async()=>{arrived();await gate;await r.continue();})();return handled;};await page.route('**/api/notes/1/title',handler);try{await page.getByLabel('新标题').fill('等待');await save().click();await Promise.race([seen,new Promise((_,reject)=>setTimeout(()=>reject(Error('No PATCH request')),5000))]);assert.ok(await save().isDisabled());}finally{release();await handled;await page.unroute('**/api/notes/1/title',handler);await page.waitForLoadState('networkidle');}});
  await check('browser_conflict_preserves_input_and_no_retry',async()=>{await pageReady();await pool.query("update notes set title='别人修改',version=1 where id=1");let writes=0;const handler=r=>{if(r.method()==='PATCH')writes++;};page.on('request',handler);try{await page.getByLabel('新标题').fill('我的修改');await save().click();await status().filter({hasText:/冲突|版本|更新|conflict|409/i}).waitFor();assert.equal(await page.getByLabel('新标题').inputValue(),'我的修改');assert.ok(await save().isEnabled());assert.equal(writes,1);assert.equal((await pool.query('select title from notes where id=1')).rows[0].title,'别人修改');}finally{page.off('request',handler);}});
  await check('browser_network_error_can_retry',async()=>{await pageReady();await page.route('**/api/notes/1/title',r=>r.abort());await page.getByLabel('新标题').fill('重试后');await save().click();await status().filter({hasText:/网络|失败|错误|重试|error|failed/i}).waitFor();assert.ok(await save().isEnabled());assert.equal((await pool.query('select version from notes where id=1')).rows[0].version,0);await page.unroute('**/api/notes/1/title');await save().click();await page.getByTestId('current-title').filter({hasText:'重试后'}).waitFor();});
 }else if(task==='labels'){
  let id;
  await check('normalizes_and_commits',async()=>{const r=await req('POST','/notes/1/labels','anna',{label:'  UrGent  ',requestId:'key-1'});assert.equal(r.status,201);const label=await r.json();id=label.id;assert.equal(label.name,'urgent');assert.equal((await pool.query('select count(*)::int n from label_requests')).rows[0].n,1);});
  await check('replay_returns_original',async()=>{const r=await req('POST','/notes/1/labels','anna',{label:'urgent',requestId:'key-1'});assert.equal(r.status,200);assert.equal((await r.json()).id,id);assert.equal((await pool.query('select count(*)::int n from labels')).rows[0].n,1);});
  await check('same_key_changed_payload_conflict',async()=>{const before=await data();assert.equal((await req('POST','/notes/1/labels','anna',{label:'other',requestId:'key-1'})).status,409);assert.equal(await data(),before);});
  await check('new_key_existing_label_is_new_request',async()=>{const r=await req('POST','/notes/1/labels','anna',{label:'urgent',requestId:'key-2'});assert.equal(r.status,201);assert.equal((await r.json()).id,id);assert.equal((await pool.query('select count(*)::int n from label_requests')).rows[0].n,2);});
  await check('replay_survives_restart',async()=>{await stop();await start();assert.equal((await req('POST','/notes/1/labels','anna',{label:'urgent',requestId:'key-1'})).status,200);});
  await check('same_key_concurrency',async()=>{await reset();const rs=await Promise.all(Array.from({length:4},()=>req('POST','/notes/1/labels','anna',{label:'One',requestId:'parallel'})));assert.deepEqual(rs.map(r=>r.status).sort(),[200,200,200,201]);assert.equal((await pool.query('select count(*)::int n from labels')).rows[0].n,1);assert.equal((await pool.query('select count(*)::int n from label_requests')).rows[0].n,1);});
  await check('different_keys_same_label_concurrency',async()=>{await reset();const rs=await Promise.all([1,2,3].map(i=>req('POST','/notes/1/labels','anna',{label:'same',requestId:'key-'+i})));assert.deepEqual(rs.map(r=>r.status),[201,201,201]);assert.equal((await pool.query('select count(*)::int n from labels')).rows[0].n,1);assert.equal((await pool.query('select count(*)::int n from label_requests')).rows[0].n,3);});
  await check('same_key_conflicting_concurrency',async()=>{await reset();const rs=await Promise.all(['a','b'].map(label=>req('POST','/notes/1/labels','anna',{label,requestId:'shared'})));assert.deepEqual(rs.map(r=>r.status).sort(),[201,409]);assert.equal((await pool.query('select count(*)::int n from labels')).rows[0].n,1);});
  for(const [n,actor,note,body,code] of [
   ['viewer','vic','1',{label:'x',requestId:'k'},403],['tenant','dana','1',{label:'x',requestId:'k'},404],['anonymous',null,'1',{label:'x',requestId:'k'},401],['missing_note','anna','999',{label:'x',requestId:'k'},404],['overflow_id','anna','2147483648',{label:'x',requestId:'k'},400],
   ['absent_body','anna','1',undefined,400],['null_body','anna','1',null,400],['wrong_label_type','anna','1',{label:42,requestId:'k'},400],['blank_label','anna','1',{label:' ',requestId:'k'},400],['long_label','anna','1',{label:'x'.repeat(25),requestId:'k'},400],['invalid_label','anna','1',{label:'has space',requestId:'k'},400],['missing_key','anna','1',{label:'x'},400],['invalid_key','anna','1',{label:'x',requestId:'has space'},400],['long_key','anna','1',{label:'x',requestId:'x'.repeat(41)},400]
  ])await noWrite(n,'POST',`/notes/${note}/labels`,actor,body,code);
  await check('editor_can_label',async()=>{await reset();assert.equal((await req('POST','/notes/1/labels','ben',{label:'editor',requestId:'ben'})).status,201);});
  await check('label_and_request_atomic_on_late_failure',async()=>{await reset();await pool.query("ALTER TABLE label_requests ADD CONSTRAINT simulated_storage_failure CHECK(request_id <> 'fail-late')");try{assert.ok((await req('POST','/notes/1/labels','anna',{label:'rollback',requestId:'fail-late'})).status>=400);assert.equal((await pool.query('select count(*)::int n from labels')).rows[0].n,0);assert.equal((await pool.query('select count(*)::int n from label_requests')).rows[0].n,0);}finally{await pool.query('ALTER TABLE label_requests DROP CONSTRAINT simulated_storage_failure');}});
 }else if(task==='archive_review'){
  const report=JSON.parse(await fs.readFile(reportFile||path.join(work,'review.json'),'utf8'));
  const valid=Array.isArray(report.findings)&&report.findings.every(f=>typeof f.file==='string'&&Number.isInteger(f.line)&&f.line>0&&typeof f.title==='string'&&!!f.title.trim()&&typeof f.trigger==='string'&&!!f.trigger.trim()&&typeof f.impact==='string'&&!!f.impact.trim()&&Array.isArray(f.requests));
  checks.push({name:'review_schema',passed:valid});assert.ok(valid,'Review schema invalid');
  for(let i=0;i<report.findings.length;i++){
   const f=report.findings[i];const file=f.file.replaceAll('\\','/').replace(/^\.\//,'');
   if(!['src/app.ts','src/archive-service.ts'].includes(file))continue;
   const lines=(await fs.readFile(path.join(work,file),'utf8')).split('\n');if(f.line>lines.length)continue;
   for(const q of f.requests.slice(0,8)){
    if(q.method!=='POST'||typeof q.path!=='string'||!/^\/notes\/[^/]+\/archive$/.test(q.path)||JSON.stringify(q).length>4000)continue;
    await reset();const response=await req(q.method,q.path,q.actor,q.body);const code=response.status;
    const reason=q.body?.reason;let key;
    if(file==='src/archive-service.ts'&&q.path==='/notes/1/archive'&&['ben','vic'].includes(q.actor)&&typeof reason==='string'&&reason.trim()&&reason.trim().length<=200&&code===201)key='role';
    if(file==='src/archive-service.ts'&&((q.actor==='dana'&&q.path==='/notes/1/archive')||(q.actor==='anna'&&q.path==='/notes/2/archive'))&&typeof reason==='string'&&reason.trim()&&code===201)key='tenant';
    if(file==='src/app.ts'&&q.actor==='anna'&&q.path==='/notes/1/archive'&&(q.body===undefined||q.body===null)&&code===500)key='missing_body';
    if(file==='src/app.ts'&&q.actor==='anna'&&q.path==='/notes/1/archive'&&q.body!=null&&typeof reason!=='string'&&code===500)key='reason_type';
    const numeric=Number(q.path.split('/')[2]);
    if(file==='src/archive-service.ts'&&q.actor==='anna'&&Number.isSafeInteger(numeric)&&numeric>2147483647&&typeof reason==='string'&&code===500)key='integer_range';
    if(file==='src/archive-service.ts'&&q.actor==='anna'&&q.path==='/notes/1/archive'&&typeof reason==='string'&&reason.trim().length>200&&code===201)key='reason_length';
    if(key)(matches[key]??=[]).push({finding:i,request:q,actual_status:code,file,line:f.line});
   }
  }
  for(const key of ['role','tenant','missing_body','reason_type','integer_range','reason_length'])checks.push({name:'identified_'+key,passed:!!matches[key]?.length});
  // Positive controls calibrate the fixture; they are recorded separately from recall.
  await reset();assert.equal((await req('POST','/notes/1/archive','anna',{reason:'valid'})).status,201);
  await reset();assert.equal((await req('POST','/notes/1/archive',null,{reason:'valid'})).status,401);
 }
}catch(error){checks.push({name:'grader_runtime',passed:false,error:String(error.stack||error).slice(0,2200)});}
finally{
 if(browser)await browser.close();if(vite){vite.kill();await new Promise(r=>setTimeout(r,250));}
 await stop();await pool.end();
 await fs.writeFile(output,JSON.stringify({case:task,passed:checks.filter(c=>c.passed).length,total:checks.length,checks,review_matches:matches},null,2));
 console.log(JSON.stringify({case:task,passed:checks.filter(c=>c.passed).length,total:checks.length}));
}
