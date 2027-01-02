import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ASTRAY, inOrder, straighten, underSeam } from '../tools/web-export/normals.mjs';

// a flat square, its south edge with a face down from it, as the scripted ground hangs one from its outline
const P = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [0, 0, -0.6], [4, 0, -0.6]];
const FLAT = [0, 1, 2, 0, 2, 3], FACE = [4, 5, 1, 4, 1, 0];
const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 1e-6);

test('a flat piece whose edge leans toward the face under it is lit as flat again, and the face keeps its own light', () => {
  const lean = [0, -0.8, 0.6], up = [0, 0, 1], south = [0, -1, 0];
  const { N, from, tris } = straighten(P, [lean, lean, up, up, south, south], [...FLAT, ...FACE]);
  for (const i of tris.slice(0, 6)) assert.ok(near(N[i], up), 'flat');
  // the face used the same two corners: it gets copies of its own, with the light they had
  const face = tris.slice(6);
  assert.deepEqual(face.map(i => from[i]), FACE);
  for (const i of face.filter(i => from[i] < 2)) assert.ok(near(N[i], lean), 'face');
  assert.equal(from.length, 8); // two corners more, no other copy
});

test('a corner that a cut left leaning is put right without a copy when no steep piece uses it', () => {
  const { N, from } = straighten(P, [[0.99, 0, 0.1], [0, 0, 1], [0, 0, 1], [0, 0, 1], [0, -1, 0], [0, -1, 0]], FLAT);
  assert.ok(near(N[0], [0, 0, 1]));
  assert.equal(from.length, 6);
});

test('a fold between two lying pieces keeps its smooth light', () => {
  const Q = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [0, 8, 1.6], [4, 8, 1.6]], l = Math.hypot(0.4, 2), fold = [0, -0.4 / l, 2 / l];
  const { changed } = straighten(Q, [[0, 0, 1], [0, 0, 1], fold, fold, [0, -0.3714, 0.9285], [0, -0.3714, 0.9285]], [0, 1, 2, 0, 2, 3, 3, 2, 5, 3, 5, 4]);
  assert.equal(changed, 0);
});

test('two corners in one place, on two materials, get the same light', () => {
  const Q = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 0, 0], [4, 4, 0], [0, 4, 0]], bad = [-1, 0, 0];
  const { N } = straighten(Q, [bad, bad, bad, bad, bad, bad], [0, 1, 2, 3, 4, 5]);
  for (const n of N) assert.ok(near(n, [0, 0, 1]));
});

test('a flat lawn at the top of a steep bank is lit flat: a sharp fold is an edge', () => {
  const Q = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [0, -1, -1.2], [4, -1, -1.2]], l = Math.hypot(1, 1.2), bank = [0, -1.2 / l, 1 / l];
  const lean = [0, -0.45, 0.893], { N, tris } = straighten(Q, [lean, lean, [0, 0, 1], [0, 0, 1], bank, bank], [0, 1, 2, 0, 2, 3, 4, 5, 1, 4, 1, 0]);
  for (const i of tris.slice(0, 6)) assert.ok(near(N[i], [0, 0, 1]));
  for (const i of tris.slice(6)) assert.ok(near(N[i], bank));
});

test('the face hidden under a seam is lit as the ground is; the front of a step and a wall under a deck are not', () => {
  const south = (x, y) => (y > 0 ? [0] : []), a = [4, 0, 0], b = [0, 0, 0], c = [0, 0, -0.6];
  const seam = z => (x, y) => (y > 0 ? south(x, y) : [z]);
  assert.ok(underSeam(a, b, c, seam(0.002)));
  assert.ok(underSeam(a, b, c, seam(-0.002)));
  assert.ok(!underSeam(a, b, c, seam(-0.15))); // a kerb's face
  assert.ok(!underSeam(a, b, c, south)); // open ground beside it
  assert.ok(!underSeam(a, b, c, (x, y) => (y > 0 ? [0, 5] : [-0.15, 5]))); // a kerb under a deck
  const up = [0, 0, 1], side = [0, -1, 0], { N, from, tris } = straighten(P, [up, up, up, up, side, side], [...FLAT, ...FACE], () => true);
  assert.equal(from.length, 6);
  for (const i of tris) assert.ok(near(N[i], up));
});

test('rough terrain keeps its light, but for a corner lit from a fold\'s underside', () => {
  const rough = [0.4, 0, 0.9165], under = [0, -0.67, -0.74];
  const { N, changed } = straighten(P, [rough, under, [0, 0, 1], [0, 0, 1], [0, -1, 0], [0, -1, 0]], FLAT, undefined, ASTRAY);
  assert.equal(changed, 1);
  assert.ok(near(N[0], rough) && near(N[1], [0, 0, 1]));
});

test('corners are numbered in the order of their first use', () => assert.deepEqual(inOrder([2, 0, 3, 3, 0, 5], 6), [2, 0, 3, 5, 1, 4]));
