import { test } from 'node:test';
import assert from 'node:assert/strict';
import { JOBS, PICTURES } from '../viewer/aside-jobs.js';
import { STEPS, whole } from '../viewer/aside-steps.js';

const rest = () => new Promise(r => setTimeout(r, 5));
/** A fresh aside.js whose page has the class `Worker` (undefined: none). */
let n = 0; async function page(Worker) { globalThis.Worker = Worker; return (await import(`../viewer/aside.js?${++n}`)).aside; }
/** A worker that does what it is told by the test: `sent` holds [message, transferred]. */
function workers() { const all = []; return { all, Worker: class { constructor(url, how) { Object.assign(this, { url, how, sent: [] }); all.push(this); } postMessage(m, t) { this.sent.push([m, t]); } } }; }

test('a job waits until the worker says that it runs, and gives what the worker made of it', async () => {
  const { all, Worker } = workers(), aside = await page(Worker), got = aside('picture', { name: 'brick' }); await rest(); const [w] = all;
  assert.match(String(w.url), /viewer\/aside-worker\.js/); assert.equal(w.how.type, 'module'); assert.equal(w.sent.length, 0, 'nothing is lost with a worker that never starts');
  w.onmessage({ data: { ready: true } }); await rest(); const [[m]] = w.sent; assert.deepEqual([m.job, m.args], ['picture', { name: 'brick' }]);
  const out = new Uint8Array(4); w.onmessage({ data: { id: m.id, out } }); assert.equal(await got, out); aside('normals', { name: 'brick' }); await rest(); assert.deepEqual([all.length, w.sent.length], [1, 2]);
});
test('a picture goes to the worker whole, and comes back with an error', async () => {
  const { all, Worker } = workers(), aside = await page(Worker), image = {}, got = aside('smaller', { image, how: {} }); await rest(); all[0].onmessage({ data: { ready: true } }); await rest();
  const [[m, t]] = all[0].sent; assert.deepEqual(t, [image]); all[0].onmessage({ data: { id: m.id, error: 'too large', image } }); await assert.rejects(got, e => e.image === image && /too large/.test(e.message));
});
test('without a worker the page does it: no such class, one that throws, one that does not load', async () => {
  const same = JOBS.picture({ name: 'ribbed' });
  assert.deepEqual(await (await page(undefined))('picture', { name: 'ribbed' }), same); assert.deepEqual(await (await page(class { constructor() { throw new Error('no'); } }))('picture', { name: 'ribbed' }), same);
  const { all, Worker } = workers(), aside = await page(Worker), got = aside('picture', { name: 'ribbed' }); await rest(); all[0].onerror({}); assert.deepEqual(await got, same);
  assert.deepEqual(await aside('picture', { name: 'ribbed' }), same); assert.equal(all.length, 1, 'it is not tried again');
});
test('each picture has its pixels and its normals, which are the same whether the picture was drawn before or not', () => {
  for (const [name, { w, h, size }] of Object.entries(PICTURES)) {
    const cold = JOBS.normals({ name }), p = JOBS.picture({ name }), warm = JOBS.normals({ name }); assert.ok(size > 0); assert.equal(p.length, w * h * 4, name); assert.deepEqual(warm, cold, name);
    assert.equal(cold.length, w * h * 4, `${name}, normals`); for (let i = 2; i < cold.length; i += 4 * 997) assert.ok(cold[i] > 127, `${name}: out of the surface`);
  }
});
test('the worker answers each message, and hands the numbers over', async () => {
  const sent = []; globalThis.self = globalThis; globalThis.postMessage = (m, t) => sent.push([m, t]); await import('../viewer/aside-worker.js'); assert.deepEqual(sent.shift(), [{ ready: true }, undefined]);
  await globalThis.onmessage({ data: { id: 3, job: 'picture', args: { name: 'ribbed' } } }); assert.equal(sent[0][0].id, 3); assert.equal(sent[0][1][0], sent[0][0].out.buffer);
  for (const job of ['none', 'constructor', 'toString']) { sent.length = 0; await globalThis.onmessage({ data: { id: 4, job, args: {} } }); assert.match(sent[0][0].error, new RegExp(`no job ${job}`)); }
});

const OAK = { name: 'PinOak', seed: undefined, age: 'grown', leafy: true, mids: [false, true] };
test('a tree grows in a worker of its own: a picture that a tile waits for does not stand behind it', async () => {
  const { all, Worker } = workers(); globalThis.Worker = Worker; const { aside, asideLong } = await import(`../viewer/aside.js?${++n}`);
  asideLong('tree', OAK); aside('picture', { name: 'brick' }); await rest(); assert.equal(all.length, 2); for (const w of all) w.onmessage({ data: { ready: true } }); await rest();
  assert.deepEqual(all.map(w => w.sent.map(([m]) => m.job)), [['tree'], ['picture']]);
});
test('without a worker the page grows a tree in steps, as its caller runs them', async () => {
  globalThis.Worker = undefined; const { asideLong } = await import(`../viewer/aside.js?${++n}`); let steps = 0;
  const out = await asideLong('tree', OAK, async work => { let r; while (!(r = work.next()).done) steps++; return r.value; }); assert.ok(steps > 20, `${steps} steps`); assert.deepEqual(out, whole(STEPS.tree(OAK)));
});
test('the worker hands over a tree without a copy: each piece of memory once, and the leaves only when they are asked for', async () => {
  const sent = []; globalThis.self = globalThis; globalThis.postMessage = (m, t) => sent.push([m, t]); await import(`../viewer/aside-worker.js?${++n}`); sent.length = 0;
  await globalThis.onmessage({ data: { id: 1, job: 'tree', args: OAK } }); const [{ out, error }, moved] = sent[0]; assert.equal(error, undefined); assert.deepEqual(out, whole(STEPS.tree(OAK)));
  const pieces = [out.crown, ...out.wood].flatMap(d => Object.values(d)).filter(ArrayBuffer.isView).map(a => a.buffer); assert.equal(out.wood.length, 2); assert.deepEqual(new Set(moved), new Set(pieces)); assert.equal(moved.length, new Set(moved).size);
  assert.equal(structuredClone(out, { transfer: moved }).level, out.level, 'all of it can cross');
  await globalThis.onmessage({ data: { id: 2, job: 'tree', args: { ...OAK, leafy: false, mids: [false] } } }); assert.equal(sent[1][0].out.crown, null); assert.equal(sent[1][0].out.wood.length, 1);
});

test('a gzip file is unpacked whole, as numbers that go to the page without a copy', async () => {
  const { gzipSync } = await import('node:zlib'), was = Uint8Array.from({ length: 300000 }, (_, i) => i % 251), out = await JOBS.unpacked({ file: new Blob([gzipSync(was)]) }); assert.deepEqual(out, was); assert.equal(out.byteOffset, 0);
});
