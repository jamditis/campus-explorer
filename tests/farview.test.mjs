import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ROAD_ASPHALT, asphaltTone, sheetGain } from '../viewer/tone.js';
import { GREEN, sheds } from '../viewer/treecards-math.js';
import { FAR_CLOSE, crownsSeen, CANOPY, FARCOVER, FAR_PAST, farPast, canopyUv, crownShare, crownNoise, NOISE_Q, leafGreen, CROWN_GREEN, LEAF_DEEP, LEAF_MID, ownLeaf, twigLeaf, leafUv, TWIG, LAND_BASE, LAWN_TONE, LAND_LIFT, STREET, FAR_OPEN, FAR_BUILT, farTone, farSun, farGlow, streetGlow } from '../viewer/farview-math.js';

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

test('shrubs, trees and the woods beyond keep to one green', () => {
  const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722, leaves = Object.entries(GREEN).filter(([k]) => sheds(k)).map(([, c]) => c), mean = [0, 1, 2].map(i => leaves.reduce((a, c) => a + c[i], 0) / leaves.length);
  const shrub = leafGreen(0.18); // the mean light of the leaves' picture
  assert.ok(Math.abs(lum(shrub) / lum(mean) - 1) < 0.15, `a shrub's leaf is as light as a tree's: ${lum(shrub)} and ${lum(mean)}`);
  assert.ok(shrub[0] / shrub[1] > 0.55 && shrub[0] / shrub[1] < mean[0] / mean[1], `olive, less yellow than a tree: ${shrub[0] / shrub[1]}`);
  const [g0, g1, g2] = CROWN_GREEN, woods = g0.map((v, i) => 0.875 * (v + g1[i]) / 2 + 0.125 * g2[i]); // the mean of what look.js mixes
  const share = lum(woods) / lum(mean); assert.ok(share > 0.4 && share < 0.5, `flat ground stands for crowns with the dark between them: ${share}`);
  assert.ok(Math.abs(woods[0] / woods[1] - mean[0] / mean[1]) < 0.04 && woods[2] / woods[1] < mean[2] / mean[1], `the sky gives it the rest of its blue: ${woods[0] / woods[1]}, ${woods[2] / woods[1]}`);
});

test('a bed plant keeps the colour of its plan; trees and the older shrubs take the leaf greens', () => {
  for (const n of ['SW_foliage_clump_red', 'SW_foliage_clump_c3c9c2_twig', 'SW_foliage_clump_straw', 'SW_foliage_clump_green.001']) assert.equal(ownLeaf(n), true, n);
  for (const n of ['SW_foliage_clump_red', 'SW_foliage_clump_green', 'SW_foliage_clump_c3c9c2_twig', 'SW_foliage_clump_hedge_evergreen']) assert.equal(twigLeaf(n), true, n);
  for (const n of ['SW_foliage_clump_straw', 'SW_foliage_clump_8a8a4e_blades', 'SW_foliage_clump_cone', 'SW_foliage_hedge_core', undefined]) assert.equal(twigLeaf(n), false, String(n)); // other pictures, whose leaves have their size
  const [k, u, v] = leafUv('SW_foliage_clump_red'); assert.equal(k, TWIG.fine);
  assert.ok(Math.abs(TWIG.core[0] * k + u - TWIG.core[0]) < 1e-12 && Math.abs(TWIG.core[1] * k + v - TWIG.core[1]) < 1e-12, 'the core keeps its place of the picture');
  assert.deepEqual(leafUv('Leaf_RedMaple'), [1, 0, 0], 'other leaves lie as their file has them');
  for (const n of ['Leaf_RedMaple', 'ShrubLeafCard_Boxwood', 'needle_WhitePine', 'SW_foliage_hedge', 'SW_foliage_blossom_ffffff', '', undefined]) assert.equal(ownLeaf(n), false, String(n));
});

test('open land is as light as in the photographs, against walls of 0.6', () => {
  const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722, lawn = LAWN_TONE, land = lum(lawn);
  assert.ok(land > 0.11 && land < 0.13, `lawn ${land}`); // about a seventh as light as a sunlit white wall, on screen
  assert.ok(lawn[0] / lawn[1] > 0.55 && lawn[0] / lawn[1] < 0.65, `green, not olive: ${lawn[0] / lawn[1]}`); // the summer photographs
});

test('a street on the far land has the tone of the modelled roads, so a road that goes on out there does not change', () => {
  const read = f => readFileSync(new URL(`../blender/scripted/${f}`, import.meta.url), 'utf8');
  const numbers = (s, re) => re.exec(s)[1].split(',').map(Number);
  // the road as the build colours it, without a paint sheet and with one (the sheet's grey, sRGB)
  assert.deepEqual(numbers(read('ground.py'), /"asphalt": \((0[^)]*)\)/), ROAD_ASPHALT);
  const sheet = numbers(read('paint.py'), /"asphalt": \(([^)]*)\)/).map(v => ((v / 255 + 0.055) / 1.055) ** 2.4);
  const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722;
  assert.deepEqual(STREET.tone, asphaltTone(ROAD_ASPHALT));
  const shown = lum(sheet) * sheetGain(lum(sheet));
  assert.ok(Math.abs(lum(STREET.tone) / shown - 1) < 0.02, `${lum(STREET.tone)} and ${shown}`);
});

