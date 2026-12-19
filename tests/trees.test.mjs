import test from 'node:test';
import assert from 'node:assert/strict';
import { farCells, FAR_CELL } from '../viewer/trees-math.js';

// far trees: [x, y, z, crown radius, height] per tree, three.js axes
const A = new Float32Array([
  10, 100, 10, 3, 9, // cell 0,0
  490, 100, 20, 3, 9, // cell 0,0
  510, 100, 20, 3, 9, // cell 1,0
  -10, 100, -600, 3, 9, // cell -1,-2
  20, 100, 30, 3, 9, // cell 0,0
]);

test('far trees are grouped in square cells of FAR_CELL metres, each tree once, in input order', () => {
  assert.equal(FAR_CELL, 500);
  const cells = farCells(A);
  assert.deepEqual([...cells.keys()].sort(), ['-1,-2', '0,0', '1,0']);
  assert.deepEqual(cells.get('0,0'), [0, 1, 4]);
  assert.deepEqual(cells.get('1,0'), [2]);
  assert.deepEqual(cells.get('-1,-2'), [3]);
  assert.equal([...cells.values()].flat().length, 5);
});

test('a cell size can be given, and an empty or ragged array gives no cells', () => {
  assert.equal(farCells(A, 2000).size, 2); // -600 falls in the cell below zero
  assert.equal(farCells(new Float32Array(0)).size, 0);
  assert.equal(farCells(new Float32Array(4)).size, 0);
});

test('a stand-in record gives the far tree trees.js draws: crown, base, trunk, height, culling radius', async () => {
  const { standIn, STAND_IN } = await import('../viewer/trees-math.js');
  assert.equal(STAND_IN, 13);
  // crown centre (0, 10, 0), half-size 3 x 4 x 2, base at y 0, half height 7, colour
  const a = new Float32Array([5, 5, 5, 1, 1, 1, 5, 4, 5, 1, 0, 0, 0, 0, 10, 0, 3, 4, 2, 0, 0, 0, 7, 0.1, 0.2, 0.3]);
  const t = standIn(a, 1);
  assert.deepEqual(t.c, [0, 10, 0]);
  assert.deepEqual(t.s.map(v => +v.toFixed(4)), [2.85, 3.8, 1.9]);
  assert.deepEqual(t.base, [0, 0, 0]);
  assert.equal(+t.trunkH.toFixed(4), 7.6); // 10 - 4 * 0.6
  assert.equal(t.h, 14);
  assert.equal(t.rad, 7); // the half height is the largest
  assert.equal(standIn(a, 0).trunkH, 0.5); // a low crown keeps a 0.5 m trunk (the film's clearance)
});

test('a far-tree card shows the baked view nearest the eye, turned with its tree', async () => {
  const { frameFor, TREE_AZ, TREE_EL } = await import('../viewer/treecards-math.js');
  const s = Math.SQRT1_2;
  assert.equal(frameFor([0, 0, 1], 0), 0); // level, from +z: the first picture
  assert.equal(frameFor([1, 0, 0], 0), 2); // from +x: a quarter turn, 1.5 steps of 60 degrees rounds up
  assert.equal(frameFor([0, s, s], 0), TREE_AZ); // 45 degrees up: the overview row (36)
  assert.equal(frameFor([0, 0.99, 0.14], 0), 2 * TREE_AZ); // from above: the top row
  assert.equal(frameFor([0, 0, 1], Math.PI / 3), TREE_AZ - 1); // the tree turned one step: the picture one step back
  assert.equal(TREE_EL.length * TREE_AZ, 18);
});

test('a tree with no species borrows a broadleaf, the same one every time; a few trees turn', async () => {
  const { borrowSpecies, hash2, cardTint } = await import('../viewer/treecards-math.js');
  const sp = ['AmericanBeech', 'NorwaySpruce', 'RedMaple', 'WhitePine'].map(name => ({ name }));
  for (const h of [0, 0.3, 0.6, 0.99]) assert.ok([0, 2].includes(borrowSpecies(sp, h)));
  assert.equal(borrowSpecies(sp.slice(1, 2), 0.5), 0); // only a conifer baked: that one
  assert.equal(hash2(12.5, -40), hash2(12.5, -40));
  assert.ok(hash2(12.5, -40) >= 0 && hash2(12.5, -40) < 1);
  let turning = 0; for (let i = 0; i < 1000; i++) { const [r, g] = cardTint(hash2(i, 7), 0.5); if (r > g) turning++; }
  assert.ok(turning > 80 && turning < 170, `${turning} of 1000 turning`);
});

test('the baked atlas was made with the frame layout the viewer reads', async () => {
  const { TREE_AZ, TREE_EL, TREE_FRAME } = await import('../viewer/treecards-math.js');
  const { readFileSync } = await import('node:fs');
  const meta = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url)));
  assert.equal(meta.az, TREE_AZ); assert.deepEqual(meta.el, TREE_EL); assert.equal(meta.frame, TREE_FRAME);
  assert.deepEqual(meta.grid, [TREE_AZ * TREE_EL.length, meta.species.length]);
  for (const s of meta.species) assert.ok(s.r > 0.4 && s.r < 1.5 && Number.isFinite(s.yaw0), s.name);
});
