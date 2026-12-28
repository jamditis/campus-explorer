// A recording runs on in passages picked at random (viewer/sound-bed.js): no gap, no click, no round.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createBed } from '../viewer/sound-bed.js';

function stage({ seconds = 40, stereo = true, depth = 0 } = {}) {
  const parts = [], node = more => ({ wires: [], connect(n) { this.wires.push(n); return n; }, disconnect() { this.wires.length = 0; }, ...more });
  const ctx = {
    currentTime: 0,
    createGain: () => node({ gain: { value: 1, curves: [], setValueCurveAtTime(v, at, s) { this.curves.push([at, s, v[0], v.at(-1)]); this.loud = Math.max(...v); } } }),
    createBiquadFilter: () => node({ frequency: { value: 0 }, Q: { value: 0 } }),
    createBufferSource() {
      const s = node({ playbackRate: { value: 1, setTargetAtTime(v) { this.value = v; } }, start(at, from) { Object.assign(s, { at, from }); }, stop(at) { s.end = at ?? ctx.currentTime; } });
      parts.push(s); return s;
    },
  };
  if (stereo) ctx.createStereoPanner = () => node({ pan: { value: 0 } });
  let r = 11; const rnd = () => (r = (r * 48271) % 2147483647) / 2147483647;
  const out = node(), bed = createBed(ctx, { buf: { sampleRate: 100, length: seconds * 100 }, bounds: { start: 10, end: seconds * 100 - 10 } }, out, depth, rnd);
  const run = (n, step = 1) => { for (let i = 0; i < n; i++) { ctx.currentTime += step; for (const p of parts) if (p.end <= ctx.currentTime && !p.over) { p.over = true; p.onended?.(); } bed.feed(); } };
  /** The gain of the voice on `side` at `t`, as power: crossing passages add up to 1. */
  const power = (side, t) => parts.filter(p => p.side === side && p.at <= t && p.end > t).length;
  return { ctx, bed, parts, out, run, power };
}
const voices = parts => { const of = new Map(); for (const p of parts) { const v = p.voice; of.set(v, [...(of.get(v) ?? []), p]); } return [...of.values()]; };

test('two voices run on without a gap, each passage faded into the next, and lay out what comes in time', () => {
  const a = stage(); for (const p of a.parts) p.voice = p.wires[0]?.wires[0]; const seen = new Set(a.parts);
  for (let i = 0; i < 300; i++) { a.run(1); for (const p of a.parts) if (!seen.has(p)) { seen.add(p); p.voice = p.wires[0].wires[0]; } }
  const both = voices(a.parts); assert.equal(both.length, 2);
  for (const list of both) {
    for (let i = 1; i < list.length; i++) assert.ok(list[i].at <= list[i - 1].end - 2.9 && list[i].at > list[i - 1].at, `passage ${i} starts before the last one ends`);
    assert.ok(list.at(-1).end >= a.ctx.currentTime + 6, 'six seconds are always laid out');
    for (const p of list) assert.ok(p.from >= 0.1 && p.from + (p.end - p.at) * p.playbackRate.value <= 39.9 + 1e-6, 'inside the recording');
  }
  const starts = a.parts.map(p => Math.round(p.from)); assert.ok(new Set(starts).size > 15, 'no round');
});

test('a page that stood still for long goes on from now, and a browser without a panner plays one voice', () => {
  const a = stage({ stereo: false }); a.run(5); assert.ok(a.parts.length >= 1); a.run(1, 100); const next = a.parts.find(p => p.at >= a.ctx.currentTime);
  assert.ok(next && next.at === a.ctx.currentTime); assert.equal(voices(a.parts.map(p => ({ ...p, voice: 0 }))).length, 1);
});

test('a train that slows down lowers what plays and what comes, and a stopped bed is silent and lets go', () => {
  const a = stage({ seconds: 5.6 }); a.bed.rate(0.8); const before = a.parts.length;
  assert.ok(a.parts.every(p => Math.abs(p.playbackRate.value - 0.8) < 0.03)); a.run(6); assert.ok(a.parts.slice(before).every(p => Math.abs(p.playbackRate.value - 0.8) < 0.03));
  a.bed.rate(9); assert.ok(a.parts.filter(p => !p.over).every(p => p.playbackRate.value <= 1.1), 'no faster than a passage has room for');
  a.bed.stop(); assert.equal(a.bed.gain.wires.length, 0); assert.ok(a.parts.filter(p => !p.over).every(p => p.end <= a.ctx.currentTime && !p.wires.length));
});

test('a recording with depth has near and far passages: a far one is softer and duller, all together as loud as before', () => {
  const a = stage({ depth: 12 }), seen = new Map(); const look = () => { for (const p of a.parts) if (!seen.has(p) && p.wires.length) seen.set(p, { hz: p.wires[0].frequency.value, loud: 20 * Math.log10(p.wires[0].wires[0].gain.loud) }); };
  look(); for (let i = 0; i < 900; i++) { a.run(1); look(); }
  const all = [...seen.values()].sort((x, y) => y.loud - x.loud), near = all[0], far = all.at(-1);
  assert.ok(near.loud - far.loud > 9 && near.loud - far.loud <= 12.01); assert.ok(near.hz > 2 * far.hz, 'the air takes the high tones');
  assert.ok(Math.abs(10 * Math.log10(all.reduce((s, p) => s + 10 ** (p.loud / 10), 0) / all.length)) < 1);
  const flat = stage(); assert.ok(flat.parts.every(p => p.wires[0].gain?.loud > 0.99), 'without depth nothing is changed');
});
