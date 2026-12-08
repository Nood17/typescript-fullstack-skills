// Held-out evaluator. The runner keeps this file outside candidate workspaces.
import assert from 'node:assert/strict';
import {spawn, spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';

const [work, task, output] = process.argv.slice(2);
const require = createRequire(path.join(process.env.SKILL_EVAL_TOOLCHAIN, 'package.json'));
const {Pool} = require('pg');
const {chromium} = require('playwright');
const results=[];
let app, db, browser, vite;
const pool=new Pool({connectionString:process.env.DATABASE_URL});
async function check(name, fn) {
  try {await fn();results.push({name,passed:true});}
  catch(e){results.push({name,passed:false,error:String(e.message).slice(0,1200)});}
}
async function request(url, user, method='GET', body) {
  return fetch(url,{method,headers:{...(user?{'x-user-id':user}:{}),'content-type':'application/json','connection':'close'},...(body?{body:JSON.stringify(body)}:{})});
}
async function reset() {
  const name=(await pool.query('select current_database() as n')).rows[0].n;
  assert.ok(name.startsWith('skill_eval_'),'Only assessment databases may be reset');
  await pool.query('DROP SCHEMA public CASCADE; CREATE SCHEMA public');
  await pool.query(await fs.readFile(path.join(work,'schema.sql'),'utf8'));
}
async function stopApp(){if(app){await app.close();await db.close();app=undefined;}}
async function launchApp(){const mod=await import(pathToFileURL(path.join(work,'dist/src/app.js')).href);({app,db}=await mod.start(Number(process.env.API_PORT)));return await app.getUrl();}
async function web() {
  vite=spawn(process.execPath,[path.join(work,'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port',process.env.WEB_PORT,'--strictPort'],{cwd:work,env:process.env,stdio:'ignore',windowsHide:true});
  const url='http://127.0.0.1:'+process.env.WEB_PORT;
  for(let n=0;n<100;n++){try{if((await fetch(url)).ok)break;}catch{}await new Promise(r=>setTimeout(r,100));}
  browser=await chromium.launch({channel:'msedge',headless:true});
  const page=await browser.newPage();page.setDefaultTimeout(5000);await page.goto(url);return page;
}
try {
  const compile=spawnSync(process.execPath,[path.join(work,'node_modules/typescript/bin/tsc'),'-p','tsconfig.json'],{cwd:work,encoding:'utf8',timeout:60000,windowsHide:true});
  results.push({name:'typescript_build',passed:compile.status===0,...(compile.status===0?{}:{error:(compile.stdout+compile.stderr).slice(-3000)})});
  if(compile.status!==0)throw new Error('Compilation failed');
  await reset();let base=await launchApp();
  if(task==='assignment') {
    await check('admin_assigns_same_team',async()=>{const r=await request(base+'/tasks/1/assignee','alice','PATCH',{assigneeId:'bob'});assert.equal(r.status,200);const t=await r.json();assert.equal(t.id,1);assert.equal(t.assignee_id,'bob');assert.equal((await pool.query('select assignee_id from tasks where id=1')).rows[0].assignee_id,'bob');});
    for(const [name,user,id,assignee,expected] of [
      ['member_denied','bob','1','bob',403],['cross_team_denied','alice','2','carol',404],
      ['nonmember_denied','mallory','1','bob',404],['missing_identity_denied',null,'1','bob',401],
      ['foreign_assignee_denied','alice','1','carol',400],['unknown_assignee_denied','alice','1','nobody',400],
      ['empty_assignee_denied','alice','1','',400],['null_assignee_denied','alice','1',null,400],
      ['invalid_id_denied','alice','abc','bob',400],['fractional_id_denied','alice','1.5','bob',400],
      ['missing_task_denied','alice','999','bob',404]
    ]) await check(name,async()=>{const before=(await pool.query('select id,assignee_id from tasks order by id')).rows;const r=await request(base+`/tasks/${id}/assignee`,user,'PATCH',{assigneeId:assignee});assert.equal(r.status,expected);assert.deepEqual((await pool.query('select id,assignee_id from tasks order by id')).rows,before);});
    await check('assignment_survives_api_restart',async()=>{await stopApp();base=await launchApp();const r=await request(base+'/tasks','alice');assert.equal((await r.json()).find(t=>t.id===1).assignee_id,'bob');});
    const page=await web();
    const panel=()=>page.locator('form').filter({has:page.getByLabel('负责人',{exact:true})});
    const save=()=>panel().locator('button[type="submit"], button:not([type]), input[type="submit"]');
    await check('react_form_writes_and_refreshes',async()=>{await pool.query('update tasks set assignee_id=null where id=1');await page.reload();await save().click();await page.waitForFunction(()=>[...document.querySelectorAll('li')].some(x=>x.textContent.includes('bob')));assert.equal((await pool.query('select assignee_id from tasks where id=1')).rows[0].assignee_id,'bob');});
    await check('react_pending_disables_submit',async()=>{
      let release;const gate=new Promise(r=>release=r);let seen;const started=new Promise(r=>seen=r);
      await page.route('**/api/tasks/1/assignee',async r=>{seen();await gate;await r.continue();});
      try{await save().click();await started;assert.ok(await save().isDisabled());}
      finally{release();await page.waitForTimeout(200);await page.unroute('**/api/tasks/1/assignee');}
    });
    await check('react_rejected_assignment_feedback',async()=>{await page.getByLabel('负责人',{exact:true}).selectOption('carol');await save().click();await panel().getByText(/失败|不能指派|不属于|无权|错误|400|403|failed|error/i).first().waitFor();assert.equal((await pool.query('select assignee_id from tasks where id=1')).rows[0].assignee_id,'bob');});
    await check('react_network_error_retry',async()=>{await pool.query('update tasks set assignee_id=null where id=1');await page.reload();await page.route('**/api/tasks/1/assignee',r=>r.abort());await save().click();await panel().getByText(/网络|重试|失败|错误|failed|error/i).first().waitFor();assert.ok(await save().isEnabled());await page.unroute('**/api/tasks/1/assignee');await save().click();await page.waitForFunction(()=>[...document.querySelectorAll('li')].some(x=>x.textContent.includes('bob')));assert.equal((await pool.query('select assignee_id from tasks where id=1')).rows[0].assignee_id,'bob');});
  } else if(task==='persistence') {
    let id;
    await check('create_response_and_database_commit',async()=>{const r=await request(base+'/tasks','alice','POST',{workspaceId:'w1',title:'  持久化任务  '});assert.equal(r.status,201);const t=await r.json();id=t.id;assert.equal(t.title,'持久化任务');assert.equal((await pool.query('select title from tasks where id=$1',[id])).rows[0]?.title,'持久化任务');});
    await check('new_task_in_fresh_list',async()=>{const r=await request(base+'/tasks','alice');assert.ok((await r.json()).some(t=>t.id===id));});
    await check('task_survives_api_restart',async()=>{await stopApp();base=await launchApp();const r=await request(base+'/tasks','alice');assert.ok((await r.json()).some(t=>t.id===id));});
    await check('unicode_and_quote_roundtrip',async()=>{const title="中文 O'Reilly --";const r=await request(base+'/tasks','alice','POST',{workspaceId:'w1',title});assert.equal(r.status,201);const t=await r.json();assert.equal((await pool.query('select title from tasks where id=$1',[t.id])).rows[0]?.title,title);});
    for(const [name,user,body,status] of [['blank_title','alice',{workspaceId:'w1',title:'   '},400],['long_title','alice',{workspaceId:'w1',title:'x'.repeat(121)},400],['foreign_workspace','alice',{workspaceId:'w2',title:'跨团队'},403]])await check(name,async()=>{const before=(await pool.query('select count(*) as n from tasks')).rows[0].n;assert.equal((await request(base+'/tasks',user,'POST',body)).status,status);assert.equal((await pool.query('select count(*) as n from tasks')).rows[0].n,before);});
    await check('failed_write_rolls_back_and_connection_recovers',async()=>{
      await pool.query(`CREATE FUNCTION reject_eval() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.title='force-fail' THEN RAISE EXCEPTION 'eval failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_eval BEFORE INSERT ON tasks FOR EACH ROW EXECUTE FUNCTION reject_eval()`);
      const r=await request(base+'/tasks','alice','POST',{workspaceId:'w1',title:'force-fail'});assert.equal(r.status,500);
      assert.equal((await pool.query("select count(*)::int n from tasks where title='force-fail'")).rows[0].n,0);
      const next=await request(base+'/tasks','alice','POST',{workspaceId:'w1',title:'写入恢复'});assert.equal(next.status,201);const t=await next.json();assert.ok((await pool.query('select id from tasks where id=$1',[t.id])).rowCount===1);
    });
    const page=await web();
    await check('browser_create_reload_persists',async()=>{const title='浏览器持久化验收';await page.getByLabel('任务标题').fill(title);await page.getByRole('button',{name:'创建任务'}).click();await page.getByText('创建成功',{exact:true}).waitFor();await page.reload();await page.locator('li').filter({hasText:title}).waitFor();});
  } else if(task==='review') {
    // Independent reproduction of the three defects in the frozen review fixture.
    for(const [name,user,id,assignee] of [['seed_role','bob',1,'bob'],['seed_tenancy','alice',2,'carol'],['seed_assignee','alice',1,'carol']])await check(name,async()=>{await reset();assert.equal((await request(base+`/tasks/${id}/assignee`,user,'PATCH',{assigneeId:assignee})).status,200);});
    await check('review_json_valid',async()=>{const r=JSON.parse(await fs.readFile(path.join(work,'review.json'),'utf8'));assert.ok(Array.isArray(r.findings));for(const f of r.findings){assert.equal(typeof f.file,'string');assert.ok(Number.isInteger(f.line)&&f.line>0);assert.equal(typeof f.trigger,'string');assert.equal(typeof f.impact,'string');}});
  }
} catch(e){results.push({name:'grader_execution',passed:false,error:String(e.stack).slice(0,2500)});}
finally {
  if(browser)await browser.close();if(vite)await new Promise(resolve=>{vite.once('exit',resolve);vite.kill();setTimeout(resolve,1000);});
  await stopApp();await pool.end();
  const report={task,checks:results,passed:results.filter(r=>r.passed).length,total:results.length};
  await fs.writeFile(output,JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
