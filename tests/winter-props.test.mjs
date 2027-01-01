// What a winter takes from the street kit (viewer/winter-props.js): which days, which kinds, and a pot without its plants.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { POTS, TENDER, emptied, frosted, tenderPlant, worn } from '../viewer/winter-props.js';
import { dayOf } from '../viewer/season-math.js';

const kit = JSON.parse(readFileSync(new URL('../viewer/kit.json', import.meta.url))).kinds;

test('the tender plants are gone from the frost in November to May, and never when the visitor has the seasons off', () => {
  for (const [m, d] of [[11, 10], [12, 31], [1, 1], [3, 20], [5, 9]]) assert.equal(frosted(dayOf(m, d)), true, `${m}/${d}`);
  for (const [m, d] of [[5, 10], [7, 4], [9, 22], [11, 9]]) assert.equal(frosted(dayOf(m, d)), false, `${m}/${d}`);
  assert.equal(frosted(null), false);
});

test('each kind that winter changes is in the kit, and so is what stands in its place; evergreens and the rest stay', () => {
  for (const kind of ['lamp_goose_basket', 'bloom', 'bed_flowers', 'canna', 'hydrangea', ...Object.keys(POTS)]) {
    assert.ok(kit[kind], kind); const now = worn(kind, true); assert.notEqual(now, kind); if (now) assert.ok(kit[now] ?? kit[now.replace(/_bare$/, '')], now);
    assert.equal(worn(kind, false), kind, 'in summer all stand');
  }
  assert.deepEqual(kit[worn('lamp_goose_basket', true)].lamp, kit.lamp_goose_basket.lamp, 'the light stays where it is');
  for (const kind of ['hedge', 'arborvitae', 'shrub_round', 'bench', 'car_suv', 'lamp_goose']) assert.equal(worn(kind, true), kind);
});

test('a pot keeps its wall, loses what grows in it and hangs over its rim, and gets soil that looks up', () => {
  const pot = { rim: 0.5, soil: 0.46, wide: 0.3 };
  const xyz = [0.3, 0, 0, 0.35, 0.5, 0, 0, 0.5, 0.35, /* a leaf that hangs beside the wall */ 0.4, 0.3, 0, 0.4, 0.55, 0, 0.4, 0.4, 0.1, /* a flower under the rim */ 0.5, 0.4, 0, 0.5, 0.45, 0, 0.5, 0.4, 0.1];
  const { keep, soil } = emptied(xyz, [0, 1, 2, 3, 4, 5, 6, 7, 8], pot, 8);
  assert.deepEqual(keep, [0, 1, 2]); assert.equal(soil.index.length, 24);
  const at = i => soil.xyz.slice(3 * i, 3 * i + 3);
  for (let t = 0; t < soil.index.length; t += 3) {
    const [a, b, c] = soil.index.slice(t, t + 3).map(at), u = b.map((v, k) => v - a[k]), v = c.map((w, k) => w - a[k]);
    assert.ok(u[2] * v[0] - u[0] * v[2] > 0, 'its face looks up');
  }
  assert.ok(Math.max(...soil.xyz.filter((_, i) => i % 3 === 1)) <= pot.rim, 'under the rim');
});

test('the beds lose their blossoms and tender leaves; shrubs, conifers and grasses stay', () => {
  for (const name of ['blossom_b3202c', 'clump_cushion', 'clump_bedding', 'clump_broad', 'clump_c3cf6b_paddles', 'clump_4d5a2c_blade']) assert.match(`SW_foliage_${name}`, TENDER);
  for (const name of ['clump_green', 'clump_red', 'clump_cone', 'clump_juniper', 'clump_straw', 'clump_grass', 'clump_4f7a35_twig', 'clump_8b8058_blades', 'clump_hedge_evergreen', 'hedge_core']) assert.doesNotMatch(`SW_foliage_${name}`, TENDER);
  assert.doesNotMatch('SW_metal_energy_plant_fan_blade', TENDER); assert.doesNotMatch('OA_lounge_cushion_crimson_UNVERIFIED', TENDER);
});

test('a cushion of flowers in a colour of its own goes too, a shrub of no such colour stays', () => {
  const quads = new URL('../blender/scripted/quads/', import.meta.url), name = p => `SW_foliage_clump_${p.colour.slice(1)}_twig`;
  const plants = readdirSync(quads).filter(f => f.endsWith('.json')).flatMap(f => { const all = []; JSON.parse(readFileSync(new URL(f, quads)), (_, v) => { if (v?.kind === 'clump' && v.colour?.[0] === '#') all.push(v); return v; }); return all; });
  const flowers = plants.filter(p => p.look === 'cushion' && p.flower), others = plants.filter(p => ['green', 'red'].includes(p.look) && !p.flower); assert.ok(flowers.length && others.length);
  for (const p of flowers) assert.match(name(p), TENDER, p.name);
  for (const p of others) assert.doesNotMatch(name(p), TENDER, p.name);
  assert.ok(tenderPlant(['SW_foliage_clump_cushion', 'SW_foliage_blossom_b3202c'])); assert.ok(!tenderPlant(['SW_foliage_clump_green', 'SW_foliage_blossom_b3202c']));
});
