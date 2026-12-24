// Where the grass tufts near the camera stand (viewer/tuft-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { createTufts, STEP, REACH, MOST } from '../viewer/tuft-math.js';

const lawn = () => { const asked = []; return { asked, ask: (x, z) => { asked.push([x, z]); return 5; } }; };
const run = (g, x, z, top = 30) => { g.start(x, z, top); while (!g.step(() => true)); const all = []; g.each((t, y, size) => all.push({ x: t.x, z: t.z, y, size, turn: t.turn })); return all; };
const key = t => `${t.x} ${t.z}`;

test('a tuft stands where it stood before, turned as before, wherever the eye goes', () => {
  const g = createTufts(lawn().ask), a = new Map(run(g, 0, 0).map(t => [key(t), t])), b = run(g, STEP, 0), both = b.filter(t => a.has(key(t)));
  assert.ok(both.length > 0.85 * b.length, `${both.length} of ${b.length}`);
  for (const t of both) { assert.equal(t.turn, a.get(key(t)).turn); assert.ok(Math.abs(t.size - a.get(key(t)).size) < 0.75); }
});

test('a step on asks only for the ground that is new, and a step back for nothing', () => {
  const l = lawn(), g = createTufts(l.ask); run(g, 100, -40); const first = l.asked.length; l.asked.length = 0;
  run(g, 100 + STEP, -40); assert.ok(l.asked.length < 0.2 * first, `${l.asked.length} of ${first}`); l.asked.length = 0;
  run(g, 100, -40); assert.ok(l.asked.length < 0.02 * first, `${l.asked.length}`);
});

test('as many tufts as before: 13.6 a square metre where lawn is only a part, and no more than MOST', () => {
  const all = run(createTufts(lawn().ask), 0, 0); assert.ok(all.length <= MOST && all.length > 0.97 * MOST, `${all.length}`);
  const half = run(createTufts(x => (x > 0 ? 5 : null)), 0, 0), area = Math.PI * REACH ** 2 / 2; assert.ok(Math.abs(half.length / area - 13.6) < 0.7, `${half.length / area}`);
  for (const t of all) assert.ok(Math.hypot(t.x, t.z) <= REACH && t.size > 0 && t.size <= 1); assert.ok(all.filter(t => t.size === 1).length > 0.3 * all.length, 'whole to 9 m');
  const quarter = (x, z) => all.filter(t => t.x * x > 0 && t.z * z > 0).length; for (const n of [quarter(1, 1), quarter(1, -1), quarter(-1, 1), quarter(-1, -1)]) assert.ok(Math.abs(n / all.length - 0.25) < 0.02, 'thinned alike on all sides');
});

test('ground that is not known yet is asked again; none, once known, is not', () => {
  let built = false; const asked = [], g = createTufts((x, z) => { asked.push([x, z]); return x > 0 && !built ? undefined : x > 5 ? null : 5; });
  const a = run(g, 0, 0); assert.ok(a.every(t => t.x <= 0)); asked.length = 0; built = true;
  const b = run(g, 0, 0); assert.ok(b.some(t => t.x > 0)); assert.ok(asked.every(([x]) => x > 0)); asked.length = 0;
  run(g, 0, 0); assert.equal(asked.length, 0);
});

test('forgotten ground, and ground of another storey, is asked anew', () => {
  const l = lawn(), g = createTufts(l.ask); run(g, 0, 0); const n = l.asked.length; l.asked.length = 0;
  run(g, 0, 0, 33); assert.equal(l.asked.length, 0); run(g, 0, 0, 60); assert.equal(l.asked.length, n); l.asked.length = 0; g.forget(); run(g, 0, 0, 60); assert.equal(l.asked.length, n);
});

test('the work stops when its time is up and goes on where it was', () => {
  const l = lawn(), g = createTufts(l.ask); let left = 0; g.start(0, 0, 30); let turns = 0;
  while (!g.step(() => left-- > 0)) { assert.ok(l.asked.length <= (turns + 1) * 501); left = 500; turns++; }
  assert.ok(turns > 5); assert.equal(new Set(l.asked.map(String)).size, l.asked.length);
});

test('a long walk does not fill the memory', () => { const g = createTufts(() => null); for (let i = 0; i < 200; i++) { g.start(i * STEP, 0, 30); while (!g.step(() => true)); } assert.ok(g.size < 60000, `${g.size}`); });
