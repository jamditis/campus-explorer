import test from 'node:test';
import assert from 'node:assert/strict';
import { fixCat, isSeeThroughSolid, isClearGlass, isDarkGlass, isTrim, shrubPart } from '../viewer/cat.js';

test('a category from the export is kept when nothing is known against it', () => {
  assert.equal(fixCat('WS27_curb_concrete_UNVERIFIED', 'concrete'), 'concrete');
  assert.equal(fixCat('SW_turf_painted_p013_0', 'turf'), 'turf');
  assert.equal(fixCat('SW_asphalt_painted_p009_1', 'asphalt'), 'asphalt');
});

test('known misfilings are corrected', () => {
  assert.equal(fixCat('WS172_lawn_fade_nostripe_WS175', 'glass'), 'grass');
  assert.equal(fixCat('WS187_Sprague_field_paint_white_UNVERIFIED', 'grass'), '');
  assert.equal(fixCat('KX_drive_concrete', 'asphalt'), 'concrete');
  assert.equal(fixCat('Bark_Maple', ''), 'bark');
  assert.equal(fixCat('Roof_barrel_tile_course', ''), 'rooftile');
});

test('synthetic turf the exporter filed as lawn is turf', () => {
  // Pittser Field (north model) and a strip of Sprague turf in the main model: the exporter's
  // grass rule matches "turf", and only SW_ names get the turf category
  assert.equal(fixCat('fs_turf', 'grass'), 'turf');
  assert.equal(fixCat('WS186_Sprague_artificial_turf_ortho2020_UNVERIFIEDtone', 'grass'), 'turf');
  // lawns stay lawn, field paint stays paint, fieldstone stays stone
  assert.equal(fixCat('CCOM_lawn_grass', 'grass'), 'grass');
  assert.equal(fixCat('BD_farfield_ortho_haze', 'grass'), 'grass');
  assert.equal(fixCat('turfgrass_lawn', 'grass'), 'grass');
  assert.equal(fixCat('fs_turf_line_paint', 'grass'), '');
  assert.equal(fixCat('hn_amphi_base_fieldstone', 'grass'), 'stone');
});

test('fence fabric and netting exported as glass are see-through metal', () => {
  assert.equal(fixCat('MH_chainlink_galv', 'glass'), 'metal');
  assert.equal(fixCat('fs_goal_net', 'glass'), 'metal');
  assert.equal(isSeeThroughSolid('MH_chainlink_galv', 'glass'), true);
  assert.equal(isSeeThroughSolid('SW_metal_chainlink_black', 'metal'), true);
});

test('#272: a decal (procedural mask, category decal) is see-through and never glass', () => {
  assert.equal(fixCat('PW_sill_drip_stain_UNVERIFIED', 'decal'), 'decal');
  assert.equal(isSeeThroughSolid('PW_sill_drip_stain_UNVERIFIED', 'decal'), true);
});

test('window and lamp glass, and see-through materials without a category, stay glass', () => {
  assert.equal(isSeeThroughSolid('CELS_win_glass_thin', 'glass'), false);
  assert.equal(isSeeThroughSolid('Glass_Lamp_Frosted', 'glass'), false);
  assert.equal(isSeeThroughSolid('some_unnamed_clear_thing', ''), false);
});

test('water of the scripted build is water, and nothing else that mentions water is', () => {
  assert.equal(fixCat('SW_water_base', 'water'), 'water');
  assert.equal(fixCat('SW_water_base', ''), 'water'); // an export without the water category
  assert.equal(fixCat('NA_water_bottle_clear_UNVERIFIED', 'glass'), 'glass');
  assert.equal(fixCat('CCM office water bottles (na)', ''), '');
});

test('clear glazing is told apart from screens, lenses and dark or frosted glass', () => {
  // inside a building with a real interior, clear glazing is drawn see-through (look.js)
  for (const n of ['SW_glass_window', 'SW_glass_interior_partition', 'NJ_entrance_glass_inside_low_r', 'CCOM_atrium_glass_interior', 'NA_water_bottle_clear_UNVERIFIED']) assert.equal(isClearGlass(n), true, n);
  for (const n of ['Dark_glass', 'NG_room_glass_dark', 'NG_frosted_glass', 'SW_glass_tvm_screen', 'NZ_projector_lens_glass_UNVERIFIED', 'OB_planter_charcoal_fibreglass', 'MW_monitor_glass', 'SW_glass_flood_lens']) assert.equal(isClearGlass(n), false, n);
  for (const n of ['Dark_glass', 'NG_room_glass_dark', 'TX_Partridge_dark_ribbon_glass_UNVERIFIED']) assert.equal(isDarkGlass(n), true, n);
  for (const n of ['SW_glass_window', 'NG_dark_frosted_glass', 'MW_dark_monitor_glass']) assert.equal(isDarkGlass(n), false, n);
});

test('a shrub is a body with leaves on it, or with twigs of needles', () => {
  for (const n of ['Leaf_Shrub_Boxwood', 'Leaf_Shrub_Azalea.003', 'Leaf_Shrub_BurningBush']) assert.equal(shrubPart(n), 'leaf', n);
  assert.equal(shrubPart('Leaf_Shrub_Yew.002'), 'twig');
  for (const n of ['ShrubCore_Yew', 'ShrubCore_BurningBush', 'WS182_shrub_mass_UNVERIFIEDspecies', 'WS35_boxwood', 'Shrub_leaves']) assert.equal(shrubPart(n), 'body', n);
  assert.equal(shrubPart('SW_foliage_hedge_evergreen'), 'hedge'); assert.equal(fixCat('ShrubCore_Boxwood.001', 'wood'), '', 'box is no plank'); assert.equal(fixCat('WS35_boxwood', 'wood'), ''); assert.equal(fixCat('dH_bench_wood', 'wood'), 'wood');
  for (const n of ['Leaf_RedMaple', 'WS141_BK_E_wall_shrub_bed_mulch_ortho2020', 'SW_foliage_clump_red', 'bv_shrub_3', 'WS99_boxwood_label', '', undefined]) assert.equal(shrubPart(n), null, String(n));
});

test('trim is told by its name; a wall, a walk and a lawn edge are none', () => {
  for (const n of ['SW_concrete_coping_977f70', 'SW_metal_reid_white_edge', 'SW_stucco_kasser_soffit', 'SW_brick_sprague_purple_band', 'SW_stone_sill_8a8a8a', 'MH_win_sill_cast_stone.001']) assert.equal(isTrim(n), true, n);
  for (const n of ['SW_brick_reid_brick', 'SW_concrete_base', 'SW_lawn_bank_edge', 'SW_concrete_step_edge', 'QT_walk_soil_edge_UNVERIFIED', 'SW_metal_dinallo_window_frame', 'SW_asphalt_husband', undefined]) assert.equal(isTrim(n), false, String(n));
});
