import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { loose, overhangs, TILES } from '../tools/web-export/loose.mjs';

const flat = (z, name = 'Terrain_LiDAR_DTM_1m_pf') => () => [[z, name]];

test('a thread of the old terrain over a valley goes, one that lies on the ground stays', () => {
  const t = [[0, 0, 10], [60, 0, 8], [60, 0.2, 8]];
  assert.equal(loose(...t, flat(2)), 'thread');
  assert.equal(loose(...t, x => [[9.7 - x / 30, 'Terrain_LiDAR_DTM_1m_pf']]), null);
  assert.equal(loose([0, 0, 10], [60, 0, 8], [60, 6, 8], flat(2)), null, 'a wide triangle is ground');
  assert.equal(loose(...t, x => (x > 40 ? [[2, 'Terrain_LiDAR_DTM_1m_pf']] : [])), 'thread', 'no ground under its middle');
  assert.equal(loose(...t, (x, y) => (y > 0.3 ? [[10 - x / 30, 'Terrain_LiDAR_DTM_1m_pf']] : flat(2)())), null, 'the edge of a terrace: without it there is a crack');
});

test('a small piece over newer ground stays: all of them lie inside buildings, where no visitor sees them', () => {
  assert.equal(loose([0, 0, 5], [1, 0, 5], [0, 1, 5], flat(3, 'OK_Schmitt_entrance_walk_lawn_embankment')), null);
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

test('the ground of every tile counts: only the land outside the campus is left out', () => {
  for (const f of ['t_0_0.glb', 'context.glb', 'sw_t_-2_9.glb', 'sw_eastbankpapa_t_0_0.glb', 'a_b_c_t_1_5.glb']) assert.ok(TILES.test(f), f);
  const out = readdirSync(new URL('../models/main/', import.meta.url)).filter(f => f.endsWith('.glb') && !TILES.test(f));
  assert.deepEqual(out.sort(), ['far_houses.glb', 'plain.glb', 'skirt.glb', 'skyline.glb']);
});

test('the old edge\'s apron goes only where other ground lies at all of it and is lower somewhere', () => {
  const t = [[0, 0, 5], [20, 0, 5], [0, 20, 5]], own = [5, 'WS60_terrain_edge_apron'];
  assert.equal(overhangs(...t, () => [own, [2, 'WJ_south_gully_LiDAR_patch']]), true);
  assert.equal(overhangs(...t, x => [own, [x < 5 ? 2 : 9, 'WJ_south_gully_LiDAR_patch']]), true, 'it cuts through a slope');
  assert.equal(overhangs(...t, () => [own, [9, 'WJ_south_gully_LiDAR_patch']]), false, 'wholly under the ground');
  assert.equal(overhangs(...t, x => (x < 17 ? [own, [2, 'WJ_south_gully_LiDAR_patch']] : [own])), false, 'the real edge of the campus');
});
