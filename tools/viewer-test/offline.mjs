// Headless check of the offline cache (sw.js, viewer/offline.js) on the built site (tools/web-export/site.sh):
//   1. the page meets Chrome's install criteria (no installability errors);
//   2. after one visit (lite profile), a reload with the network off shows the campus;
//   3. a smaller model budget drops the least recently used model files;
//   4. a server error gives the stored manifest; a changed manifest drops the stored named model files;
//   5. the first start after a release is the new version, with no reload; only the changed files are downloaded;
//   6. a kill-switch deploy (KILL = true) removes the worker and every cache, and a start that registers it again too;
//   7. ?sw=0 removes them on this device.
//   node tools/viewer-test/offline.mjs
// Playwright and Chrome as tools/viewer-test/README.md (lib.mjs). It takes no screenshots (shots.mjs does), and
// takes a browser slot as shots.mjs does (slot.mjs), with a hard time limit.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join, normalize } from 'node:path';
import { MODEL_BUDGET } from '../../viewer/offline.js';
import { ROOT, SITE_ROOT, checkChrome, chromeOptions, playwright, still } from './lib.mjs';

// run again under flock on the working tree, whose site this serves, in a browser slot (slot.mjs), and a time limit that stops this run's whole process group
if (!process.env.CAMPUS_OFFLINE_LOCKED) {
  const r = spawnSync('flock', ['-x', ROOT, process.execPath, join(ROOT, 'tools/viewer-test/slot.mjs'), 'timeout', '-k', '30', '20m', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CAMPUS_OFFLINE_LOCKED: '1' } });
  process.exit(r.status ?? 1);
}
assert.ok(SITE_ROOT.endsWith('_site'), 'build the site first: tools/web-export/site.sh');
const LIST = join(SITE_ROOT, 'shell.json');
assert.ok(existsSync(LIST), 'the site has no shell.json: build it first');
const shell = JSON.parse(readFileSync(LIST, 'utf8'));

