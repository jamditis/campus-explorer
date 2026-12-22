import test from 'node:test';
import assert from 'node:assert/strict';
import { heightGrid, finish } from '../tools/web-export/town_mesh.mjs';

const OPT = { cell: 4, fill: 1, sink: 0.5 };
/** Points 4 m apart, n x n, at the height y(i, j); null leaves one out. */
const field = (n, y) => Array.from({ length: n * n }, (_, k) => [k % n, Math.floor(k / n)])
  .flatMap(([i, j]) => (y(i, j) === null ? [] : [i * 4, y(i, j), j * 4]));
const heights = (P) => new Map(Array.from({ length: P.length / 3 }, (_, i) => [`${P[i * 3]},${P[i * 3 + 2]}`, P[i * 3 + 1]]));

test('heightGrid: a cell holds the mean of its points, lowered by sink, and the triangles face up', () => {
  const { P, I } = heightGrid([...field(3, () => 10), 0, 14, 0], OPT), h = heights(P);
  assert.equal(h.get('0,0'), 11.5); // mean of 10 and 14, less 0.5
  assert.equal(h.get('4,4'), 9.5);
  assert.ok(I.length > 0);
  const { n } = finish(P, I);
  for (let i = 1; i < n.length; i += 3) assert.ok(n[i] > 0, `normal ${i} points up`);
});

test('heightGrid: a gap is filled from its neighbours, no further than fill cells', () => {
  const { P } = heightGrid(field(9, (i, j) => (i >= 2 && i <= 6 && j >= 2 && j <= 6 ? null : 8)), OPT), h = heights(P);
  assert.equal(h.get('8,8'), 7.5); // one cell into the 5 x 5 gap
  assert.equal(h.get('16,16'), undefined); // three cells in
});

test('finish: unused vertices go, and normals are unit length, weighted by triangle area', () => {
  // vertex 0 is unused; a flat triangle of area 8 and an upright one of area 2 share the edge from (0, 0, 0) to (0, 0, 4)
  const P = [9, 9, 9, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 1, 0];
  const { p, n, index } = finish(P, [1, 2, 3, 1, 4, 2]);
  assert.equal(p.length / 3, 4);
  assert.deepEqual([...index], [0, 1, 2, 0, 3, 1]);
  assert.deepEqual([...n.slice(6, 9)], [0, 1, 0]); // only on the flat one
  const [x, y, z] = n; // on both: 16 up against 4 sideways
  assert.ok(Math.abs(Math.hypot(x, y, z) - 1) < 1e-6);
  assert.ok(Math.abs(y / Math.abs(x) - 4) < 1e-5 && z === 0);
});
