import { test } from 'node:test';
import assert from 'node:assert/strict';
import { clusters, humpOverGround, indexWalls, outside, passable, pointTriangle } from '../tools/web-export/sweep_geom.mjs';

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
