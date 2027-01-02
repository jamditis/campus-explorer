// Not run yet. node again.mjs SITES OUT [THEN]: SITES holds built sites, one folder each. A visitor who was on the page of SITES/live comes back to the same address when it serves SITES/THEN (default base). Which files does the page get, and from which release?
import { launch, serve } from '../lib.mjs'; import { createServer } from 'node:http'; import { createHash } from 'node:crypto'; import { readFileSync, existsSync, statSync, mkdirSync, appendFileSync } from 'node:fs'; import { join, normalize, extname } from 'node:path';
const [V, out, then = 'base'] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const say = (...a) => { console.log(...a); appendFileSync(`${out}/log.txt`, a.join(' ') + '\n'); };
const T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.png': 'image/png' };
let now = 'live', asked = 0;
// keeps files as tools/edge/_headers does: hashed ones a year, all else a minute (here: ask again)
const server = createServer((req, res) => { const u = new URL(req.url, 'http://x'), p = normalize(decodeURIComponent(u.pathname)).replace(/^(\.\.[/\\])+/, ''), root = join(V, now); let f = join(root, p); asked++; if (!f.startsWith(root)) return res.writeHead(403).end(); if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html'); if (!existsSync(f)) return res.writeHead(404).end('not found');
  const b = readFileSync(f), tag = `"${createHash('sha256').update(b).digest('hex').slice(0, 16)}"`, h = { 'content-type': T[extname(f)] ?? 'application/octet-stream', etag: tag, 'cache-control': /models\/main\/(tex|geo)\//.test(p) || u.searchParams.has('v') ? 'public, max-age=31536000, immutable' : 'public, max-age=60' };
  if (req.headers['if-none-match'] === tag) return res.writeHead(304, h).end(); res.writeHead(200, { ...h, 'content-length': b.length }); res.end(b); });
await new Promise(d => server.listen(0, '127.0.0.1', d)); const base = `http://127.0.0.1:${server.address().port}/`;
const sha = b => createHash('sha256').update(b).digest('hex').slice(0, 12), fileIn = (v, p) => { const f = join(V, v, p === '/' ? 'index.html' : p); return existsSync(f) ? sha(readFileSync(f)) : null; };
const browser = await launch(), ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } }); await ctx.route('https://*.workers.dev/**', r => r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{}' }));
async function visit(name, { link = '', stay = 20000 } = {}) {
  const page = await ctx.newPage(), got = []; let loads = 0; page.on('pageerror', e => say(name, 'PAGE ERROR', e.message.slice(0, 200))); page.on('console', m => m.type() === 'error' && say(name, 'console error', m.text().slice(0, 200))); page.on('domcontentloaded', () => loads++);
  const jobs = []; page.on('response', r => { if (!r.url().startsWith(base)) return; const p = decodeURIComponent(new URL(r.url()).pathname), sw = r.fromServiceWorker(); if (r.status() >= 400) say(name, 'HTTP', r.status(), p); jobs.push(r.body().then(b => got.push([p, sha(b), sw]), () => {})); });
  await page.goto(base + link, { waitUntil: 'commit' });
  const ready = await page.waitForFunction(() => { const a = window.__campus?.app; return a?.state?.ready; }, null, { polling: 500, timeout: 120000 }).then(() => true, () => false);
  await page.waitForTimeout(stay); await Promise.all(jobs);
  const count = {}; const odd = []; for (const [p, h, sw] of got) { const a = fileIn('live', p), b = fileIn(then, p), k = a === b && a === h ? 'same in both' : h === b ? then : h === a ? 'live (today)' : 'neither'; count[k] = (count[k] ?? 0) + 1; if (k === 'live (today)' && now !== 'live' || k === 'neither') odd.push(`${p}${sw ? ' (worker)' : ''}`); }
  const s = await page.evaluate(async () => ({ menu: !!document.getElementById('menu'), panel: !!document.getElementById('panel'), caches: await Promise.all((await caches.keys()).map(async k => `${k}: ${(await (await caches.open(k)).keys()).length}`)), worker: navigator.serviceWorker.controller?.state, state: window.__campus?.app?.state?.ready, mode: window.__campus?.app?.state?.mode })).catch(e => e.message);
  await page.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg', quality: 88 }).catch(e => say(name, 'no picture'));
  say(name, `server holds ${now}; ready ${ready}; page loads ${loads}; files by release ${JSON.stringify(count)}`); say(name, JSON.stringify(s)); if (odd.length) say(name, `not of ${now}:`, odd.length, odd.slice(0, 40).join(', ')); await page.close(); return s;
}
const walk = '?welcome=0#v=1&m=walk&c=-203.0,140.0,92.0&t=-150.0,140.0,95.0&d=2027-01-01T13:30&w=clear';
try { await visit('1-today', { link: walk, stay: 30000 }); await visit('2-today-again', { link: walk }); now = then; await visit('3-after-switch', { link: walk }); await visit('4-after-switch-again', { link: walk }); await visit('5-third-visit', { stay: 8000 }); now = 'live'; await visit('6-today-back', { link: walk }); } finally { await browser.close(); server.close(); }
