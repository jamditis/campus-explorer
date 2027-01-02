import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, it } from 'node:test';
import { createContext, runInContext } from 'node:vm';
import { startOffline, ASK_MS, INSTALL_MS } from '../viewer/offline.js';

const flush = async (n = 5) => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };

/** A page that a stored worker serves, with a clock of its own. */
function page({ controlled = true, waiting = null, covered = true } = {}) {
  const timers = [], events = {}, leaves = {}, posted = [];
  const reg = { waiting, installing: null, asked: 0, update() { this.asked++; return new Promise((ok, no) => { reg.answer = ok; reg.fail = no; }); } };
  const p = { reg, posted, registered: 0, reloads: 0, started: false, waits: timers };
  const put = (name, value) => Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
  put('navigator', { serviceWorker: {
    controller: controlled ? {} : null, getRegistration: async () => reg, register: async () => { p.registered++; return reg; }, ready: new Promise(() => {}),
    addEventListener: (name, fn) => { events[name] = fn; },
  } });
  put('document', { readyState: 'complete', querySelector: () => ({ getAnimations: () => [{ currentTime: 2650.4 }] }) }); put('window', { campusAsked: 'walk' });
  put('sessionStorage', { setItem: (k, v) => { p.kept = [k, JSON.parse(v)]; } });
  put('location', { reload() { p.reloads++; } }); put('addEventListener', (name, fn) => { leaves[name] = fn; }); p.leave = () => leaves.pagehide?.();
  put('setTimeout', (fn, ms) => { timers.push([ms, fn]); return timers.length; });
  p.pass = ms => { for (const t of timers.splice(0).sort((a, b) => a[0] - b[0])) if (t[0] <= ms) t[1](); else timers.push(t); };
  p.worker = () => { const w = { state: 'installing', heard: [], addEventListener(_, fn) { this.heard.push(fn); }, postMessage: m => posted.push(m), to(s) { this.state = s; for (const fn of this.heard) fn(); } }; return w; };
  p.take = () => events.controllerchange?.();
  p.said = {}; startOffline({ covered, on: (name, fn) => { (p.said[name] ??= new Set()).add(fn); return () => p.said[name].delete(fn); }, world: { profile: 'lite' } }, new URLSearchParams()).then(() => { p.started = true; });
  return p;
}

const real = globalThis.setTimeout;
const kept = fn => async () => { const was = ['navigator', 'document', 'window', 'sessionStorage', 'location', 'setTimeout', 'addEventListener'].map(n => [n, Object.getOwnPropertyDescriptor(globalThis, n)]); try { await fn(); } finally { for (const [n, d] of was) if (d) Object.defineProperty(globalThis, n, d); else delete globalThis[n]; assert.equal(globalThis.setTimeout, real); } };

describe('a start with a stored version', () => {
  it('asks for a new version, waits until it is stored, and has it take over before the campus loads', kept(async () => {
    const p = page(); await flush();
    assert.equal(p.reg.asked, 1); assert.equal(p.started, false);
    const w = p.reg.installing = p.worker(); p.reg.answer(); await flush();
    assert.equal(p.started, false, 'the old code must not load the new models');
    p.reg.installing = null; p.reg.waiting = w; w.to('installed'); await flush();
    assert.deepEqual(p.posted, [{ type: 'activate' }]);
    p.take(); assert.equal(p.reloads, 1); assert.equal(p.kept, undefined, 'this page is in view until the next one answers: its time goes on');
    p.leave();
    assert.deepEqual(p.kept, ['campus-reload', { ran: 2650, way: 'walk' }], 'the loading screen goes on after the reload');
  }));
  it('on a phone the worker begins once, when the campus is complete or all of the town is in', kept(async () => {
    for (const [first, then] of [['scene:complete', 'town:complete'], ['town:complete', 'scene:complete']]) {
      const p = page(), say = name => { for (const fn of [...p.said[name]]) fn(); }; await flush();
      for (const fn of [...p.said['scene:ready']]) fn(); assert.equal(p.registered, 0, 'not while the first view loads');
      say(first); assert.equal(p.registered, 1, first); say(then); say(first); assert.equal(p.registered, 1);
    }
  }));
  it('starts anew when the switch comes after the campus is in view', kept(async () => {
    const p = page({ waiting: { postMessage() {} }, covered: false }); await flush(); p.take(); p.leave(); assert.equal(p.reloads, 1); assert.equal(p.kept, undefined);
  }));
  it('starts at once when the stored version is the newest', kept(async () => {
    const p = page(); await flush(); p.reg.answer(); await flush();
    assert.equal(p.started, true); assert.equal(p.reloads, 0); assert.deepEqual(p.posted, []);
  }));
  it('starts from the device without a network', kept(async () => {
    const p = page(); await flush(); p.reg.fail(Error('offline')); await flush();
    assert.equal(p.started, true);
  }));
  it('does not wait for a slow answer or a slow download longer than its limits', kept(async () => {
    const p = page(); await flush(); p.pass(ASK_MS - 1); await flush(); assert.equal(p.started, false);
    p.pass(ASK_MS); await flush(); assert.equal(p.started, true);
    const q = page(); await flush(); q.reg.installing = q.worker(); q.reg.answer(); await flush();
    q.pass(ASK_MS); await flush(); assert.equal(q.started, false);
    q.pass(INSTALL_MS); await flush(); assert.equal(q.started, true);
  }));
  it('starts when the new version could not be stored', kept(async () => {
    const p = page(); await flush(); const w = p.reg.installing = p.worker(); p.reg.answer(); await flush();
    p.reg.installing = null; w.to('redundant'); await flush();
    assert.equal(p.started, true); assert.deepEqual(p.posted, []);
  }));
  it('does not ask on a first visit, or when a version already waits', kept(async () => {
    const p = page({ controlled: false }); await flush(); assert.equal(p.reg.asked, 0); assert.equal(p.started, true);
    const w = { postMessage() {} }, q = page({ waiting: w }); await flush(); assert.equal(q.reg.asked, 0); assert.equal(q.started, false);
  }));
});

