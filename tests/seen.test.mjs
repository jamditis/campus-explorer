import test from 'node:test';
import assert from 'node:assert/strict';
import { pixels, surfaces } from '../tools/web-export/seen.mjs';

// a square of side 2r in the plane x = d, facing the eye at the origin
const wall = (d, r, clear = false) => ({ pos: Float32Array.of(d, -r, -r, d, r, -r, d, r, r, d, -r, r), ix: [0, 1, 2, 0, 2, 3], clear });
const near = (a, b, by) => assert.ok(Math.abs(a - b) <= by, `${a} is not ${b} +- ${by}`);

test('a wall covers its share of the view, and hides what is behind it', () => {
  const [front, behind, beside] = pixels([wall(10, 5), wall(20, 5), wall(-20, 5)], [0, 0, 0], 200);
  near(front, 100 * 100, 250); // 5 m to each side at 10 m: half of a face across
  assert.equal(behind, 0);
  near(beside, 50 * 50, 150); // in the face behind the eye
});

test('a clear item hides nothing, and is itself hidden by a solid one', () => {
  const [pane, behind, hidden] = pixels([wall(10, 5, true), wall(20, 5), wall(30, 5, true)], [0, 0, 0], 200);
  near(pane, 100 * 100, 250);
  near(behind, 50 * 50, 150);
  assert.equal(hidden, 0);
});

test('a floor that runs under the eye is cut at the near plane, not dropped', () => {
  const floor = { pos: Float32Array.of(-50, -1.65, -50, -50, -1.65, 50, 50, -1.65, 50, 50, -1.65, -50), ix: [0, 1, 2, 0, 2, 3], clear: false };
  const [n] = pixels([floor], [0, 0, 0], 100);
  assert.ok(n > 100 * 100 * 2.5, `${n}`); // all of the face down, near half of the four round it
  assert.deepEqual(surfaces([floor, wall(10, 5)], 3, 4).map(y => +y.toFixed(2)), [-1.65]);
  assert.deepEqual(surfaces([floor], 60, 0), []);
});
