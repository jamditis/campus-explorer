import test from 'node:test';
import assert from 'node:assert/strict';
import { CLEAR, DEEP, isPatch, LOWEST, sinkUnder } from '../tools/web-export/skirtunder.mjs';

// far ground of two triangles, 10 m wide, at 100.5 m; the patch covers x < 8 at 100 m, with a place each metre
const land = () => [[0, 0, 100.5], [10, 0, 100.5], [10, 10, 100.5], [0, 0, 100.5], [10, 10, 100.5], [0, 10, 100.5]], tris = [0, 1, 2, 3, 4, 5];
const top = x => (x < 8 ? 100 : null), spots = []; for (let x = 0; x < 8; x++) for (let y = 0; y <= 10; y++) spots.push([x, y, 100]);

test('the far ground goes under a patch, its corners beside the patch stay, and corners at one place stay together', () => {
  const P = land(), { moved, most } = sinkUnder(P, tris, spots.filter(([x]) => x < 5), top);
  assert.ok(moved > 0 && most <= LOWEST + 0.5 + 1e-9, `${most} m`); assert.deepEqual(P[0], P[3]); assert.ok(P[0][2] <= 100 - CLEAR);
  for (const i of [1, 2, 4]) assert.equal(P[i][2], 100.5, 'beside the patch the land stays');
  assert.ok(P.every(p => p[2] >= 100 - LOWEST - 1e-9), 'no corner falls deep');
});
test('what lies clear of the patch already, or stands far over it, stays', () => {
  for (const z of [100 - DEEP, 100 - CLEAR - 0.01, 104]) { const P = land().map(([x, y]) => [x, y, z]), was = structuredClone(P); assert.equal(sinkUnder(P, tris, spots, () => 100).moved, 0); assert.deepEqual(P, was); }
});
test('patches inside the campus count, the aprons at its edge do not', () => {
  for (const n of ['WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED', 'WS230_NE_east_gap_fill_3DEP_UNVERIFIED', 'RZ2_SC_LiDAR_ground_patch_UNVERIFIED']) assert.ok(isPatch(n), n);
  for (const n of ['WS60_terrain_edge_apron_LiDAR_to_skirt', 'MH_terrain_apron_3m', 'Context_skirt_3DEP_ortho_4km', 'Terrain_LiDAR_DTM_1m', 'SW_ground_streets_lawn_1_2']) assert.ok(!isPatch(n), n);
});
