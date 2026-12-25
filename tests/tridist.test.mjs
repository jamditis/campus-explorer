import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nearTo, toTriangle } from '../tools/web-export/tridist.mjs';

// tools/web-export/tridist.mjs: whether points lie near a surface, for the levels of the land (land_levels.mjs).

let seed = 11; const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
// triangles about 10 m wide in a field of 80 m
const surface = n => Float32Array.from({ length: n * 9 }, (_, i) => Math.floor(i / 9) % 10 * 8 * (i % 3 !== 1) + random() * 12);

/** The least squared distance to a triangle by trying a fine net of points on it. */
function tried(p, P, t) {
  let least = Infinity; const N = 60, at = k => [P[t * 9 + k], P[t * 9 + 3 + k], P[t * 9 + 6 + k]];
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N - i; j++) {
    least = Math.min(least, [0, 1, 2].reduce((s, k) => { const [a, b, c] = at(k); return s + (a + (b - a) * i / N + (c - a) * j / N - p[k]) ** 2; }, 0));
  }
  return least;
}

test('the distance to a triangle is that to its nearest point: inside it, on a side or at a corner', () => {
  const P = [0, 0, 0, 4, 0, 0, 0, 0, 4], to = (x, y, z) => toTriangle(x, y, z, P, 0, 1, 2);
  assert.equal(to(1, 3, 1), 9); assert.equal(to(2, 0, -2), 4); assert.equal(to(-3, 4, 0), 25); assert.ok(Math.abs(to(4, 0, 4) - 8) < 1e-9);
  const Q = surface(40);
  for (let t = 0; t < 40; t++) {
    const p = [random() * 80, random() * 20, random() * 80], net = Math.sqrt(tried(p, Q, t));
    const near = Math.sqrt(toTriangle(...p, Q, t * 3, t * 3 + 1, t * 3 + 2));
    assert.ok(near <= net + 1e-6 && net - near < 0.4, `${near} is not ${net}`);
  }
});

test('a triangle without an area is its longest side', () => {
  assert.equal(toTriangle(2, 1, 0, [0, 0, 0, 4, 0, 0, 1, 0, 0], 0, 1, 2), 1); assert.equal(toTriangle(3, 4, 0, [0, 0, 0, 0, 0, 0, 0, 0, 0], 0, 1, 2), 25);
});

test('a point is near a surface exactly when one of all its triangles is within reach', () => {
  const P = surface(120), index = Uint32Array.from({ length: 360 }, (_, i) => i);
  for (const reach of [0.3, 3, 30]) {
    const near = nearTo(P, index, reach); let yes = 0;
    for (let i = 0; i < 600; i++) {
      const p = [random() * 120 - 20, random() * 24 - 6, random() * 120 - 20];
      const all = index.some(t => t % 3 === 0 && toTriangle(...p, P, t, t + 1, t + 2) <= reach * reach);
      assert.equal(near(...p), all); yes += all;
    }
    assert.ok(yes > 5 && yes < 600, `${yes} of 600 within ${reach} m`);
  }
});

test('nothing is near a surface without triangles', () => assert.equal(nearTo([0, 0, 0], [], 5)(0, 0, 0), false));
