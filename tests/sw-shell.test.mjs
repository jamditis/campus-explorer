// The stored page (sw.js): how a file of the shell is found, and which files do not wait for the worker.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { createContext, runInContext } from 'node:vm';
import { joinedStyles } from '../tools/web-export/join_styles.mjs';
import { fileURLToPath } from 'node:url';

const base = 'https://fixture.invalid/map/', source = readFileSync(new URL('../sw.js', import.meta.url), 'utf8');

function worker(build) {
  const on = {}, asked = [], routes = [], files = { 'app.js': 'the script' };
  const self = { URLPattern: class { constructor({ pathname }) { this.pathname = pathname; } }, registration: { scope: base }, addEventListener(name, fn) { on[name] = fn; }, skipWaiting() {} };
  const caches = {
    async open() { return {}; }, async keys() { return []; },
    async match(what, how) { asked.push([String(what.url ?? what), { ...how }]); return files[String(what.url ?? what).slice(base.length)]; },
  };
  runInContext(source.replace("const BUILD = 'dev';", `const BUILD = '${build}';`), createContext({ self, caches, URL, URLPattern: self.URLPattern, Request, fetch: async req => `net ${req.url}`, crypto }));
  const install = () => on.install({ waitUntil() {}, async addRoutes(list) { routes.push(...list); } });
  const get = url => new Promise(done => { on.fetch({ request: new Request(new URL(url, base)), waitUntil() {}, respondWith: p => done(p) }); });
  return { asked, routes, install, get };
}

test('a file of the shell is found by its plain name in one look, and one that is not stored comes from the network', async () => {
  const w = worker('b1');
  assert.equal(await w.get('app.js?v=2'), 'the script');
  assert.deepEqual(w.asked, [[`${base}app.js`, { cacheName: 'shell-b1' }]], 'with ignoreSearch the browser reads the whole cache for each file');
  assert.equal(await w.get('other.js'), `net ${base}other.js`);
});

test('the style sheet, the crest and the stills come from the shell of this version without the worker; a checkout has no shell', () => {
  const w = worker('b1'); w.install();
  const stored = w.routes.filter(r => r.source !== 'network'), names = stored.map(r => r.condition.urlPattern.pathname);
  assert.ok(stored.every(r => r.source.cacheName === 'shell-b1'));
  const page = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), stills = [...page.matchAll(/--still:url\(([^)]+)\)/g)].map(m => m[1]);
  assert.ok(stills.length > 5);
  for (const f of ['style.css', 'viewer/crest.svg', ...stills]) assert.ok(names.some(n => { const [head, tail] = n.split('*'), at = `/map/${f}`; return tail === undefined ? at === n : at.startsWith(head) && at.endsWith(tail); }), f);
  const dev = worker('dev'); dev.install(); assert.ok(dev.routes.length && dev.routes.every(r => r.source === 'network'));
});
