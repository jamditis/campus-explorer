import test from 'node:test';
import assert from 'node:assert/strict';
import { loose } from '../tools/web-export/loose.mjs';

const flat = (z, name = 'Terrain_LiDAR_DTM_1m_pf') => () => [[z, name]];

test('a thread of the old terrain over a valley goes, one that lies on the ground stays', () => {
  const t = [[0, 0, 10], [60, 0, 8], [60, 0.2, 8]];
  assert.equal(loose(...t, flat(2)), 'thread');
  assert.equal(loose(...t, x => [[9.7 - x / 30, 'Terrain_LiDAR_DTM_1m_pf']]), null);
  assert.equal(loose([0, 0, 10], [60, 0, 8], [60, 6, 8], flat(2)), null, 'a wide triangle is ground');
  assert.equal(loose(...t, x => (x > 40 ? [[2, 'Terrain_LiDAR_DTM_1m_pf']] : [])), 'thread', 'no ground under its middle');
  assert.equal(loose(...t, (x, y) => (y > 0.3 ? [[10 - x / 30, 'Terrain_LiDAR_DTM_1m_pf']] : flat(2)())), null, 'the edge of a terrace: without it there is a crack');
});

test('a piece of old terrain in the air over newer lawn goes, but not over a building or under a cover', () => {
  const t = [[0, 0, 5], [1, 0, 5], [0, 1, 5]];
  assert.equal(loose(...t, flat(3, 'OK_Schmitt_entrance_walk_lawn_embankment')), 'flap');
  assert.equal(loose(...t, flat(4.5, 'OK_Schmitt_entrance_walk_lawn_embankment')), null, 'half a metre over it');
  assert.equal(loose(...t, flat(3, 'QJ_NE_seam_fill_UNVERIFIED')), null, 'a fill below the edge of the old terrain');
  assert.equal(loose(...t, flat(3, 'SW_Speech_Building_hall')), null);
  assert.equal(loose(...t, flat(3)), null, 'over old terrain: which of the two is right is not known');
  assert.equal(loose(...t, () => [[3, 'SW_ground_core_lawn_0_0'], [7, 'SW_ground_core_lawn_0_0']]), null);
});

test('a sheet that stands free goes, a bank with ground behind it stays', () => {
  const t = [[0, 0, 0], [3, 0, 0], [0, 0.2, 3]];
  assert.equal(loose(...t, flat(0)), 'sheet');
  assert.equal(loose(...t, (x, y) => [[y > 0.07 ? 3 : 0, 'Terrain_LiDAR_DTM_1m_pf']]), null);
  assert.equal(loose(...t, () => []), null, 'no ground beside it: not known');
  const low = [[0, 0, 3.5], [2, 0, 3.5], [1, 0.02, 4]];
  assert.equal(loose(...low, flat(0)), 'sheet', 'half a metre high, but high over the ground');
  assert.equal(loose(...low, flat(3.45)), null, 'half a metre high, on the ground');
});
