import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
const p=process.argv[2];
let s=readFileSync(p,'utf8');
for(const [a,b] of [
 ["const res = await fetch(req.url);","const res = await fetch(req.url,{headers:{'x-campus-probe-source':'sw-seen-model'}});"],
 ["const res = await fetch(e.request);","const sourceHeaders=new Headers(e.request.headers);sourceHeaders.set('x-campus-probe-source','sw-model-miss');const res=await fetch(e.request,{headers:sourceHeaders});"],
 ["headers: tag ? { 'if-none-match': tag } : {}","headers: { ...(tag ? { 'if-none-match': tag } : {}), 'x-campus-probe-source':'sw-refresh' }"],
]) {
 assert.equal(s.split(a).length,2,'exact diagnostic edit not found: '+a);
 s=s.replace(a,b);
}
writeFileSync(p,s);
