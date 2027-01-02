import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import * as THREE from '../vendor/three.module.js';
import { createViewOwner } from '../viewer/view-owner.js';
import { poseAt } from '../viewer/cinema-math.js';

register('./three-hook.mjs', import.meta.url); // flier.js names three.js as the page does

// The film's player on a page and a campus of stand-ins, with a clock that the test moves: it can stop the film at any
// moment, also between two steps of a join, and look at what is left of it. What a real browser draws is not tested here.
let now = 0, reduced = false, timers = [], page = new Map();
const node = () => { const kids = new Map(), names = new Set(); return { style: {}, hidden: false, textContent: '', offsetWidth: 1, width: 0, height: 0, names,
  classList: { add: c => names.add(c), remove: c => names.delete(c) }, querySelector: s => kids.get(s) ?? kids.set(s, node()).get(s), appendChild() {}, getContext: () => ({ drawImage() {} }) }; };
const body = node(), listen = (type, f) => (page.get(type) ?? page.set(type, []).get(type)).push(f);
const stand = { matchMedia: () => ({ get matches() { return reduced; } }), location: { search: '' }, navigator: { webdriver: true }, addEventListener: listen, setInterval: () => 0,
  document: { body, hidden: false, createElement: () => { const n = node(); stand.root = n; return n; }, getElementById: () => null, addEventListener: listen },
  setTimeout: (f, ms = 0) => { const t = { at: now + ms, f }; timers.push(t); return t; }, clearTimeout: t => { timers = timers.filter(o => o !== t); }, performance: { now: () => now } };
for (const [k, value] of Object.entries(stand)) Object.defineProperty(globalThis, k, { value, configurable: true, writable: true });
// each film is drawn anew: here from numbers that are the same in every run
let seed = 1; const reseed = (n = 1) => { seed = n * 52000001; store.clear(); }; Math.random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const store = new Map(); Object.defineProperty(globalThis, 'localStorage', { value: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) }, configurable: true });
const { createCinema } = await import('../viewer/cinema.js');

