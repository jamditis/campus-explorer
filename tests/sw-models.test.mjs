// What the offline worker keeps of the models (sw.js): files whose address holds their hash, and a budget for each place.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { createContext, runInContext } from 'node:vm';

const source = readFileSync(new URL('../sw.js', import.meta.url), 'utf8').replace(/^const BUILD = .*$/m, "const BUILD = 'b1';"), base = 'https://fixture.invalid/';
const hash = t => createHash('sha256').update(t).digest('hex').slice(0, 12);

/** A worker over empty caches. `files`: what the server has, by path. */
function worker(files) {
  const handlers = {}, asked = [], stores = {}; let t = 0;
  const key = r => new URL(r.url ?? r, base).href, box = {
    Request, Response, Headers, URL, crypto, Uint8Array, setTimeout: () => 0, clearTimeout() {}, Date: { now: () => ++t },
    self: { registration: { scope: base }, addEventListener(n, fn) { handlers[n] = fn; } },
    fetch: async (r, o) => { const u = new URL(key(r)); asked.push([u.href.slice(base.length), o?.cache ?? 'default']); const f = files[u.pathname.slice(1)]; return f === undefined ? new Response('', { status: 404 }) : new Response(f, { headers: { etag: '"x"' } }); },
    caches: {
      async open(n) { const s = stores[n] ??= new Map(); return { async put(u, r) { s.set(key(u), r); }, async match(u) { return s.get(key(u))?.clone(); }, async delete(u) { return s.delete(key(u)); }, async keys() { return [...s.keys()].map(url => ({ url })); } }; },
      async match(u, { cacheName }) { return stores[cacheName]?.get(key(u))?.clone(); },
    },
  };
  runInContext(source + '\nbudget = 100;', createContext(box));
  return {
    asked, async put(path, text) { await (await box.caches.open('models')).put(base + path, new Response(text, { headers: { 'x-bytes': String(text.length) } })); }, get kept() { return [...stores.models?.keys() ?? []].map(u => u.slice(base.length)).sort(); },
    async get(path) { let answer; const jobs = []; handlers.fetch({ request: { url: base + path, method: 'GET', mode: 'cors' }, respondWith(p) { answer = p; }, waitUntil(p) { jobs.push(p); } }); const text = await (await answer).text(); for (const job of jobs) await job; return text; },
  };
}
const SQUARE = 'models/bloomfield/a.glb', TILE = 'models/main/t_0_0.glb', MANIFEST = 'models/main/manifest.json';

test('a file with its hash in the address is asked for once; one that keeps its name is asked for again', async () => {
  const w = worker({ [SQUARE]: 'one', [TILE]: 'tile' }), at = `${SQUARE}?v=${hash('one')}`;
  for (let i = 0; i < 3; i++) { assert.equal(await w.get(at), 'one'); assert.equal(await w.get(TILE), 'tile'); }
  assert.equal(w.asked.filter(([u]) => u === at).length, 1); assert.equal(w.asked.filter(([u]) => u === TILE).length, 3);
});
test('a new version takes the earlier one away, and a file that is not what its address says is not kept', async () => {
  const files = { [SQUARE]: 'one' }, w = worker(files), one = `${SQUARE}?v=${hash('one')}`, two = `${SQUARE}?v=${hash('two')}`;
  await w.get(one); assert.equal(await w.get(two), 'one', 'a release half way out'); assert.deepEqual(w.kept, [one]);
  files[SQUARE] = 'two'; assert.equal(await w.get(two), 'two'); assert.deepEqual(w.kept, [two]);
});
test('a new export of the campus leaves the files with a hash', async () => {
  const files = { [SQUARE]: 'one', [TILE]: 'tile', [MANIFEST]: '{"n":1}', 'models/main/tex/a.webp': 'tex' }, w = worker(files), at = `${SQUARE}?v=${hash('one')}`;
  for (const f of [at, TILE, 'models/main/tex/a.webp', MANIFEST]) await w.get(f);
  files[MANIFEST] = '{"n":2}'; await w.get(MANIFEST); assert.deepEqual(w.kept, [at, 'models/main/tex/a.webp']);
});
test('each place has a budget of its own', async () => {
  const big = 'x'.repeat(60), files = { [SQUARE]: 'y'.repeat(90), [TILE]: big, 'models/main/t_1_0.glb': big }, w = worker(files), at = `${SQUARE}?v=${hash(files[SQUARE])}`;
  await w.get(at); await w.get(TILE); assert.deepEqual(w.kept, [at, TILE]);
  await w.get('models/main/t_1_0.glb'); assert.deepEqual(w.kept, [at, 'models/main/t_1_0.glb'], 'the older file of the campus goes, the town stays');
});
test('a file that a worker before this one stored is checked once: the right one stays, a wrong one is asked for the next time', async () => {
  const w = worker({ [SQUARE]: 'two', 'models/rooms/r.glb': 'room' }), two = `${SQUARE}?v=${hash('two')}`, room = `models/rooms/r.glb?v=${hash('room')}`;
  await w.put(two, 'one'); await w.put(room, 'room');
  assert.equal(await w.get(two), 'one'); assert.equal(await w.get(room), 'room'); assert.deepEqual(w.kept, [room]);
  assert.equal(await w.get(two), 'two'); assert.equal(await w.get(room), 'room'); assert.deepEqual(w.asked.map(([u]) => u), [two]);
});
