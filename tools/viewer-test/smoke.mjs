// The browser run on the site of each pull request and after a release: the checks that have found faults which no other test found. Each step has a page of its own, in which nothing is drawn
// (`drawNothing`), as they ask what the page holds and look at no picture. gate.mjs opens both towns and draws them.
//   node tools/viewer-test/smoke.mjs [--url URL]
import assert from 'node:assert/strict';
import { cardBacks } from './card-backs.mjs';
import { comes, drawNothing, launch, open as openPage, serve, shows, taps, waitFor } from './lib.mjs';

const args = process.argv.slice(2), at = args.indexOf('--url'), server = at < 0 ? await serve() : null, base = at < 0 ? server.url : args[at + 1];
const open = (hash, options) => openPage(`${base}${hash}`, { minutes: 10, init: drawNothing, ...options });
const PLAZA = '#v=1&m=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0'; // a link with a view opens no start card, which waits for a choice
let failed = false;
/** Every step runs, whatever the one before it found. */
const step = async (name, fn) => {
  const t = Date.now(), took = () => `(${((Date.now() - t) / 1000).toFixed(1)} s)`;
  try { await fn(); console.log(`ok   ${name} ${took()}`); } catch (e) { failed = true; console.error(`FAIL in the step: ${name} ${took()}\n${e.stack}`); } // the stack names the wait that failed
};

