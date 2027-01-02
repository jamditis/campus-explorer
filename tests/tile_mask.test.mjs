import test from 'node:test';
import assert from 'node:assert/strict';
import { KINDS, kindOf, makeMask } from '../tools/web-export/tile_mask.mjs';

const k = name => KINDS.findIndex(c => c.name === name);
const square = (mask, x0, z0, x1, z1, kind) => { mask.paint([x0, z0, x1, z0, x1, z1], kind); mask.paint([x0, z0, x1, z1, x0, z1], kind); };

test('kindOf: tile meshes by name; far field and trees are not campus', () => {
  assert.equal(KINDS[kindOf(['Sprague_field', 'Soccer_pitch_turf', 'Turf'])].name, 'pitch');
  assert.equal(KINDS[kindOf(['WS74_cogen_lot_asphalt', null, 'Asphalt'])].name, 'road');
  assert.equal(KINDS[kindOf(['Footpaths_OSM', 'Footpaths_OSM', 'Paving_concrete'])].name, 'path');
  assert.equal(KINDS[kindOf(['Terrain_LiDAR_DTM_1m', '', 'Ground_ortho_grass'])].name, 'ground');
  assert.equal(KINDS[kindOf(['Pond_south', '', 'Water'])].name, 'water');
  assert.equal(KINDS[kindOf(['Dickson Hall', 'dk_shell', 'Brick'])].name, 'building');
  for (const name of ['VR_wall_concrete_0', 'VR_roof_concrete_0', 'VR_trim_concrete_0']) assert.equal(KINDS[kindOf([name, name, 'Concrete'])].name, 'building');
  assert.equal(kindOf(['BD_farfield_3DEP_ortho', 'TS_farfield_skirt_hole']), -1);
  assert.equal(kindOf(['', 'Tree_PinOak_LOD1', 'Leaf_PinOak']), -1);
  assert.equal(KINDS[kindOf(['SW_ground_streets_asphalt_0_0_UNVERIFIED', '', 'SW_asphalt_base'])].name, 'road'); // a street is not a tree
});

test('the mask: what is painted under a place, and what lies within a reach of it', () => {
  const mask = makeMask(500), pitch = 1 << k('pitch'), house = 1 << k('building');
  square(mask, 0, 0, 100, 60, k('pitch')); square(mask, 200, 0, 230, 30, k('building'));
  assert.equal(mask.at(50, 30), pitch); assert.equal(mask.at(215, 15), house); assert.equal(mask.at(-20, -20), 0); assert.equal(mask.at(900, 0), 0);
  assert.equal(mask.near(-3, 30, 4), pitch); assert.equal(mask.near(233, 15, 4), house); assert.equal(mask.near(-20, -20, 4), 0);
});

test('a path narrower than a grid cell is painted all along', () => {
  const mask = makeMask(200); square(mask, 0, 0, 0.8, 100, k('path'));
  for (const z of [1, 50, 97]) assert.equal(mask.near(0.4, z, 1), 1 << k('path'));
});
