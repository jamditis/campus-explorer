// The film of a trip (viewer/ride-film.js) with the real shots and trains, without a browser: at which cut it gives way to the place.
import test from 'node:test';
import './world-rig.mjs';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SCENES, ARRIVAL } from '../viewer/ride-scenes.js';
import { parseTracks, planDay } from '../viewer/trains-math.js';

const made = {};
function node() {
  const classes = new Set(), on = {};
  return { classes, on, hidden: false, style: {}, offsetWidth: 0, classList: { add: c => classes.add(c), remove: c => classes.delete(c) }, append() {}, setAttribute() {}, addEventListener(name, f) { on[name] = f; }, getContext: () => ({ drawImage() {} }) };
}
globalThis.document = { body: node(), createElement: () => node(), addEventListener() {} };
globalThis.matchMedia = () => ({ matches: false }); globalThis.requestAnimationFrame = f => setTimeout(f, 1);
const { createRideFilm } = await import('../viewer/ride-film.js');
const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url))), tracks = parseTracks(read('tracks')), plan = planDay(read('service').timetables[0], tracks);
const [first, second] = SCENES.msu.map(s => s.seconds * 1000);

/** A film of the campus station's scenes, on a clock that `run(ms)` moves. `seen`: the shots that began, and whether it is over. */
function trip(t) {
  let clock = 0, settle, fail, last = null;
  t.mock.timers.enable({ apis: ['setTimeout'] }); t.mock.method(performance, 'now', () => clock);
  const heard = {}, seen = { cuts: 0, went: null };
  const make = document.createElement; document.createElement = tag => { const e = make(tag); (made[tag] ??= []).push(e); return e; }; t.after(() => { document.createElement = make; });
  for (const k of Object.keys(made)) delete made[k];
  const app = {
    state: { mode: 'orbit' }, covered: false, controls: { enabled: true, maxPolarAngle: 1, target: { set() {} } }, camera: { aspect: 1.6, position: { set() {} }, lookAt() {} },
    renderer: { domElement: { width: 1280, height: 800 } }, look: { update() {}, render() {}, setFilm() {}, invalidateShadows() {} }, world: { prioritize() {}, isLoaded: () => true, groundFor: () => () => true },
    // a shot's clock starts again with its first picture: the same second is the same shot
    trains: { tracks, plan, warm: async () => {}, film: second => { if (second !== null && second !== last) seen.cuts++; last = second; } }, view: { define() {}, take() {}, release() {} },
    on: (name, f) => { (heard[name] ??= new Set()).add(f); }, off: (name, f) => heard[name]?.delete(f), emit() {}, say() {}, setLens() {}, refreshView() {}, setMode: async () => {},
    invalidate: () => queueMicrotask(() => heard.drawn?.forEach(f => f())),
  };
  const film = createRideFilm(app), ready = new Promise((r, x) => { settle = r; fail = x; });
  const rest = async () => { for (let i = 0; i < 5; i++) await new Promise(r => setImmediate(r)); };
  const run = async ms => { for (let left = ms; left > 0; left -= 100) { clock += 100; t.mock.timers.tick(100); await rest(); } };
  const [, veil] = made.div, [back, skip] = made.button;
  const start = () => film.play({ shots: SCENES.msu, more: [], ready, name: 'Bloomfield' }).then(went => { seen.went = went; });
  return { app, seen, film, run, start, ready: async () => { settle(); await rest(); }, fail: async () => { fail(new Error('no')); await rest(); }, veil, back, skip };
}

test('a place that is ready at once gets one whole shot', async t => {
  const c = trip(t); await c.ready(); c.start(); await c.run(first - 500);
  assert.deepEqual(c.seen, { cuts: 1, went: null }, 'the first shot still plays'); assert.equal(c.skip.hidden, false, '"Skip" is there');
  await c.run(1000); assert.deepEqual(c.seen, { cuts: 1, went: true });
});

test('a place that is ready in the middle of the second shot is shown at its end', async t => {
  const c = trip(t); c.start(); await c.run(first + 2000); assert.equal(c.skip.hidden, false); assert.equal(c.back.hidden, true);
  await c.ready(); await c.run(second - 3000); assert.deepEqual(c.seen, { cuts: 2, went: null });
  await c.run(2000); assert.deepEqual(c.seen, { cuts: 2, went: true });
});

