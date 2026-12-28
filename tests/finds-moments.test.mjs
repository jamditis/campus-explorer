import test from 'node:test';
import assert from 'node:assert/strict';

globalThis.matchMedia = () => ({ matches: true }); // reduced motion: the hawk's shape stays out, its call does not
const { createMoments } = await import('../viewer/finds-moments.js');

/** The ambient sound as far as the moments use it: which recordings are asked for, what plays and what has stopped. */
function stage(elevation = -10, { late = null, fails = 0 } = {}) {
  const param = () => ({ value: 0, setTargetAtTime(v) { this.value = v; } }), played = [], loops = [], ctx = { currentTime: 0, asked: 0, buses: 0 };
  const node = more => ({ context: ctx, connect: n => n, disconnect() {}, ...more });
  Object.assign(ctx, { createGain: () => (ctx.buses++, node({ gain: param() })), createBiquadFilter: () => node({ frequency: param() }), createBufferSource() { const s = node({ start() { played.push(s); }, stop() { s.stopped = true; } }); return s; } });
  const sound = {
    state: 'playing', context: ctx, output: node(), async clip(name) { await late; return { buf: name, takes: [[0, 5]] }; },
    async loop(name) { ctx.asked++; if (fails-- > 0) throw new Error('not there'); const run = { name, gain: node({ gain: param() }), stop() { run.stopped = true; } }; loops.push(run); return run; },
  };
  const app = { THREE: {}, sound, sun: { elevation }, world: { profile: 'full' }, look: { setFloods(on) { app.floods = on; } }, invalidate() {}, on: () => () => {} };
  return { app, ctx, sound, played, loops, moments: createMoments(app) };
}
const soon = () => new Promise(r => setImmediate(r)), at = moment => ({ id: moment, moment, x: 0, z: 0, r: 20 });

test('each moment plays its own recording, and none before the sound is on', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout', 'Date'], now: Date.parse('2026-12-27T17:00:00Z') }); // noon in Montclair
  for (const moment of ['hawk']) {
    const s = stage(), stop = s.moments.start(at(moment)); await soon(); assert.deepEqual(s.played.map(p => p.buffer), [moment]); stop();
    const off = stage(); off.sound.state = 'off'; const end = off.moments.start(at(moment)); await soon(); assert.deepEqual(off.played, [], `${moment} with the sound off`); end();
  }
  const s = stage(), stop = s.moments.start(at('rink')); await soon(); t.mock.timers.tick(250); assert.equal(s.loops[0].name, 'rink'); assert.ok(s.loops[0].gain.gain.value > 0); assert.equal(s.loops.length, 1);
  stop(); t.mock.timers.tick(3000); assert.ok(s.loops[0].stopped, 'it stops when the walker has left');
});
test('the crowd is heard at the field by night, not by day, and the floodlights are on while the visit lasts', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout'] });
  for (const [elevation, heard] of [[-10, true], [30, false]]) {
    const s = stage(elevation), stop = s.moments.start(at('field-night')); await soon(); t.mock.timers.tick(250); await soon(); t.mock.timers.tick(250);
    assert.equal((s.loops[0]?.gain.gain.value ?? 0) > 0.1, heard); assert.equal(s.app.floods, true); stop(); assert.equal(s.app.floods, false);
  }
});
test('a loop that comes when the walker has left does not run on', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout'] });
  const s = stage(), stop = s.moments.start(at('rink')); stop(); await soon(); assert.ok(s.loops[0].stopped);
});
test('by day an instrument and singers practise at Chapin Hall, one after the other with a pause', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout', 'Date'], now: Date.parse('2026-12-27T17:00:00Z') }); let now = 0; t.mock.method(performance, 'now', () => now);
  const s = stage(), stop = s.moments.start(at('practice')), step = async ms => { now += ms; t.mock.timers.tick(250); await soon(); }; await soon();
  assert.equal(s.played.length, 1); await step(20000); assert.equal(s.played.length, 1, 'one at a time');
  s.played[0].onended(); await step(4000); assert.equal(s.played.length, 1, 'a pause'); await step(7000); assert.equal(s.played.length, 2);
  assert.deepEqual(s.played.map(p => p.buffer).sort(), ['practice', 'singers']); stop();
});
test('nobody practises at night', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout', 'Date'], now: Date.parse('2026-12-28T04:00:00Z') });
  const s = stage(), stop = s.moments.start(at('practice')); await soon(); assert.deepEqual(s.played, []); stop();
});
test('a call whose recording comes when the walker has left is not heard', async () => {
  for (const moment of ['hawk']) {
    let there; const s = stage(-10, { late: new Promise(r => { there = r; }) }), stop = s.moments.start(at(moment)); stop(); there(); await soon(); assert.deepEqual(s.played, [], moment);
  }
});
test('a loop that does not load is asked for again after a minute, through the same nodes', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout'] }); let now = 0; t.mock.method(performance, 'now', () => now); t.mock.method(console, 'warn', () => {});
  const s = stage(-10, { fails: 1 }), stop = s.moments.start(at('rink')), wait = async seconds => { for (let i = 0; i < seconds * 4; i++) { now += 250; t.mock.timers.tick(250); await soon(); } };
  await wait(10); assert.deepEqual([s.ctx.asked, s.ctx.buses], [1, 1]); await wait(60); assert.deepEqual([s.ctx.asked, s.ctx.buses], [2, 1]); assert.ok(s.loops[0].gain.gain.value > 0); stop();
});
