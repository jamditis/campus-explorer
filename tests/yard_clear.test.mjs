import test from 'node:test';
import assert from 'node:assert/strict';
import { KINDS, kindOf, makeMask, coverKind, refuse } from '../tools/web-export/yard_clear.mjs';

const k = name => KINDS.findIndex(c => c.name === name);
const square = (mask, x0, z0, x1, z1, kind) => { mask.paint([x0, z0, x1, z0, x1, z1], kind); mask.paint([x0, z0, x1, z1, x0, z1], kind); };
const none = () => null;

test('kindOf: tile meshes by name; far field and trees are not campus', () => {
  assert.equal(KINDS[kindOf(['Sprague_field', 'Soccer_pitch_turf', 'Turf'])].name, 'pitch');
  assert.equal(KINDS[kindOf(['WS74_cogen_lot_asphalt', null, 'Asphalt'])].name, 'road');
  assert.equal(KINDS[kindOf(['Footpaths_OSM', 'Footpaths_OSM', 'Paving_concrete'])].name, 'path');
  assert.equal(KINDS[kindOf(['Terrain_LiDAR_DTM_1m', '', 'Ground_ortho_grass'])].name, 'ground');
  assert.equal(KINDS[kindOf(['Pond_south', '', 'Water'])].name, 'water');
  assert.equal(KINDS[kindOf(['Dickson Hall', 'dk_shell', 'Brick'])].name, 'building');
  assert.equal(kindOf(['BD_farfield_3DEP_ortho', 'TS_farfield_skirt_hole']), -1);
  assert.equal(kindOf(['', 'Tree_PinOak_LOD1', 'Leaf_PinOak']), -1);
  assert.equal(KINDS[kindOf(['SW_ground_streets_asphalt_0_0_UNVERIFIED', '', 'SW_asphalt_base'])].name, 'road'); // a street is not a tree
});

test('refuse: every tree on or over a campus shape goes, one clear of them stays', () => {
  const mask = makeMask(500);
  square(mask, 0, 0, 100, 60, k('pitch'));
  square(mask, 200, 0, 230, 30, k('building'));
  square(mask, 300, 0, 306, 200, k('road'));
  square(mask, 400, 0, 402, 200, k('path'));
  // a tree on each shape, and on the pitch's and the building's edge with only its crown over them
  assert.equal(refuse(mask, none, 50, 30, 4), 'pitch');
  assert.equal(refuse(mask, none, -3, 30, 4), 'pitch'); // trunk 3 m off the pitch, crown 4 m
  assert.equal(refuse(mask, none, 215, 15, 4), 'building');
  assert.equal(refuse(mask, none, 233, 15, 4), 'building');
  assert.equal(refuse(mask, none, 303, 100, 4), 'road');
  assert.equal(refuse(mask, none, 401, 100, 4), 'path');
  // a crown may lean over a road or a path, not a trunk stand in one
  assert.equal(refuse(mask, none, 310, 100, 4), null);
  assert.equal(refuse(mask, none, 405, 100, 4), null);
  assert.equal(refuse(mask, none, -20, -20, 4), null);
});

test('refuse: the land-cover map\'s paved ground at the trunk and water under the crown', () => {
  const mask = makeMask(100);
  const cover = (x, z) => (x > 50 ? 'water' : z > 50 ? 'paved' : null);
  assert.equal(refuse(mask, cover, 0, 60, 4), 'paved');
  assert.equal(refuse(mask, cover, 47, 0, 4), 'water');
  assert.equal(refuse(mask, cover, 0, 0, 4), null);
});

test('coverKind: landcover.py palette colours, with noise', () => {
  assert.equal(coverKind(104, 104, 104), 'paved'); // parking
  assert.equal(coverKind(84, 83, 88), 'paved'); // road
  assert.equal(coverKind(58, 78, 92), 'water');
  assert.equal(coverKind(61, 80, 97), 'water');
  for (const c of [[88, 104, 62], [44, 60, 34], [84, 98, 62], [92, 118, 60], [98, 122, 64]]) assert.equal(coverKind(...c), null, String(c));
});

test('refuse: a path narrower than a grid cell is painted all along', () => {
  const mask = makeMask(200);
  square(mask, 0, 0, 0.8, 100, k('path'));
  assert.equal(refuse(mask, none, 0.4, 50, 4), 'path');
  assert.equal(refuse(mask, none, 0.4, 97, 4), 'path');
});
