import test from 'node:test';
import assert from 'node:assert/strict';
import { createWeatherSound } from '../viewer/weather-sound.js';

/** A Web Audio context as far as weather-sound.js uses it: nodes, their wires, and when a source starts. */
function audio() {
  const param = of => ({ value: 0, setTargetAtTime(v, at, s) { this.value = v; c.glides.push({ of, v, s }); } });
  const node = more => ({ out: [], connect(n) { this.out.push(n); return n; }, disconnect() { this.out.length = 0; }, ...more });
  let made = 0; const c = {
    currentTime: 0, sources: [], glides: [], master: node(),
    createGain: () => node({ gain: param(made++) }), createBiquadFilter: () => node({ frequency: param() }),
    createBufferSource() { const s = node({ start(at, from, seconds) { Object.assign(s, { at, end: at + seconds }); } }); c.sources.push(s); return s; },
    /** What will still be heard: [the recording, in how many seconds]. */
    due: () => c.sources.filter(s => s.end > c.currentTime && reaches(s, c.master)).map(s => [s.buffer, Math.round(s.at - c.currentTime)]),
  };
  const reaches = (n, to) => n === to || n.out.some(m => reaches(m, to));
  return c;
}
/** `late`: a promise the recordings wait for. `tree`, `indoors`: where the visitor is. */
function stage({ late = null, fails = 0, tree = false, indoors = false } = {}) {
  const ctx = audio(), asked = [], loops = [];
  const sound = {
    state: 'playing', context: ctx, output: ctx.master, room: { room: true }, height: 1.7, indoors, async clip(name) { asked.push(name); await late; return { buf: name, takes: [[0, 20]] }; },
    async loop(name, out) { asked.push(name); if (fails-- > 0) throw new Error('not there'); const run = { name, out, gain: { gain: { value: 0 } }, stop() { run.stopped = true; } }; loops.push(run); return run; },
  };
  const app = { THREE: { Vector3: class { copy() { return this; } } }, sound, state: { mode: 'orbit' }, camera: { position: { x: 0, z: 0 } }, world: { raycast: () => null }, treesNear: () => tree ? [{}] : [] };
  /** How loud the recording `name` is now, and over how many seconds it gets there. */
  const loud = name => { const l = loops.find(r => r.name === name && !r.stopped); return l ? { v: l.out.gain.value, s: ctx.glides.filter(g => g.v === l.out.gain.value).at(-1).s } : { v: 0 }; };
  let now = 0; const weather = createWeatherSound(app);
  return { app, ctx, asked, loops, loud, sound: weather, run(seconds, level = 1) { for (let i = 0; i < seconds * 4; i++) { now += 250; ctx.currentTime += app.sound.state === 'playing' ? 0.25 : 0; weather.update(level, now); } } };
}
const soon = () => new Promise(r => setImmediate(r));

