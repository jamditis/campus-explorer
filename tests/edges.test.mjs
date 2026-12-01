import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DROP, PAST, STEP, drop, openEdges, outward } from '../tools/web-export/edges.mjs';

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
