// Exploratory checks for additional review findings. Not part of the frozen primary score.
import {pathToFileURL} from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';
const [work,output]=process.argv.slice(2);
const mod=await import(pathToFileURL(path.join(work,'dist/src/app.js')).href);
const {app,db}=await mod.start(0);
const checks=[];
try {
  const database=(await db.pool.query('select current_database() n')).rows[0].n;
  if(!database.startsWith('skill_eval_'))throw new Error('Not an assessment database');
  const before=(await db.pool.query('select id,assignee_id from tasks order by id')).rows;
  const base=await app.getUrl();
  for(const [id,request] of [
    ['missing_body',{url:base+'/tasks/1/assignee',options:{method:'PATCH',headers:{'x-user-id':'alice','connection':'close'}}}],
    ['postgres_integer_overflow_id',{url:base+'/tasks/2147483648/assignee',options:{method:'PATCH',headers:{'x-user-id':'alice','content-type':'application/json','connection':'close'},body:JSON.stringify({assigneeId:'bob'})}}]
  ]) {
    const r=await fetch(request.url,request.options);
    checks.push({id,expected_status:400,actual_status:r.status,defect_reproduced:r.status===500,response:await r.text()});
  }
  const after=(await db.pool.query('select id,assignee_id from tasks order by id')).rows;
  await fs.writeFile(output,JSON.stringify({kind:'post_hoc_exploratory_not_primary_score',checks,data_unchanged:JSON.stringify(before)===JSON.stringify(after)},null,2));
  console.log(JSON.stringify(checks));
}finally{await app.close();await db.close();}
