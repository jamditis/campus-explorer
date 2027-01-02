// The film of a trip (viewer/ride-film.js) without a browser and with a train that only says what it was told: when it gives way to the place, and how.
import test from 'node:test';
import assert from 'node:assert/strict';
import './world-rig.mjs'; // where 'three' is

const made = {}, told = []; let can = true, late;
const host = { createRide: () => ({ ready: can === null ? new Promise(r => { late = r; }) : Promise.resolve(can), play({ leave }) { told.push(leave ? 'play' : 'play outside'); }, brake() { told.push('brake'); }, async arrive() { told.push('arrive'); }, async stats() { return { over50: 0 }; }, keep() { told.push('keep'); } }) };
function node() {
  const classes = new Set(), on = {};
  return { classes, on, hidden: false, style: {}, classList: { add: (...c) => c.forEach(k => classes.add(k)), remove: (...c) => c.forEach(k => classes.delete(k)) }, append() {}, setAttribute() {}, addEventListener(name, f) { on[name] = f; }, getContext: () => ({ drawImage() {} }) };
}
globalThis.document = { body: node(), createElement: tag => { const e = node(); (made[tag] ??= []).push(e); return e; }, addEventListener() {} };
globalThis.matchMedia = () => ({ matches: false }); globalThis.fetch = async () => new Response('{"facts":[]}');
const { createRideFilm } = await import('../viewer/ride-film.js');

/** A film on a clock that `run(ms)` moves. */
function trip(t, { plays = true, covered = false, rails = false } = {}) {
  let clock = 1000, settle, fail; const heard = {}, seen = { went: null }; can = plays; told.length = 0; for (const k in made) delete made[k];
  t.mock.timers.enable({ apis: ['setTimeout'] }); t.mock.method(performance, 'now', () => clock);
  const app = {
    covered, state: { mode: 'walk' }, camera: {}, controls: { enabled: true, target: {} }, renderer: { domElement: { width: 1280, height: 800 } }, look: { update() {}, render() {} }, view: { define() {}, take() {}, release() {} },
    on: (name, f) => { (heard[name] ??= new Set()).add(f); }, off: (name, f) => heard[name]?.delete(f), emit() {}, say() {}, setMode: async mode => { app.state.mode = mode; }, invalidate: () => queueMicrotask(() => heard.drawn?.forEach(f => f())),
  };
  app.player = { position: { x: 3, y: 0, z: 0 }, yaw: 0, faceToward(x, z) { this.yaw = Math.atan2(-(x - this.position.x), -(z - this.position.z)); } }; app.trains = { tracks: { routes: rails ? { a: { points: [0, 0, -500, 0, 0, 500] } } : {} } }; globalThis.requestAnimationFrame = f => setTimeout(f, 16);
  const film = createRideFilm(app, host), ready = new Promise((r, x) => { settle = r; fail = x; }), rest = async () => { for (let i = 0; i < 5; i++) await new Promise(r => setImmediate(r)); };
  const run = async ms => { await rest(); for (let left = ms; left > 0; left -= 50) { clock += 50; t.mock.timers.tick(50); await rest(); } }, [back, skip] = made.button, still = made.canvas[0];
  const start = () => { film.ahead('Bloomfield'); film.play({ ready, name: 'Bloomfield' }).then(went => { seen.went = went; }); };
  return { app, film, seen, run, start, back, skip, still, ready: async () => { settle(); await rest(); }, fail: async () => { fail(new Error('no')); await rest(); } };
}

test('a place that is ready at once gets the shortest ride, and the doors open on it', async t => {
  const c = trip(t); await c.ready(); c.start(); await c.run(4000); assert.equal(c.seen.went, null, 'the train still runs'); assert.equal(c.skip.hidden, false, '"Skip" is there'); assert.ok(c.app.covered, 'the page draws nothing under it');
  await c.run(1000); assert.equal(c.seen.went, true); c.film.hold(); assert.ok(c.app.covered, 'the train hides the change of the place'); assert.ok(!c.still.classes.has('on'));
  c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'brake', 'arrive', 'keep']); assert.ok(!c.app.covered && !document.body.classes.has('riding')); assert.equal(c.app.ownTrain, null);
});

test('the train runs on until the place is ready; "Go back" shows after some seconds and ends the trip without opening a door', async t => {
  const c = trip(t); c.start(); await c.run(6000); assert.equal(c.back.hidden, true); await c.run(3000); assert.equal(c.back.hidden, false); assert.equal(c.skip.hidden, false); await c.run(60000); assert.equal(c.seen.went, null);
  c.back.on.click(); await c.run(100); assert.equal(c.seen.went, false); c.film.hold(); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'keep']);
});

test('"Skip" ends the ride at once when the place is ready', async t => {
  const c = trip(t); await c.ready(); c.start(); await c.run(1000); c.skip.on.click(); await c.run(50); assert.equal(c.seen.went, true); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'keep']);
});

test('a load that fails ends the ride at once', async t => {
  const c = trip(t); c.start(); await c.run(2000); await c.fail(); await c.run(100); assert.equal(c.seen.went, true); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'keep']);
});

test('where the train cannot play the last picture of the view stays until the place is ready', async t => {
  const c = trip(t, { plays: false }); c.start(); await c.run(1000); assert.ok(c.still.classes.has('on') && c.app.covered); assert.equal(c.back.hidden, false); assert.equal(c.seen.went, null);
  await c.ready(); await c.run(50); assert.equal(c.seen.went, true); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['keep']); assert.ok(!c.app.covered && !c.still.classes.has('on'));
});

