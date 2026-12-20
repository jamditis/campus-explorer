import { test } from 'node:test';
import assert from 'node:assert/strict';
import { addTop, clusters, humpOverGround, indexWalls, instanceLow, nearestWall, outside, partGap, passable, pointTriangle, shareUnderRoof } from '../tools/web-export/sweep_geom.mjs';

test('clusters join diagonal neighbours and split at a gap, keeping points that share a cell', () => {
  const pts = [[0, 0], [0.1, 0.1], [0.5, 0.5], [1, 1], [3, 1], [3.5, 1]].map(([x, y]) => ({ x, y }));
  const sizes = clusters(pts, 0.5).map(c => c.length).sort();
  assert.deepEqual(sizes, [2, 4]);
});

test('a domed bed gives its height over the ground round it, on a slope', () => {
  // ground rising 0.1 m per metre east round a 4 m square, and a bed centre 0.5 m over that slope
  const ground = x => 10 + 0.1 * x;
  const around = [[-2, -2], [0, -2], [2, -2], [2, 0], [2, 2], [0, 2], [-2, 2], [-2, 0]].map(([x, y]) => [x, y, ground(x)]);
  const P = [[0, 0, ground(0) + 0.5], [1, 0, ground(1)]];
  const best = humpOverGround(P, around);
  assert.ok(Math.abs(best.h - 0.5) < 1e-9);
  assert.deepEqual(best.p, P[0]);
  assert.equal(humpOverGround(P, around.slice(0, 2)), null);
});

test('a roof point inside a closed square of walls is not outside them, one past a side is', () => {
  // walls 0 to 6 m high round a 10 m square; the roof at 6 m
  const segs = [[0, 0, 10, 0], [10, 0, 10, 10], [10, 10, 0, 10], [0, 10, 0, 0]].map(s => [...s, 0, 6]);
  const cells = indexWalls(segs);
  assert.equal(outside(5, 5, 6, segs, cells), false);
  assert.equal(outside(12, 5, 6, segs, cells), true);
  // walls that stop well under the roof do not hold it
  assert.equal(outside(5, 5, 9, segs, cells), true);
});

test('a roof point in a building longer than the old 80 m rays is inside its walls', () => {
  // a closed 100 x 20 m rectangle of walls 0 to 6 m high; the roof at 6 m, 10 m in from the west end
  const segs = [[0, 0, 100, 0], [100, 0, 100, 20], [100, 20, 0, 20], [0, 20, 0, 0]].map(s => [...s, 0, 6]);
  const cells = indexWalls(segs);
  assert.equal(nearestWall(10, 10, 6, segs, cells), Infinity);
  assert.equal(outside(10, 10, 6, segs, cells), false);
  assert.equal(outside(110, 10, 6, segs, cells), true);
});

test('point to triangle distance: over the face, past an edge, past a corner', () => {
  const T = [[0, 0, 0], [2, 0, 0], [0, 2, 0]];
  assert.equal(pointTriangle([0.5, 0.5, 3], T), 3);
  assert.ok(Math.abs(pointTriangle([1, -1, 0], T) - 1) < 1e-9);
  assert.ok(Math.abs(pointTriangle([-3, -4, 0], T) - 5) < 1e-9);
  assert.equal(pointTriangle([0.5, 0.5, 0], T), 0);
});

test('the walker passes through glass, not fence fabric or a baked cutout', () => {
  const glass = { mat: 'Glass_Clear', cat: 'glass', node: 'Hall', alpha: 'BLEND', tex: false, cutout: false };
  assert.equal(passable(glass), true);
  assert.equal(passable({ ...glass, mat: 'chainlink_fence', cat: 'metal' }), false);
  assert.equal(passable({ ...glass, alpha: 'MASK', tex: true, cutout: true }), false);
  assert.equal(passable({ ...glass, alpha: 'OPAQUE' }), false);
});

test('a slab resting on a post under its face meets it; lifted half a metre it does not', () => {
  // a 4 m slab's underside at z 3 (two triangles) and a 20 cm post from 0 to 3 under it at (3, 1), away from the
  // slab's corners, edge middles and centroids (four sides)
  const slab = z => [[[0, 0, z], [4, 0, z], [4, 4, z]], [[0, 0, z], [4, 4, z], [0, 4, z]]];
  const ring = [[2.9, 0.9], [3.1, 0.9], [3.1, 1.1], [2.9, 1.1]], post = [];
  ring.forEach(([x, y], i) => {
    const [u, v] = ring[(i + 1) % 4];
    post.push([[x, y, 0], [u, v, 0], [u, v, 3]], [[x, y, 0], [u, v, 3], [x, y, 3]]);
  });
  const near = (lo, hi) => post.filter(t => [0, 1, 2].every(q => Math.max(...t.map(p => p[q])) >= lo[q] && Math.min(...t.map(p => p[q])) <= hi[q]));
  assert.ok(partGap(slab(3), near) < 0.02);
  assert.ok(partGap(slab(3.5), near) > 0.5);
});

test('an instanced tree foot is its lowest bark after the instance rotation and scale', () => {
  // bark (viewer frame, y up) from 1 m under its origin to 5 m over it, placed at 130 m, turned upside down
  // about x and scaled 2: the bark reaches 10 m under the translation
  const local = [0, -1, 0, 0, 5, 0, 0.3, 0, 0];
  const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  assert.deepEqual(instanceLow(local, I, [10, 130, -20]), [10, 20, 129]);
  const lo = instanceLow(local, I, [10, 130, -20], [1, 0, 0, 0], [2, 2, 2]);
  assert.ok(Math.abs(lo[2] - 120) < 1e-9 && Math.abs(lo[0] - 10) < 1e-9 && Math.abs(lo[1] - 20) < 1e-9);
});

test('a tree inside a building is found; one beside it, over it or with a branch under the eave is not (#243)', () => {
  const top = new Map(), z = 8; // a flat roof, 10 m square, 8 m over the ground
  addTop(top, [0, 0, z], [10, 0, z], [10, 10, z], 'hall'); addTop(top, [0, 0, z], [10, 10, z], [0, 10, z], 'hall');
  addTop(top, [20, 0, 0], [20, 10, 0], [20, 10, 8], 'wall'); // upright: no roof
  const column = (x, y) => Array.from({ length: 12 }, (_, i) => [x, y, i]); // points 0 to 11 m up
  const inside = shareUnderRoof(column(5, 5), 0, top);
  assert.ok(Math.abs(inside.share - 8 / 12) < 1e-9); // those at 0 to 7 m
  assert.equal(inside.name, 'hall');
  assert.equal(shareUnderRoof(column(13, 5), 0, top).share, 0);
  assert.equal(shareUnderRoof(column(9.6, 5), 0, top).share, 0); // within 1 m of the roof's edge
  assert.equal(shareUnderRoof(column(20, 5), 0, top).share, 0);
  assert.equal(shareUnderRoof(column(5, 5).map(([x, y, h]) => [x, y, h + 8]), 8, top).share, 0); // stands on the roof
});
