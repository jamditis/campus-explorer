// The train ride of the start (viewer/ride-loop.js): what can be checked without a graphics chip.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { landAt, gone, viewAt, PERIOD, COPIES, SPEED, VIEW_S, INSIDE, LEAVE_S, departure } from '../viewer/ride-loop.js';

const close = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-6, `${what}: ${a} and ${b}`);

test('the land has no step where one strip ends and the next begins', () => {
  for (let x = -260; x <= 260; x += 6.5) close(landAt(x, 0), landAt(x, PERIOD), `height at x ${x}`);
  for (const x of [0, 4.1, -2]) for (let z = 0; z < PERIOD; z += 20) assert.equal(landAt(x, z), -0.2, 'the track is level');
  assert.ok(COPIES[0] * PERIOD <= -450 && COPIES.at(-1) * PERIOD >= 330, 'the strips fill the view wherever the land is in its run');
});

test('the train keeps its speed, and braking brings it to a stand without a jump', () => {
  close(gone(4000), 4 * SPEED, 'metres in 4 s');
  let before = gone(4990), speed = Infinity;
  for (let ms = 5000; ms <= 8000; ms += 10) { const v = (gone(ms, 5000) - before) * 100; assert.ok(v >= -1e-6 && v <= speed + 1e-6, `slower at ${ms} ms`); speed = v; before = gone(ms, 5000); }
  close(speed, 0, 'speed at the end');
});

test('the views follow each other and begin again; the last is inside at the doors', () => {
  assert.deepEqual([0, VIEW_S, 2 * VIEW_S, 3 * VIEW_S, 4 * VIEW_S].map(s => viewAt(s * 1000)[0]), [0, 1, 2, 3, 0]); assert.equal(INSIDE, 3);
});

test('the scene needs nothing that a worker does not have', () => {
  const code = readFileSync(new URL('../viewer/ride-loop.js', import.meta.url), 'utf8').replace(/\/\*(?! glsl)[\s\S]*?\*\/|\/\/.*$/gm, '');
  assert.doesNotMatch(code, /\b(window|innerWidth|innerHeight|localStorage|matchMedia)\b|(?<!owner)(?<!\w)document\b|from ['"]three/);
});

test('a train that departure a place begins with the place alone, closes its doors on it, and gets to its speed without a jump', () => {
  const first = departure(0); assert.deepEqual(first, { bright: 1, clear: 1, open: 1, walk: 1, metres: 0 }); const end = departure(LEAVE_S * 1000); assert.deepEqual([end.bright, end.clear, end.open, end.walk], [0, 0, 0, 0]);
  let before = 0, speed = 0; for (let ms = 10; ms <= LEAVE_S * 1000; ms += 10) { const { metres, open, clear } = departure(ms), v = (metres - before) * 100; assert.ok(v >= speed - 1e-6 && v <= SPEED + 1e-6, `faster at ${ms} ms`); assert.ok(metres === 0 || open < 0.05, 'it stands while a door is open'); if (clear < 1) assert.ok(open < 0.05, 'the doors close on the place'); before = metres; speed = v; }
  assert.ok(Math.abs(speed - SPEED) < 0.01);
});
