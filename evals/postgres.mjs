import EmbeddedPostgres from 'embedded-postgres';
import fs from 'node:fs';
import path from 'node:path';
const dir=process.env.SKILL_EVAL_PG_DIR;
const pg=new EmbeddedPostgres({databaseDir:dir,user:'skill_eval_admin',password:process.env.SKILL_EVAL_PG_PASSWORD,
  port:Number(process.env.SKILL_EVAL_PG_PORT),persistent:true,autoRehydrateSymlinks:true,
  postgresFlags:['-h','127.0.0.1'],onLog:()=>{},onError:e=>console.error(String(e))});
if(!fs.existsSync(path.join(dir,'PG_VERSION')))await pg.initialise();
await pg.start();
const client=pg.getPgClient();await client.connect();
const version=(await client.query('select version()')).rows[0].version;await client.end();
console.log(JSON.stringify({ready:true,port:Number(process.env.SKILL_EVAL_PG_PORT),version}));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,async()=>{await pg.stop();process.exit(0);});
process.stdin.resume();process.stdin.on('end',async()=>{await pg.stop();process.exit(0);});
