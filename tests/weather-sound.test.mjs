import test from 'node:test';
import assert from 'node:assert/strict';
import { createWeatherSound } from '../viewer/weather-sound.js';

/** A Web Audio context as far as weather-sound.js uses it: nodes, their wires, and when a source starts. */
function audio() {
  const param = of => ({ value: 0, setTargetAtTime(v, at, s) { this.value = v; c.glides.push({ of, v, s }); } });
  const node = more => ({ out: [], connect(n) { this.out.push(n); return n; }, disconnect() { this.out.length = 0; }, ...more });
  const c = {
    currentTime: 0, sources: [], glides: [], gains: 0, master: node(),
    createGain: () => node({ gain: param(c.gains++ ? 'thunder' : 'rain') }), createBiquadFilter: () => node({ frequency: param() }),
    createBufferSource() { const s = node({ start(at, from, seconds) { Object.assign(s, { at, end: at + seconds }); } }); c.sources.push(s); return s; },
    /** What will still be heard: [the recording, in how many seconds]. */
    due: () => c.sources.filter(s => s.end > c.currentTime && reaches(s, c.master)).map(s => [s.buffer, Math.round(s.at - c.currentTime)]),
  };
  const reaches = (n, to) => n === to || n.out.some(m => reaches(m, to));
  return c;
}
/** `late`: a promise the recordings wait for. */
function stage({ late = null, fails = 0 } = {}) {
  const ctx = audio(), asked = [], loops = [];
  const sound = {
    state: 'playing', context: ctx, output: ctx.master, async clip(name) { asked.push(name); await late; return { buf: name, takes: [[0, 20]] }; },
    async loop(name) { asked.push(name); if (fails-- > 0) throw new Error('not there'); const run = { name, gain: { gain: { value: 0 } } }; loops.push(run); return run; },
  };
  const app = { THREE: { Vector3: class { copy() { return this; } } }, sound, state: { mode: 'orbit' }, camera: {}, world: {} };
  let now = 0; const weather = createWeatherSound(app);
  return { app, ctx, asked, loops, sound: weather, run(seconds, level = 1) { for (let i = 0; i < seconds * 4; i++) { now += 250; ctx.currentTime += app.sound.state === 'playing' ? 0.25 : 0; weather.update(level, now); } } };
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
test('the rain is a recording, asked for with the first drops and again when it did not load', async () => {
  const warn = console.warn; console.warn = () => {};
  try {
    const a = stage({ fails: 1 }); a.run(5, 0); assert.deepEqual(a.asked, []); a.run(1, 1); await soon(); a.run(10, 1); await soon(); assert.deepEqual(a.asked, ['rain']); assert.equal(a.loops.length, 0);
    a.run(60, 1); await soon(); a.run(120, 1); await soon(); assert.deepEqual(a.asked, ['rain', 'rain']); assert.equal(a.loops[0].gain.gain.value, 1);
  } finally { console.warn = warn; }
});
test('with the speaker off the rain is not waited for: switched on again, it is as loud as the weather now, at once', () => {
  const a = stage(), rain = () => a.ctx.glides.filter(g => g.of === 'rain').at(-1); a.run(2, 1); assert.ok(rain().v > 0.2 && rain().s > 0.5, 'a change of the weather glides');
  a.app.sound.state = 'suspended'; a.run(300, 0); a.app.sound.state = 'playing'; a.run(0.25, 0); assert.equal(rain().v, 0); assert.ok(rain().s < 0.1, 'the shower that was over long ago is not heard');
});
test('thunder on its way is taken back: by a cut to other weather, and while the speaker is off', async () => {
  const a = stage(); a.run(1); await a.sound.thunder({ km: 10, power: 1 }); a.sound.hush(); assert.deepEqual(a.ctx.due(), []); await a.sound.thunder({ km: 1, power: 1 }); assert.equal(a.ctx.due().length, 1, 'the next storm is heard');
  // with the speaker off the audio clock stands still: without this the roll of a storm long over would wait for it
  const b = stage(); b.run(1); await b.sound.thunder({ km: 10, power: 1 }); b.app.sound.state = 'suspended'; b.run(600, 0); b.app.sound.state = 'playing'; b.run(1, 0); assert.deepEqual(b.ctx.due(), []);
});