test('thunder comes with the speed of sound: near with its crack, farther off as a roll, far off as a rumble', async () => {
  const { ctx, sound, run } = stage(); run(1); await sound.thunder({ km: 1.715, power: 1 }); await sound.thunder({ km: 3.43, power: 1 }); await sound.thunder({ km: 13.72, power: 1 });
  assert.deepEqual(ctx.due(), [['thunder', 5], ['roll', 10], ['rumble', 40]]); run(4); assert.equal(ctx.due().length, 3, 'a storm that goes on keeps its thunder');
});
test('thunder whose recording comes late is heard as soon as it is there, and not at all when the storm was cut meanwhile', async () => {
  let there; const a = stage({ late: new Promise(r => { there = r; }) }); a.run(1); const one = a.sound.thunder({ km: 0.343, power: 1 }); a.run(5); a.sound.hush();
  const two = a.sound.thunder({ km: 0.343, power: 1 }); a.run(3); there(); await one; await two; assert.deepEqual(a.ctx.due(), [['thunder', 0]]);
});
test('each recording of rain is asked for when it is first heard, and again when it did not load', async () => {
  const warn = console.warn; console.warn = () => {};
  try {
    const a = stage({ fails: 1 }); a.run(5, 0); assert.deepEqual(a.asked, []); a.run(1, 0.3); await soon(); a.run(10, 0.3); await soon();
    assert.equal(a.asked[0], 'rain'); assert.ok(!a.asked.includes('pane') && !a.loops.some(l => l.name === 'rain'));
    a.run(120, 0.3); await soon(); assert.equal(a.asked.filter(n => n === 'rain').length, 2); assert.equal(a.loops.find(l => l.name === 'rain').gain.gain.value, 1);
  } finally { console.warn = warn; }
});
test('a storm pours, rain does not all the time: it swells and falls; under a tree it drips, in a room it taps on the window', async () => {
  const rain = stage(), storm = stage(), tree = stage({ tree: true }), room = stage({ indoors: true });
  for (const s of [tree, room]) { s.run(1, 1); await soon(); }
  // the swells start anywhere, so what is said of them is said of five minutes: three can pass without a swell
  const over = async (s, level, name) => { const v = []; for (let i = 0; i < 150; i++) { s.run(2, level); await soon(); v.push(s.loud(name).v); } return v; }, mean = v => v.reduce((a, b) => a + b, 0) / v.length;
  const v = await over(rain, 1, 'rain'), pour = await over(storm, 1.5, 'downpour'), drip = await over(tree, 1, 'drops'), open = await over(stage(), 1, 'drops');
  assert.ok(Math.max(...v) > 1.5 * Math.min(...v), 'never the same for long'); assert.ok(v.every((x, i) => !i || Math.abs(x - v[i - 1]) < 0.15), 'and never a jump');
  assert.ok(Math.max(...pour) > 1.3 * Math.max(...v), 'a storm at its hardest is louder than rain at its hardest'); assert.ok(mean(drip) > 1.8 * mean(open), 'it drips from a tree');
  assert.ok(mean(await over(room, 1, 'pane')) > 0.05); assert.equal(room.loops.find(l => l.name === 'pane').out.out[0], room.app.sound.room, 'the window is in the room: no wall dulls it'); assert.ok(!rain.asked.includes('pane'));
});
test('rain that is over stops playing, and is there again with the next shower', async () => {
  const a = stage(); a.run(3, 1); await soon(); a.run(20, 0); assert.ok(a.loops.length && a.loops.every(l => l.stopped)); const n = a.asked.length; a.run(2, 1); await soon(); assert.ok(a.asked.length > n && a.loops.some(l => !l.stopped));
});
test('with the speaker off the rain is not waited for: switched on again, it is as loud as the weather now, at once', async () => {
  const a = stage(); a.run(1, 1); await soon(); a.run(2, 1); assert.ok(a.loud('rain').v > 0.1 && a.loud('rain').s > 0.5, 'a change of the weather glides');
  a.app.sound.state = 'suspended'; a.run(300, 0); a.app.sound.state = 'playing'; a.run(0.25, 0); assert.equal(a.loud('rain').v, 0); assert.ok(a.ctx.glides.filter(g => g.v === 0).at(-1).s < 0.1, 'the shower that was over long ago is not heard');
});
test('thunder on its way is taken back: by a cut to other weather, and while the speaker is off', async () => {
  const a = stage(); a.run(1); await a.sound.thunder({ km: 10, power: 1 }); a.sound.hush(); assert.deepEqual(a.ctx.due(), []); await a.sound.thunder({ km: 1, power: 1 }); assert.equal(a.ctx.due().length, 1, 'the next storm is heard');
  // with the speaker off the audio clock stands still: without this the roll of a storm long over would wait for it
  const b = stage(); b.run(1); await b.sound.thunder({ km: 10, power: 1 }); b.app.sound.state = 'suspended'; b.run(600, 0); b.app.sound.state = 'playing'; b.run(1, 0); assert.deepEqual(b.ctx.due(), []);
});