test('the far ground starts in the tone of the lawns it meets and has its own a few kilometres on, without a step', () => {
  // the skirt's open land as look.js draws it: the lifted map tone, a little greyer, with a suburb's grey
  const lum = LAND_BASE[0] * 0.2126 + LAND_BASE[1] * 0.7152 + LAND_BASE[2] * 0.0722;
  const skirt = LAND_BASE.map((v, i) => 0.8 * (lum + (v - lum) * 0.85) * LAND_LIFT[i] + 0.2 * [0.16, 0.155, 0.13][i]);
  farTone(0, 2000).forEach((v, i) => assert.ok(Math.abs(v - skirt[i]) < 0.012, `${v} against ${skirt[i]}`));
  for (const [built, own] of [[0, FAR_OPEN], [1, FAR_BUILT]]) farTone(built, 9000).forEach((v, i) => assert.ok(Math.abs(v - own[i]) < 1e-9));
  for (let d = 2000; d < 9000; d += 100) assert.ok(Math.abs(farTone(0, d + 100)[1] - farTone(0, d)[1]) < 0.006);
});

test('a low sun behind the eye lights the far plain, one before it does not; at noon it hardly matters', () => {
  assert.ok(farSun(8, 50) > 2 * farSun(8, 50, 0), 'the sides of walls, crowns and reeds');
  assert.equal(farSun(8, 180), 0);
  assert.ok(Math.abs(farSun(70, 120) / farSun(70, 120, 0) - 1) < 0.2);
});

test('after dark built-up land glows, woods little, water and the campus\'s surroundings not at all', () => {
  assert.equal(farGlow(1, 0, 1, 9000), 0); assert.equal(farGlow(0, 0, 0, 9000), 0); assert.equal(farGlow(1, 0, 0, 2000), 0);
  assert.equal(farGlow(1, 0, 0, 9000), 1);
  assert.ok(farGlow(0.4, 0.5, 0, 9000) < 0.2 && farGlow(0.9, 0.1, 0, 9000) > 0.75);
  // round the campus the street map says where the lamps are: the street and a strip beside it
  assert.equal(streetGlow(2, 1900), 1); assert.equal(streetGlow(-4, 1900), 0); assert.ok(streetGlow(-1, 1900) > 0.4 && streetGlow(-1, 1900) < 0.9);
  assert.equal(streetGlow(2, 500), 0, 'the campus has its own lamps');
});

test('the land round a town that is modelled reads the land cover map, and no other lawn does', () => {
  const look = readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8');
  assert.match(look, /suburb = land && \/far_lawn\/\.test\(m\.name\)/);
  assert.match(look, /far \|\| suburb \? Promise\.allSettled/, 'it loads the map');
  assert.match(look, /suburb \? '_canopyS' : '_canopyT'/, 'a program of its own');
  const { bounds: { min, max } } = JSON.parse(readFileSync(new URL('../viewer/bloomfield.json', import.meta.url))), [x0, z0, x1, z1] = FARCOVER.box, reach = 1800;
  assert.ok(min[0] - reach > x0 && min[2] - reach > z0 && max[0] + reach < x1 && max[2] + reach < z1, 'the map covers all of it');
});

test('past the edge of its maps the far ground goes on softly, and well inside it is as the maps have it', () => {
  const at = x => farPast((x + 10000) / 31920, 0.5, 31920, 30000);
  assert.equal(at(0), 0); assert.equal(at(-9000), 0); assert.equal(at(-12000), 1); assert.equal(at(-30000), 1);
  for (let x = -9000; x > -12000; x -= 50) assert.ok(at(x - 50) >= at(x) && at(x - 50) - at(x) < 0.03, 'no line at the edge');
  assert.ok(FARCOVER.box.every((v, i) => Math.abs(v - CANOPY.box[i]) < 100) && 120 * 2 ** FAR_PAST.blur.built === 60 * 2 ** FAR_PAST.blur.woods, 'both maps alike');
});

test('from straight above the map\'s share of crowns shows, and from a flat angle they close', () => {
  assert.ok(Math.abs(crownsSeen(0.3, 0) - 0.3) < 1e-9); assert.equal(crownsSeen(0, 20), 0); assert.ok(crownsSeen(0.3, 20) > 0.8 && crownsSeen(0.05, 20) < 0.3, 'a wooded suburb is a wood, a city is not');
  for (let f = 0; f < 6; f += 0.5) assert.ok(crownsSeen(0.3, f + 0.5) >= crownsSeen(0.3, f)); assert.equal(crownsSeen(0.3, FAR_CLOSE.most), crownsSeen(0.3, 99));
});