const FOV = { orbit: 50, fly: 60, walk: 68 }, NEAR = { orbit: 0.5, fly: 0.3, walk: 0.1 }, square = [[0, 0], [60, 0], [60, 60], [0, 60]];
const RUNS = [{ dir: 'west', through: true, time: 18 * 3600, stops: [{ name: 'msu', from: 18 * 3600 }] }];
/** A campus: flat ground at 130 m, one building without a view inside it, everything loaded. `mode`, `date`: the user's own. */
function campus({ mode = 'orbit', date = null, weather = ['clear', 'default'], profile = 'full', open = false, live = false, draw = 1 } = {}) {
  now = 0; timers = []; page = new Map(); body.names.clear(); reseed(draw);
  const on = new Map(), camera = new THREE.PerspectiveCamera(FOV[mode], 16 / 9, NEAR[mode], 1e5), look = { lapse: null, half: null };
  const a = { THREE, camera, canvas: { width: 1600, height: 900 }, controls: { target: new THREE.Vector3(10, 130, 20), maxPolarAngle: 1.5, enabled: mode === 'orbit', update() { camera.lookAt(this.target); } }, bounds: { min: { y: 120 } },
    renderer: { compile: () => { a.compiled.push(+a.time.date); return new Set(a.material); }, properties: { get: m => m }, getRenderTarget: () => null, setRenderTarget() {} }, scene: {}, parts: { toCompile: scene => scene }, compiled: [], material: [], places: [{ kind: 'building', name: 'Hall', x: 30, z: 30, r: 30 }],
    look: { ...look, update() {}, render() {}, setLapse(f) { a.look.lapse = f; }, setShadowHalf(v) { a.look.half = v; }, setFilm(on) { a.look.film = on; }, setFloods(on) { a.look.floods = on; }, drawTarget: null, quality: 'high' },
    world: { profile, whole: false, tiles: [], paused: false, seen: [], foresee(views = [], how = {}) { this.seen.push({ views, ...how }); }, foreseen: () => true, isLoaded: () => true, viewState: () => ({ ready: true }), prioritize() {}, updateLevels() {}, warmed: 0, async warm() { this.warmed++; await new Promise(r => setTimeout(r, 40)); }, groundAt: (x, z, y) => (open || y === null || y === undefined ? 130 : null), raycast: () => null },
    rooms: { volumes: ['a', 'b', 'c'].map((id, i) => ({ id, building: 'Hall', ring: square, levels: [{ floor: String(i + 1), y: 130 }] })), rooms: [] }, state: { mode, ready: true, complete: true },
    weather: { names: ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'fog', 'snow'], name: weather[0], by: weather[1], ground: 'snow that still lies', ready: true,
      set(name, { by }) { this.name = this.ground = name; this.by = by; }, keep() { const { name, by, ground } = this; return () => Object.assign(this, { name, by, ground }); } },
    trains: { weekday: () => RUNS, timetable: () => ({ west: [18 * 60] }), at: null, film(second, how = {}) { this.at = second; this.clock = how.clock; } }, player: { busy: false, position: new THREE.Vector3(5, 130, 6) }, covered: false, sun: {}, toasts: [], toast(t) { this.toasts.push(t); },
    on(k, f) { (on.get(k) ?? on.set(k, new Set()).get(k)).add(f); }, off(k, f) { on.get(k)?.delete(f); }, emit(k, d) { for (const f of [...on.get(k) ?? []]) f(d); }, invalidate() {}, refreshView() {}, treesNear: () => [],
    focus: () => ({ x: 10, z: 20 }), setTime(d, { preset = false, live = false } = {}) { a.time = { date: d, preset, live }; }, resetTime() { a.setTime(new Date('2026-10-05T19:00:00Z'), { preset: true }); },
    putTime(t) { if (t.live) a.setTime(new Date('2026-12-23T17:00:00Z'), { live: true }); else if (t.preset) a.resetTime(); else a.setTime(t.date); },
    setLens(deg, { near = 0.3 } = {}) { a.lens = deg; camera.near = deg === null ? NEAR[a.state.mode] : near; camera.fov = deg ?? FOV[a.state.mode]; },
    async setMode(to, { at = null } = {}) { if (to === a.state.mode && !at) return; a.view.mode(to); a.state.mode = to; a.controls.enabled = to === 'orbit'; camera.near = NEAR[to]; if (!a.lens) camera.fov = FOV[to]; if (at) a.player.position.copy(at); } };
  a.view = createViewOwner(); a.lens = null; if (live) a.putTime({ live }); else if (date) a.setTime(date); else a.resetTime();
  a.weatherNow = { on: live, follow() { this.on = true; a.weather.by = 'live'; } };
  const set = a.weather.set; a.weather.set = function (name, how) { a.weatherNow.on = how.by === 'live'; set.call(this, name, how); };
  camera.position.set(100, 200, 300); camera.lookAt(a.controls.target);
  a.cinema = createCinema(a);
  a.micro = async () => { for (let i = 0; i < 12; i++) await null; };
  /** What happens next: the first timer that is due, or a frame of the display (one in half a second is enough here). */
  a.step = async () => {
    timers.sort((p, q) => p.at - q.at);
    if (timers.length && timers[0].at <= a.next) { const t = timers.shift(); now = Math.max(now, t.at); t.f(); }
    else { now = a.next; a.next += 500; a.emit('frame', { dt: 0.1, time: now }); if (!a.covered) a.emit('drawn'); }
    await a.micro();
  };
  a.next = 500;
  const r = v => Math.round(v * 1e6) / 1e6;
  a.seen = () => ({ mode: a.state.mode, position: camera.position.toArray().map(r), look: camera.quaternion.toArray().map(r), target: a.controls.target.toArray().map(r), polar: a.controls.maxPolarAngle, enabled: a.controls.enabled,
    lens: a.lens, fov: camera.fov, near: camera.near, time: +a.time.date, preset: a.time.preset, live: a.time.live, weather: [a.weather.name, a.weather.by, a.weather.ground, a.weatherNow.on], train: a.trains.at, covered: a.covered,
    lapse: a.look.lapse, half: a.look.half, film: !!a.look.film, floods: !!a.look.floods, owner: a.view.owner, bars: body.names.has('cinema'), phase: a.cinema.phase, walker: a.player.position.toArray() });
  return a;
}