describe('storing a new version', () => {
  const source = readFileSync(new URL('../sw.js', import.meta.url), 'utf8');
  /** Runs the install of a worker with this shell (`{ file: hash }`) over caches as they are: `{ cache: { url: Response } }`. */
  async function install(shell, stores, answer = f => new Response('new ' + f)) {
    const handlers = {}, asked = [], base = 'https://fixture.invalid/';
    const box = {
      crypto, Uint8Array, Request: class { constructor(url, o) { this.url = new URL(url, base).href; Object.assign(this, o); } }, Response, Headers, URL,
      self: { registration: { scope: base }, addEventListener(n, fn) { handlers[n] = fn; }, skipWaiting() {} },
      fetch: async r => { asked.push([r.url.slice(base.length), r.cache]); return answer(r.url.slice(base.length)); },
      caches: {
        keys: async () => Object.keys(stores),
        async open(n) { const s = stores[n] ??= {}; return { async put(u, r) { s[new URL(u.url ?? u, base).pathname.slice(1)] = r; }, async match(u) { return s[new URL(u.url ?? u, base).pathname.slice(1)]?.clone(); } }; },
      },
    };
    const text = source.replace(/^const BUILD = .*$/m, "const BUILD = 'b2';").replace(/^const SHELL = .*$/m, `const SHELL = ${JSON.stringify(shell)};`);
    runInContext(text, createContext(box));
    let done; handlers.install({ waitUntil(p) { done = p; } }); await done;
    return asked;
  }
  const text = r => r.clone().text(), hash = t => createHash('sha256').update(t).digest('hex').slice(0, 12);

  it('downloads only the files that changed', async () => {
    const stores = {}, big = hash('new big.js'), next = { 'app.js': hash('newer app.js'), 'big.js': big };
    assert.deepEqual((await install({ 'app.js': hash('new app.js'), 'big.js': big }, stores)).sort(), [['app.js', 'no-cache'], ['big.js', 'no-cache']]);
    stores['shell-b1'] = stores['shell-b2']; delete stores['shell-b2'];
    assert.deepEqual(await install(next, stores, f => new Response('newer ' + f)), [['app.js', 'no-cache']]);
    assert.equal(await text(stores['shell-b2']['app.js']), 'newer app.js'); assert.equal(await text(stores['shell-b2']['big.js']), 'new big.js');
    // and the copy can be copied again
    stores['shell-b1'] = stores['shell-b2']; delete stores['shell-b2'];
    assert.deepEqual(await install(next, stores), []);
  });
  it('keeps the type of a file: a script without one does not run', async () => {
    const stores = {}; await install({ 'app.js': hash('x') }, stores, () => new Response('x', { headers: { 'content-type': 'text/javascript' } }));
    assert.equal(stores['shell-b2']['app.js'].headers.get('content-type'), 'text/javascript');
  });
  it('downloads a file stored by an earlier worker, which kept no hash', async () => {
    const stores = { 'shell-b1': { 'app.js': new Response('old') } };
    assert.equal((await install({ 'app.js': hash('new app.js') }, stores)).length, 1); assert.equal(await text(stores['shell-b2']['app.js']), 'new app.js');
  });
  it('fails as a whole when one file is missing, or is of another version', async () => {
    const shell = { 'app.js': hash('new app.js'), 'gone.js': hash('new gone.js') };
    await assert.rejects(install(shell, {}, f => new Response('new ' + f, { status: f === 'gone.js' ? 404 : 200 })), /404/);
    await assert.rejects(install(shell, {}, f => new Response(f === 'gone.js' ? 'old' : 'new ' + f)), /gone.js is not of this version/);
  });
});
