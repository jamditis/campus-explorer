import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { PICTURES } from '../viewer/aside-jobs.js';
import { MIX_GLSL, OLD, WORN } from '../viewer/mix-math.js';
import { SURFACES, surfaceOf, weatherOf } from '../viewer/surfaces.js';
import { wearDice } from '../viewer/wear-math.js';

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
  is('concrete', { BF_walk_squares_7: 'squares', kerb: 'kerb', SW_concrete_curb_concrete: 'kerb', SW_concrete_base: 'slabs', SW_concrete_worn_base: 'slabs', SW_concrete_worn_aggregate_7d7269: 'aggregate', SW_concrete_footing: 'concrete', SW_concrete_carparc_white: 'concrete', SW_concrete_painted_redhawkdeck_d1_0: 'concrete' });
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

test('road paint stays nearly whole, and only a few places have old paint', () => {
  const grid = Array.from({ length: 200 * 200 }, (_, k) => [k % 200, Math.floor(k / 200)]);
  /** The shader's `wrNoise`. */
  const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), s = v => v * v * (3 - 2 * v), f = s(x - i), g = s(y - j), mix = (a, b, t) => a + (b - a) * t; return mix(mix(wearDice(i, j), wearDice(i + 1, j), f), mix(wearDice(i, j + 1), wearDice(i + 1, j + 1), f), g); };
  const old = grid.filter(([x, y]) => noise(x / 3.7, y / 3.7) > (OLD[0] + OLD[1]) / 2).length / grid.length;
  assert.ok(old > 0.02 && old < 0.15, `old places: ${old}`);
  assert.ok(WORN.all + WORN.patch < 0.15, 'the usual stripe'); assert.ok(WORN.all + WORN.patch + 1.3 * Math.max(WORN.old, WORN.rolled) < 0.65, 'the oldest still shows');
});

test('the asphalt has no seam where one step of its noise goes over to the next', () => {
  /** A function of the shader's text, run as it stands there. */
  const shader = name => { const [, args, body] = MIX_GLSL.match(new RegExp(`vec2 ${name}\\(([^)]*)\\) \\{(.*)\\}`)); return new Function('mod', 'mix', 'vec2', 'sin', ...args.split(',').map(a => a.trim().split(' ')[1]), body.replace(/\bfloat /, 'const ')).bind(null, (a, b) => a - b * Math.floor(a / b), (a, b, t) => a + (b - a) * t, (x, y) => [x, y], Math.sin); };
  const turn = shader('mixTurn'), move = shader('mixMove'), g = { x: 0.3, y: 1.7 };
  const read = (name, k) => { const [, t, m, dx, dy] = MIX_GLSL.match(new RegExp(`\\b${name} = textureGrad\\(map, mixTurn\\(g, (\\w)\\) \\+ mixMove\\((\\w)\\), mixTurn\\(gx, (\\w)\\), mixTurn\\(gy, (\\w)\\)\\)`)), at = { i: k, j: k + 1 }; assert.ok(t === dx && t === dy); return turn(g, at[t]).map((v, n) => v + move(at[m])[n]); };
  assert.match(MIX_GLSL, /i = floor\(l\), j = i \+ 1\.0;/);
  const ways = Array.from({ length: 8 }, (_, k) => { assert.deepEqual(read('b', k), read('a', k + 1), `step ${k}`); return turn(g, k); });
  for (const w of ways) assert.ok(Math.abs(Math.hypot(...w) - Math.hypot(g.x, g.y)) < 1e-12, 'a turn, no stretch');
  assert.equal(new Set(ways.map(String)).size, 4, 'four ways to lie');
});

test('a roof holds its snow, a metal one and a walk keep what their kind holds', () => {
  for (const name of ['roof_concrete', 'roof_plaster', 'SW_concrete_bond_flat_roof', 'SW_rubber_ccis_roof', 'TI_roof_membrane_UNVERIFIED']) for (const row of Object.values(SURFACES).filter(r => r.base !== 'metal')) { const own = weatherOf(name, row); assert.ok(own[3] >= 1, name); assert.deepEqual(own.slice(0, 3), row.weather.slice(0, 3)); }
  for (const name of ['kerb', 'roof_metal', 'BF_walk_squares_7', 'wall_brick', undefined]) assert.deepEqual(weatherOf(name, SURFACES.squares), SURFACES.squares.weather);
  for (const row of [SURFACES.metal, SURFACES.metal_roof]) assert.deepEqual(weatherOf('clove_red_roof', row), row.weather, 'metal by its kind');
});