const users = [{ date: new Date('2026-10-05T14:00:00Z'), weather: ['rain', 'user'] }, { mode: 'walk' }, { mode: 'fly', date: new Date('2027-02-01T14:00:00Z') }, { open: true, weather: ['fog', 'user'] }, { live: true, weather: ['overcast', 'live'] }];
/** Start the film, let `moments` go by (a number, or until it says stop), stop it with `end`, and compare what is left. */
async function stopped(user, programme, moments, end = a => page.get('keydown').forEach(f => f({ code: 'KeyX' }))) {
  const a = campus(user), before = a.seen();
  a.cinema.start({ programme }); await a.micro(); // the switch to orbit mode and the first still are one task
  for (let i = 0; typeof moments === 'number' ? i < moments : !moments(a); i++) { assert.ok(i < 5000, 'never came to that moment'); await a.step(); }
  const phase = a.cinema.phase, at = `${programme}: ${phase}, ${a.cinema.row?.shot.id ?? a.cinema.row?.shot.kind}, after ${now} ms`;
  end(a); await a.micro();
  assert.deepEqual(a.seen(), before, `at once, ${at}`);
  const { warmed } = a.world; for (let i = 0; i < 60; i++) await a.step();
  assert.deepEqual(a.seen(), before, `30 s later, ${at}`);
  assert.ok(a.world.warmed <= warmed + 1, `collision still built after the stop, ${at}`);
  return phase;
}
test('a stop at any moment gives everything back, and nothing that still ran changes it later', async () => {
  const seen = { joining: 0, playing: 0 };
  let k = 0;
  for (const user of users) for (const programme of ['evening', 'front', 'fog', 'winter']) for (let n = ++k; n < 1100; n += 131) seen[await stopped(user, programme, n)]++;
  assert.ok(seen.joining > 8 && seen.playing > 60, JSON.stringify(seen));
});
test('a stop while the film checks a shot that it makes: its answer comes too late and moves nothing', async () => {
  // the view went back to the film's last frame, and its lens stayed, up to 12 s after the user had stopped it
  const ahead = a => { const { rows, row } = a.cinema; return rows[rows.indexOf(row) + 1]?.shot.kind === 'arc'; }; // the shot before it plays on meanwhile
  let draw = 0; for (let n = 1; n < 60 && !draw; n++) { const a = campus({ draw: n }); a.cinema.start({ programme: 'evening' }); await a.micro(); if (a.cinema.rows.some((r, i) => i && r.shot.kind === 'arc')) draw = n; a.cinema.stop(); }
  assert.ok(draw, 'no film of these makes a shot');
  for (let n = 0; n < 12; n++) {
    let left = n;
    await stopped({ ...users[0], draw }, 'evening', a => a.cinema.phase === 'playing' && a.world.warmed > 0 && ahead(a) && left-- === 0);
  }
});
test('a hidden tab, the wheel and a gamepad stop it in the same way', async () => {
  const fire = (type, e) => page.get(type).forEach(f => f(e));
  for (const n of [3, 60]) {
    await stopped(users[0], 'front', n, () => fire('wheel', {}));
    await stopped(users[1], 'front', n, () => { document.hidden = true; fire('visibilitychange'); document.hidden = false; });
    await stopped(users[2], 'front', n, a => { navigator.getGamepads = () => [{ buttons: [{ pressed: true }], axes: [] }]; a.emit('frame', { dt: 0.1, time: now }); delete navigator.getGamepads; });
  }
});
test('a mode key takes the view as it is: the light, the weather, the trains and the lens still come back', async () => {
  const a = campus(users[0]), before = a.seen();
  a.cinema.start({ programme: 'front' }); await a.micro();
  while (a.cinema.row?.weather.at(-1) !== 'rain' || a.cinema.phase !== 'playing') await a.step();
  const film = a.seen(); await a.setMode('fly');
  const { mode, position, target, enabled, fov, near, ...rest } = a.seen(), { mode: _m, position: _p, target: _t, enabled: _e, fov: _f, near: _n, look, ...own } = before;
  assert.deepEqual([mode, enabled, fov, near, position, target], ['fly', false, 60, 0.3, film.position, film.target]);
  delete rest.look; assert.deepEqual(rest, own);
});
test('a phone that is turned while a shot loads keeps the still before it', async () => {
  // the next shot showed as it came in: its tiles one by one, in the light of the shot before
  const a = campus(), still = stand.root.querySelector('.cine-still'); let turned = 0;
  a.cinema.start({ programme: 'evening' }); await a.micro();
  for (let i = 0; i < 400; i++, await a.step()) {
    if (a.cinema.phase !== 'joining' || !a.cinema.joins.length && !a.covered) continue; // before the first shot the user's own view goes on
    const { covered } = a; for (const f of page.get('resize') ?? []) f({});
    assert.deepEqual([a.covered, still.style.opacity], [covered, '1'], `step ${i}`); turned += covered;
  }
  assert.ok(turned >= 3, `${turned} times while nothing was drawn behind it`); // here every tile is in at once, and a join is short
});
test('a weather the user chose while the film ran stays', async () => {
  const a = campus(users[0]);
  a.cinema.start({ programme: 'front' }); await a.micro(); for (let i = 0; i < 90; i++) await a.step();
  a.weather.set('snow', { by: 'user' }); a.cinema.stop();
  assert.deepEqual([a.weather.name, a.weather.by], ['snow', 'user']);
});
test('a tile that came while the film ran is compiled before the next shot shows', async () => {
  // else the first frame of the shot does it in one go, with no input handled, and what comes into view later in the middle of the shot
  const a = campus(), next = async () => { const was = a.cinema.row; while (a.cinema.row === was || a.cinema.phase !== 'playing') await a.step(); };
  a.cinema.start({ programme: 'front' }); await a.micro(); await next();
  const had = a.compiled.length; assert.equal(had, 1, 'the start compiles the campus once');
  await next(); assert.equal(a.compiled.length, had, 'nothing came, so there is nothing to compile');
  let due = Infinity; a.material = [{ currentProgram: { usedTimes: 1, isReady: () => now >= due } }]; a.emit('tile', {});
  while (a.compiled.length === had) { assert.ok(a.cinema.rows.indexOf(a.cinema.row) < 3, 'the next shot did not wait'); await a.step(); }
  assert.equal(a.cinema.phase, 'joining'); due = now + 9000;
  const { row } = a.cinema; for (; now < due; await a.step()) assert.ok(a.cinema.row === row && a.covered, 'it shows before its shaders are there');
  await next(); assert.deepEqual([a.cinema.row, a.compiled.length], [a.cinema.rows[a.cinema.rows.indexOf(row) + 1], had + 1]);
});
test('a shot asks for what it will show before it starts, and for what the next one shows while it runs; the stop ends that', async () => { // `flat`: the height of a made shot is known only once its ground is
  const flat = p => [p[0], p[2]], a = campus(users[1]), playing = async n => { while (!(a.cinema.phase === 'playing' && a.cinema.row !== n)) await a.step(); return a.cinema.row; }; let is = false; a.world.foreseen = () => is;
  const at = a.camera.position.toArray(); a.cinema.start({ programme: 'evening' }); await a.micro(); for (let i = 0; i < 20; i++) await a.step(); assert.equal(a.cinema.phase, 'joining', 'it waits'); assert.ok(now < 8000);
  const lead = a.world.seen.at(-1), [first, second] = a.cinema.rows; assert.equal(a.covered, false, 'and the view of the user goes on'); assert.equal(lead.only, true); assert.deepEqual(lead.views.map(v => v.later), [0, 1, 1, 1, 1, 1, 2]);
  assert.deepEqual([lead.views[0].position, lead.views[6].position, lead.views[6].fov, lead.views[6].around], [at, at, 68, true], 'what the user looks at, and the place they come back to');
  let views = null; const { foresee } = a.world; a.world.foresee = function (v, how) { if (v?.length === 11) views ??= v; foresee.call(this, v, how); };
  is = true; const row = await playing(null); assert.equal(row, first); assert.deepEqual(views.map(v => v.later), [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2]); assert.deepEqual(flat(views[0].position), flat(poseAt(row.shot, 0).position));
  const next = await playing(row); assert.equal(next, second); assert.deepEqual(flat(views[5].position), flat(poseAt(next.shot, 0).position)); assert.deepEqual(flat(a.world.seen.at(-1).views[0].position), flat(views[5].position), 'its turn');
  a.cinema.stop(); assert.deepEqual(a.world.seen.at(-1), { views: [] });
});
test('after a stop the world is asked for what is round the user, not round the last picture of the film', async () => {
  for (const user of [users[0], users[1]]) {
    const a = campus(user), at = a.camera.position.toArray(), mode = a.state.mode; a.cinema.start({ programme: 'front' }); await a.micro(); while (a.cinema.phase !== 'playing') await a.step();
    assert.notDeepEqual(a.camera.position.toArray(), at); let seen = null; a.world.foresee = views => { seen = { views, at: a.camera.position.toArray(), mode: a.state.mode, lens: a.lens }; };
    a.cinema.stop(); assert.deepEqual(seen, { views: undefined, at, mode, lens: null });
  }
});
test('on a slow line the film waits for a view that does not come once, then shows what stands', async () => {
  const a = campus(), waits = []; a.world.foreseen = () => false; a.cinema.start({ programme: 'evening' }); await a.micro();
  for (let row = null, from = now, i = 0; waits.length < 3 && i < 5000; i++, await a.step()) { if (a.cinema.phase === 'joining' && row === a.cinema.row && row) { from = now; row = null; } if (a.cinema.phase === 'playing' && a.cinema.row !== row) { waits.push(now - from); row = a.cinema.row; } }
  assert.ok(waits[0] >= 12000 && waits[0] < 15500 && waits[1] < 4000 && waits[2] < 4000, `${waits}`);
});
test('a shot goes on, slower and slower, while the next one is not ready, and takes up its pace again when it is', async () => {
  const a = campus(), to = async f => { for (let i = 0; i < 2000 && !f(); i++) await a.step(); }; let is = true; a.world.foreseen = () => is; a.cinema.start({ programme: 'evening' }); await a.micro();
  await to(() => a.cinema.phase === 'playing'); is = false; await to(() => a.cinema.joins.length === 2); const { row } = a.cinema, from = now, { seconds } = row.shot;
  await to(() => now > from + seconds * 1000 + 3000); assert.equal(a.cinema.phase, 'playing', 'it would be over by now'); assert.equal(a.covered, false);
  const here = a.camera.position.clone(); for (let i = 0; i < 6; i++) await a.step(); assert.ok(a.camera.position.distanceTo(here) > 0, 'and it still moves');
  is = true; const ready = now; await to(() => a.cinema.phase !== 'playing'); assert.ok(now - ready < 6000, `${now - ready}`);
});
test('the first shot of the next programme is known before the last shot of this one plays', async () => {
  const a = campus({ draw: 3 }); a.cinema.start({ programme: 'fog' }); await a.micro(); const last = a.cinema.rows.length; let rows = 0, row = null, seen = null;
  for (let i = 0; i < 20000 && rows <= last; i++, await a.step()) if (a.cinema.phase === 'playing' && a.cinema.row !== row) { row = a.cinema.row; if (++rows === last) seen = a.world.seen.at(-1).views[5].position; }
  assert.ok(seen); assert.deepEqual([0, 2].map(k => a.world.seen.at(-1).views[0].position[k]), [seen[0], seen[2]]);
});
test('only a shot that played counts as shown: a stop in the middle leaves the rest of the programme new', async () => {
  const a = campus(), played = [];
  a.cinema.start({ programme: 'evening' }); await a.micro();
  while (played.length < 3) { await a.step(); const id = a.cinema.phase === 'playing' && a.cinema.row.shot.id; if (id && id !== played.at(-1)) played.push(id); }
  assert.deepEqual(a.cinema.seen, played);
  page.get('keydown').forEach(f => f({ code: 'KeyX' })); await a.micro();
  for (let i = 0; i < 60; i++) await a.step();
  assert.deepEqual(a.cinema.seen, played);
});
test('what played is remembered on the device, so that the next visit begins with something new', async () => {
  const a = campus(); a.cinema.start({ programme: 'evening' }); await a.micro(); while (a.cinema.seen.length < 4) await a.step(); a.cinema.stop();
  const kept = JSON.parse(store.get('campus-film')); assert.deepEqual(kept.seen, a.cinema.seen); assert.deepEqual(kept.played, ['evening']);
  const b = createCinema(a); assert.deepEqual(b.seen, kept.seen, 'a page opened later');
  for (const bad of ['{', '7', '{"seen":5,"played":[{}]}']) { store.set('campus-film', bad); assert.deepEqual(createCinema(a).seen, [], bad); }
});
test('the floodlights are on in a shot that wants them, and off again after it', async () => {
  const a = campus(), on = new Set(); a.cinema.start({ programme: 'night' }); await a.micro();
  for (const r of a.cinema.rows) r.floods = a.cinema.rows.indexOf(r) % 2 === 1;
  for (let i = 0; i < 1500 && on.size < 2; i++, await a.step()) if (a.cinema.phase === 'playing') { assert.equal(!!a.look.floods, a.cinema.row.floods); on.add(a.cinema.row.floods); }
  assert.equal(on.size, 2); a.cinema.stop(); assert.equal(a.look.floods, false);
});
test('a phone plays the same film: the whole campus, its weather and its trains, each view asked for before it shows', async () => {
  const a = campus({ profile: 'lite' }); a.cinema.start({ programme: 'front' }); await a.micro(); const seen = new Set(); let train = false;
  for (let i = 0; i < 3000; i++, await a.step()) if (a.cinema.phase === 'playing') { seen.add(a.weather.name); train ||= a.trains.at !== null; }
  assert.ok(seen.has('rain') && train, [...seen].join()); assert.equal(a.world.seen.at(-1).only, true);
  a.cinema.stop(); assert.equal(a.trains.at, null);
});

