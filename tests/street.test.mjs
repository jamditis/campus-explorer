// The street map read for a point of the ground: no grass stands on the asphalt that it draws (viewer/street-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { STREET } from '../viewer/farview-math.js';
import { streetDepth } from '../viewer/street-math.js';

/** A map of 2 m texels, `half` metres each way, with a street 6 m wide along z at x = 11. */
function map(half = 40) {
  const w = half, h = half, data = new Uint8Array(w * h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) data[j * w + i] = Math.max(0, Math.min(255, Math.round(STREET.zero + STREET.scale * (3 - Math.abs(2 * i + 1 - half - 11)))));
  return { w, h, data, half };
}

test('a point of the street has its distance to the edge, whatever texel it is in', () => {
  const m = map();
  for (const [x, depth] of [[11, 3], [12, 2], [13.5, 0.5], [14.5, -0.5], [9, 1], [7, -1]]) assert.ok(Math.abs(streetDepth(m, x, -7.3) - depth) < 0.05, `${x}: ${streetDepth(m, x, -7.3)}`);
});

test('past the map, and in a town that it does not show, there is no street', () => {
  const m = map();
  assert.equal(streetDepth(m, 41, 0), -Infinity); assert.equal(streetDepth(m, 11, -5000), -Infinity); assert.equal(streetDepth(m, NaN, 0), -Infinity);
  assert.ok(Number.isFinite(streetDepth(m, 39.99, 39.99)) && Number.isFinite(streetDepth(m, -39.99, -39.99)));
});
