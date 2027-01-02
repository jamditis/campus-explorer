// The page's side of the offline cache (viewer/offline.js): when the worker begins, and that no start waits or reloads for it.
import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { startOffline } from '../viewer/offline.js';

const flush = async (n = 5) => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };
function page({ profile = 'lite', search = '' } = {}) {
  const p = { posted: [], registered: 0, reloads: 0, gone: [], heard: {}, said: {} }, reg = { active: { postMessage: m => p.posted.push(m.type) }, waiting: { postMessage() { p.reloads++; } }, unregister: async () => p.gone.push('worker') };
  const put = (name, value) => Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
  put('navigator', { serviceWorker: { controller: { postMessage: (m, ports) => ports?.[0].postMessage(m.type) }, ready: Promise.resolve(reg), register: async () => { p.registered++; return reg; }, getRegistration: async () => reg, getRegistrations: async () => [reg], addEventListener: (n, fn) => { p.heard[n] = fn; } } });
  put('location', { reload() { p.reloads++; } }); put('caches', { keys: async () => ['shell', 'models'], delete: async n => p.gone.push(n) });
  p.say = name => { for (const fn of [...p.said[name] ?? []]) fn(); };
  p.started = startOffline({ on: (name, fn) => { (p.said[name] ??= new Set()).add(fn); return () => p.said[name].delete(fn); }, world: { profile } }, new URLSearchParams(search));
  return p;
}
const kept = fn => async () => { const was = ['navigator', 'location', 'caches'].map(n => [n, Object.getOwnPropertyDescriptor(globalThis, n)]); try { await fn(); } finally { for (const [n, d] of was) if (d) Object.defineProperty(globalThis, n, d); else delete globalThis[n]; } };

describe('the offline cache and the start of the page', () => {
  it('holds no start, and never reloads, also when a worker takes over', kept(async () => {
    const p = page(); await p.started; p.say('scene:complete'); await flush(); p.heard.controllerchange(); await flush(); assert.equal(p.reloads, 0);
  }));
  it('begins once: on a phone when the campus is complete or all of the town is in, on a computer with the first view', kept(async () => {
    for (const [first, then] of [['scene:complete', 'town:complete'], ['town:complete', 'scene:complete']]) {
      const p = page(); p.say('scene:ready'); assert.equal(p.registered, 0, 'not while the first view loads');
      p.say(first); assert.equal(p.registered, 1, first); p.say(then); p.say(first); assert.equal(p.registered, 1); await flush(); assert.deepEqual(p.posted, ['budget', 'seen', 'keep']);
    }
    const p = page({ profile: 'full' }); p.say('scene:ready'); assert.equal(p.registered, 1);
  }));
  it('?sw=0 takes the worker and its caches away, and starts none', kept(async () => {
    const p = page({ search: 'sw=0' }); await p.started; await new Promise(r => setTimeout(r, 50)); assert.deepEqual(p.gone, ['worker', 'shell', 'models']); p.say('scene:complete'); assert.equal(p.registered, 0);
  }));
});