// the built site, with sw.js and index.html swapped for later versions on demand
let edit = { sw: s => s, index: s => s, list: s => s, manifest: s => s, manifestStatus: 200 }, notModified = 0, asked = [];
// the files the check swaps: no ETag, so the browser never revalidates them to an earlier body
const edited = path => ['/sw.js', '/index.html', '/shell.json', '/models/main/manifest.json'].includes(path);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml' };
const server = createServer((req, res) => {
  let path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  if (path.endsWith('/')) path += 'index.html';
  const file = join(SITE_ROOT, path);
  if (!path.startsWith('/models/')) asked.push(path);
  try {
    const st = statSync(file), tag = `"${st.size}-${st.mtimeMs}"`;
    // an ETag as GitHub Pages sends, so the worker's background refresh gets a 304 for an unchanged file
    if (!edited(path) && req.headers['if-none-match'] === tag) { notModified++; res.writeHead(304, { etag: tag }).end(); return; }
    let body = readFileSync(file);
    if (path === '/sw.js') body = edit.sw(body.toString());
    if (path === '/index.html') body = edit.index(body.toString());
    if (path === '/shell.json') body = edit.list(body.toString());
    if (path === '/models/main/manifest.json') {
      if (edit.manifestStatus !== 200) { res.writeHead(edit.manifestStatus).end('unavailable'); return; }
      body = edit.manifest(body.toString());
    }
    res.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'cache-control': 'max-age=600', ...(edited(path) ? {} : { etag: tag }) }).end(body);
  } catch { res.writeHead(404).end('not found'); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/`;

const { chromium } = await playwright();
// a profile on disk: Chrome does not offer to install from an incognito window
const profile = mkdtempSync(join(tmpdir(), 'campus-offline-'));
const context = await chromium.launchPersistentContext(profile, { ...chromeOptions(), viewport: { width: 390, height: 844 } });
const t0 = Date.now(), say = m => console.log(`${((Date.now() - t0) / 1000).toFixed(0)} s  ${m}`);
const until = (page, fn, arg, minutes = 20) => page.waitForFunction(fn, arg, { polling: 1000, timeout: minutes * 60e3 });
// the worker's own state (caches, registrations, requests seen here) settles on its own time: check it every second
// until it holds, for at most `seconds`; a check after a fixed sleep fails or passes by chance
const poll = async (check, seconds) => { for (let i = 0; i < seconds && !await check(); i++) await new Promise(r => setTimeout(r, 1000)); };
// a deploy of sw.js: the browser checks sw.js on its own round page loads, and `update()` joins a check already
// running, which may have fetched the version before; so ask again every second until a new version is installing,
// waiting or switching, or the registration is gone (a kill switch that has already run)
const deploy = (page, seconds) => poll(() => page.evaluate(async () => {
  const r = await navigator.serviceWorker.getRegistration();
  if (!r || r.installing || r.waiting || r.active?.state === 'activating') return true;
  await r.update().catch(() => {});
  return false;
}), seconds);
// how long the kill switch may wait to take over a running page (step 6): Chrome stops the old worker to switch, and
// when a page request starts it again in between, makes the switch only 5 minutes after it was asked
// (`kMaxLameDuckTime`)
const SWITCH_SECONDS = 330;
// a start ends here with its first bytes: `load` takes longer than Playwright's 30 s on a busy machine without a graphics chip, and each step waits for a state of the page
const START = { waitUntil: 'commit', timeout: 120e3 };
const again = page => page.reload(START);
const cacheState = page => page.evaluate(async () => {
  const names = await caches.keys(), state = {};
  for (const n of names) {
    const c = await caches.open(n), keys = await c.keys();
    let bytes = 0, campus = 0; // campus: what counts against the page's budget
    for (const k of keys) { const b = Number((await c.match(k))?.headers.get('x-bytes')) || 0; bytes += b; if (k.url.includes('/models/main/')) campus += b; }
    state[n] = { files: keys.length, bytes, campus };
  }
  return state;
});

try {
  let page = context.pages()[0] ?? await context.newPage();
  // the full version: a reduced user agent gives only the major one (Chrome/156.0.0.0)
  const cdp = await context.newCDPSession(page);
  checkChrome((await cdp.send('Browser.getVersion')).product.split('/')[1]);
  const problems = [];
  page.on('pageerror', e => problems.push(e.message));
  await page.goto(still(`${url}?lite=1&quality=low`), START);

  // 1. install criteria
  await until(page, () => window.__campus?.ready);
  const { installabilityErrors } = await cdp.send('Page.getInstallabilityErrors');
  assert.deepEqual(installabilityErrors, [], 'installability errors');
  say('installable: no errors');

  // 2. one visit, then the network off
  await until(page, () => navigator.serviceWorker.controller);
  await until(page, () => window.__campus.loaded);
  // the worker has the shell and the files this visit loaded (models change no more once the view is still)
  let last = '';
  for (let i = 0; i < 60; i++) {
    await page.waitForTimeout(3000);
    const s = JSON.stringify(await cacheState(page));
    if (s === last) break; last = s;
  }
  const visit = await cacheState(page);
  say(`after one visit: ${JSON.stringify(visit)}`);
  assert.equal(visit.shell?.files, Object.keys(shell).length, 'all files of the page are stored');
  assert.ok(visit.models?.files > 0, 'model files are stored');
  assert.ok(visit.models.campus <= MODEL_BUDGET.lite, 'the lite budget holds');

  await context.setOffline(true);
  await again(page);
  await until(page, () => window.__campus?.ready, null, 10);
  await until(page, () => window.__campus.loaded, null, 10);
  const shown = await page.evaluate(() => window.__campus.app.world.tiles.filter(t => t.state === 'ready').length);
  assert.ok(shown > 0, 'tiles are shown offline');
  say(`offline reload: ready, ${shown} tiles in`);
  await context.setOffline(false);

  // 3. budget: the least recently used files go first
  // the use index as saved once the page has stopped loading (it is saved 2 s after each change)
  const readIndex = () => page.evaluate(async () => (await (await caches.open('models-meta')).match('./__models-index'))?.json() ?? {});
  let before = await readIndex();
  for (let i = 0; i < 40; i++) {
    await page.waitForTimeout(5000);
    const now = await readIndex();
    if (JSON.stringify(now) === JSON.stringify(before)) break;
    before = now;
  }
  const target = Math.floor(visit.models.campus / 2);
  await page.evaluate(b => navigator.serviceWorker.controller.postMessage({ type: 'budget', bytes: b }), target);
  await poll(async () => (await cacheState(page)).models.campus <= target, 60);
  const after = await cacheState(page);
  assert.ok(after.models.campus <= target, `models ${after.models.campus} bytes over the ${target} budget`);
  const kept = new Set(await page.evaluate(async () => (await (await caches.open('models')).keys()).map(r => r.url)));
  const order = Object.entries(before).filter(([u]) => u.includes('/models/main/')).sort((a, b) => a[1][1] - b[1][1]).map(([u]) => u);
  const dropped = order.filter(u => !kept.has(u)), keptOrdered = order.filter(u => kept.has(u));
  if (dropped.length && keptOrdered.length) assert.ok(before[dropped.at(-1)][1] <= before[keptOrdered[0]][1], 'a newer file was dropped before an older one');
  say(`budget ${target}: ${after.models.files} files, ${after.models.campus} bytes of the campus kept, ${dropped.length} oldest dropped`);
  await page.evaluate(bytes => navigator.serviceWorker.controller.postMessage({ type: 'budget', bytes }), MODEL_BUDGET.lite);

  // 4. the manifest: a server error gives the stored copy; a changed one (a new export) drops the stored model files
  // whose names stay across exports, and keeps the content-hash ones
  const fetchManifest = () => page.evaluate(() => fetch('./models/main/manifest.json', { cache: 'no-cache' }).then(r => r.status));
  const storedKinds = () => page.evaluate(async () => {
    const keys = (await (await caches.open('models')).keys()).map(r => r.url);
    const hashed = keys.filter(k => /\/models\/main\/(tex|geo)\/|\?v=/.test(k)).length;
    return { hashed, named: keys.length - hashed };
  });
  edit.manifestStatus = 503;
  assert.equal(await fetchManifest(), 200, 'a 503 gives the stored manifest');
  edit.manifestStatus = 200;
  const kinds = await storedKinds();
  assert.ok(kinds.named > 0 && kinds.hashed > 0, `stored files: ${JSON.stringify(kinds)}`);
  edit.manifest = s => s.replace(/"exported": "[^"]*"/, '"exported": "a later build"'); // a site build with the same models
  assert.equal(await fetchManifest(), 200);
  assert.deepEqual(await storedKinds(), kinds, 'a new build time alone keeps the stored files');
  edit.manifest = s => s.replace('"total_bytes"', '"next": 1, "total_bytes"');
  assert.equal(await fetchManifest(), 200);
  const afterNew = await storedKinds();
  assert.deepEqual(afterNew, { hashed: kinds.hashed, named: 0 }, 'a new manifest drops the named files only');
  say(`manifest: 503 answered from the store; a new build time kept the files; new models dropped ${kinds.named} named files, kept ${afterNew.hashed} content-hash files`);
  await again(page);
  await until(page, () => window.__campus?.ready, null, 10);

  // 5. a new release: the first start after it shows it at once, with no reload, and downloads only the changed file
  const index = s => s.replace('<head>', '<head><meta name="build" content="next">');
  const hash = createHash('sha256').update(index(readFileSync(join(SITE_ROOT, 'index.html'), 'utf8'))).digest('hex').slice(0, 12);
  edit = { ...edit, index, list: s => s.replace(`"index.html":"${shell['index.html']}"`, `"index.html":"${hash}"`) };
  asked.length = 0; let starts = 0; page.on('domcontentloaded', () => { starts++; });
  await again(page);
  await until(page, () => document.readyState !== 'loading', null, 5);
  assert.equal(await page.evaluate(() => document.querySelector('meta[name=build]')?.content), 'next', 'the first page after a release is the new one');
  await until(page, () => window.__campus?.loaded, null, 10);
  await poll(async () => (await wholeList(page))?.['index.html'] === hash, 60);
  assert.equal((await wholeList(page))['index.html'], hash, 'the new release is stored whole');
  assert.equal(starts, 1, 'no reload');
  assert.deepEqual([...new Set(asked.filter(p => p === '/index.html' || shell[p.slice(1)]))].filter(p => p !== '/favicon.svg'), ['/index.html'], 'the update downloads only what changed');
  assert.equal((await cacheState(page)).shell.files, Object.keys(shell).length, 'the files of the release before are gone');
  say('a new release: shown at once, one start, one file');
  await poll(() => notModified > 0, 60);
  assert.ok(notModified > 0, 'stored tiles are refreshed with a conditional request');
  say(`background refresh: ${notModified} files unchanged (304)`);

  // 6. kill switch
  edit.sw = s => s.replace(/^const KILL = false;$/m, 'const KILL = true;');
  await deploy(page, 60);
  // it asks to take over at once, as a new version asked by a starting page does: no reload while that switch is
  // pending (a reload then hung the navigation for over 30 s on a4000)
  const gone = () => page.evaluate(async () => !await navigator.serviceWorker.getRegistration() && (await caches.keys()).length === 0);
  const state = () => page.evaluate(async () => JSON.stringify({ reg: !!await navigator.serviceWorker.getRegistration(), names: await caches.keys() }));
  await poll(gone, SWITCH_SECONDS + 60);
  assert.ok(await gone(), `the worker and its caches are gone: ${await state()}`);
  // a page that registers it again gets the same
  await again(page);
  await until(page, () => window.__campus?.ready, null, 10);
  await poll(gone, 60);
  assert.ok(await gone(), `after the next start, still no worker and no caches: ${await state()}`);
  say('kill switch: no worker, no caches');
  assert.deepEqual(problems, [], 'page errors');
  // 7. ?sw=0 on a device: the worker that controls the page stops storing, then it and its caches go
  edit.sw = edit.index = edit.list = s => s; // both of one version again: the worker stores no file that is not the one its list names
  await page.goto(still(`${url}?lite=1&quality=low`), START);
  await until(page, () => window.__campus?.ready, null, 10);
  await until(page, () => navigator.serviceWorker.controller, null, 5);
  await page.goto(still(`${url}?lite=1&quality=low&sw=0`), START);
  await until(page, () => window.__campus?.loaded, null, 10);
  await poll(gone, 60);
  assert.ok(await gone(), `?sw=0 leaves no worker and no caches: ${await page.evaluate(async () => JSON.stringify(await caches.keys()))}`);
  say('?sw=0: no worker, no caches after a full load');
  console.log('offline: all checks passed');
} finally {
  await context.close(); server.close(); rmSync(profile, { recursive: true });
}

/** The list of the newest release that the device has whole. */
function wholeList(page) { return page.evaluate(async () => (await (await globalThis.caches.open('models-meta')).match('./__whole'))?.json()); }
