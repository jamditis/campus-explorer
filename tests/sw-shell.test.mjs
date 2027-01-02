// The stored page (sw.js): a page that opens is the newest release and gets exactly its own files, without a reload; without an answer it is the last whole one.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { createContext, runInContext } from 'node:vm';

const base = 'https://fixture.invalid/map/', source = readFileSync(new URL('../sw.js', import.meta.url), 'utf8');
const hash = t => createHash('sha256').update(t).digest('hex').slice(0, 12), flush = () => new Promise(r => setTimeout(r, 5));
/** What the server has of a release: `files` and their list. */
const release = files => ({ ...files, 'shell.json': JSON.stringify(Object.fromEntries(Object.entries(files).map(([f, t]) => [f, hash(t)]))) });

/** A device: its caches stay, `start` begins a worker on it (again). `net.files`: what the server has; `net.off`: no network; `net.hang`: no answer. */
function device(files) {
  const stores = {}, net = { files, asked: [] }, timers = [], key = r => new URL(r.url ?? r, base).href, d = { net, stores, skipped: 0, pass() { for (const fn of timers.splice(0)) fn(); } };
  const open = n => { const s = stores[n] ??= new Map(); return { async put(u, r) { s.set(key(u), r); }, async match(u) { return s.get(key(u))?.clone(); }, async delete(u) { return s.delete(key(u)); }, async keys() { return [...s.keys()].map(url => ({ url })); } }; };
  d.start = () => {
    const on = {}, box = {
      Response, Headers, URL, crypto, Uint8Array, setTimeout: (fn, ms) => (ms === 1000 ? setTimeout(fn, 0) : timers.push(fn)), clearTimeout() {},
      Request: class { constructor(r, o) { this.url = key(r); this.cache = o?.cache ?? r.cache; } },
      URLPattern: class { constructor({ pathname }) { this.pathname = pathname; } },
      self: { registration: { scope: base }, addEventListener(n, fn) { on[n] = fn; }, skipWaiting() { d.skipped++; }, clients: { async claim() {} } },
      caches: { async open(n) { return open(n); }, async keys() { return Object.keys(stores); }, async delete(n) { delete stores[n]; }, async match(u, { cacheName }) { return stores[cacheName]?.get(key(u))?.clone(); } },
      async fetch(r) {
        const f = new URL(r.url).href.slice(base.length); net.asked.push([f, r.cache ?? 'default']);
        if (net.off) throw new Error('no network'); if (net.hang) return new Promise(() => {});
        const text = net.edge?.[f]?.pop() ?? net.files[f === '' ? 'index.html' : f]; return text === undefined ? new Response('', { status: 404 }) : new Response(text, { headers: { 'content-type': f.endsWith('.js') ? 'text/javascript' : 'text/html' } });
      },
    };
    box.self.URLPattern = box.URLPattern; runInContext(source, createContext(box));
    const run = (name, e) => { const jobs = []; on[name]({ ...e, waitUntil: p => jobs.push(p) }); return Promise.all(jobs); };
    d.run = run; d.keep = () => run('message', { data: { type: 'keep' } });
    d.get = async (path, mode = 'cors') => { let answer = null; const jobs = []; on.fetch({ request: { url: base + path, method: 'GET', mode }, respondWith(p) { answer = p; }, waitUntil(p) { jobs.push(p); } }); if (!answer) return null; const res = await answer, text = await res.text(); await Promise.all(jobs); d.type = res.headers.get('content-type'); return text; };
    d.open = (path = '?at=1,2') => d.get(path, 'navigate');
  };
  d.start(); return d;
}
const one = release({ 'index.html': 'page one', 'app.js': 'app one', 'big.js': 'big' }), two = release({ 'index.html': 'page two', 'app.js': 'app two', 'big.js': 'big' });

