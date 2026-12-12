import {test} from 'node:test';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import assert from 'node:assert/strict';
import {sampler} from './startup-process-sampler.mjs';
test('sampler separates browser and renderer, records headroom, detects browser exit',async ()=>{
 const root=spawn(process.execPath,['-e',`let c=require('node:child_process').spawn(process.execPath,['-e','setInterval(()=>{},30)','--','--type=renderer']);console.log(c.pid);process.stdin.on('data',()=>c.kill());c.on('close',()=>process.exit(0))`]);
 const [b]=await once(root.stdout,'data');const renderer=Number(b.toString()); const s=sampler(root.pid);
 try{
  const row=s.sample();assert.equal(row.browserAlive,true);
  assert.ok(row.rows.some(r=>r.kind==='browser'&&r.pid===root.pid&&r.rssKiB>0));
  assert.ok(row.rows.some(r=>r.kind==='renderer'&&r.pid===renderer&&r.rssKiB>0));
  assert.ok(row.memAvailableKiB>0);
  const closed=once(root,'close');root.stdin.end('quit');await closed;
  assert.equal(s.sample().browserAlive,false);assert.equal(s.stop().at(-1).rssKiB,null);
 }finally{s.stop();if(root.exitCode===null)root.stdin.end('quit');}
});

