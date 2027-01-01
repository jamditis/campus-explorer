import { test } from 'node:test';
import assert from 'node:assert/strict';
import { walkable, scanDown, groundAhead, surfacesDown, glideFrom, CLIMB, BUILT, TOWN_LAND, landIn } from '../viewer/ground-math.js';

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

test('the ground ahead: a steep walkable slope still climbs, a roof overhead is still out of reach', () => {
  // a 45 degree slope (normal y 0.71, walkable): 2 m on it rises 2 m, more than CLIMB. The surface is one-sided,
  // so a ray that starts under it passes through to the terrain 10 m below (a cut, a basement)
  const slope = column([{ y: 102, ny: 0.71, name: 'ground' }, { y: 90, ny: 1, name: 'ground' }]);
  const under = top => (top <= 102 ? column([{ y: 90, ny: 1 }])(top) : slope(top));
  assert.equal(groundAhead(top => scanDown(under, top), 100, 2), 102);
  // nothing at all under the near read (the slope's edge of the model): read again from over the steepest rise
  const edge = top => (top <= 102 ? null : { y: 102, ny: 0.71, name: 'ground' });
  assert.equal(groundAhead(top => scanDown(edge, top), 100, 2), 102);
  // the second read reaches a canopy roof 5 m up over the slope's top: the slope under it is the ground
  const roofed = top => (top <= 102 ? null : top <= 105 ? { y: 102, ny: 0.71, name: 'ground' } : { y: 105, ny: 1, name: 'canopy' });
  assert.equal(groundAhead(top => scanDown(roofed, top), 100, 2), 102);
  // level walk beside a 14 m roof: the first read is good, so the roof is never read
  assert.equal(groundAhead(top => scanDown(besideBuilding, top), 136, 2), 136);
});

test('every walkable level under a point, highest first, trees and walls passed through', () => {
  const deck = column([
    { y: 141, ny: 1, name: 'roof' }, { y: 139, ny: 0.8, name: 'Tree_Oak' },
    { y: 137, ny: 1, name: 'deck2' }, { y: 135, ny: 0.1, name: 'wall' }, { y: 133.5, ny: 1, name: 'deck1' }, { y: 130, ny: 1, name: 'ground' },
  ]);
  assert.deepEqual(surfacesDown(deck, 1000), [141, 137, 133.5, 130]);
});

test('follow me glides from the chosen storey, or from the higher of the two on one storey', () => {
  assert.equal(glideFrom(130, null), 130);
  assert.equal(glideFrom(130, 137), 137, 'up to a deck');
  assert.equal(glideFrom(137, 130), 130, 'down to the ground');
  assert.equal(glideFrom(131, 130), 131, 'downhill between fixes: from the feet, never under the slope');
  assert.equal(glideFrom(130, 131.5), 131.5, 'uphill between fixes');
});

test('the land under a point is told by its sheets: close ones are one ground, a deck with room under it is not', () => {
  assert.equal(landIn([100], 104), 100);
  assert.equal(landIn([100], 90), 100, 'sunk into it: the ground is above');
  assert.equal(landIn([102, 100], 100.5), 102, 'a far sheet just under the terrain is the same ground');
  assert.equal(landIn([102, 100], 90), 102, 'and from far under both');
  assert.equal(landIn([106, 100], 101.5), 100, 'under a bridge the road is the ground');
  assert.equal(landIn([106, 100], 107), 106, 'over it the bridge is');
  assert.equal(landIn([], 100), null);
});

test('what was built is told from the land, whatever the land is called', () => {
  for (const name of ['SW_ground_quads_lawn_-1_0', 'Terrain_LiDAR_DTM_1m_pf_1', 'M3b_north_LiDAR_DTM_1m_west_rail_corridor_UNVERIFIED_seam_mesh', 'WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED', 'Context_skirt_lite_3']) assert.ok(!BUILT.test(name), name);
  for (const name of ['SW_Blanton_Hall_ground_walls001', 'SW_Richardson_Hall_ground_entrance_1', 'SW_Red_Hawk_Deck_levels_slabs_UNVERIFIED', 'far_houses_osm']) assert.ok(BUILT.test(name), name);
});

test('in a town only its ground meshes are land: no roof, wall, trim or prop box', () => {
  for (const name of ['BF_city_lawn_0_0', 'BF_SW_asphalt_painted_bloomfield_UNVERIFIED', 'BF_walk_squares_UNVERIFIED_1_0', 'BF_far_lawn_UNVERIFIED', 'BF_kerb_UNVERIFIED', 'BF_platform_asphalt']) assert.ok(TOWN_LAND.test(name), name);
  for (const name of ['BF_roof_concrete_0_0', 'BF_wall_brick', 'BF_trim_metal', 'BF_station_canopy', 'BF_fence_wall_8a4636', 'BF_platform_edge', 'BF_rail_steel', 'prop_solids']) assert.ok(!TOWN_LAND.test(name), name);
  assert.ok(BUILT.test('prop_solids'));
});
