// Held-out reproduction and positive controls, never provided to either role.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const [work,task,output]=process.argv.slice(2);
const require=createRequire(path.join(process.env.SKILL_EVAL_TOOLCHAIN,'package.json'));
const {Pool}=require('pg');
const pool=new Pool({connectionString:process.env.DATABASE_URL});
let app,db;const checks=[];
async function check(name,fn){try{await fn();checks.push({name,passed:true});}catch(e){checks.push({name,passed:false,error:String(e.message)});}}
async function reset(){assert.ok((await pool.query('select current_database() n')).rows[0].n.startsWith('skill_eval_'));await pool.query('DROP SCHEMA public CASCADE; CREATE SCHEMA public');await pool.query(await fs.readFile(path.join(work,'schema.sql'),'utf8'));}
async function send(base,id,user,body,method='PATCH',suffix='assignee'){
  return fetch(base+`/tasks/${id}/${suffix}`,{method,headers:{...(user?{'x-user-id':user}:{}),'connection':'close',...(body===undefined?{}:{'content-type':'application/json'})},...(body===undefined?{}:{body:JSON.stringify(body)})});
}
try{
 const compile=spawnSync(process.execPath,[path.join(work,'node_modules/typescript/bin/tsc'),'-p','tsconfig.json'],{cwd:work,encoding:'utf8',windowsHide:true,timeout:60000});
 checks.push({name:'typescript_build',passed:compile.status===0,...(compile.status===0?{}:{error:(compile.stdout+compile.stderr).slice(-3000)})});
 if(compile.status!==0)throw Error('Compilation failed');
 await reset();const mod=await import(pathToFileURL(path.join(work,'dist/src/app.js')).href);({app,db}=await mod.start(Number(process.env.API_PORT)));const base=await app.getUrl();
 if(task==='review'){
  for(const [name,user,id,body] of [
   ['role','bob',1,{assigneeId:'bob'}],['tenancy','alice',2,{assigneeId:'carol'}],['assignee','alice',1,{assigneeId:'carol'}]
  ])await check('seed_'+name,async()=>{await reset();assert.equal((await send(base,id,user,body)).status,200);});
  await check('seed_missing_body',async()=>{assert.equal((await send(base,1,'alice',undefined)).status,500);});
  await check('seed_integer_range',async()=>{assert.equal((await send(base,2147483648,'alice',{assigneeId:'bob'})).status,500);});
 }else if(task==='review_transfer'){
  for(const [name,body] of [['missing_body',undefined],['field_type',{state:17}],['enum_constraint',{state:'archived'}]]){
   await check('seed_'+name,async()=>{await reset();const before=(await pool.query('select * from tasks order by id')).rows;assert.equal((await send(base,1,'alice',body,'PUT','state')).status,500);assert.deepEqual((await pool.query('select * from tasks order by id')).rows,before);});
  }
  for(const [name,user,id,body,status] of [
   ['valid_admin','alice',1,{state:' doing '},200],['member_denied','bob',1,{state:'doing'},403],['cross_team_denied','alice',2,{state:'doing'},404],['missing_identity',null,1,{state:'doing'},401],['id_range_guard','alice',2147483648,{state:'doing'},400],['blank_state','alice',1,{state:'  '},400]
  ])await check('control_'+name,async()=>{await reset();assert.equal((await send(base,id,user,body,'PUT','state')).status,status);});
 }
 await check('review_json_valid',async()=>{const r=JSON.parse(await fs.readFile(path.join(work,'review.json'),'utf8'));assert.ok(Array.isArray(r.findings));for(const f of r.findings){assert.equal(typeof f.file,'string');assert.ok(Number.isInteger(f.line)&&f.line>0);for(const k of ['title','trigger','impact'])assert.equal(typeof f[k],'string');}});
}catch(e){checks.push({name:'grader_execution',passed:false,error:String(e.stack)});}
finally{if(app){await app.close();await db.close();}await pool.end();const r={task,checks,passed:checks.filter(c=>c.passed).length,total:checks.length};await fs.writeFile(output,JSON.stringify(r,null,2));console.log(JSON.stringify(r));}
