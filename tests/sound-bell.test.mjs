// The bell of Cole Hall strikes the hour while the campus goes by the clock, and a train is heard in the parts of its stop (viewer/sound-life.js, sound-math.js `strokes`).
import test from 'node:test';
import assert from 'node:assert/strict';
import { BELL, strokes } from '../viewer/sound-math.js';
import { createSoundLife } from '../viewer/sound-life.js';

const at = iso => Date.parse(iso);

test('strokes: one for each hour in Montclair, once, just after the full hour', () => {
  assert.equal(strokes(at('2026-12-27T19:59:59.900Z'), at('2026-12-27T20:00:00.100Z')), 3); // 3 PM, winter time
  assert.equal(strokes(at('2026-07-10T18:59:59.900Z'), at('2026-07-10T19:00:00.100Z')), 3); // 3 PM, summer time
  assert.equal(strokes(at('2026-12-27T16:59:59Z'), at('2026-12-27T17:00:01Z')), 12); // noon
  assert.equal(strokes(at('2026-12-28T04:59:59Z'), at('2026-12-28T05:00:01Z')), 12); // midnight
  assert.equal(strokes(at('2026-12-27T20:00:01Z'), at('2026-12-27T20:00:02Z')), 0, 'the hour has struck');
  assert.equal(strokes(at('2026-12-27T19:40:00Z'), at('2026-12-27T20:20:00Z')), 0, 'a page that was asleep does not strike late');
});

/** sound-life.js with an audio context that only takes notes. */
function stage(t, now, { live = true, clip = async () => ({ buf: 'bell', takes: [[0.15, 5.5]] }) } = {}) {
  t.mock.timers.enable({ apis: ['setInterval', 'Date'], now });
  const starts = [], made = [], param = () => ({ value: 0, setTargetAtTime(v) { this.value = v; } });
  const node = kind => { const n = { kind, gain: param(), frequency: param(), playbackRate: param(), positionX: param(), positionY: param(), positionZ: param(), connect: o => o, disconnect() {}, start: (...a) => starts.push(a), stop() {} }; made.push(n); return n; };
  const ctx = { currentTime: 0, listener: { setPosition() {}, setOrientation() {} }, createGain: () => node('gain'), createPanner: () => node('panner'), createBiquadFilter: () => node('filter'), createBufferSource: () => node('source') };
  class Vector3 { set() { return this; } clone() { return this; } applyQuaternion() { return this; } }
  const camera = { position: { x: 0, y: 140, z: 0 }, quaternion: {}, getWorldDirection() {} };
  const app = { THREE: { Vector3 }, camera, world: { profile: 'full' }, time: { live, date: new Date(now) }, sound: {}, trains: { now: [] }, treesNear: () => [], on() {} };
  const bus = { ctx, playing: true, height: 2, outside: {}, clip };
  const life = createSoundLife(app, bus);
  return { app, bus, life, starts, made, go: async ms => { for (let i = 0; i < ms; i += 250) { t.mock.timers.tick(250); await new Promise(r => setImmediate(r)); } } };
}
const rung = s => s.life.heard.filter(h => h.name === 'bell');

