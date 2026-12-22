import test from 'node:test';
import assert from 'node:assert/strict';
import { createWeatherSound } from '../viewer/weather-sound.js';

/** A Web Audio context as far as weather-sound.js uses it: nodes, their wires, and when a source starts and stops. */
function audio() {
  const param = of => ({ value: 0, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {}, setTargetAtTime(v, at, s) { this.value = v; c.glides.push({ of, v, s }); } });
  const node = more => ({ out: [], connect(n) { this.out.push(n); return n; }, disconnect() { this.out.length = 0; }, ...more });
  const c = {
    currentTime: 0, sampleRate: 8, sources: [], glides: [], gains: 0, master: node(),
    createBuffer: (n, length) => ({ getChannelData: () => new Float32Array(length) }), createGain: () => node({ gain: param(c.gains++ ? 'thunder' : 'rain') }),
    createBiquadFilter: () => node({ frequency: param(), Q: param() }), createBufferSource() { const s = node({ start(at = 0) { s.at = at; }, stop(at) { s.end = at; } }); c.sources.push(s); return s; },
    /** Seconds until each roll or crack that will still be heard. */
    due: () => c.sources.filter(s => s.end > c.currentTime && reaches(s, c.master)).map(s => s.at - c.currentTime),
  };
  const reaches = (n, to) => n === to || n.out.some(m => reaches(m, to));
  return c;
}
function stage() {
  const ctx = audio(), app = { THREE: { Vector3: class { copy() { return this; } } }, sound: { state: 'playing', context: ctx, output: ctx.master }, state: { mode: 'orbit' }, camera: {}, world: {} };
  let now = 0; const sound = createWeatherSound(app);
  return { app, ctx, sound, run(seconds, level = 1) { for (let i = 0; i < seconds * 4; i++) { now += 250; ctx.currentTime += app.sound.state === 'playing' ? 0.25 : 0; sound.update(level, now); } } };
}

test('thunder comes with the speed of sound, a near strike with a crack', () => {
  const { ctx, sound, run } = stage(); run(1); sound.thunder({ km: 3.43, power: 1 }); assert.deepEqual(ctx.due().map(Math.round), [10, 10]);
  sound.thunder({ km: 6.86, power: 1 }); assert.deepEqual(ctx.due().map(Math.round), [10, 10, 20]); run(9); assert.equal(ctx.due().length, 3, 'a storm that goes on keeps its thunder');
});
test('with the speaker off the rain is not waited for: switched on again, it is as loud as the weather now, at once', () => {
  const a = stage(), rain = () => a.ctx.glides.filter(g => g.of === 'rain').at(-1); a.run(2, 1); assert.ok(rain().v > 0.2 && rain().s > 0.5, 'a change of the weather glides');
  a.app.sound.state = 'suspended'; a.run(300, 0); a.app.sound.state = 'playing'; a.run(0.25, 0); assert.equal(rain().v, 0); assert.ok(rain().s < 0.1, 'the shower that was over long ago is not heard');
});
test('thunder on its way is taken back: by a cut to other weather, and while the speaker is off', () => {
  const a = stage(); a.run(1); a.sound.thunder({ km: 10, power: 1 }); a.sound.hush(); assert.deepEqual(a.ctx.due(), []); a.sound.thunder({ km: 1, power: 1 }); assert.equal(a.ctx.due().length, 2, 'the next storm is heard');
  // with the speaker off the audio clock stands still: without this the roll of a storm long over would wait for it
  const b = stage(); b.run(1); b.sound.thunder({ km: 10, power: 1 }); b.app.sound.state = 'suspended'; b.run(600, 0); b.app.sound.state = 'playing'; b.run(1, 0); assert.deepEqual(b.ctx.due(), []);
});
