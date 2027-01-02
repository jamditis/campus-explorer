// The start of the page on a phone, and the film of the train, in numbers (README.md, "The start on a phone").
//   node tools/viewer-test/phonestart.mjs [--url URL] [--cpu 5] [--mbps 5] [--visits 1,2] [--hour 13] [--place montclair|bloomfield] [--no-trip] [--json FILE]
// Visit 1 has an empty cache and chooses the place once nothing more comes; visit 2 has the cache of visit 1 and chooses as soon as the card shows. From
// Montclair each then takes the train to Bloomfield and back, where there is a graphics card (halo) and without --no-trip: in software the drawing itself takes longer than a frame may. Exit code 1: a limit of `faults` is passed.
import { writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { drawsOn, launch, serve } from './lib.mjs';

const { values: o } = parseArgs({ allowNegative: true, options: { url: { type: 'string' }, json: { type: 'string' }, cpu: { type: 'string', default: '5' },
  mbps: { type: 'string', default: '5' }, visits: { type: 'string', default: '1,2' }, hour: { type: 'string', default: '13' }, place: { type: 'string', default: 'montclair' }, trip: { type: 'boolean', default: true } } });
if (!['montclair', 'bloomfield'].includes(o.place)) throw new Error(`--place is montclair or bloomfield, not ${o.place}`);
const LONG = 50, LIMIT = 15 * 60; // ms of a long frame; seconds for one step
const card = drawsOn(), server = o.url ? null : await serve(), base = o.url ?? server.url; // without --url the built site, as gate.mjs and smoke.mjs

/** In the page from its first moment: each crest that comes into view or goes, the start card, and the frames of the film. Times are of the machine's clock, so they go on over a reload. */
function watch({ shift, LONG }) {
  const D = Date; globalThis.Date = class extends D { constructor(...a) { super(...(a.length ? a : [D.now() + shift])); } static now() { return D.now() + shift; } };
  const at = () => performance.timeOrigin + performance.now(), note = (what, more = {}) => window.__note({ what, at: at(), ...more });
  const names = { 'load-mark': 'loading screen', 'welcome-head': 'start card', card: 'top bar', 'menu-head': 'menu' };
  const inView = e => {
    if (e.tagName === 'IMG' && !(e.complete && e.naturalWidth)) return false;
    const b = e.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
    if (!b.width || !b.height || !e.checkVisibility({ visibilityProperty: true })) return false;
    const over = e.closest('#load')?.querySelector('canvas.ride'); if (over && +getComputedStyle(over).opacity > 0.7) return false; // the train over the loading screen lets a touch through, so elementFromPoint does not find it
    let seen = 1; for (let p = e; p; p = p.parentElement) seen *= +getComputedStyle(p).opacity;
    if (seen < 0.3) return false;
    const top = document.elementFromPoint(x, y); return !!top && (e.contains(top) || top.contains(e));
  };
  const shown = new Map(); let carded = false, last = 0, button = false, looked = 0, ride = null;
  note('page');
  addEventListener('pagehide', () => note('page goes'));
  const tick = now => {
    const gap = now - last; last = now;
    const riding = !!document.body?.classList.contains('riding');
    if (riding && !ride) ride = { frames: 0, long: [], longest: 0, tap: 0, from: now };
    else if (riding) { ride.frames++; if (gap > LONG) ride.long.push([Math.round(now - ride.from), Math.round(gap)]); ride.longest = Math.max(ride.longest, gap); if (button) ride.tap = Math.max(ride.tap, gap); } // tap: the longest that a tap on a button of the film waited
    else if (ride) { window.__ride = { ...ride, ms: now - ride.from }; ride = null; }
    button = riding && !!document.querySelector('#ride-film button:not([hidden])');
    if (!riding && now - looked > 45 && document.body) {
      looked = now;
      for (const e of document.querySelectorAll('img[src*="crest.svg"]')) {
        const on = inView(e); if (on === !!shown.get(e)) continue;
        shown.set(e, on); note(on ? 'crest' : 'crest goes', { where: names[e.parentElement.className.split(' ')[0]] ?? e.parentElement.className });
      }
      const w = document.getElementById('welcome'), on = !!w && !w.hidden && inView(w);
      if (on !== carded) { carded = on; note(on ? 'card' : 'card goes'); }
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

const sleep = ms => new Promise(done => setTimeout(done, ms));
async function until(what, ok) {
  for (const end = Date.now() + LIMIT * 1000; ;) {
    let got; try { got = await ok(); } catch (e) { if (/closed/i.test(e.message) || !/context|navigat/i.test(e.message)) throw e; } // the page reloads itself for a new version
    if (got) return got;
    if (Date.now() > end) throw new Error(`${what} did not come in ${LIMIT} s`);
    await sleep(50);
  }
}

async function visit(context, n) {
  const page = await context.newPage(), line = await context.newCDPSession(page);
  const notes = [], files = new Map(), errors = []; let first = null, quiet = Date.now();
  page.on('pageerror', e => errors.push(e.message));
  await page.exposeFunction('__note', e => { notes.push(e); });
  const now = new Date(), noon = new Date(now); noon.setUTCHours(+o.hour + 5, 0, 0, 0);
  await page.addInitScript(watch, { shift: noon - now, LONG });
  line.on('Network.requestWillBeSent', e => { files.set(e.requestId, { url: e.request.url, bytes: 0 }); quiet = Date.now(); });
  line.on('Network.responseReceived', e => { first ??= Date.now(); const f = files.get(e.requestId); if (f) f.came = true; });
  line.on('Network.dataReceived', e => { const f = files.get(e.requestId); if (f) f.bytes += e.encodedDataLength; quiet = Date.now(); });
  line.on('Network.loadingFinished', e => { const f = files.get(e.requestId); if (f) f.bytes = e.encodedDataLength; quiet = Date.now(); });
  await line.send('Network.enable');
  await line.send('Network.emulateNetworkConditions', { offline: false, latency: 100, downloadThroughput: o.mbps * 125000, uploadThroughput: o.mbps * 31250 });
  await line.send('Emulation.setCPUThrottlingRate', { rate: +o.cpu });
  await page.goto(base, { waitUntil: 'commit' });
  const start = first ?? Date.now(), since = t => +((t - start) / 1000).toFixed(2);
  const models = () => [...files.values()].filter(f => /\/models\//.test(f.url) && !/\/manifest\.json|\/models\/(kit|walkers)\//.test(f.url) && f.came); // the list of the files, and the props and people of both places, may come before the choice (docs/areas/loading.md)

  const chooser = await until('the start card', () => notes.findLast(e => /^card/.test(e.what))?.what === 'card' && notes.findLast(e => e.what === 'card').at);
  if (n === 1) {
    // the viewer runs and the page's thread is free; then nothing is asked for and no byte comes for 3 s (no event says that nothing more comes, and a worker's script never ends here)
    await until('the viewer', () => page.evaluate(() => { if (document.getElementById('error')?.hidden === false) throw new Error(`the page does not start: ${document.getElementById('error-text').textContent}`); return !!window.__campus?.app; })); quiet = Date.now();
    await until('a quiet line', async () => { await page.evaluate(() => new Promise(done => requestIdleCallback(done))); return Date.now() - quiet > 3000; });
  }
  const before = models().map(f => ({ file: new URL(f.url).pathname, bytes: f.bytes }));
  const chose = Date.now();
  await until('the button of the place', () => page.evaluate(id => { const b = document.getElementById(id); if (!b?.checkVisibility()) return !!window.campusAsked; b.click(); return true; }, o.place === 'bloomfield' ? 'welcome-bloomfield' : 'welcome-walk'));
  await until('the walk', () => page.evaluate(() => { const a = window.__campus?.app, l = document.getElementById('load'); return !!a && a.state.mode === 'walk' && !a.covered && !a.gliding && (!l || getComputedStyle(l).opacity < 0.5); }));
  const walks = Date.now();
  await sleep(1500); // the crest of the top bar comes and goes within the fade

  const loading = card ? await page.evaluate(() => window.__campus.app.firstRide ?? null) : null; // the train over the loading screen: it draws in a worker, which counts its own frames (viewer/ride-run.js)
  const trips = {};
  if (card && o.trip && o.place === 'montclair') for (const [to, go] of [['Bloomfield', 'toBloomfield'], ['Montclair', 'toMontclair']]) {
    await page.evaluate(go => { const { app } = window.__campus; window.__ride = app.tripRide = null; app[go](); }, go);
    trips[to] = await until(`the end of the film to ${to}`, () => page.evaluate(() => !window.__campus.app.travelling && window.__ride && { ...window.__ride, drawn: window.__campus.app.tripRide, train: window.__campus.app.trainMs }));
    await sleep(3000); // the visitor looks round before the way back
  }
  await page.close();
  const crests = notes.filter(e => e.at < walks + 1500 && /^(crest|page)/.test(e.what));
  return {
    visit: n, place: o.place, chooser: since(chooser), chose: since(chose), walk: +((walks - chose) / 1000).toFixed(2), reloads: notes.filter(e => e.what === 'page').length - 1,
    crest: crests.filter(e => e.what === 'crest').length, crests: crests.map(e => `${since(e.at)} s ${e.what}${e.where ? ` (${e.where})` : ''}`),
    before: { files: before.length, bytes: before.reduce((s, f) => s + f.bytes, 0), names: before.map(f => f.file) },
    loading, trains: Object.entries(trips).map(([to, { ms, frames, long, longest, tap, drawn, train }]) => ({ to, seconds: +(ms / 1000).toFixed(1), train, when: drawn?.when, worker: !!drawn, // drawn: the pictures of the train that a worker drew; else the page drew them
      ...(drawn ? { frames: drawn.frames, long: drawn.over50, longest: drawn.longest } : { frames, long: long.length, longest: Math.round(longest) }), page: { long: long.length, longest: Math.round(longest), tap: Math.round(tap), when: long.sort((a, b) => b[1] - a[1]).slice(0, 12) } })), errors,
  };
}

/** What a phone must not show. */
const faults = r => [
  r.crest > 1 && `the logo comes ${r.crest} times`,
  r.reloads > 0 && `the page reloads itself ${r.reloads} times`,
  r.before.files > 0 && `${r.before.files} files of a campus (${(r.before.bytes / 1e6).toFixed(2)} MB) come before the choice`,
  ...r.trains.map(t => t.long > 0 && `${t.long} frames of the train to ${t.to} take more than ${LONG} ms, the longest ${t.longest} ms`),
  r.loading?.over50 > 0 && `${r.loading.over50} frames of the train over the loading screen take more than ${LONG} ms, the longest ${r.loading.longest} ms`,
  ...r.errors.map(e => `page error: ${e}`),
].filter(Boolean);

const browser = await launch(card, { here: true }), version = browser.version(), results = [];
try {
  const context = await browser.newContext({ viewport: { width: 412, height: 783 }, screen: { width: 412, height: 915 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, timezoneId: 'America/New_York',
    userAgent: `Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${version.split('.')[0]}.0.0.0 Mobile Safari/537.36 EdgA/${version.split('.')[0]}.0.0.0` });
  for (const n of o.visits.split(',').map(Number)) {
    const r = await visit(context, n); results.push({ ...r, faults: faults(r) });
    console.log(`\n${base}, ${o.place}, visit ${n} (${n === 1 ? 'empty cache' : 'cache of visit 1'}; ${card ? 'graphics card' : 'software'}, CPU ${o.cpu}x slower, ${o.mbps} Mbit/s)`);
    console.log(`  start card after ${r.chooser} s; from the choice to the walk ${r.walk} s`);
    console.log(`  the logo comes ${r.crest} times: ${r.crests.join(', ')}`);
    console.log(`  files of a campus before the choice: ${r.before.files} (${r.before.bytes} bytes) ${r.before.names.slice(0, 8).join(' ')}`);
    if (r.loading) console.log(`  train over the loading screen: ${r.loading.frames} frames, ${r.loading.over50} over ${LONG} ms, longest ${r.loading.longest} ms (it draws in a worker, which the slower CPU does not slow: a phone can do worse)`);
    for (const t of r.trains) console.log(`  train to ${t.to} (${t.worker ? 'a worker, which the slower CPU does not slow,' : 'the page'} draws): ${t.seconds} s, ${t.frames} frames, ${t.long} over ${LONG} ms, longest ${t.longest} ms; the page's own frames: ${t.page.long} over ${LONG} ms, longest ${t.page.longest} ms, longest while a button shows ${t.page.tap} ms; the train ready ${t.train}, its halts ${JSON.stringify(t.when)}; [ms into the film, ms long] ${JSON.stringify(t.page.when)}`);
    for (const f of results.at(-1).faults) console.log(`  FAULT: ${f}`);
  }
} finally { await browser.close(); server?.close(); }
if (o.json) writeFileSync(o.json, JSON.stringify(results, null, 1));
process.exitCode = results.some(r => r.faults.length) ? 1 : 0;