test('the train of a shot goes with the shot, also where the shot goes slower because the next one is not ready', async () => {
  const a = campus(); a.world.foreseen = () => a.cinema.phase !== 'playing'; a.cinema.start({ programme: 'front' }); await a.micro();
  for (let i = 0; i < 3000 && !(a.cinema.phase === 'playing' && a.trains.clock); i++) await a.step();
  const { clock } = a.trains, { shot } = a.cinema.row, from = now; assert.ok(clock, 'a shot with a train plays');
  while (a.cinema.phase === 'playing' && a.cinema.row.shot === shot) { assert.ok(clock(now) <= shot.seconds + 1e-6, `${clock(now)} of ${shot.seconds} s`); await a.step(); }
  assert.ok(now - from > 1000 * shot.seconds * 1.1, `it went slower: ${now - from} ms`); a.cinema.stop();
});
test('a shot that is made while the film runs and is not ready in time still plays: the film waits for it, not for the next one', async () => {
  let made = 0;
  for (let draw = 1; draw < 12 && !made; draw++) {
    const a = campus({ draw }); a.world.foreseen = () => a.cinema.phase !== 'playing'; a.cinema.start({ programme: 'evening' }); await a.micro();
    const { rows } = a.cinema, n = rows.findIndex((r, i) => i && r.shot.kind !== 'keys'); if (n < 0) { a.cinema.stop(); continue; }
    for (let i = 0; i < 6000 && rows.indexOf(a.cinema.row) < n && a.cinema.rows[0] === rows[0]; i++) await a.step();
    assert.equal(rows.indexOf(a.cinema.row), n, `${rows[n].shot.kind} ${rows[n].shot.caption}: ${a.cinema.skips}`); made++; a.cinema.stop();
  }
  assert.ok(made, 'no film of these makes a shot');
});
test('a film whose flying character never comes goes on without its shot', async t => {
  await import('../viewer/flier.js'); const a = campus(), { fetch } = globalThis; t.after(() => { globalThis.fetch = fetch; }); let asked = 0;
  globalThis.fetch = () => { asked++; return new Promise(() => {}); }; a.scene.add = () => {}; a.walker = 'hawk'; a.emit('glide', { on: true });
  a.cinema.start({ programme: 'evening' }); for (const until = Date.now() + 10000; !asked && Date.now() < until;) await new Promise(setImmediate); // flier.js comes in real time, and the film's clock stands until it has
  for (let i = 0; i < 2000 && a.cinema.phase !== 'playing'; i++) { await new Promise(setImmediate); await a.step(); }
  assert.equal(a.cinema.phase, 'playing'); assert.ok(asked > 0, 'it was asked for'); assert.ok(!a.cinema.row.shot.fly); assert.ok(now < 40000, `${now} ms`); a.cinema.stop();
});

