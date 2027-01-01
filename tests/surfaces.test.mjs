import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { PICTURES } from '../viewer/aside-jobs.js';
import { SURFACES, surfaceOf } from '../viewer/surfaces.js';

const kind = (name, category, own) => surfaceOf(name, category, own)?.kind;

test('every kind of surface has all its numbers, and a picture that exists', () => {
  for (const [name, row] of Object.entries(SURFACES)) {
    for (const k of ['k', 'rough', 'spec', 'sky', 'env']) assert.ok(Number.isFinite(row[k]), `${name}.${k}`);
    for (const k of ['warm', 'weather']) assert.ok(row[k].length === 4 && row[k].every(Number.isFinite), `${name}.${k}`);
    if (row.drawn) assert.ok(PICTURES[row.picture], `${name}: ${row.picture}`);
    else assert.ok(row.size > 0 && existsSync(new URL(`../textures/${row.picture}.webp`, import.meta.url)) && (row.relief === undefined || existsSync(new URL(`../textures/${row.picture}_n.webp`, import.meta.url))), `${name}: ${row.picture}`);
    assert.equal(SURFACES[row.base].base, row.base, name);
  }
});

test('a name says the kind in the town and on campus; what it does not say, the category does', () => {
  const is = (category, all) => { for (const [name, want] of Object.entries(all)) assert.equal(kind(name, category), want, name); };
  is('asphalt', { SW_asphalt_painted_bloomfield: 'street', drive_worn: 'yard', SW_asphalt_painted_yogidrive_p014_1: 'road', SW_asphalt_painted_lot60_p003_0: 'lot', SW_asphalt_painted_lotjunction_p001_0: 'road', SW_asphalt_base: 'road', MID_street_asphalt_20261014ag: 'road', fn_lot_asphalt: 'lot', HouseProxy_Roof_Asphalt_20261014ad: 'asphalt', WS173_driveway_asphalt_aged_UNVERIFIED: 'road', SW_asphalt_drive_over_road: 'road' });
  is('concrete', { BF_walk_squares_7: 'squares', kerb: 'kerb', SW_concrete_curb_concrete: 'concrete', SW_concrete_base: 'concrete', SW_concrete_carparc_white: 'concrete', SW_concrete_painted_redhawkdeck_d1_0: 'concrete' });
  is('pavers', { SW_pavers_herringbone_red: 'herringbone', SW_pavers_977f78: 'pavers' }); is('brick', { SW_brick_square_block: 'square_block', SW_brick_calcia_brick: 'brick' });
  is('plaster', { roof_plaster: 'plaster_roof', roof_roof: 'plaster_roof', wall_stucco: 'plaster', Roof_tile_or_membrane: 'plaster' }); is('shingle', { roof_shingle: 'shingle_roof' }); is('rooftile', { roof_rooftile: 'rooftile' });
  is('gravel', { SW_gravel_river_stone: 'river' }); is('metal', { SW_metal_delta_island_kerb: 'metal' }); is('glass', { SW_glass_window: undefined });
});

test('a material takes another kind only by its data, with a reason', () => {
  assert.equal(kind('SW_asphalt_base', 'asphalt', { kind: 'concrete', why: 'a test slab' }), 'concrete');
  assert.throws(() => surfaceOf('SW_asphalt_base', 'asphalt', { kind: 'concrete' }), /a reason/); assert.throws(() => surfaceOf('SW_asphalt_base', 'asphalt', { kind: 'lava', why: 'a test' }), /known kind/);
});

test('a row inherits what it does not say, the wear too', () => {
  const { road, lot, asphalt } = SURFACES; assert.equal(asphalt.wear, undefined); assert.deepEqual(lot.wear, { ...road.wear, drops: lot.wear.drops }); assert.deepEqual([lot.base, lot.rough, lot.weather], ['asphalt', asphalt.rough, asphalt.weather]);
});
