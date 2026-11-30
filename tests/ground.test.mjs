import { test } from 'node:test';
import assert from 'node:assert/strict';
import { walkable, scanDown, CLIMB } from '../viewer/ground-math.js';

// A column of surfaces under one point, highest first, as a ray straight down meets them.
const column = list => top => list.find(s => s.y < top) ?? null;
// #256, 9:15 readout: a walk at 134.5 m under a tree whose branches spread over it (bark at 139 m, 142 m)
const underTree = column([
  { y: 142, ny: 0.9, name: 'Tree_Oak_LOD1', cat: 'bark' },
  { y: 139, ny: 0.6, name: 'Bark_Oak', cat: 'bark' },
  { y: 134.5, ny: 1, name: 'ground', cat: 'concrete' },
]);
// #256, 9:16 readout: a walk at 136 m beside a building whose flat roof is at 150 m and wall face is steep
const besideBuilding = column([
  { y: 150, ny: 1, name: 'roof', cat: 'concrete' },
  { y: 136, ny: 1, name: 'ground', cat: 'concrete' },
]);

test('a ray through a tree crown reads the walk under it, never the branches', () => {
  assert.equal(scanDown(underTree, 1000), 134.5);
  assert.equal(scanDown(underTree, 134.5 + CLIMB), 134.5);
});

test('read from a walker\'s height plus CLIMB, a roof over the point is never reached', () => {
  assert.equal(scanDown(besideBuilding, 136 + CLIMB), 136);
  // from the sky the roof is the first walkable surface: why every walker read starts from its own height
  assert.equal(scanDown(besideBuilding, 1000), 150);
});

test('walls and banks steeper than the walker can climb are not ground', () => {
  assert.equal(walkable({ ny: 0.2, name: 'wall', cat: 'brick' }), false);
  assert.equal(walkable({ ny: 0.45, name: 'bank', cat: 'grass' }), true);
  assert.equal(scanDown(column([{ y: 140, ny: 0.1 }, { y: 135, ny: 1 }]), 141), 135);
});

test('nothing walkable below is null', () => {
  assert.equal(scanDown(column([{ y: 140, ny: 0.9, name: 'T_Maple' }]), 141), null);
  assert.equal(scanDown(column([]), 141), null);
});
