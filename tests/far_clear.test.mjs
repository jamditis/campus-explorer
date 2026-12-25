// What of the town a campus tile has built too (tools/web-export/far_clear.mjs): no house and no tree stands twice.
import test from 'node:test';
import assert from 'node:assert/strict';
import { besideTrees, footOn, houseTaken, housesOf, OWN, areaTile, treeTaken } from '../tools/web-export/far_clear.mjs';
import { KINDS, makeMask } from '../tools/web-export/tile_mask.mjs';

const kind = name => KINDS.findIndex(k => k.name === name);
const square = (mask, x0, z0, x1, z1, k) => { mask.paint([x0, z0, x1, z0, x1, z1], k); mask.paint([x0, z0, x1, z1, x0, z1], k); };
/** A box with a flat roof that reaches out 0.35 m over its walls, as farhouse.py makes a block: walls and roof share no corner. */
function block(P, I, x0, z0, x1, z1, top = 6) {
  const quad = q => { const n = P.length / 3; P.push(...q.flat()); I.push(n, n + 1, n + 2, n, n + 2, n + 3); }, o = 0.35, at = [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
  at.forEach(([x, z], i) => { const [u, w] = at[(i + 1) % 4]; quad([[x, 0, z], [u, 0, w], [u, top, w], [x, top, z]]); });
  quad([[x0 - o, top, z0 - o], [x1 + o, top, z0 - o], [x1 + o, top, z1 + o], [x0 - o, top, z1 + o]]);
}

test('housesOf: a wing under the roof of its house belongs to it, a neighbour whose eaves touch does not', () => {
  const P = [], I = []; block(P, I, 0, 0, 10, 8); block(P, I, 9.5, 2, 15, 6, 4); block(P, I, 0, 8.6, 10, 16); block(P, I, 100, 0, 108, 8);
  const houses = housesOf(P, I).sort((a, b) => a.box[0] - b.box[0] || a.box[1] - b.box[1]);
  assert.equal(houses.length, 3); assert.deepEqual(houses.map(h => h.tris.length), [20, 10, 10]);
  assert.ok(houses[0].box[2] > 15 && houses[0].roof.length === 4);
});

test('houseTaken: a house on a tile\'s building goes, one beside it stays', () => {
  const P = [], I = [], mask = makeMask(200); block(P, I, 0, 0, 10, 10); const [h] = housesOf(P, I);
  assert.equal(houseTaken(mask, h), null);
  square(mask, 11, -20, 40, 20, kind('building')); assert.equal(houseTaken(mask, h), null); // a wall 1 m off
  square(mask, -20, -20, 30, 1, kind('ground')); assert.equal(houseTaken(mask, h), null); // the first model's lawn runs under the town
  square(mask, 3, 3, 9, 9, kind('building')); assert.equal(houseTaken(mask, h), 'building');
  const own = makeMask(200); square(own, 0, 0, 3, 10, OWN); assert.equal(houseTaken(own, h), null);
  square(own, 0, 0, 9, 10, OWN); assert.equal(houseTaken(own, h), 'own');
});

test('treeTaken: no trunk in a road, on a pitch or in a scripted area; its crown may reach over them', () => {
  const mask = makeMask(200); square(mask, 0, 0, 6, 100, kind('road')); square(mask, 20, 0, 60, 60, OWN); square(mask, -60, 0, -20, 60, kind('ground'));
  assert.equal(treeTaken(mask, 3, 50), 'road'); assert.equal(treeTaken(mask, 10, 50), null);
  assert.equal(treeTaken(mask, 30, 30), 'own'); assert.equal(treeTaken(mask, -30, 30), null);
});

test('besideTrees: a tree of a tile and the scan\'s are one where their crowns lie in each other', () => {
  const beside = besideTrees([[0, 0, 5]]);
  assert.ok(beside(3, 0, 4)); assert.ok(!beside(8, 0, 4)); assert.ok(!beside(30, 0, 4));
});

test('areaTile: the first model\'s tiles are not a scripted area\'s', () => {
  assert.deepEqual(['t_0_-1.glb', 'n_t_-2_3.glb', 'sw_t_-2_-1.glb', 'sw_trackbedmdpb_t_0_0.glb', 'context.glb', 'n_context.glb'].map(areaTile), [false, false, true, true, false, false]);
});

test('footOn: a house stands in the lower of the two lands, a stone no deeper than it must', () => {
  const house = [[0, 0], [9, 0], [9, 7], [0, 7]], stone = [[0, 0], [1, 0], [1, 0.3], [0, 0.3]];
  assert.equal(footOn([100, 99.5], house, 0.3), 99.2);
  assert.equal(footOn([100, 99.9], stone, 0.3), 99.7); assert.equal(footOn([100, 99.5], stone, 0.3), 99.5); assert.equal(footOn([100, 101], stone, 0.3), 99.7);
  assert.equal(footOn([null, null], stone, 0.3), null); assert.equal(footOn([100], stone, 0.3), 99.7); assert.equal(footOn([null, 100], house, 0.3), 99.7);
});
