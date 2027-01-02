// What a visitor does first, by the controls that they press: the start card, the search, the menu, the trains and the trips between the towns.
// A pull request that touches them runs it before the merge (.github/workflows/ci.yml), and each release after it.
//   node tools/viewer-test/visit.mjs [--part start|controls|station|trips] [--url URL | --data URL]
// --data: the page is this checkout as it is, without a build; what a build makes (tiles, lists) comes from that address.
// It asks for facts of the page (visit-rule.mjs) and looks at no picture, so nothing of the page is drawn (`drawNothing`). The clock stands on a Saturday.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize, resolve } from 'node:path';
import { comes, drawNothing, open, serve, shows, taps, viewTools } from './lib.mjs';
import { allDoors, footFaults, tripFaults } from './visit-rule.mjs';

const args = process.argv.slice(2), flag = n => { const i = args.indexOf(n); return i < 0 ? null : args[i + 1]; };
const WAIT_S = 60, TRIP_S = 240; // seconds in which the page answers (lib.mjs `comes`)
const SATURDAY = '2026-12-19T12:00', NOW = '2026-12-19T17:00:00Z'; // no train runs near the campus then; the same moment for a page with the clock of now
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };

/** This checkout as a site. `data`: where the files come from that a build makes; of models/ all, unless they are only here. */
async function checkout(data) {
  const root = resolve(import.meta.dirname, '../..'), here = path => readFile(join(root, path.endsWith('/') ? `${path}index.html` : path)).catch(() => null);
  const there = async path => { const r = await fetch(new URL(path.slice(1), data)); return r.ok ? Buffer.from(await r.arrayBuffer()) : null; };
  const server = createServer(async (q, res) => {
    const path = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname));
    try {
      const body = path.startsWith('/models/') ? await there(path) ?? await here(path) : await here(path) ?? await there(path);
      if (body) res.writeHead(200, { 'content-type': TYPES[path.endsWith('/') ? '.html' : extname(path)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(body); else res.writeHead(404).end('not found');
    } catch (e) { res.writeHead(502).end(e.message); }
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done)); return { url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() };
}
const server = flag('--url') ? null : flag('--data') ? await checkout(flag('--data')) : await serve(), base = flag('--url') ?? server.url;

/** In the page: `__visit.start()` keeps what it shows from now on, ten times in a second, `__visit.stop()` gives it back with the tracks of each town, and `__visit.now()` says where the visitor is. */
async function watch() {
  const { app: a, THREE } = window.__campus, load = f => import(new URL(`viewer/${f}`, document.baseURI).href);
  const { carPose, consist } = await load('trains-math.js'), { boardingTrain, berths } = await load('ride-math.js'), { cars } = consist(), dir = new THREE.Vector3(), p = new THREE.Vector3();
  const place = () => a.away ?? 'montclair', over = (x, z, y) => { const g = a.world.groundAt(x, z, y); return Number.isFinite(g) ? y - g : null; };
  const carsOf = t => cars.map(car => { const { x, y, z } = carPose(a.trains.tracks.routes[t.route], t.s, car, {}); return { x, y, z }; });
  let of = null, places = []; // where trains stand at the platforms of the town
  const stop = (x, z) => { if (!a.trains) return null; const names = Object.keys(a.trains.tracks.routes).join(); if (of !== names) { of = names; places = berths(a.trains.tracks.routes, carsOf); } return boardingTrain(places, x, z, b => b.cars)?.at ?? null; };
  const shown = q => { const e = document.querySelector(q); return !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility === 'visible'; };
  const sees = () => (a.trains?.now ?? []).some(t => carsOf(t).some(c => { p.set(c.x, c.y + 2, c.z).project(a.camera); return Math.abs(p.x) < 1 && Math.abs(p.y) < 1 && p.z < 1; }));
  const sample = () => {
    const { x, y, z } = a.camera.position; a.camera.getWorldDirection(dir);
    return { ms: performance.now(), place: place(), mode: a.state.mode, film: shown('#ride-film'), doors: shown('canvas.ride.on'), seen: !a.covered, eye: [x, y, z], look: [dir.x, dir.z], up: over(x, z, y), stop: stop(x, z), train: sees() };
  };
  let samples = [], routes = {}, timer = 0;
  window.__visit = {
    start() { samples = []; routes = {}; clearInterval(timer); timer = setInterval(() => { samples.push(sample()); if (a.trains) routes[place()] ??= Object.values(a.trains.tracks.routes).map(r => ({ points: [...r.points] })); }, 100); },
    stop() { clearInterval(timer); return { samples, routes }; },
    now() { const walks = a.state.mode === 'walk', { x, y, z } = walks ? a.player.position : a.controls.target, up = walks ? over(x, z, y + 1) : null; return { place: place(), mode: a.state.mode, feet: up === null ? null : up - 1, stop: stop(x, z), travelling: !!a.travelling, x, z }; },
  };
}
const where = ({ place, mode, x, z, stop }) => `${place}, ${mode === 'walk' ? 'on foot' : mode}, ${x.toFixed(0)} ${z.toFixed(0)}${stop ? `, platform ${stop}` : ''}`;
/** What the page showed, one line for each change. */
function tell(samples) {
  let last = ''; for (const s of samples) {
    const what = [s.place, s.mode, s.film && 'film', s.doors && 'train over the view', s.seen ? 'view shown' : 'view covered', s.train && 'a train in the view'].filter(Boolean).join(', ');
    if (what !== last) console.log(`  ${((s.ms - samples[0].ms) / 1000).toFixed(1).padStart(6)} s ${what}; the eye ${s.up === null ? 'over no ground' : `${s.up.toFixed(1)} m over the ground`}${s.stop ? `, platform ${s.stop}` : ''}`); last = what;
  }
}

let failed = false;
/** A page of its own for `steps({ page, app, wait, press, step })`. */
async function visit(query, steps, { ready = true, ...options } = {}) {
  const { browser, page, problems } = await open(`${base}?quality=low&${query}`, { minutes: 10, ...options });
  const app = (fn, arg) => page.evaluate(fn, arg), wait = (what, ok, arg, s = WAIT_S) => comes(page, s, what, ok, arg);
  const press = async id => { if (!await page.isVisible('#menu:not([hidden])')) await wait('the button of the menu takes no click', taps, '#menu-call'); await wait(`no ${id} in the menu`, taps, `#do-${id}`); };
  const walks = async () => { await press('walk'); await wait('nobody walks', () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; }); };
  /** `fn` gives a list of faults, or throws. A step that fails stops none of the others. */
  const step = async (name, fn) => {
    const t = Date.now(); let faults; try { faults = await fn() ?? []; } catch (e) { faults = [e.message.split('\n')[0]]; }
    faults.push(...problems.splice(0).map(p => `the page reported: ${p}`)); const s = `(${((Date.now() - t) / 1000).toFixed(0)} s)`;
    if (faults.length) { failed = true; console.error(`FAIL ${name} ${s}\n  ${faults.join('\n  ')}`); } else console.log(`ok   ${name} ${s}`);
  };
  const ease = async () => { await app(viewTools); await app(drawNothing); await app(watch); };
  try {
    if (ready) { await page.waitForFunction(() => window.__campus?.app.state.ready && window.__campus.app.trains && document.getElementById('load').hidden, null, { polling: 250 }); await ease(); }
    await steps({ page, app, wait, press, walks, step, ease });
  } catch (e) { failed = true; console.error(`FAIL ${e.stack}`); } finally { await browser.close(); }
}