test('a film that was stopped while the shots of the town still came does not give them to the next one', async () => {
  const a = campus(), { BLOOMFIELD } = await import('../viewer/film-bloomfield.js');
  a.away = 'bloomfield'; a.cinema.start(); a.cinema.stop(); a.away = null; a.cinema.start({ programme: 'evening' });
  const programmes = new Set(), names = () => a.cinema.rows.map(r => r.shot.id ?? r.shot.kind).join(); // the second one is planned long after the late answer
  for (let i = 0; i < 9000 && programmes.size < 2; i++) { if (i < 20) await new Promise(setImmediate); await a.step(); if (a.cinema.phase === 'playing') programmes.add(names()); }
  assert.equal(programmes.size, 2); for (const p of programmes) assert.ok(!p.split(',').some(id => id in BLOOMFIELD.shots), p);
  a.cinema.stop();
});

test('in Bloomfield the film starts from the menu or a link and plays the town', async () => {
  const a = campus(); a.away = 'bloomfield'; const before = a.seen(), { BLOOMFIELD } = await import('../viewer/film-bloomfield.js');
  for (const from of [undefined, { programme: 'evening' }]) {
    a.cinema.start(from); for (let i = 0; i < 400 && a.cinema.phase !== 'playing'; i++) { await new Promise(setImmediate); await a.step(); }
    assert.equal(a.cinema.phase, 'playing');
    assert.ok(a.cinema.rows.length > 5 && a.cinema.rows.every(r => !r.shot.id || r.shot.id in BLOOMFIELD.shots), 'its shots are those of the town');
    a.cinema.stop(); assert.deepEqual(a.seen(), before);
  }
  const other = campus(); other.away = 'elsewhere'; other.cinema.start({ programme: 'evening' }); await other.micro(); assert.equal(other.cinema.phase, 'off', 'a place without shots of its own has no film');
});
