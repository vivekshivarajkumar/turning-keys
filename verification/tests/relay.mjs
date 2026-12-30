// SQLite is real, but time is scoped to this short-lived fixture process.
import { Queue } from './queue.js';
import { openDb } from './node-db.js';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const {op,day,owner,mid,body,seq} = JSON.parse(readFileSync('request.json','utf8'));
Date.now=()=>1800000000000+86400000*day;
const db=openDb('relay.db');
const q=new Queue(db.sql,{maxQueue:1000,queueDays:3});
const door=Buffer.alloc(16,8);
const doorHash=createHash('sha256').update(door).digest('hex');
let result;
if(op==='send'){
  q.setDoors(owner,{keys:[doorHash]});
  const via=q.opens(owner,door.toString('base64url'));
  assert.ok(via);
  result=q.add(owner,via,mid,body);
  assert.ok(result);
} else if(op==='capacity'){
  // Use a distinct test mailbox and exercise the actual queue policy.
  let accepted=0;
  for(let i=0;i<1001;i++){
    if(!q.add('test-capacity','fixture-via','id'+i,'synthetic'))break;
    accepted++;
  }
  result={accepted};
  q.drop('test-capacity');
} else {
  if(op==='sweep')q.sweep();
  if(op==='ack')q.ack(owner,seq);
  result=q.after(owner,0);
}
db.close();
console.log(JSON.stringify(result));
