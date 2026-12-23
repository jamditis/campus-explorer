import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { beyond, isFiller, goes, OLD, EDGE, inSquare, isProxy, replaced, clearOf, TWICE } from '../tools/web-export/farcut_rules.mjs';

// a wall as triangles, model frame: x east, y north, z up
function wall(x0, y0, x1, y1, z0, z1) {
  return [x0, y0, z0, x1, y1, z0, x1, y1, z1, x0, y0, z0, x1, y1, z1, x0, y0, z1];
}

test('beyond: a mesh counts as super distant only when all its corners are past the distance in plan', () => {
  assert.equal(beyond(wall(10500, -300, 12000, 400, 0, 50), 10000), true);
  assert.equal(beyond(wall(9000, 5000, 12000, 6000, 0, 50), 10000), true); // nearest corner 10.3 km
  assert.equal(beyond(wall(-2000, 0, 25000, 0, 0, 50), 10000), false); // reaches the campus
  assert.equal(beyond(wall(9000, -100, 9500, 100, 0, 50), 10000), false);
  // towers on an arc 12 km out: their box reaches within 9 km, their corners do not
  assert.equal(beyond([...wall(12000, 0, 12000, 10, 0, 50), ...wall(0, -12000, 10, -12000, 0, 50)], 10000), true);
  assert.equal(beyond([], 10000), false);
});

test('buildings past the distance go, ground never does, and the flat stand-in of before goes wherever it lies', () => {
  const far = wall(17000, -9000, 17100, -9000, 0, 300), near = wall(2000, -900, 2100, -900, 0, 30);
  assert.equal(goes('BD_manhattan_blocks', 'blocks', far, 10000), true);
  assert.equal(goes('BD_town_houses', 'houses', near, 10000), false);
  for (const n of ['BD_farfield_3DEP_ortho', 'WS60_terrain_edge', 'Roads_OSM_far', 'skirt_outer']) {
    assert.equal(goes(n, 'x', far, 10000), false, n);
    assert.equal(goes('x', n, far, 10000), false, n);
  }
  assert.equal(goes(OLD, OLD, near, 10000), true);
});

test('isFiller names the far-field filler the viewer hides in context.glb (look.js FILLER), by mesh name', () => {
  for (const n of ['WS62_crown_broad', 'WS62_crown_tall', 'MID_street_trunk_mesh_20261015ah', 'Icosphere.001', 'Icosphere001']) assert.equal(isFiller(n), true, n);
  for (const n of ['Icosphere', 'Icosphere.002', 'Tree_WS62_crown_x', 'MID_lod1_20261014ad_003', '']) assert.equal(isFiller(n), false, n);
});

test('what plain.glb draws from real outlines goes from the context tile: masts, two towers, the boxes past the campus square', () => {
  for (const n of ['MID_WPAT_tower_11357251874', 'MID_Country_Club_Towers_1']) assert.equal(replaced(n), true, n);
  for (const n of ['MID_streets_far', 'BD_farfield_3DEP_ortho', 'WPAT', '']) assert.equal(replaced(n), false, n);
  for (const n of ['Cube', 'Cube.005', 'Cube005', 'HG2_roof_fixed_20261014ad_me']) assert.equal(isProxy(n), true, n);
  for (const n of ['Cube_wall', 'Icosphere', 'Tree_WhitePine_LOD1.001', 'Roof_vent']) assert.equal(isProxy(n), false, n);
  assert.deepEqual(inSquare([[1500, -900], [2400, -900], [-300, -1990], [EDGE, 0]]), [0, 3]);
  // the tool that builds plain.glb leaves the same square alone
  const py = readFileSync(new URL('../tools/skyline/plain.py', import.meta.url), 'utf8');
  assert.equal(+py.match(/^EDGE = ([\d.]+)/m)[1], EDGE);
});

test('the apartment tower that plain.glb draws goes from the houses, its neighbours stay', () => {
  const [x0, y0, x1, y1] = TWICE, at = [[x0 + 2, y0 + 2], [x1 - 2, y0 + 2], [x1 - 2, y1 - 2], [x0 + 3, y1 + 1], [x0 + 5, y1 + 1], [x0 + 3, y1 + 12]];
  assert.deepEqual(clearOf([0, 1, 2, 3, 4, 5, 2, 3, 4], i => at[i]), [3, 4, 5, 2, 3, 4]);
});