test('the page after a release is the new one at once, and only what changed is downloaded', async () => {
  const d = device(one); assert.equal(await d.open(), 'page one'); await d.keep(); d.net.asked.length = 0;
  assert.equal(await d.get('app.js?x=1'), 'app one'); assert.equal(d.type, 'text/javascript', 'a script without its type does not run'); assert.deepEqual(d.net.asked, [], 'from the device');
  d.net.files = two; assert.equal(await d.open(), 'page two'); assert.equal(await d.get('app.js'), 'app two'); assert.equal(await d.get('big.js'), 'big');
  assert.deepEqual(d.net.asked.sort(), [['', 'no-cache'], ['app.js', 'no-cache'], ['shell.json', 'no-cache']]);
  await d.keep(); assert.equal(d.stores.shell.size, 3, 'the files of the release before are gone');
});
test('a file of the release before that the server still gives beside new ones reaches no page', async () => {
  const d = device(one); await d.open(); await d.keep(); d.net.files = two; d.net.edge = { 'app.js': ['app one', 'app one'], 'shell.json': [one['shell.json']] };
  assert.equal(await d.open(), 'page two'); assert.equal(await d.get('app.js'), 'app two'); await d.keep(); d.net.off = true; assert.equal(await d.open(), 'page two'); assert.equal(await d.get('app.js'), 'app two');
});
test('a file that a newer release has replaced meanwhile comes as it is now, and is not stored', async () => {
  const d = device(one); await d.open(); d.net.files = two; assert.equal(await d.get('app.js'), 'app two'); assert.equal(d.stores.shell, undefined);
});
test('a page in view keeps its files when a newer release is stored behind it, also for a worker that began again', async () => {
  const d = device(one); await d.open(); await d.keep(); d.net.files = two; await d.keep(); d.start();
  assert.equal(await d.get('app.js'), 'app one'); d.net.off = true; assert.equal(await d.open(), 'page two', 'the next start, without a network'); assert.equal(await d.get('app.js'), 'app two');
});
test('without a network, without an answer in time or with half a release the page is the last one that is stored whole', async () => {
  const d = device(one); await d.open(); await d.keep();
  d.net.files = { ...two, 'index.html': 'page one' }; assert.equal(await d.open(), 'page one'); assert.equal(await d.get('app.js'), 'app one', 'half a release');
  d.net.files = two; d.net.hang = true; const slow = d.open(); await flush(); d.pass(); assert.equal(await slow, 'page one'); assert.equal(await d.get('app.js'), 'app one');
  d.net.hang = false; d.net.off = true; assert.equal(await d.open(), 'page one'); assert.equal(await d.get('app.js'), 'app one');
});
test('a release that could not be stored whole is not the one a start without a network shows; the next try goes on from there', async () => {
  const d = device(one); await d.open(); await d.keep(); const { 'big.js': _, ...half } = release({ 'index.html': 'page two', 'app.js': 'app two', 'big.js': 'bigger' }); d.net.files = half;
  await d.keep(); d.net.off = true; assert.equal(await d.open(), 'page one'); assert.equal(await d.get('big.js'), 'big');
  d.net.off = false; d.net.files = { ...half, 'big.js': 'bigger' }; d.net.asked.length = 0; await d.keep(); assert.ok(!d.net.asked.some(([f]) => f === 'app.js'), 'what came stays');
  d.net.off = true; assert.equal(await d.open(), 'page two'); assert.equal(await d.get('big.js'), 'bigger');
});
test('a checkout has no list: every file comes from the network, and nothing of the page is stored', async () => {
  const d = device({ 'index.html': 'here', 'app.js': 'now' }); assert.equal(await d.open(), 'here'); assert.equal(await d.get('app.js'), 'now'); await d.keep(); assert.equal(d.stores.shell, undefined);
});
test('a first visit that the worker takes over gets its files from the network; other pages and the list are left alone', async () => {
  const d = device(one); await d.keep(); assert.equal(await d.get('app.js'), 'app one'); assert.equal(await d.open('LICENSE'), null); assert.equal(await d.get('shell.json'), null);
});
test('the worker takes over at once, but a page of a release before 2027 asks for that itself', async () => {
  const d = device(one); await d.run('install', {}); assert.equal(d.skipped, 1);
  const old = device(one); old.stores['shell-abc'] = new Map(); old.stores.models = new Map(); await old.run('install', {}); assert.equal(old.skipped, 0);
  await old.run('message', { data: { type: 'activate' } }); assert.equal(old.skipped, 1); await old.run('activate', {}); assert.deepEqual(Object.keys(old.stores), ['models']);
});