await step('Bloomfield: no walk to a place begins on a roof, an address leads before its house, and what is typed stays here', async () => {
  const own = await open('?lite=0&quality=low&tiles=2#v=1&p=bloomfield&m=orbit&c=-34.7,90.4,6988.3&t=-60.5,48.4,7038.0&w=clear', { width: 1000, height: 700 });
  try {
    const p = own.page; await p.waitForFunction(() => { const a = window.__campus?.app; return a?.state.ready && !a.travelling && a.away === 'bloomfield' && document.getElementById('load').hidden; });
    await p.evaluate(() => window.__campus.app.finder.load());
    await p.waitForFunction(() => window.__campus.app.scene.getObjectByName('away')?.children.filter(o => /^bloomfield_-?\d/.test(o.name)).length > 70); // every square
    const high = await p.evaluate(async () => {
      const { app: a } = window.__campus, out = [];
      for (const q of a.places) {
        await a.goToPlace(q, { duration: 0 }); await a.setMode('walk'); const { x, y, z } = a.player.position;
        if (!a.player.placed || y - q.floor > 2.5 || Math.hypot(x - q.x, z - q.z) > q.r + 60) out.push(`${q.name}: ${[x, y, z].map(Math.round)}, its floor at ${q.floor}`);
      }
      return out;
    });
    assert.deepEqual(high, [], 'a walk begins on a roof or far off');
    const asked = []; p.on('request', r => asked.push(r.url() + (r.postData() ?? ''))); // no request carries an address that is typed
    await p.fill('#search', '55 park ave'); await comes(p, 60, 'the address is not found', () => /^55 Park Avenue/.test(document.querySelector('#search-results li')?.textContent));
    await comes(p, 60, 'the address takes no click', taps, '#search-results li'); await comes(p, 60, 'the walk to the address does not begin', () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; });
    assert.deepEqual(asked.filter(u => /55.?park/i.test(decodeURIComponent(u))), [], 'a request carries the typed address');
    const lost = await p.evaluate(async () => { // one address in twelve: on foot on the ground, at most 25 m from the wall, looking at it, or on a narrow walk along the front of the first house on the line to it
      const { app: a, THREE } = window.__campus, all = await (await fetch('./viewer/search.json')).json(), out = [], look = new THREE.Vector3(), { ringGap } = await import('./viewer/rooms-math.js');
      const houses = (await (await fetch('./viewer/map-bloomfield.json')).json()).buildings.map(([, , [x, z, ...steps]]) => { const ring = [[x / 4, z / 4]]; for (let i = 0; i < steps.length; i += 2) ring.push([(x += steps[i]) / 4, (z += steps[i + 1]) / 4]); return ring; }); // as viewer/map-draw.js reads them
      const front = (p, to) => { const hit = way => a.world.raycast(new THREE.Vector3(p.x, p.y + 2.2, p.z), way, 25, { glass: true }), wall = hit(to)?.point, seen = hit(look)?.point; return !!wall && !!seen && houses.some(r => ringGap(r, wall.x, wall.z) < 1.5 && ringGap(r, seen.x, seen.z) < 1.5); };
      const asks = all.streets.filter(s => s.map === 1).flatMap(s => s.numbers.map(r => `${r[0]} ${s.name}, ${all.towns[r[1]]}`)).filter((_, i) => i % 12 === 0);
      for (const ask of asks) {
        const [{ place, map }] = a.finder.find(ask).results; await a.goToFound(place, { map, walk: true });
        const p = a.player.position, to = new THREE.Vector3(place.x - p.x, 0, place.z - p.z), far = to.length(), wall = a.world.raycast(new THREE.Vector3(p.x, p.y + 2.2, p.z), to.normalize(), far)?.distance ?? far;
        a.camera.getWorldDirection(look).setY(0).normalize();
        if (`${place.name}, ${place.where}` !== ask || !a.player.placed || p.y - a.world.groundsAt(p.x, p.z).at(-1) > 2.5 || wall > 25 || (look.dot(to) < 0.9 && !front(p, to))) out.push(`${ask}: ${[p.x, p.y, p.z, wall].map(Math.round)}`);
      }
      return asks.length > 90 ? out : ['too few addresses'];
    });
    assert.deepEqual(lost, [], 'an address leads to a spot that is not before its house');
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('no button of the menu loses part of its word at any width, and none is too small for a finger', async () => {
  const own = await open('?lite=0&quality=low&tiles=2#v=1&m=orbit&c=-150.0,190.0,60.0&t=-60.0,132.0,-120.0', { width: 1280, height: 844 }); // a link with a view shows no welcome card over the menu
  try {
    const { page } = own, app = (fn, arg) => page.evaluate(fn, arg); await waitFor(page, 'loaded');
    for (const [width, height] of [[1280, 844], [844, 340], [320, 640], [390, 844]]) {
      await page.setViewportSize({ width, height });
      // a new size draws a new frame, and a wait for the page stands behind it: seconds in software, 30 on a slow machine
      // the page hears of the width with that frame too, and ui.js `layout` moves the search then: a look at the menu before it is of the old width
      await comes(page, 120, `the page did not change to ${width} px`, w => innerWidth === w && document.getElementById(matchMedia('(max-width: 700px), (max-height: 520px)').matches ? 'menu-go' : 'top').contains(document.getElementById('search')), width);
      if (!await page.isVisible('#menu:not([hidden])')) { await comes(page, 120, `the button of the menu takes no click at ${width} px`, taps, '#menu-call'); }
      await comes(page, 120, `the menu did not open at ${width} px`, shows, '#menu:not([hidden]) #do-weather');
      // offsetHeight: while the card slides in, the rectangle of a 44 px button measures 43.99998
      const faults = () => app(() => {
        const edge = document.getElementById('menu').getBoundingClientRect().right + 0.5;
        return [...document.querySelectorAll('#menu button')].filter(b => b.checkVisibility({ visibilityProperty: true }) && (b.scrollWidth > b.clientWidth || b.getBoundingClientRect().right > edge || b.offsetHeight < 44)).map(b => b.id || b.textContent);
      });
      for (const id of [null, 'way', 'trains']) {
        if (id) await page.click(`#do-${id}`);
        assert.deepEqual(await faults(), [], `cut off or too small at ${width} px, ${id ?? 'the menu'}`);
        if (id) await page.click('#menu-back');
      }
    }
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('a phone holds the tiles within its ring, under the cap, and something in every square', async () => {
  const small = () => Object.defineProperty(Navigator.prototype, 'deviceMemory', { get: () => 4 }); // a phone with little memory: Chrome here reports that of the machine
  const own = await open(`?lite=1&quality=low${PLAZA}`, { width: 390, height: 844, touch: true, init: [drawNothing, small] });
  try {
    const p = own.page; await waitFor(p, 'loaded'); await p.evaluate(() => window.__campus.app.setMode('walk'));
    const near = () => p.evaluate(async () => {
      const { squareAway } = await import('./viewer/square-math.js'), { world, focus } = window.__campus.app, n = world.near, f = focus(), away = t => squareAway(t.square, { x: f.x, z: f.z });
      const all = world.tiles.filter(t => t.square), names = l => l.map(t => `${t.file} ${Math.round(away(t))} m`);
      return { files: all.filter(t => t.root).length, held: n.held, cap: n.cap, waiting: n.waiting, missing: names(all.filter(t => !t.root && away(t) <= n.ring && !n.cut.includes(t.file))),
        cut: Math.min(...all.filter(t => n.cut.includes(t.file)).map(away)), far: names(all.filter(t => t.root && away(t) > 1.5 * n.ring)),
        levels: world.levels, empty: world.squares.filter(s => s.cells.some(c => c.now < 0)).map(s => s.at.join(' ')) };
    });
    let n; for (let i = 0; i < 60; i++) { n = await near(); if (!n.waiting.length && !n.far.length && !n.levels.waiting.length) break; await p.waitForTimeout(500); }
    console.log(`phone tiles: ${n.files} files near the walker, ${Math.round(n.held / 1e6)} of ${Math.round(n.cap / 1e6)} MB with those that always stay; ${n.levels.in} files of the levels, ${Math.round(n.levels.held / 1e6)} of ${Math.round(n.levels.cap / 1e6)} MB`);
    assert.ok(n.held <= n.cap, `the tiles hold ${n.held} bytes`); assert.deepEqual(n.missing, [], 'within the ring and not in memory'); assert.deepEqual(n.far, [], 'far from the walker and still in memory');
    assert.deepEqual(n.empty, [], 'squares with nothing in one of their cells'); assert.ok(n.levels.held <= n.levels.cap, `the levels hold ${n.levels.held} bytes`);
    assert.ok(!(n.cut < 60), `the cap leaves out a tile ${n.cut} m from the walker`);
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('a computer holds the tiles near the eye and levels of the rest, and a pick far off meets a level', async () => {
  // the step asks what the page holds and looks at no picture, and in software each picture of the whole campus takes seconds
  const own = await open('?lite=0&quality=low#v=1&m=orbit&c=-150.0,190.0,60.0&t=-60.0,132.0,-120.0', { width: 640, height: 400 });
  try {
    const p = own.page; await waitFor(p, 'ready');
    if (!await p.evaluate(() => window.__campus.app.world.squares.length)) { console.log('     this site has no detail levels, so a computer takes every tile (a checkout; CI tests the built site)'); return; }
    await waitFor(p, 'loaded');
    const near = () => p.evaluate(async () => {
      const { squareAway } = await import('./viewer/square-math.js'), { world, camera: { position: eye } } = window.__campus.app, n = world.near, away = t => squareAway(t.square, eye), ground = t => squareAway(t.square, { x: eye.x, z: eye.z }), all = world.tiles.filter(t => t.square); // in the ring by the eye's height too, out of it over the ground
      return { whole: world.whole, ring: Math.round(n.ring), held: n.held, cap: n.cap, waiting: n.waiting.length, levels: world.levels.waiting.length, files: all.filter(t => t.root).length, of: all.length, gone: all.filter(t => !t.root && ground(t) > 1.5 * n.ring).length,
        missing: all.filter(t => !t.root && away(t) <= n.ring && !n.cut.includes(t.file)).map(t => t.file), far: all.filter(t => t.root && ground(t) > 1.5 * n.ring).map(t => t.file), empty: world.squares.filter(s => s.cells.some(c => c.now < 0)).map(s => s.at.join(' ')) };
    });
    const settled = async what => {
      let n; for (let i = 0; i < 240; i++) { n = await near(); if (!n.waiting && !n.levels && !n.far.length) break; await p.waitForTimeout(500); }
      console.log(`     ${what}: ${n.files} of ${n.of} files within ${n.ring} m and near it, ${Math.round(n.held / 1e6)} of ${Math.round(n.cap / 1e6)} MB`);
      assert.deepEqual([n.whole, n.missing, n.far, n.empty], [false, [], [], []], `${what}: every tile asked for; tiles within the ring that are not in; tiles far off that are; squares with nothing in one of their cells`);
      assert.ok(n.held <= n.cap && n.files && n.gone, `${what}: ${JSON.stringify(n)}`);
    };
    await settled('by the plaza');
    assert.equal(await p.evaluate(() => document.getElementById('load-rest').hidden), false, 'the full profile has no button for the full campus');
    await p.evaluate(() => window.__campus.goto(20, 190, -900, -60, 132, -160)); await settled('at the north end');
    const seen = await p.evaluate(() => {
      const { app, camera } = window.__campus, r = app.canvas.getBoundingClientRect(), at = [r.left + r.width / 2, r.top + r.height / 2]; camera.updateMatrixWorld();
      const h = app.world.pick(...at); return h && { rough: !!h.rough, name: h.object.name, x: h.point.x, y: h.point.y, z: h.point.z, in: app.world.isReady(h.point.x, h.point.z) };
    });
    assert.ok(seen?.rough && !seen.in, `the middle of the view far off: ${JSON.stringify(seen)}`);
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('no shot of the film runs into anything', async () => {
  const own = await open(`?lite=1&quality=low${PLAZA}`, { width: 390, height: 844, touch: true }); // the phone's loader brings in the tiles round each shot
  try {
    const p = own.page; await waitFor(p, 'loaded'); await p.waitForFunction(() => window.__campus.tools.cinema);
    const { hits } = await p.evaluate(async () => {
      const { app, controls, camera, tools } = window.__campus, { SHOTS } = await import('./viewer/film-shots.js'), { shotPose } = await import('./viewer/shot-math.js'), hits = [];
      const left = Object.entries(SHOTS).map(([id, s]) => ({ id, s, at: [0, 0.5, 1].map(k => shotPose(s, k * s.seconds).position) }));
      for (let here = left[0].at[1]; left.length;) { // each time the shot nearest to the last one, so the tiles of an area load once
        const off = left.map(({ at: [, m] }) => Math.hypot(m[0] - here[0], m[2] - here[2]));
        const [{ id, s, at }] = left.splice(off.indexOf(Math.min(...off)), 1), [x, y, z] = here = at[1];
        camera.position.set(x, y + 60, z + 60); controls.target.set(x, y, z); app.invalidate(); // the loader keeps the tiles near the target
        await window.__within(60, () => { for (const [px, , pz] of at) app.world.prioritize(px, pz); return at.every(([px, , pz]) => app.world.isLoaded(px, pz)); });
        const why = await tools.cinema.check({ kind: 'keys', id, ...s });
        if (why) hits.push(`${id}: ${why}`);
      }
      return { hits };
    });
    assert.deepEqual(hits, []);
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
const press = async (p, id) => { if (!await p.isVisible('#menu:not([hidden])')) await comes(p, 60, 'the button of the menu takes no click', taps, '#menu-call'); await comes(p, 60, `no ${id} in the menu`, taps, `#do-${id}`); };
const arrived = place => { const a = window.__campus?.app; return !!a?.state.ready && (a.away ?? 'montclair') === place && !a.travelling && !a.covered && document.getElementById('load').hidden && document.getElementById('ride-film').hidden; };
/** Where the walker stands after a trip: on foot, at eye height over the ground, and how far from `to` ({ x, z }). */
const stands = (p, to) => p.evaluate(to => {
  const { state, player, world } = window.__campus.app, q = player.position;
  return { mode: state.mode, placed: player.placed, over: +(q.y - world.groundAt(q.x, q.z, q.y + 1)).toFixed(2), off: to && Math.round(Math.hypot(q.x - to.x, q.z - to.z)), at: [q.x, q.y, q.z].map(Math.round) };
}, to);
const onFoot = (s, what) => assert.ok(s.mode === 'walk' && s.placed && Math.abs(s.over) < 0.5, `${what}: ${JSON.stringify(s)}`);
const walking = () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; };
const SUNDAY = '2026-12-20T12:00'; // on the trains' clock: no train passes

await step('the search box: Enter and a click fly to a place, a slip of the keys is answered, and a house of the other town leads there on foot, before it', async () => {
  const own = await open(`?lite=0&quality=low&trainclock=${SUNDAY}${PLAZA}`, { width: 1280, height: 800 });
  try {
    const p = own.page, near = ([x, z]) => { const t = window.__campus.controls.target; return Math.hypot(t.x - x, t.z - z) < 15; };
    await waitFor(p, 'ready');
    await p.fill('#search', 'kasser'); await p.waitForSelector('#search-results li'); await p.keyboard.press('Enter');
    await comes(p, 60, 'Enter does not fly to Kasser', near, [-216, 30]);
    await p.evaluate(() => window.__campus.goto(0, 500, 0, 0, 120, -1));
    await p.fill('#search', 'kasser'); await comes(p, 60, 'the result of the search takes no click', taps, '#search-results li');
    await comes(p, 60, 'a click does not fly to Kasser', near, [-216, 30]);
    await p.evaluate(() => window.__campus.app.finder.load());
    await p.fill('#search', 'fraklin hall'); await comes(p, 60, 'a slip of the keys has no answer', shows, '.search-note');
    assert.match(await p.textContent('#search-results'), /Not on the map.*“fraklin hall”.*Franklin Street Residence Hall/);
    const asked = []; p.on('request', r => asked.push(r.url() + (r.postData() ?? '')));
    await p.fill('#search', '55 park ave'); await comes(p, 60, 'the address is not found', () => /^55 Park Avenue/.test(document.querySelector('#search-results li')?.textContent));
    const house = await p.evaluate(() => { const [{ place }] = window.__campus.app.finder.find('55 Park Avenue, Bloomfield').results; return { x: place.x, z: place.z }; });
    await comes(p, 60, 'the address takes no click', taps, '#search-results li');
    await comes(p, 600, 'the search does not lead to Bloomfield', arrived, 'bloomfield'); await comes(p, 60, 'the walk to the address does not begin', walking);
    const there = await stands(p, house); console.log(`     the search to Bloomfield: ${JSON.stringify(there)}`);
    onFoot(there, 'at 55 Park Avenue'); assert.ok(there.off < 40, `the walk begins ${there.off} m from the house`);
    assert.deepEqual(asked.filter(u => /55.?park/i.test(decodeURIComponent(u))), [], 'a request carries the typed address');
    await press(p, 'montclair'); await comes(p, 60, 'no way to skip the scenes', taps, '.ride-skip'); await comes(p, 600, 'no way back to Montclair', arrived, 'montclair');
    assert.equal(await p.inputValue('#search'), '', 'the text of the other place stays in the search');
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('the Trains button: it opens words or rests, a train that comes is told, Watch flies to its station and offers the ride, and a late train says so', async () => {
  const own = await open(`?lite=0&quality=low&trainclock=${SUNDAY}${PLAZA}`, { width: 1280, height: 800 });
  try {
    const p = own.page, app = (fn, arg) => p.evaluate(fn, arg);
    await waitFor(p, 'ready'); await comes(p, 60, 'the trains did not load', () => !!window.__campus.app.trains);
    const menu = async clock => { // the menu's line is that of the clock, then the button: pressed, a page with words; at rest, nothing to press
      await app(t => new Promise(done => { const { app: a } = window.__campus, off = a.on('trains', () => { off(); done(); }); a.trains.setClock(t); }), clock); // the menu's button follows that event (ui.js)
      assert.equal(await app(() => document.getElementById('trains-next').textContent), await app(() => window.__campus.app.trains.next()), `${clock}: the menu's line is not that of the clock`);
      const rests = await app(() => document.getElementById('do-trains').disabled); if (rests) return null;
      await press(p, 'trains'); await comes(p, 60, `${clock}: the Trains page does not open`, shows, '#menu-trains');
      const page = await app(() => ({ words: document.getElementById('trains-next').textContent, watch: [...document.querySelectorAll('#trains-watch button')].filter(b => !b.hidden).map(b => b.dataset.stop) }));
      assert.ok(page.words, `${clock}: the Trains page is empty: ${JSON.stringify(page)}`);
      await comes(p, 60, 'no way back in the menu', taps, '#menu-back');
      return page;
    };
    for (const clock of ['2026-12-19T12:00', SUNDAY, '2026-12-22T02:30']) console.log(`     ${clock}: ${JSON.stringify(await menu(clock))}`); // a Saturday, a Sunday, a weekday night
    const STANDS = '2026-12-22T16:18:05'; // train 1003 from New York stands at the campus from 4:18 PM, for 45 s
    const busy = await menu(STANDS); console.log(`     ${STANDS}: ${JSON.stringify(busy)}`);
    assert.ok(busy && /^Train /.test(busy.words) && busy.watch.includes('msu'), `a train at the campus station is not offered: ${JSON.stringify(busy)}`);
    for (const stop of busy.watch) {
      await app(t => window.__campus.app.trains.setClock(t), STANDS); // the flights can take longer than the train stands, in software
      const { target: [x, , z] } = await app(s => window.__campus.app.trains.stations[s], stop);
      await press(p, 'trains'); await comes(p, 60, `no Watch for ${stop}`, taps, `#trains-watch [data-stop=${stop}]`);
      await comes(p, 120, `Watch does not fly to ${stop}`, ([x, z]) => { const t = window.__campus.controls.target; return Math.hypot(t.x - x, t.z - z) < 15 && !window.__campus.app.view.owner; }, [x, z]);
      if (stop === 'msu') await comes(p, 60, 'the watched train does not offer the ride to Bloomfield', () => document.getElementById('ride-board')?.hidden === false);
    }
    await app(() => { // the relay's news (viewer/service.js readLive): six minutes late, the train is still on its way, and the menu says so
      const { trains } = window.__campus.app; trains.setClock('2026-12-22T16:18:05');
      trains.setLive({ asOf: new Date().toISOString(), trains: [{ train: '1003', day: '20261222', late: 360, cancelled: false }] });
    });
    await comes(p, 60, 'the late train stands at the station', () => !window.__campus.app.trains.now.some(t => t.train === 1003 && t.at === 'msu'));
    assert.match(await app(() => document.getElementById('trains-next').textContent), /^Train from New York in \d+ min, 6 min late/);
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
await step('a train from the campus platform brings a phone to the platform of Bloomfield, on foot, and the menu brings it back, on the ground', async () => {
  const own = await open(`?lite=1&quality=low${PLAZA}`, { width: 390, height: 844, touch: true });
  try {
    const p = own.page, app = (fn, arg) => p.evaluate(fn, arg);
    await waitFor(p, 'loaded'); await comes(p, 120, 'the ride did not load after the trains', () => !!window.__campus.ride);
    await app(async () => { const { STOPS: { msu: { x, y, z } } } = await import('./viewer/ride-math.js'); await window.__campus.app.setMode('walk', { at: { x, y, z } }); });
    await app(() => window.__campus.app.trains.setClock('2026-12-22T16:18:05'));
    const height = await comes(p, 120, 'no train to board at the campus platform', () => { const b = document.getElementById('ride-board'), { height } = b.getBoundingClientRect(); if (b.hidden || !height) return null; b.click(); return height; });
    assert.ok(height >= 44, `the button to board is ${height} px high, too small for a finger`);
    await comes(p, 600, 'the train does not come to Bloomfield', arrived, 'bloomfield'); await comes(p, 60, 'nobody walks in Bloomfield', walking);
    const platform = await app(async () => (await (await fetch('./viewer/bloomfield.json')).json()).platform);
    const there = await stands(p, platform); console.log(`     the train to Bloomfield: ${JSON.stringify(there)}`);
    onFoot(there, 'off the train in Bloomfield'); assert.ok(there.off < 10, `${there.off} m from the platform of Bloomfield`);
    await press(p, 'montclair'); await comes(p, 60, 'no way to skip the scenes', taps, '.ride-skip'); await comes(p, 600, 'no way back to Montclair', arrived, 'montclair');
    if (!await app(walking)) await press(p, 'walk');
    await comes(p, 60, 'nobody walks in Montclair', walking); onFoot(await stands(p, null), 'back in Montclair');
    assert.equal(await app(() => window.__campus.app.scene.getObjectByName('away')?.children.length ?? 0), 0, 'the town stays after the way back');
    assert.deepEqual(own.problems, [], 'the page reported problems');
  } finally { await own.browser.close(); }
});
// The station shots on each trip (viewer/ride-scenes.js and tests/ride-scenes.test.mjs) went in #1012; the check comes back with them (hlo-train-and-search).
console.log('skip the trip shows the train at the real stations, seen from outside, each way (no station shots on main)');
await step('the back of every card fits its frame on a phone, and a longer one scrolls', async () => {
  const browser = await launch(); try { await cardBacks(browser, new URL('./', base).href); } finally { await browser.close(); }
});
server?.close(); process.exit(failed ? 1 : 0);
