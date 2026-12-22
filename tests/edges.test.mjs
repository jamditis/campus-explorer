import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Cells, DROP, Ground, LEAN, LOW, PAST, RUN, STEP, corners, drop, fan, flat, foot, openEdges, outward } from '../tools/web-export/edges.mjs';

test('the open edges of two triangles are the four outline edges, not the shared one, even split by material', () => {
  // a 1 m square in two triangles; the second triangle's copy of the shared corners (a material seam)
  const P = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0], [1, 1, 0]];
  const edges = openEdges(P, [0, 1, 2, 4, 5, 3]);
  assert.equal(edges.length, 4);
  const mid = edges.map(([i, j]) => [(P[i][0] + P[j][0]) / 2, (P[i][1] + P[j][1]) / 2].join());
  assert.ok(!mid.includes('0.5,0.5'));
});

test('an edge faces away from its triangle', () => {
  const P = [[0, 0, 0], [1, 0, 0], [0, 1, 0]];
  assert.deepEqual(outward(P, 0, 1, 2).map(v => Math.round(v * 1e9) / 1e9 + 0), [0, -1]); // south edge: faces south
  assert.deepEqual(outward(P, 1, 0, 2).map(v => Math.round(v * 1e9) / 1e9 + 0), [0, -1]);
});

test('a face goes down past lower ground beside an edge, and not where the ground beside it meets it', () => {
  assert.equal(drop(10, 10), 0);
  assert.equal(drop(10, 10 - STEP / 2), 0); // a seam
  assert.equal(drop(10, 10.5), 0); // higher ground beside: its own edge or bank shows
  assert.ok(Math.abs(drop(10, 9.85) - (0.15 + PAST)) < 1e-9);
  assert.equal(drop(10, null), DROP);
});

const level = z => { const g = new Ground(); g.add([-9, -9, z], [9, -9, z], [9, 9, z]); g.add([-9, -9, z], [9, 9, z], [-9, 9, z]); return g; };
test('a small step down to lawn gets a gentle slope that ends just under the lower lawn', () => {
  const none = new Ground(), p = [0, 0, 10.1], n = [1, 0];
  const f = foot(p, n, level(10), none);
  assert.ok(Math.abs(f[0] - 0.1 * LEAN) <= 0.05 + 1e-9 && f[1] === 0); // 10 cm down at 1 in LEAN
  assert.ok(f[2] < 10 && f[2] > 9.95);
  assert.equal(foot(p, n, level(10.1 - LOW - 0.05), none), null); // a bank: it keeps its upright face
  const hill = new Ground(); // the lower lawn falls 1 in 2, steeper than the slope: the gap to it still closes at 1 in LEAN
  hill.add([-9, -9, 14.5], [9, -9, 5.5], [9, 9, 5.5]); hill.add([-9, -9, 14.5], [9, 9, 5.5], [-9, 9, 14.5]);
  const h = foot(p, n, hill, none);
  assert.ok(h && h[0] > 0.3 && Math.abs(h[2] - (10 - h[0] / 2 - STEP)) < 1e-9);
  assert.equal(foot(p, n, none, none), null); // nothing there
  assert.equal(foot(p, n, level(10), level(10)), null); // no lawn over a walk
  assert.ok(foot(p, n, level(10), level(9.9))); // an old walk buried under the lawn does not show
});

test('two edges that meet share one direction there, so their slopes join', () => {
  const at = corners([[[0, 0, 5], [1, 0, 5], [0, -1]], [[1, 0, 5], [1, 1, 5], [1, 0]], [[1, 0, 4], [0, 0, 4], [0, 1]]]);
  const [x, y] = at([1, 0, 5]); // the edge a metre lower, facing the other way, has no say
  assert.ok(Math.abs(x - Math.SQRT1_2) < 1e-9 && Math.abs(y + Math.SQRT1_2) < 1e-9);
  assert.deepEqual(at([0, 0, 5]), [0, -1]);
});

test('an upright skirt under an edge does not hide that the ground ends there', () => {
  const P = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 0, -1], [1, 0, -1]], tris = [0, 1, 2, 0, 3, 1, 1, 3, 4];
  assert.ok(!openEdges(P, tris).some(([i, j]) => i + j === 1));
  assert.ok(openEdges(P, flat(P, tris)).some(([i, j]) => i + j === 1));
});

test('a slope that ends has a quarter-round side down to the lower lawn', () => {
  const [a, b, c] = fan([0, 0, 10], [0, -1], [-1, 0], level(9.8), new Ground()); // out is south, the row's end faces west
  assert.ok(Math.hypot(a[0], a[1] + 0.8) < 1e-9 && Math.hypot(c[0] + 0.8, c[1]) < 1e-9); // 4 times the 20 cm step
  assert.ok(Math.abs(Math.hypot(b[0], b[1]) - 0.8) < 1e-9 && b[0] < 0 && b[1] < 0);
  assert.equal(fan([0, 0, 10], [0, -1], [-1, 0], new Ground(), new Ground()), null);
});

test('ground a corner\'s slope can reach is all in the index, so it never runs over paving (#631)', () => {
  // lawn 0 to 1.9 m, paving 2 to 2.4 m both ways: from the corner the slope heads across the diagonal onto the paving
  const near = new Cells(); near.around(1.9, 1.9, RUN);
  const paving = [[[2, 2, 0], [2.4, 2, 0], [2.4, 2.4, 0]], [[2, 2, 0], [2.4, 2.4, 0], [2, 2.4, 0]]];
  assert.ok(paving.every(t => near.meets(...t)));
  assert.ok(near.meets([0.8, 0.8, 0], [0.9, 0.8, 0], [0.9, 0.9, 0]));
  assert.ok(!near.meets([20, 20, 0], [21, 20, 0], [20, 21, 0]));
});