test('past the last shot the picture blurs and stands, with "Go back", until the place is ready', async t => {
  const c = trip(t); c.start(); await c.run(first + second + 1000);
  assert.ok(c.veil.classes.has('on') && !c.app.covered, 'the blur comes over a picture that is still drawn'); assert.equal(c.back.hidden, false); assert.equal(c.skip.hidden, true);
  c.veil.on.transitionend(); await c.run(1000); assert.ok(c.app.covered, 'nothing is drawn under it'); assert.equal(c.back.hidden, false); assert.deepEqual(c.seen, { cuts: 2, went: null });
  await c.ready(); assert.deepEqual(c.seen, { cuts: 2, went: true });
});

test('a load that fails ends the film in the middle of a shot', async t => {
  const c = trip(t); c.start(); await c.run(2000); await c.fail(); await c.run(100); assert.deepEqual(c.seen, { cuts: 1, went: true });
});

test('the first shot waits for the shaders of the train, and no longer', async t => {
  const c = trip(t); let built; const shaders = new Promise(r => { built = r; }); c.app.trains.warm = () => shaders;
  c.start(); await c.run(1000); assert.equal(c.seen.cuts, 0); built(); await c.run(200); assert.equal(c.seen.cuts, 1);
});

test('Skip during the first shot also skips the arrival after the load', async t => {
  const c = trip(t); c.start(); await c.run(1200);
  assert.equal(c.skip.hidden, false); c.skip.on.click(); await c.run(100);
  assert.equal(c.back.hidden, false); assert.equal(c.seen.went, null);
  await c.ready(); await c.run(100);
  c.app.trains.weekday = () => plan;
  await c.film.arrive(ARRIVAL.heights, 'Montclair');
  assert.deepEqual(c.seen, { cuts: 1, went: true });
  const end = c.film.end(); await c.run(1000); await end;
  assert.ok(!c.app.covered && !document.body.classes.has('riding'));
});

test('Skip during the approach goes straight to the platform', async t => {
  const c = trip(t); await c.ready(); c.start(); await c.run(first + 1500);
  c.app.trains.weekday = () => plan;
  const finish = c.film.arrive(ARRIVAL.heights, 'Montclair');
  await c.run(1200); assert.equal(c.seen.cuts, 2); assert.equal(c.skip.hidden, false);
  c.skip.on.click(); await c.run(100); await finish; assert.ok(c.app.covered);
  const end = c.film.end(); await c.run(1000); await end;
  assert.equal(c.app.covered, false);
});

test('the station waits for the platform, and Skip works before it comes', async t => {
  const c = trip(t); c.app.world.isLoaded = () => false;
  await c.ready(); c.start(); await c.run(1200);
  assert.equal(c.skip.hidden, false); c.skip.on.click(); await c.run(100);
  assert.deepEqual(c.seen, { cuts: 0, went: true });
});

test('without train data a visitor can go back or wait for the destination', async t => {
  const c = trip(t); c.app.trains = null; c.app.trainsLost = true;
  c.start(); await c.run(1000); assert.equal(c.back.hidden, false);
  c.back.on.click(); await c.run(100);
  assert.deepEqual(c.seen, { cuts: 0, went: false });
  await c.ready(); c.start(); await c.run(100);
  assert.deepEqual(c.seen, { cuts: 0, went: true });
});

test('a stalled platform cannot keep a visitor from a loaded destination', async t => {
  const c = trip(t); c.app.world.isLoaded = () => false;
  await c.ready(); c.start(); await c.run(16000);
  assert.deepEqual(c.seen, { cuts: 0, went: true });
});

test('orbit controls work after a trip that started on foot', async t => {
  const c = trip(t); c.app.controls.enabled = false; c.app.state.mode = 'walk';
  c.app.setMode = async mode => { c.app.state.mode = mode; };
  await c.ready(); c.start(); await c.run(first + 1500);
  assert.equal(c.app.state.mode, 'orbit'); assert.equal(c.app.controls.enabled, true);
});