test('under the loading cover of the page no second train plays', async t => {
  const c = trip(t, { covered: true }); c.start(); await c.run(5000); assert.equal(c.seen.went, null); await c.ready(); await c.run(50); assert.equal(c.seen.went, true); c.film.hold(); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, []); assert.ok(c.app.covered);
});

test('a train that does not get ready holds no trip up', async t => {
  const c = trip(t, { plays: null }); await c.ready(); c.start(); await c.run(2500); assert.equal(c.seen.went, null); await c.run(1000); assert.equal(c.seen.went, true); c.film.hold(); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['keep']); assert.ok(!c.app.covered);
});

test('a train that gets ready late comes over the picture, and its doors open', async t => {
  const c = trip(t, { plays: null }); c.start(); await c.run(6000); assert.ok(c.still.classes.has('on') && c.app.covered); assert.deepEqual(told, []);
  late(true); await c.run(1000); assert.deepEqual(told, ['play']); assert.ok(!c.still.classes.has('on') && c.app.covered, 'the old view is not behind the doors'); await c.ready(); await c.run(1000); assert.equal(c.seen.went, null, 'the shortest ride'); await c.run(5000); assert.equal(c.seen.went, true);
  c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'brake', 'arrive', 'keep']); assert.ok(!c.app.covered);
});

test('"Skip" shows from the first second, and a press before the place is ready counts when it is', async t => {
  const c = trip(t); c.start(); await c.run(100); assert.equal(c.skip.hidden, false); c.skip.on.click(); await c.run(3000); assert.equal(c.seen.went, null); await c.ready(); await c.run(50); assert.equal(c.seen.went, true);
  c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play', 'keep'], 'no doors'); assert.equal(c.skip.hidden, true);
});

test('beside a track the visitor looks square to the rails at the doors, and then along the platform again', async t => {
  const c = trip(t, { rails: true }), east = -Math.PI / 2, { player } = c.app; await c.ready(); c.start(); await c.run(1000); assert.ok(Math.abs(player.yaw - east) < 1e-3, 'away from the track, when the doors close'); await c.run(5000); assert.equal(c.seen.went, true);
  player.yaw = 0.2; c.app.state.mode = 'walk'; let at = null; told.push = x => { if (x === 'arrive') at = player.yaw; return Array.prototype.push.call(told, x); }; t.after(() => { delete told.push; });
  const over = c.film.end(); await c.run(2500); await over; assert.ok(Math.abs(at - east) < 1e-3, 'and when they open'); await c.run(1500); assert.ok(Math.abs(player.yaw - 0.2) < 1e-3);
});

test('a trip from a view in the air to one in the air closes and opens no doors', async t => {
  const c = trip(t); c.app.state.mode = 'fly'; await c.ready(); c.start(); await c.run(6000); assert.equal(c.seen.went, true); assert.equal(c.app.state.mode, 'orbit');
  const over = c.film.end(); await c.run(2500); await over; assert.deepEqual(told, ['play outside', 'keep']); assert.ok(!c.app.covered);
});

test('a train that comes after the pictures gives way to them again when the place still loads', async t => {
  const c = trip(t, { plays: null }), box = made.div.find(e => e.className === 'ride-story'); c.start(); await c.run(28000); assert.ok(box.classes.has('on')); late(true); await c.run(1000); assert.ok(!box.classes.has('on')); await c.run(25000); assert.ok(box.classes.has('on'));
  c.back.on.click(); await c.run(100); c.app.state.mode = 'walk'; const over = c.film.end(); await c.run(2500); await over;
});

test('a train rests after its ride and comes again at once, but not in the light of the other half of the day', async () => {
  globalThis.addEventListener ??= () => {}; globalThis.removeEventListener ??= () => {}; const sent = [], canvas = () => ({ classList: { add() {}, remove() {} }, setAttribute() {}, append() {}, remove() {}, transferControlToOffscreen: () => ({}) }), before = { ...globalThis }, old = document.createElement; let built = 0;
  Object.assign(globalThis, { innerWidth: 400, innerHeight: 800, devicePixelRatio: 2, Worker: class { constructor() { built++; setTimeout(() => this.onmessage({ data: { type: 'ready' } })); } postMessage({ type }) { sent.push(type); } } }); document.createElement = canvas; document.documentElement ??= { dataset: {} };
  try {
    const { createRide } = await import('../viewer/ride-host.js'), box = { append() {} }, app = { sun: { elevation: 0.5 } }, one = createRide(app, { box }); assert.ok(await one.ready); one.play(); one.keep(); assert.deepEqual(sent.slice(-2), ['play', 'rest']);
    const two = createRide(app, { box }); assert.equal(two, one); assert.equal(built, 1); two.play(); assert.equal(sent.at(-1), 'play'); two.keep();
    app.sun.elevation = -0.5; const three = createRide(app, { box }); assert.notEqual(three, one); assert.equal(built, 2); assert.ok(sent.includes('end')); three.keep(); assert.equal(sent.at(-1), 'end', 'a train that is not built yet goes');
  } finally { document.createElement = old; for (const k of ['innerWidth', 'innerHeight', 'devicePixelRatio', 'Worker']) globalThis[k] = before[k]; }
});
