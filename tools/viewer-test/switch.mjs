// A device that has stored TODAY whole opens the page after the release NEXT went out (with the dropped files of TODAY beside it, as tools/edge/publish.sh does).
//   node tools/viewer-test/slot.mjs node tools/viewer-test/switch.mjs TODAY NEXT     (two built sites; never run yet)
import { createHash } from 'node:crypto'; import { createServer } from 'node:http'; import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { extname, join, normalize, resolve } from 'node:path';
import { optionsFor, playwright } from './lib.mjs';
const [today, next] = process.argv.slice(2).map(p => resolve(p)); let roots = [today];
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.wasm': 'application/wasm', '.webmanifest': 'application/manifest+json' };
const server = createServer((req, res) => {
  let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)); if (p.endsWith('/')) p += 'index.html';
  const file = roots.map(r => join(r, p)).find(f => existsSync(f) && statSync(f).isFile()); if (!file) { res.writeHead(404).end(); return; }
  const body = readFileSync(file), tag = `"${createHash('sha256').update(body).digest('hex').slice(0, 16)}"`;
  if (req.headers['if-none-match'] === tag) { res.writeHead(304, { etag: tag }).end(); return; }
  res.writeHead(200, { 'content-type': T[extname(file)] ?? 'application/octet-stream', 'cache-control': 'public, max-age=0, must-revalidate', etag: tag }).end(body);
});
await new Promise(r => server.listen(0, '127.0.0.1', r)); const url = `http://127.0.0.1:${server.address().port}/`;
const { chromium } = await playwright(), profile = mkdtempSync(join(tmpdir(), 'hdt-switch-')), t0 = Date.now(), say = m => console.log(`${((Date.now() - t0) / 1000).toFixed(0)} s  ${m}`);
const context = await chromium.launchPersistentContext(profile, { ...optionsFor(), viewport: { width: 390, height: 844 } });
const h = f => createHash('sha256').update(readFileSync(join(f, 'index.html'))).digest('hex').slice(0, 12), is = { [h(today)]: 'TODAY', [h(next)]: 'NEXT' };
const visit = async (what, whole) => {
  const page = await context.newPage(), t = Date.now(), errors = []; page.on('pageerror', e => errors.push(e.message)); let body = '';
  page.on('response', async r => { if (r.request().isNavigationRequest()) body = await r.body().catch(() => ''); });
  await page.goto(url, { waitUntil: 'commit', timeout: 60000 }); const first = Date.now() - t;
  const ok = await page.waitForFunction(() => window.__campus?.app?.state.ready, null, { polling: 500, timeout: 240000 }).then(() => true, () => false);
  say(`${what}: page ${is[createHash('sha256').update(body).digest('hex').slice(0, 12)] ?? 'of another release'} after ${first} ms, campus ${ok ? `ready after ${((Date.now() - t) / 1000).toFixed(0)} s` : 'NOT ready in 240 s'}, errors ${errors.length} ${errors.slice(0, 2).join(' | ')}`);
  if (whole) { const s = await page.waitForFunction(async () => await (await caches.match('./__whole', { cacheName: 'models-meta' }))?.json().then(l => l['index.html']), null, { polling: 1000, timeout: 400000 }).then(v => v.jsonValue(), () => null); say(`  stored whole: ${is[s] ?? s}`); }
  else await page.waitForTimeout(20000); // the worker looks for its next version
  say(`  caches ${await page.evaluate(async () => JSON.stringify(Object.fromEntries(await Promise.all((await caches.keys()).map(async n => [n, (await (await caches.open(n)).keys()).length])))))}, worker ${await page.evaluate(async () => { const r = await navigator.serviceWorker.getRegistration(); return `active ${r?.active?.state} waiting ${Boolean(r?.waiting)}`; })}`);
  await page.close();
};
try { await visit('first visit', true); roots = [next, today]; for (const n of [1, 2]) await visit(`visit ${n} after the release`); } finally { await context.close(); server.close(); rmSync(profile, { recursive: true, force: true }); }
