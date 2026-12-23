import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CANOPY, FARCOVER, canopyUv, crownShare, crownNoise, NOISE_Q, LANDMARKS, towerTop, TOWER_UNIT, TOWER_BLOCK, FACADES, FACADE_MEAN, GAP, towerFace, leafGreen, LEAF_DEEP, LEAF_MID, ownLeaf, LAND_LIFT, LAND_BASE, STREET } from '../viewer/farview-math.js';

test('the canopy box is canopy.json\'s Blender box in the viewer frame', () => {
  const meta = JSON.parse(readFileSync(new URL('../viewer/canopy.json', import.meta.url)));
  const [x0, y0, x1, y1] = meta.box; // Blender x east, y north; rows run north to south
  assert.deepEqual(CANOPY.box, [x0, -y1, x1, -y0]);
  assert.deepEqual(meta.size, [(x1 - x0) / meta.cell, (y1 - y0) / meta.cell]);
});

test('the land cover box and mean are farcover.json\'s, in the viewer frame', () => {
  const meta = JSON.parse(readFileSync(new URL('../viewer/farcover.json', import.meta.url)));
  const [x0, y0, x1, y1] = meta.box;
  assert.deepEqual(FARCOVER.box, [x0, -y1, x1, -y0]);
  assert.deepEqual(meta.size, [(x1 - x0) / meta.cell, (y1 - y0) / meta.cell]);
  assert.equal(FARCOVER.mean.built, meta.mean.built);
});

test('map coordinates: row 0 is the north edge, outside is null', () => {
  assert.deepEqual(canopyUv(-10000, -10000), [0, 0]);
  assert.deepEqual(canopyUv(21980, 20000), [1, 1]);
  assert.equal(canopyUv(-10001, 0), null);
  const [u, v] = canopyUv(0, 0); // the campus origin
  assert.ok(Math.abs(u - 10000 / 31980) < 1e-12 && Math.abs(v - 10000 / 30000) < 1e-12);
});

test('the noise quantiles match the noise, and crowns over it cover the map\'s share near and far', () => {
  const v = [];
  for (let x = 3000; x < 9000; x += 7.3) for (let z = -4000; z < 2000; z += 7.9) v.push(crownNoise(x, z));
  const sorted = [...v].sort((a, b) => a - b);
  for (let k = 1; k < 20; k++) assert.ok(Math.abs(sorted[Math.round((k / 20) * (sorted.length - 1))] - NOISE_Q[k]) < 0.01, `quantile ${k * 5} %`);
  for (const cover of [0.05, 0.2, 0.5, 0.8, 0.95]) {
    const near = v.reduce((s, n) => s + crownShare(cover, n, 1), 0) / v.length;
    assert.ok(Math.abs(near - cover) < 0.02, `cover ${cover}: crowns ${near.toFixed(3)}`);
    assert.equal(crownShare(cover, 0.3, 0), cover, 'far: the share itself');
  }
});

test('a tower top is the highest skyline point along its bearing', () => {
  // three columns at bearings 120, 124.5 and 130 degrees, 17 km out
  const col = (deg, h) => { const r = deg * Math.PI / 180; return [17000 * Math.sin(r), h, -17000 * Math.cos(r)]; };
  const pos = new Float32Array([...col(120, 300), ...col(124.5, 0), ...col(124.5, 420), ...col(124.52, 380), ...col(130, 500)]);
  assert.deepEqual([...towerTop(pos, 124.5)].map(v => Math.round(v)), col(124.5, 420).map(v => Math.round(v)));
  assert.equal(towerTop(pos, 140), null);
  for (const l of LANDMARKS) assert.ok(l.name && l.lat > 40.7 && l.lat < 40.8 && l.lon > -74.1 && l.lon < -73.9);
});

