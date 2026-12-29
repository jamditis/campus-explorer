import { test } from 'node:test';
import assert from 'node:assert/strict';
import { JOBS, PICTURES } from '../viewer/aside-jobs.js';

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
  await globalThis.onmessage({ data: { id: 4, job: 'none', args: {} } }); assert.ok(sent[1][0].error);
});
