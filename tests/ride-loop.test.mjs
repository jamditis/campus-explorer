// The train ride of the start (viewer/ride-loop.js): what can be checked without a graphics chip.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { landAt, gone, viewAt, PERIOD, COPIES, SPEED, VIEW_S } from '../viewer/ride-loop.js';

const close = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-6, `${what}: ${a} and ${b}`);

test('the land has no step where one strip ends and the next begins', () => {
  for (let x = -260; x <= 260; x += 6.5) close(landAt(x, 0), landAt(x, PERIOD), `height at x ${x}`);
  for (const x of [0, 4.1, -2]) for (let z = 0; z < PERIOD; z += 20) assert.equal(landAt(x, z), -0.2, 'the track is level');
  assert.ok(COPIES[0] * PERIOD <= -450 && COPIES.at(-1) * PERIOD >= 330, 'the strips fill the view wherever the land is in its run');
});

test('the train keeps its speed through every exterior view and the loop repeats', () => {
  for (let ms = 0; ms < VIEW_S * 6000; ms += 10) close(gone(ms + 10) - gone(ms), SPEED / 100, 'metres per 10 ms');
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6].map(i => viewAt(i * VIEW_S * 1000)[0]), [0, 1, 2, 0, 1, 2, 0]);
});

test('the scene needs nothing that a worker does not have', () => {
  const code = readFileSync(new URL('../viewer/ride-loop.js', import.meta.url), 'utf8').replace(/\/\*(?! glsl)[\s\S]*?\*\/|\/\/.*$/gm, '');
  assert.doesNotMatch(code, /\b(window|innerWidth|innerHeight|localStorage|matchMedia)\b|(?<!owner)(?<!\w)document\b|from ['"]three/);
});