test('skyline towers: uneven widths, two faces toward the campus, gaps and facade shares', () => {
  const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const towers = new Map(), widths = [], gapped = new Set();
  // bearings 104 to 164 degrees (Newark to past Manhattan), 10 samples a unit
  for (let u = 104 / 0.05 * 10; u < 164 / 0.05 * 10; u++) {
    const b = (u + 0.5) / 10 * TOWER_UNIT, p = towerFace(b);
    const toward = [-Math.sin(b), 0, Math.cos(b)], right = [Math.cos(b), 0, Math.sin(b)];
    assert.ok(p.width >= 1 && p.width <= 5 && p.start + p.width <= TOWER_BLOCK, `tower in its block: ${p.start} + ${p.width}`);
    assert.ok(p.f >= 0 && p.f < 1);
    assert.ok(Math.abs(Math.hypot(...p.normal) - 1) < 1e-9 && p.normal[1] === 0, 'level unit normal');
    if (p.gap) { gapped.add(p.id); assert.ok(p.f > 1 - GAP.width / p.width, 'a gap is at the right edge'); assert.ok(dot(p.normal, toward) > 1 - 1e-9, 'a gap faces the campus square'); }
    else {
      assert.ok(dot(p.normal, toward) > 0.5, 'faces the campus');
      assert.ok(p.left ? dot(p.normal, right) < 0 : dot(p.normal, right) > 0, 'the left face turns left');
    }
    if (!towers.has(p.id)) { towers.set(p.id, p); widths.push(p.width); }
  }
  // the towers are not one even grid: every width from 2 to 5 is common, a width of 1 (a block's last unit) rare
  for (const w of [2, 3, 4, 5]) assert.ok(widths.filter(v => v === w).length / widths.length > 0.12, `width ${w}`);
  assert.ok(widths.filter(v => v === 1).length / widths.length < 0.1);
  const all = [...towers.values()];
  FACADES.forEach((d, i) => {
    const want = d.upTo - (i ? FACADES[i - 1].upTo : 0), got = all.filter(t => t.facade === i).length / all.length;
    assert.ok(Math.abs(got - want) < 0.08, `${d.name}: ${got.toFixed(2)}`);
  });
  assert.ok(Math.abs(gapped.size / all.length - GAP.share) < 0.08, `gaps: ${gapped.size} of ${all.length}`);
  for (const c of FACADE_MEAN) assert.ok(c > 0.2 && c < 0.3, 'facade mean');
});

test('leaf green runs deep to mid with the texel\'s luminance, green ahead of red and blue', () => {
  assert.deepEqual(leafGreen(0), LEAF_DEEP);
  assert.deepEqual(leafGreen(1), LEAF_MID);
  let last = -1;
  for (let l = 0; l <= 0.5; l += 0.05) {
    const [r, g, b] = leafGreen(l);
    assert.ok(g > r && g > b, `green at ${l}`);
    assert.ok(g >= last, `rising at ${l}`); last = g;
  }
});

test('a bed plant keeps the colour of its plan; trees and the older shrubs take the leaf greens', () => {
  for (const n of ['SW_foliage_clump_red', 'SW_foliage_clump_c3c9c2_twig', 'SW_foliage_clump_straw', 'SW_foliage_clump_green.001']) assert.equal(ownLeaf(n), true, n);
  for (const n of ['Leaf_RedMaple', 'ShrubLeafCard_Boxwood', 'needle_WhitePine', 'SW_foliage_hedge', 'SW_foliage_blossom_ffffff', '', undefined]) assert.equal(ownLeaf(n), false, String(n));
});

test('open land and the old streets are as light as in the photographs, against walls of 0.6', () => {
  const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722, lawn = LAND_BASE.map((v, i) => v * LAND_LIFT[i]), land = lum(lawn);
  assert.ok(land > 0.11 && land < 0.13, `lawn ${land}`); // about a seventh as light as a sunlit white wall, on screen
  assert.ok(lawn[0] / lawn[1] > 0.55 && lawn[0] / lawn[1] < 0.65, `green, not olive: ${lawn[0] / lawn[1]}`); // the summer photographs
  assert.ok(lum(STREET.tone) > 0.1 && lum(STREET.tone) < 0.12); // the lowest tone look.js gives the modelled roads
});