test('at three it strikes three times, evenly, from its place on the hall', async t => {
  const s = stage(t, at('2026-12-27T19:59:58Z')); await s.go(4000);
  assert.deepEqual(rung(s).map(h => h.strokes), [3]);
  const bells = s.starts.filter(([, from]) => from === 0.15).map(([when]) => when); assert.equal(bells.length, 3);
  assert.ok(Math.abs(bells[1] - bells[0] - BELL.every) < 1e-9 && Math.abs(bells[2] - bells[1] - BELL.every) < 1e-9);
  assert.ok(s.made.some(n => n.kind === 'panner' && n.positionX.value === BELL.at[0] && n.positionZ.value === BELL.at[2]));
});
test('it does not strike for a time the visitor chose, in another place, or with the sound off', async t => {
  for (const off of [s => { s.app.time.live = false; }, s => { s.app.away = true; }, s => { s.bus.playing = false; }]) {
    const s = stage(t, at('2026-12-27T19:59:58Z')); off(s); await s.go(4000); assert.deepEqual(rung(s), []); t.mock.timers.reset();
  }
});
test('a recording that comes too late does not strike: the hour is past, or the visitor chose a time or left', async t => {
  for (const [wait, off, rings] of [[1000, () => {}, [3]], [60000, () => {}, []], [1000, s => { s.app.time.live = false; }, []], [1000, s => { s.app.away = 'bloomfield'; }, []]]) {
    let send; const s = stage(t, at('2026-12-27T19:59:58Z'), { clip: () => new Promise(f => { send = () => f({ buf: 'bell', takes: [[0.15, 5.5]] }); }) });
    await s.go(2500); off(s); await s.go(wait); send(); await s.go(500);
    assert.deepEqual(rung(s).map(h => h.strokes), rings, `after ${wait} ms`); t.mock.timers.reset();
  }
});
/** A train that runs to a stop, stands there and leaves again, 250 ms at a time; what was heard, and how the loops went. */
async function ride(t, train, { stop = 'bloomfield', end = 1200, late = false, fails = 0 } = {}) {
  const loops = [], held = [], got = name => ({ buf: name, takes: [[0.15, 1], [1.3, 1], [2.45, 1]] });
  const s = stage(t, at('2026-12-27T19:30:00Z'), { clip: name => late ? new Promise(f => held.push(() => f(got(name)))) : Promise.resolve(got(name)) });
  s.bus.loop = async name => { loops.push(name); if (name === 'engine' && fails-- > 0) throw new Error('no line'); return { gain: { gain: { setTargetAtTime() {} } }, rate() {}, stop() {} }; };
  Object.assign(s.app.camera.position, { x: 20, y: 45, z: 0 });
  const now = { train, route: 'in', s: 0, speed: 16, at: null, run: { stops: stop ? [{ name: stop, s: 600 }] : [] } };
  s.app.trains = { now: [now], tracks: { routes: { in: { d: [0, end], points: [0, 43, 600, 0, 43, 600 - end], away: -1 } } } };
  const go = async () => { s.bus.ctx.currentTime += 0.25; await s.go(250); };
  while (now.s < end - 100) {
    now.speed = stop && now.s < 600 ? Math.min(16, Math.sqrt(1.4 * (600 - now.s)) + 0.2) : 16; now.s += now.speed * 0.25; await go();
    if (stop && !now.stood && now.s >= 600) { Object.assign(now, { s: 600, speed: 0, at: stop, stood: true }); for (let i = 0; i < 8; i++) await go(); Object.assign(now, { at: null, speed: 0.1, s: 600.1 }); await go(); }
  }
  for (const send of held) send(); await go();
  const heard = s.life.heard.map(h => h.name).filter(n => n.startsWith('train')), bells = s.made.filter(n => n.loop).length; t.mock.timers.reset(); return { heard, loops, bells };
}
test('a train that stops is heard with its horn, bell and brakes, one that passes only with its wheels and its engine', async t => {
  assert.deepEqual(await ride(t, 6214), { heard: ['trainhorn', 'trainbrake', 'trainbrake', 'trainbrake'], loops: ['train', 'engine', 'train'], bells: 1 }); // squeal, air, air as it leaves
  assert.deepEqual((await ride(t, 6216)).heard, ['trainbrake', 'trainbrake', 'trainbrake'], 'not every train blows');
  assert.ok(!(await ride(t, 6214, { stop: 'heights' })).heard.includes('trainhorn'), 'nor any at Montclair Heights');
  assert.deepEqual(await ride(t, 6214, { stop: null }), { heard: [], loops: ['train', 'engine'], bells: 0 });
});
test('a loop that did not load is asked for again at the next part of the stop, not four times a second', async t => {
  t.mock.method(console, 'warn', () => {});
  assert.equal((await ride(t, 6214, { fails: 1 })).loops.filter(n => n === 'engine').length, 2);
});
test('a sound that comes when its moment is over is not played', async t => {
  assert.deepEqual((await ride(t, 6214, { late: true })).heard, []);
});
