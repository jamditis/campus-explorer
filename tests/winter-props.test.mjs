// What a winter takes from the street kit (viewer/winter-props.js): which days, which kinds, and a pot without its plants.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { POTS, emptied, frosted, worn } from '../viewer/winter-props.js';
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