const PARTS = {
  /** Each button of the start card, on a visit without a link, on a phone. */
  start: () => Promise.all([['walk', 'montclair'], ['bloomfield', 'bloomfield'], ['find', 'montclair']].map(([way, to]) => visit('live=1&lite=1', async ({ page, app, wait, step, ease }) => {
    await step(`${way} on the start card`, async () => {
      await wait('the start card does not show', shows, `#welcome-${way}`); await wait('the page is not in', () => !!window.__campus?.app.world); await ease(); await app(() => window.__visit.start());
      assert.ok(await app(() => !window.__campus.app.state.ready), 'the campus loads before the choice');
      await page.tap(`#welcome-${way}`);
      try {
        await wait('the view does not open', () => { const { app: a } = window.__campus; return a.state.ready && document.getElementById('load').hidden && !a.covered && !a.travelling && a.trains; }, null, TRIP_S);
        if (way !== 'find') await wait('nobody stands there', () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; });
      } finally { const { samples } = await app(() => window.__visit.stop()); tell(samples); page.samples = samples; }
      const end = await app(() => window.__visit.now()), { routes } = await app(() => ({ routes: Object.values(window.__campus.app.trains.tracks.routes).map(r => ({ points: [...r.points] })) })), faults = allDoors(page.samples, { [to]: routes });
      if (end.place !== to) faults.push(`the visit begins in ${end.place}`);
      if (way === 'find') { if (await app(() => document.activeElement?.id) !== 'search') faults.push('the search does not have the cursor'); if (!await app(shows, '#search')) faults.push('the search does not show'); } else faults.push(...footFaults(end));
      return faults;
    });
  }, { ready: false, width: 390, height: 844, touch: true, now: NOW }))),

  /** Every button of the menu changes something, and the search leads to a place. */
  controls: () => visit(`lite=0&trainclock=${SATURDAY}`, async ({ page, app, wait, press, walks, step }) => {
    await page.context().grantPermissions(['geolocation', 'clipboard-write']);
    await page.context().setGeolocation(await app(async () => { const { x, z } = window.__campus.app.spawn(), g = (await import(new URL('viewer/geo.js', document.baseURI).href)).localToLatLon(x, z); return { latitude: g.lat, longitude: g.lon, accuracy: 8 }; }));
    for (const [how, go] of [['Enter', () => page.keyboard.press('Enter')], ['a click', () => wait('the result takes no click', taps, '#search-results li[role=option]')]]) await step(`the search flies to a place by ${how}`, async () => {
      await app(() => window.__campus.goto(0, 500, 0, 0, 120, -1)); await page.fill('#search', 'kasser'); await wait('Kasser Theater is not found', () => /Kasser/.test(document.querySelector('#search-results li[role=option]')?.textContent)); await go();
      await wait('the view does not go there', () => { const t = window.__campus.controls.target; return Math.hypot(t.x + 216, t.z - 30) < 15 && !window.__campus.app.gliding; });
    });
    /** What a press can change, but for the menu itself: modes, buttons, panels, the owner and the place of the view, the words on the page. */
    const state = () => app(() => {
      const { app: a, controls } = window.__campus, shown = e => e.getClientRects().length > 0, c = a.camera.position, t = controls.target;
      return JSON.stringify([a.state.mode, a.state.view, a.away, !!a.travelling, a.view.owner, !!a.follow?.active, !!document.fullscreenElement, [...document.querySelectorAll('#menu [aria-pressed=true], #menu [aria-current], #menu [aria-expanded=true]')].map(e => e.id),
        ['sky', 'info', 'help-dialog', 'menu-way', 'menu-trains', 'toast'].filter(id => shown(document.getElementById(id))), !shown(document.getElementById('toast')) || document.getElementById('toast').textContent, a.state.mode === 'orbit' && !a.gliding ? [c.x, c.y, c.z, t.x, t.z].map(n => Math.round(n / 5)) : a.gliding ? 'glides' : a.player.position.toArray().map(Math.round)]);
    });
    const ids = (await app(() => [...document.querySelectorAll('#menu button[id^=do-]')].map(b => b.id.slice(3)))).filter(id => !['montclair', 'bloomfield'].includes(id)); // the towns: part `trips`
    assert.ok(ids.length > 15, `only ${ids} in the menu`);
    for (const id of ids) await step(`${id} in the menu changes something`, async () => {
      // each begins in the wide view, where the button is off: of a group another one is pressed before
      await app(() => { const { app: a } = window.__campus; document.querySelector('dialog[open]')?.close(); a.view.stop?.(); return a.setMode('orbit'); });
      if (id === 'orbit') await walks(); else await app(() => window.__campus.goto(0, 500, 0, 0, 120, -1));
      const other = await app(id => { const b = document.getElementById(`do-${id}`); return b.ariaPressed === 'true' && b.closest('#menu-figure') ? [...document.querySelectorAll('#menu-figure button')].find(o => o !== b).id.slice(3) : null; }, id); if (other) await press(other);
      if (!await page.isVisible('#menu:not([hidden])')) await wait('the button of the menu takes no click', taps, '#menu-call');
      const before = await state(); await wait(`no ${id} in the menu`, taps, `#do-${id}`);
      const end = Date.now() + WAIT_S * 1000; while (await state() === before) { if (Date.now() > end) return ['the press changes nothing']; await new Promise(r => setTimeout(r, 100)); }
      await page.keyboard.press('Escape'); await app(() => { for (const id of ['sky-close', 'info-close', 'menu-back']) { const b = document.getElementById(id); if (b.getClientRects().length) b.click(); } return document.fullscreenElement && document.exitFullscreen(); });
    });
  }),

  /** The trains of a weekday, Watch, and the ride from the platform. */
  station: () => visit(`lite=0&trainclock=${SATURDAY}`, async ({ app, wait, press, step }) => {
    const clock = t => app(t => window.__campus.app.trains.setClock(t), t);
    await step('Watch flies to each station', async () => {
      for (const [stop, x, z] of [['heights', -450, 286], ['msu', -25, -1075]]) { await press('trains'); await wait(`no ${stop} to watch`, taps, `#trains-watch [data-stop=${stop}]`); await wait(`Watch does not fly to ${stop}`, ([x, z]) => { const t = window.__campus.controls.target; return Math.hypot(t.x - x, t.z - z) < 15; }, [x, z]); }
    });
    await step('a train stops at the campus by the timetable, and a late one comes later', async () => {
      await clock('2026-12-22T16:18:05'); await wait('no train stands at the station', () => window.__campus.app.trains.now.some(t => t.train === 1003 && t.at === 'msu')); // from 4:18 PM, for 45 s
      await clock('2026-12-22T16:18:05'); await wait('the watched train does not offer the ride', () => document.getElementById('ride-board')?.hidden === false);
      await app(() => { const { trains } = window.__campus.app; trains.setClock('2026-12-22T16:18:05'); trains.setLive({ asOf: new Date().toISOString(), trains: [{ train: '1003', day: '20261222', late: 360, cancelled: false }] }); });
      await wait('the late train stands at the station', () => !window.__campus.app.trains.now.some(t => t.train === 1003 && t.at === 'msu'));
      assert.match(await app(() => document.getElementById('trains-next').textContent), /^Train from New York in \d min, 6 min late/); await app(() => window.__campus.app.trains.setLive(null));
    });
    await step('the ride from the platform of the campus to Bloomfield', async () => {
      await app(async () => { const { STOPS: { msu: { x, y, z } } } = await import(new URL('viewer/ride-math.js', document.baseURI).href); await window.__campus.app.setMode('walk', { at: { x, y, z } }); });
      assert.equal((await app(() => window.__visit.now())).stop, 'msu'); await clock('2026-12-22T16:18:05');
      return trip({ app, wait }, 'bloomfield', () => wait('no train to board', taps, '#ride-board'));
    });
  }),

  /** The trips between the towns. */
  trips: () => visit(`lite=0&trainclock=${SATURDAY}`, async ({ page, app, wait, press, walks, step }) => {
    const on = { app, wait };
    await walks(); await step('Bloomfield in the menu, on foot', () => trip(on, 'bloomfield', () => press('bloomfield')));
    const goal = await app(() => { const p = window.__campus.app.places.find(p => p.name === 'Six Points'); return { x: p.x, z: p.z }; });
    await step('Montclair in the menu, on foot', () => trip(on, 'montclair', () => press('montclair')));
    await app(() => window.__campus.app.player.respawn());
    await step('a place of Bloomfield in the search, from the plaza', () => trip(on, 'bloomfield', async () => {
      if (!await page.isVisible('#search')) await wait('the button of the menu takes no click', taps, '#menu-call');
      await page.fill('#search', 'six points'); await wait('Six Points is not found', () => /^Six Points/.test(document.querySelector('#search-results li[role=option]')?.textContent)); await wait('Six Points takes no click', taps, '#search-results li[role=option]');
    }, goal));
    await app(() => window.__campus.app.setMode('orbit')); await step('Montclair in the menu, from above', () => trip(on, 'montclair', () => press('montclair')));
    await app(() => window.__campus.app.setMode('orbit')); await step('Bloomfield in the menu, from above', () => trip(on, 'bloomfield', () => press('bloomfield')));
  }),
};
/** `go` starts a trip to `to`; gives the faults of what the page shows until it has ended. */
async function trip({ app, wait }, to, go, goal = null) {
  const before = await app(() => window.__visit.now()); await app(() => window.__visit.start()); let fault = null;
  try {
    await go(); await wait(`the page does not leave for ${to}`, () => window.__campus.app.travelling);
    await wait('the trip does not end', () => { const { app: a } = window.__campus; return !a.travelling && !a.covered && document.getElementById('ride-film').hidden && !a.gliding && !(a.state.mode === 'walk' && (!a.player.placed || a.player.busy)); }, null, TRIP_S);
  } catch (e) { fault = e.message; }
  const { samples, routes } = await app(() => window.__visit.stop()), end = await app(() => window.__visit.now()); console.log(`${where(before)} -> ${where(end)}`); tell(samples);
  return [...fault ? [fault] : [], ...tripFaults({ samples, routes, end, to, goal })];
}

const only = flag('--part'); assert.ok(!only || PARTS[only], `--part ${only}: ${Object.keys(PARTS).join(', ')}`);
for (const part of only ? [only] : Object.keys(PARTS)) await PARTS[part]();
server?.close(); process.exit(failed ? 1 : 0);
