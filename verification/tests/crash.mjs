// Local SQLite WAL. Worker children stop without running db.close().
import {spawnSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {mkdtempSync,rmSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const [dir,file,stage]=process.argv.slice(2);
const {Queue}=await import(pathToFileURL(resolve(dir,'src','queue.js')));
const {openDb}=await import(pathToFileURL(resolve(dir,'src','node-db.js')));
const open=(file)=>{ const db=openDb(file);return [db,new Queue(db.sql,{maxQueue:1000,queueDays:3})]; };
if(file){
  const [db,q]=open(file);
  const one=()=>q.add('a','door','msg1','first');
  if(stage==='insert'){
    assert.equal(one().seq,1);
    q.add('b','door','msg1','second');
  }
  if(stage==='retry'){
    assert.deepEqual(one(),{seq:1,repeat:true});
    q.ack('b',1);
  }
  if(stage==='ack')q.ack('a',1);
  if(stage==='again')q.ack('a',1);
  process.kill(process.pid,'SIGKILL');
}else{
  const root=mkdtempSync(join(tmpdir(),'tk16-queue-'));
  const file=join(root,'fixture.sqlite');
  try{
    for (const stage of ['insert','retry','ack','again']){
      const r=spawnSync(process.execPath,['--disable-warning=ExperimentalWarning',fileURLToPath(import.meta.url),dir,file,stage],{encoding:'utf8',timeout:15000});
      assert.equal(r.signal,'SIGKILL',r.stderr);
      assert.equal(r.error,undefined);
      const [db,q]=open(file);
      const a=q.after('a',0).map(r=>r.body),b=q.after('b',0).map(r=>r.body);
      assert.deepEqual(a,['insert','retry'].includes(stage)?['first']:[]);
      assert.deepEqual(b,['second']);
      db.close();
      console.log(JSON.stringify({stage,reopen:'passed',a:a.length,b:b.length}));
    }
  } finally {rmSync(root,{recursive:true,force:true});}
}
