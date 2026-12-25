// The solids filed by ground cell (viewer/solids-math.js) against a plain loop over all of them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createSolids, groupTriangles, aheadOf } from '../viewer/solids-math.js';

let seed = 7; const rnd = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };
const box = (x, y, z, w, h, d) => ({ min: { x, y, z }, max: { x: x + w, y: y + h, z: z + d } });
const random = () => { const w = rnd() < 0.05 ? 700 : rnd() < 0.3 ? 60 : 4; return { box: box(Math.round(rnd(-400, 400)), rnd(0, 30), Math.round(rnd(-400, 400)), rnd(0, w), rnd(0, 20), rnd(0, w)) }; };
const over = ({ min, max }, ax, az, bx, bz) => min.x <= bx && max.x >= ax && min.z <= bz && max.z >= az;
/** Whether the ray meets the box (slabs). */
function meets({ min, max }, o, d, far) {
  let t0 = 0, t1 = far;
  for (const k of ['x', 'y', 'z']) {
    if (!d[k]) { if (o[k] < min[k] || o[k] > max[k]) return false; continue; }
    const a = (min[k] - o[k]) / d[k], b = (max[k] - o[k]) / d[k]; t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b));
  }
  return t0 <= t1;
}

test('a rectangle and a ray find all that a loop over every solid finds, each once', () => {
  const file = createSolids(32, 64), list = Array.from({ length: 1500 }, random); for (const s of list) file.add(s);
  const same = () => {
    let tested = 0, rays = 0;
    for (let i = 0; i < 1500; i++) {
      const x = i % 3 ? rnd(-450, 450) : 32 * Math.round(rnd(-12, 12)), z = i % 3 ? rnd(-450, 450) : 32 * Math.round(rnd(-12, 12)), r = rnd(0, 50);
      const near = file.inRect(x - r, z - r, x + r, z + r); assert.equal(new Set(near).size, near.length); assert.ok(near.every((s, k) => !k || near[k - 1].n < s.n), 'in the order they came');
      for (const s of list) if (over(s.box, x - r, z - r, x + r, z + r)) assert.ok(near.includes(s));
      const kind = i % 4, a = rnd(0, 7), t = rnd(-1, 1), o = { x, y: rnd(0, 60), z }, d = kind === 0 ? { x: 0, y: -1, z: 0 } : kind === 1 ? { x: i % 8 < 4 ? 1 : 0, y: 0, z: i % 8 < 4 ? 0 : -1 } : { x: Math.cos(a) * Math.cos(t), y: Math.sin(t), z: Math.sin(a) * Math.cos(t) };
      const far = i % 5 ? rnd(1, 900) : Infinity, on = file.onRay(o, d, far); assert.equal(new Set(on).size, on.length);
      for (const s of list) if (meets(s.box, o, d, far)) assert.ok(on.includes(s), `ray ${JSON.stringify({ o, d, far })} misses ${JSON.stringify(s.box)}`);
      if (kind === 0) { rays++; tested += on.length; }
    }
    return tested / rays;
  };
  assert.ok(same() < 150, 'a ray down asks for few'); assert.equal(file.size, 1500);
  for (const s of list) if (rnd() < 0.3) { s.box = random().box; file.move(s); } same();
  for (const s of list.splice(0, 700)) file.remove(s); assert.equal(file.size, 800); same();
  assert.deepEqual(createSolids().onRay({ x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 }, Infinity), []); assert.deepEqual(createSolids().inRect(-9, -9, 9, 9), []);
});

test('a part takes the place of its solid in the order', () => {
  const file = createSolids(), [a, b, c] = [0, 0, 0].map(() => ({ box: box(0, 0, 0, 1, 1, 1) })), [p, q] = [{ box: a.box }, { box: a.box }]; for (const s of [a, b, c]) file.add(s);
  file.remove(b); file.add(p, b.n); file.add(q, b.n); file.remove(b); assert.deepEqual(file.inRect(0, 0, 1, 1).map(s => [a, p, q, c].indexOf(s)), [0, 1, 2, 3]); assert.ok(!file.has(b));
});

test('the triangles of a mesh come apart in compact groups, each once', () => {
  const n = 9000, array = new Float32Array(n * 3 * 4), index = new Uint32Array(n * 3).map((_, i) => n * 3 - 1 - i); // corners of 4 numbers, the first is not a place
  for (let t = 0; t < n; t++) { const x = rnd(0, 400), y = rnd(0, 3), z = rnd(0, 100); for (let k = 0; k < 3; k++) array.set([9999, x + k, y, z + k / 2], (t * 3 + k) * 4); }
  const at = (i, a) => array[i * 4 + 1 + a], groups = groupTriangles({ array, step: 4, at: 1 }, index, n, 1000);
  assert.ok(groups.every(g => g.index.length <= 3000 && g.index.length > 600)); const seen = groups.flatMap(g => Array.from({ length: g.index.length / 3 }, (_, t) => [...g.index.subarray(t * 3, t * 3 + 3)].join()));
  assert.deepEqual(seen.sort(), Array.from({ length: n }, (_, t) => [...index.subarray(t * 3, t * 3 + 3)].join()).sort());
  for (const g of groups) { assert.ok(g.max[0] - g.min[0] < 60); for (const a of [0, 1, 2]) { const l = [...g.index].map(i => at(i, a)); assert.equal(g.min[a], Math.min(...l)); assert.equal(g.max[a], Math.max(...l)); } }
  const one = groupTriangles({ array: new Float32Array(9 * 10) }, null, 10, 4); assert.ok(one.every(g => g.index.length <= 12), 'all in one place'); assert.deepEqual(one.flatMap(g => [...g.index]).sort((a, b) => a - b), Array.from({ length: 30 }, (_, i) => i));
});

test('what a walker comes to next is nearer than what lies to the side or behind', () => {
  const p = { x: 0, z: 0 }, at = (x, z) => box(x - 1, 0, z - 1, 2, 2, 2); assert.equal(aheadOf(at(0, 0), p, 1, 0), 0);
  assert.equal(aheadOf(at(11, 0), p, 2, 0), 10); assert.equal(aheadOf(at(0, 11), p, 2, 0), 30); assert.equal(aheadOf(at(-11, 0), p, 2, 0), 60); assert.equal(aheadOf(at(-11, 0), p, 0, 0), 10);
});
