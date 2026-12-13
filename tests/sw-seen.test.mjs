import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { describe, it } from 'node:test';
import { createContext, runInContext } from 'node:vm';
const source = readFileSync(new URL('../sw.js', import.meta.url), 'utf8');
const base = 'https://fixture.invalid/';
const model = base + 'models/main/context.glb';

function fixture() {
  const handlers = {}, kept = new Set(), downloads = [];
  const browser = {
    Request, URL, fetch() { throw Error('Network is controlled by the test'); },
    self: { registration: { scope: base }, addEventListener(name, fn) { handlers[name] = fn; } },
    caches: { async open() { return { async match(url) { return kept.has(url); } }; } },
    copy(req) {
      return new Promise((resolve, reject) => downloads.push({
        url: req.url, ok() { kept.add(req.url); resolve(); }, fail() { reject(Error('temporary')); },
      }));
    },
  };
  runInContext(source + '\nfetchAndStore = copy;', createContext(browser));
  return {
    downloads,
    seen(urls) {
      let result;
      handlers.message({ data: { type: 'seen', urls }, waitUntil(p) { result = p; } });
      return result;
    },
    stop() {
      handlers.message({ data: { type: 'off' }, ports: [], waitUntil() {} });
    },
  };
}

const flush = () => new Promise(resolve => setImmediate(resolve));
describe('offline cache seed', () => {
  it('shares concurrent fills and keeps the durable cache hit', async () => {
    const f = fixture(), a = f.seen([model]), b = f.seen([model]);
    await flush();
    assert.deepEqual(f.downloads.map(d => d.url), [model]);
    f.downloads[0].ok(); await Promise.all([a, b]);
    await f.seen([model]);
    assert.equal(f.downloads.length, 1);
  });

  it('allows a later attempt after a shared failure', async () => {
    const f = fixture(), a = f.seen([model]), b = f.seen([model]);
    await flush(); assert.equal(f.downloads.length, 1);
    f.downloads[0].fail(); await Promise.all([a, b]);
    const c = f.seen([model]); await flush();
    assert.equal(f.downloads.length, 2);
    f.downloads[1].ok(); await c;
  });

  it('stops seeding when disabled before a cache lookup completes', async () => {
    const f = fixture(), a = f.seen([model]);
    f.stop(); await a;
    assert.equal(f.downloads.length, 0);
  });
});
