import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const file=process.argv[2];
assert(file);
const input=readFileSync(file,'utf8');
const begin=input.indexOf('async function model(e, hashed)'), end=input.indexOf('// The manifest names',begin);
assert(begin>=0&&end>begin&&!input.includes('const sharedFills = new Map();'));
const candidate="const sharedFills = new Map();\nasync function model(e, hashed) {\n  const url=e.request.url;\n  const hit = await caches.match(url, {cacheName: MODELS});\n  if (hit) {\n    e.waitUntil(touch(url));\n    if (!hashed) e.waitUntil(refresh(e.request, hit).catch(() => {}));\n    return hit;\n  }\n  const canJoin = hashed && !e.request.headers.has('range') && !stopped();\n  const pending = canJoin && sharedFills.get(url);\n  if (pending) {\n    let timer;\n    await Promise.race([pending, new Promise(resolve => {timer=setTimeout(resolve, 750);})]);\n    clearTimeout(timer);\n    const filled = await caches.match(url, {cacheName: MODELS});\n    if (filled) {e.waitUntil(touch(url)); return filled;}\n  }\n  let release;\n  if (canJoin && !sharedFills.has(url)) {\n    let done;\n    const task = new Promise(resolve => {done=resolve;});\n    sharedFills.set(url, task);\n    release = () => {if (sharedFills.get(url) === task) sharedFills.delete(url); done();};\n  }\n  try {\n    const res=await fetch(e.request);\n    if (res.ok && res.status===200) {\n      const saved = store(e.request,res.clone()).catch(() => {});\n      e.waitUntil(release ? saved.finally(release) : saved);\n    } else release?.();\n    return res;\n  } catch (error) {release?.(); throw error;}\n}\n";
writeFileSync(file,input.slice(0,begin)+candidate+input.slice(end));
