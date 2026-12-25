// The grid of windows on the town's bare walls (viewer/house-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { houseCells, PLINTH, STOREY, WIDE } from '../viewer/house-math.js';

/** A wall from (0, z) to (long, z), its two triangles as farhouse.py cuts them. */
const wall = (long, high, z = 0, foot = 100) => { const [a, b, c, d] = [[0, foot, z], [long, foot, z], [long, foot + high, z], [0, foot + high, z]]; return Float32Array.from([a, b, c, a, c, d].flat()); };
/** The corners' cells, counted from where the wall's own grid begins (whole numbers). */
const cells = P => { const c = houseCells(P), [x, y] = [0, 1].map(k => Math.floor(Math.min(...c.filter((_, i) => i % 2 === k)))); return Array.from({ length: c.length / 2 }, (_, i) => [c[i * 2] - x, +(c[i * 2 + 1] - y).toFixed(4)]); };

test('a wall has whole cells from end to end and whole storeys from the eave down, the same in both its triangles', () => {
  const [a, b, c, a2, c2, d] = cells(wall(3 * WIDE, 2 * STOREY + PLINTH));
  assert.deepEqual([a[0], b[0], c[0], d[0]], [0, 3, 3, 0]); assert.deepEqual(a, a2); assert.deepEqual(c, c2);
  assert.equal(c[1], 0); assert.equal(d[1], 0); // the eave
  assert.ok(a[1] > 2 && a[1] === b[1]); // two storeys, and the foot of the wall under them
});

test('no cut-off windows stand at the foot of a wall', () => {
  const begins = Number(readFileSync('look.js', 'utf8').match(/ciTrim = step\([\d.]+, ciF\.x\)[^;]*? step\(([\d.]+), ciF\.y\)/)[1]); // where in its cell a window with its boards begins, from the eave down
  for (const high of [3.4, 5.5, 6.6, 8.2, 9.6, 14]) { const foot = Math.max(...cells(wall(9, high)).map(c => c[1])); assert.ok(foot % 1 < begins, `${high} m high: the wall ends ${foot % 1} into a cell`); }
});

test('the grid turns with the wall and does not ask how its corners are listed', () => {
  const P = wall(9, 6), turn = Float32Array.from(P); for (let i = 0; i < P.length; i += 3) { turn[i] = -P[i + 2] + 5; turn[i + 2] = P[i] - 7; }
  assert.deepEqual(cells(turn), cells(P));
  const back = Float32Array.from([...P.slice(3, 9), ...P.slice(0, 3), ...P.slice(9)]); assert.deepEqual(cells(back)[2], cells(P)[0]);
});

test('two walls that one sees together have grids of their own, so other windows are lit', () => {
  const at = P => houseCells(P).slice(0, 2).map(Math.floor).join(), seen = new Set([0, 9, 18, 27, 36].map(z => at(wall(9, 6, z)))); assert.equal(seen.size, 5);
  for (const v of houseCells(wall(9, 6, -300))) assert.ok(v >= 0 && v < 200); // small numbers: the shader's dice and its fractions stay exact
});

test('no window on a roof, a gable, a low wall or a narrow one', () => {
  const none = P => assert.ok(houseCells(P).every(v => v === -1));
  const storeys = high => Math.floor(Math.max(...cells(wall(9, high)).map(c => c[1]))); assert.deepEqual([3.4, 6.6, 8.2, 9.6].map(storeys), [1, 2, 2, 3]); // a low house, two storeys on level ground and on a slope, three
  none(wall(9, 1.8)); none(wall(1.5, 6));
  none(Float32Array.from([0, 106, 0, 9, 106, 0, 4.5, 109, 0])); // a gable over the eave
  none(Float32Array.from([0, 106, 0, 12, 106, 0, 12, 110, 5])); // a slope of a roof is no wall: its corners do not stand over each other
});
