import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { alwaysLit, beaconsUp, bodies, clusters, FLASH_S, flashAt, flashing, groundLit, lampKind, LAMP_POST, lampsOf, lampsUp, litSurface, nearestLamps, onePerPost, packLamps, paintLamps, evenLight, poolAt, reachOf, unpackLamps } from '../viewer/lamp-math.js';

const row = xs => xs.flatMap(x => [x, 4, 0]);

test('nearestLamps: the n nearest, nearest first', () => {
  const got = nearestLamps(row([30, -5, 12, 2, -40]), 0, 4, 0, 3);
  assert.deepEqual(got.map(l => l.i), [3, 1, 2]);
});

test('nearestLamps: a lamp fades out as it nears the next one left out, and toward the reach', () => {
  const [a, b] = nearestLamps(row([2, 20, 24]), 0, 4, 0, 2);
  assert.equal(a.w, 1);
  assert.equal(b.w, 0.5); // 4 m short of the third lamp, fade 8 m
  const [far] = nearestLamps(row([56]), 0, 4, 0, 4);
  assert.equal(far.w, 0.5); // 4 m inside the 60 m reach
  assert.deepEqual(nearestLamps(row([61, -70]), 0, 4, 0, 4), []);
});

test('nearestLamps: fewer lamps than lights', () => {
  assert.deepEqual(nearestLamps(row([3]), 0, 4, 0, 4), [{ i: 0, w: 1 }]);
  assert.deepEqual(nearestLamps([], 0, 0, 0, 4), []);
});

test('onePerPost: the parts of one post become one point at the highest', () => {
  // post and glass of one lamp, and a second lamp 15 m away
  assert.deepEqual(onePerPost([0, 3.6, 0, 0.1, 4.1, 0, 15, 3.6, 0]), [0, 4.1, 0, 15, 3.6, 0]);
  assert.deepEqual(onePerPost([]), []);
});

/** Two triangles that share an edge, as a square of 0.2 m round (x, y, z), with its corners not shared (creased). */
const pane = (x, y, z) => [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]].flatMap(([a, b]) => [x + a * 0.1, y + b * 0.1, z]);

test('bodies: the glass of several lamps joined in one mesh gives one place per lamp', () => {
  const got = bodies([...pane(0, 4, 0), ...pane(15, 4.2, 3)], null);
  assert.deepEqual(got.map(b => b.at.map(v => +v.toFixed(3))), [[0, 4, 0], [15, 4.2, 3]]);
  assert.deepEqual(got.map(b => +b.size.toFixed(3)), [0.2, 0.2]); // the longest side of its box
});

test('bodies: triangles that share vertices by index, or stand on the same place, are one body', () => {
  const xyz = [0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0, /* the same place as vertex 3, another normal */ 1, 1, 0, 2, 1, 0, 1, 2, 0];
  assert.equal(bodies(xyz, [0, 1, 2, 2, 1, 3, 4, 5, 6]).length, 1);
  assert.equal(bodies(xyz, [0, 1, 2]).length, 1, 'vertices that no triangle uses are no body');
  assert.deepEqual(bodies([], null), []);
});

test('lampKind: which glass lights up after dark, by its material', () => {
  const size = n => lampKind(n)?.size ?? 0;
  assert.ok(size('SW_glass_lamp_globe') > 2 && size('SW_glass_lamp_lens') > 2);
  assert.ok(size('SW_glass_lamp_bulb') < 1 && size('SW_glass_lamp_bulb') > 0, 'a festoon bulb glows small');
  assert.ok(lampKind('SW_glass_lamp_blue').rgb[2] > lampKind('SW_glass_lamp_blue').rgb[0], 'the emergency phone is blue');
  const up = lampKind('SW_glass_lamp_uplight'); // round lights let into the Kasser terrace's floor
  assert.ok(up?.size < 1 && up.light < 0.25, 'a light in the floor throws its light up, little of it on the floor');
  for (const n of ['Glass_window', 'SW_metal_lamp_dark', 'NJT_headlight', undefined]) assert.equal(lampKind(n), null, `${n}`);
});

test('clusters: a string of bulbs lights the walk as a few lights, not as one light per bulb', () => {
  const string = Array.from({ length: 20 }, (_, i) => [i * 0.6, 3, 0]).flat();
  const got = clusters(string, 2);
  assert.ok(got.length >= 3 && got.length <= 7, `${got.length}`);
  assert.equal(got.reduce((s, c) => s + c.n, 0), 20);
  for (const c of got) assert.ok(Math.abs(c.at[1] - 3) < 1e-9 && c.at[0] >= 0 && c.at[0] <= 11.4);
});

test('frosted glass is a lamp only in an object named as one: the same glass is in windows and stains', () => {
  assert.equal(lampKind('Glass_Lamp_Frosted', 'Partridge Hall exterior'), null);
  assert.equal(lampKind('Glass_Lamp_Frosted'), null);
  const canopy = lampKind('Glass_Lamp_Frosted', 'JM Platform canopy pendant lamp lenses');
  assert.ok(canopy.strung && canopy.size < LAMP_POST.size && canopy.light < 0.5);
  assert.equal(lampKind('WS339_Lamp_globe_opal_UNVERIFIED', 'LIFEF_beds_UNVERIFIED'), LAMP_POST);
});

const lamp = (x, z, more = {}) => ({ at: [x, 104, z], k: 1, h: 4, ...more }), BOX = { x: 0, z: 0, size: 64, px: 64 };
/** The texel over (x, z) of a painted map: [to the lamp x, z, the lamp's height, light on level ground]. */
const texel = (map, x, z, { size, px } = BOX) => { const i = Math.floor((x + size / 2) / size * px), j = Math.floor((z + size / 2) / size * px); return [...map.slice(4 * (j * px + i), 4 * (j * px + i) + 4)]; };

test('poolAt: brightest at the foot, wider under a taller lamp, and gone at its reach without an edge', () => {
  assert.equal(poolAt(0, 4), 1); assert.ok(poolAt(6, 7.3) > poolAt(6, 4)); assert.equal(poolAt(reachOf(4), 4), 0); assert.ok(poolAt(reachOf(4) - 1.5, 4) < 0.01);
  for (let r = 0, was = 2; r <= 20; r += 0.5) { const e = poolAt(r, 4); assert.ok(e <= was); was = e; }
});
test('paintLamps: each texel knows the way to its lamp, the lamp\'s height and the light on the ground', () => {
  const map = paintLamps([lamp(10.5, -3.5)], BOX, new Float32Array(4 * 64 * 64));
  assert.deepEqual(texel(map, 10.5, -3.5), [0, 0, 104, 1]);
  const [dx, dz, y, e] = texel(map, 5.5, -1.5); [[dx, 5], [dz, -2], [y, 104]].forEach(([got, want]) => assert.ok(Math.abs(got - want) < 1e-4, `${got}, not ${want}`)); assert.ok(Math.abs(e - poolAt(Math.hypot(5, 2), 4)) < 1e-6);
  assert.deepEqual(texel(map, -20.5, 20.5), [0, 0, 0, 0], 'no lamp reaches it');
});
test('paintLamps: where two lamps meet their light adds up and the way turns over from one to the other without a jump', () => {
  const map = paintLamps([lamp(-6.5, 0.5), lamp(7.5, 0.5)], BOX, new Float32Array(4 * 64 * 64)), row = Array.from({ length: 14 }, (_, i) => texel(map, -6.5 + i, 0.5));
  row.forEach(([dx, , , e], i) => { const alone = poolAt(i, 4) + poolAt(14 - i, 4); assert.ok(Math.abs(e - alone) < 1e-6); if (i) assert.ok(Math.abs(dx - row[i - 1][0]) < 6, `${row[i - 1][0]} to ${dx}`); });
  assert.ok(Math.abs(texel(map, 0.5, 0.5)[0]) < 1e-6, 'half way it comes from straight above');
  const other = paintLamps([lamp(7.5, 0.5), lamp(-6.5, 0.5)], BOX, new Float32Array(4 * 64 * 64)); map.forEach((v, i) => assert.ok(Math.abs(v - other[i]) < 1e-3, 'in whatever order they came'));
});
test('evenLight: one lamp is as it was, and what many add up to grows slower and stops', () => {
  assert.equal(evenLight(0.7), 0.7); assert.ok(Math.abs(evenLight(1.2001) - 1.2001) < 1e-4, 'no edge'); assert.ok(evenLight(9) < 2.1); assert.ok(evenLight(9) > evenLight(2.7) && evenLight(2.7) > evenLight(1.5));
  const seven = paintLamps([lamp(0.5, 0.5, { k: 7 })], BOX, new Float32Array(4 * 64 * 64)); assert.ok(texel(seven, 0.5, 0.5)[3] < 2.1, 'the seats at the foot of a mast');
});
test('paintLamps: an old map is wiped, lamps outside it cost nothing, and one past its edge still reaches in', () => {
  const out = new Float32Array(4 * 64 * 64).fill(9); paintLamps([lamp(500, 0)], BOX, out); assert.ok(out.every(v => v === 0));
  paintLamps([lamp(35, 0.5)], BOX, out); assert.ok(texel(out, 30.5, 0.5)[3] > 0.2);
  assert.ok(texel(paintLamps([lamp(0.5, 0.5, { k: 0.25 })], BOX, out, v => v * 2), 0.5, 0.5)[3] === 0.5, 'through `half` into the texture\'s own numbers');
});
test('the masts of a sports field: each is one light, low in the map, that reaches over the field; the build\'s own glass, not the lamps\' that are always on', () => {
  const heads = (x, y, z) => Array.from({ length: 12 }, (_, i) => [x + (i % 6) * 0.75, y + Math.floor(i / 6), z]).flatMap(([a, b, c]) => [a, b, c, a + 0.3, b, c, a, b + 0.3, c]);
  const { glows, lights } = lampsOf([{ name: 'SW_sp_flood_light', glass: 'SW_glass_flood_lens', xyz: [...heads(0, 24, 0), ...heads(90, 24, 0)], index: null }]);
  assert.deepEqual([glows.length, lights.length], [24, 2], 'every lamp glows, a mast is one light');
  assert.ok(lights.every(l => l.kind.field && l.k > 3 && l.at[1] > 6 && l.at[1] < 9.5), 'the shader leaves out what hangs higher');
  const map = paintLamps(lights.map(l => ({ at: l.at, k: l.k, h: l.kind.h })), { x: 45, z: 0, size: 256, px: 64 }, new Float32Array(4 * 64 * 64));
  assert.ok(map[4 * (32 * 64 + 32) + 3] > 0.5, 'light in the middle between two masts 90 m apart');
  const h = object => lampKind('SW_glass_yogi_stadium_floodlight_glass', object).h;
  assert.ok(h('SW_Yogi_Stadium_Mast_3B_lamps') > h('SW_Softball_light_mast_in_left_field'), 'the stadium has the high masts');
  for (const n of ['SW_glass_lamp_lens', 'SW_glass_lamp_globe']) assert.ok(!lampKind(n).field, n);
});
test('paintLamps: all lamps of the campus with its masts take a moment, not seconds: each is worked out only where it reaches, and each texel is written once', () => {
  const lamps = Array.from({ length: 1000 }, (_, i) => ({ at: [(i % 40) * 24 - 480, 4, Math.floor(i / 40) * 24 - 300], k: 1, h: 4 })), masts = Array.from({ length: 27 }, (_, i) => ({ at: [i * 30 - 400, 8, (i % 3) * 80], k: 6, h: 32 }));
  // the work is counted, not timed: a distance (Math.hypot) for each texel that a lamp looks at, four numbers (`half`) for each that is lit
  const all = [...lamps, ...masts], px = 1024, { hypot } = Math; let looks = 0, writes = 0; Math.hypot = (a, b) => { looks++; return hypot(a, b); };
  try { paintLamps(all, { x: 0, z: 0, size: 1024, px }, new Float32Array(4 * px * px), v => { writes++; return v; }); } finally { Math.hypot = hypot; }
  const most = all.reduce((n, l) => n + (2 * reachOf(l.h) + 1) ** 2, 0); assert.ok(looks > 0 && looks <= most, `${looks} of ${most}`); assert.ok(most < all.length * px * px / 100, 'a hundredth of every lamp on every texel');
  assert.ok(writes > 0 && writes <= 4 * px * px, `${writes}`);
});
test('every kind of lamp says how high it hangs', () => {
  for (const [name, object] of [['lamp_globe'], ['lamp_lens'], ['lamp_slot'], ['lamp_bulb'], ['lamp_blue'], ['lamp_uplight'], ['GlobeGlass_opal'], ['lamp_frosted', 'canopy lamp']]) assert.ok(lampKind(name, object).h > 0.5, name);
  assert.ok(lampKind('lamp_lens').h > lampKind('lamp_globe').h, 'the lights of a car park hang higher');
});
test('the lamps\' shader text finds its place in the vendored three.js', async () => {
  const { ShaderChunk } = await import('../vendor/three.module.js'), { joinLamps } = await import('../viewer/lamp-glsl.js'); assert.deepEqual(joinLamps({ ...ShaderChunk }), []);
});
test('wet ground mirrors the lamps on Medium and High: a phone does not even compile it', async () => {
  const { ShaderChunk } = await import('../vendor/three.module.js'), { joinLamps } = await import('../viewer/lamp-glsl.js'), { MAPS_TAIL } = await import('../viewer/weather-glsl.js'), look = readFileSync(new URL('../look.js', import.meta.url), 'utf8');
  for (const n of [0, 11]) { const chunk = { ...ShaderChunk }; joinLamps(chunk, n); assert.match(chunk.lights_physical_pars_fragment, new RegExp(`\\n#define WET_LAMPS ${n}\\n`)); }
  assert.match(MAPS_TAIL, /#if WET_LAMPS > 0\n[^#]*wetLamps\[ 2 \* i \][^#]*#endif/); assert.match(look, /MIRRORED = COARSE \? 0 : 11/);
  const levels = [...look.matchAll(/ mirrors: (\d+) }/g)].map(m => +m[1]), signals = +look.match(/SIGNALS = (\d+)/)[1]; assert.deepEqual(levels, [0, 4, 8]); assert.equal(levels[2] + signals, 11);
});

test('lampsOf: the lamps among a model\'s meshes, and the same again from the manifest\'s numbers', () => {
  const cube = (x, y, z, r = 0.15) => { const c = [-r, r].flatMap(a => [-r, r].flatMap(b => [-r, r].map(d => [x + a, y + b, z + d]))); return [0, 1, 2, 1, 3, 2, 4, 6, 5, 5, 6, 7, 0, 2, 4, 2, 6, 4, 1, 5, 3, 3, 5, 7, 0, 4, 1, 1, 4, 5, 2, 3, 6, 3, 7, 6].flatMap(i => c[i]); };
  const found = lampsOf([
    { name: 'SW_up_lamp', glass: 'SW_glass_lamp_globe', xyz: [...cube(0, 4, 0, 0.25), ...cube(20, 4, 0, 0.25)], index: null },
    { name: 'SW_festoon', glass: 'SW_glass_lamp_bulb', xyz: [0, 0.5, 1].flatMap(x => cube(40 + x, 3.6, 0, 0.03)), index: null },
    { name: 'SW_hall_window', glass: 'Glass_Pane', xyz: cube(5, 5, 5), index: null },
    { name: 'Lamp_Acorn', posts: [60, 4.1, 0, 60.1, 3.6, 0] },
  ]);
  assert.deepEqual(found.glows.map(g => g.at.map(v => Math.round(v * 10) / 10)), [[0, 4, 0], [20, 4, 0], [40, 3.6, 0], [40.5, 3.6, 0], [41, 3.6, 0], [60, 4.1, 0]], 'every globe, bulb and post, no pane');
  assert.equal(found.lights.length, 4, 'the string lights the ground as one'); assert.ok(found.lights.every(l => l.k > 0 && l.kind.h > 0));
  const packed = JSON.parse(JSON.stringify(packLamps(found))), back = unpackLamps(packed), by = l => `${l.at.map(v => v.toFixed(1))} ${l.kind.h} ${l.k?.toFixed(2)}`;
  assert.deepEqual(Object.keys(packed).sort(), ['bulb', 'post']);
  for (const k of ['glows', 'lights']) assert.deepEqual(back[k].map(by).sort(), found[k].map(by).sort(), k);
  assert.deepEqual(unpackLamps({ ...packed, lantern_of_a_newer_build: { glows: [1, 2, 3], lights: [] } }).glows.length, back.glows.length, 'a kind this viewer does not know is left out');
});

test('lampsOf: the letters of a lit sign in the lamps\' glass are no lamps', () => {
  const head = (x, z) => [-0.1, 0.1].flatMap(a => [x + a, 3, z, x, 3.2, z + a, x, 3, z - a]); // a small body about its place
  const row = Array.from({ length: 6 }, (_, i) => head(30, -105 - 0.7 * i)).flat();
  const { glows, lights } = lampsOf([{ name: 'LIFEF_beds', glass: 'WS339_Lamp_globe_opal', xyz: row, index: null }, { name: 'SW_walk_lamp', glass: 'SW_glass_lamp_globe', xyz: [...head(0, 0), ...head(1.2, 0)], index: null }]);
  assert.equal(glows.length, 2); assert.equal(lights.length, 2, 'two lamps on one post, 1.2 m apart, stay');
});

test('lampsUp: the lamps are on at sunset at full strength, and off by day', () => {
  assert.equal(lampsUp(10), 0); assert.equal(lampsUp(2), 0);
  assert.ok(lampsUp(-0.83) > 0.8, 'the sun\'s upper edge has just gone'); assert.equal(lampsUp(-2), 1); assert.equal(lampsUp(-40), 1);
});

test('lampsOf: a lantern on a wall gives less light than the globe of a post', () => {
  const globe = (x, size) => ({ at: [x, 104, 0], size }), { glows, lights } = lampsOf([{ name: 'SW_Panzer_center_front_lanterns', glass: 'SW_glass_panzer_lamp_globe', own: [globe(0, 0.38), globe(5, 0.38)] }, { name: 'SW_walk_lamp', glass: 'SW_glass_lamp_globe', own: [globe(20, 0.51)] }]);
  assert.deepEqual(glows.map(g => g.kind.id), ['wall', 'wall', 'post']); assert.ok(lights[0].k < 0.5 && lights[2].k === 1);
});

test('lampsOf: the small glass of a lamp at a building is no street lamp, and a small part of a street lamp is no lamp of its own', () => {
  const bar = (x, size) => ({ at: [x, 104, 0], size }), lens = own => lampsOf([{ name: 'SW_Hall_entrance', glass: 'SW_glass_lamp_lens', own }]);
  const { glows, lights } = lens([bar(0, 0.6), bar(0.3, 0.2), bar(10, 0.27)]);
  assert.deepEqual(glows.map(g => [g.kind.id, g.at[0]]), [['lens', 0], ['wall', 10]]);
  assert.ok(lights.length === 2 && lights[1].k < 0.5 && lights[1].kind.h < 4 && glows[1].kind.size < 1);
  for (const [name, size] of [['prop_lens', 0.2], ['SW_Montclair_Heights_lamps', 0.36]]) assert.equal(lampsOf([{ name, glass: 'lamp_lens', own: [bar(0, size)] }]).glows[0].kind.id, 'lens', `${name}: on a pole`);
  assert.deepEqual(unpackLamps(packLamps({ glows, lights })), { glows, lights });
});

test('a small light in a soffit is no street lamp: it lights little and glows small', () => {
  const small = lampKind('SW_glass_lamp_downlight', 'SW_Sprague_Library_fittings_soffit_lights');
  assert.ok(small.strung && small.size < 0.5 && small.light <= 0.1 && small.light > 0);
});

test('litSurface: a deck\'s tubes outshine what they light, and no other surface glows', () => {
  const [tube, sign, wall] = ['SW_plaster_deck_lit_tube', 'SW_plaster_deck_lit_exit', 'SW_concrete_deck_lit_slab'].map(litSurface);
  assert.ok(tube > sign && sign > wall && wall > 0, `${tube} ${sign} ${wall}`);
  for (const name of ['SW_concrete_red_hawk_deck_wall', 'SW_glass_lamp_globe', 'SW_plaster_station_grey_siding', undefined]) assert.equal(litSurface(name), 0);
  assert.ok(litSurface('SW_plastic_station_lit_board_white') > litSurface('SW_metal_station_lit_white') && litSurface('SW_metal_station_lit_white') > 0, 'the signs on US 46 outshine what the pump roof lights');
  const cafe = 'SW_plastic_sprague_lit_cafe_sign', phone = 'SW_metal_sprague_red_sign';
  assert.ok(alwaysLit(cafe) > 0.3 && litSurface(cafe) > 0 && alwaysLit(cafe) + litSurface(cafe) < 0.8, 'the letters over the cafe shine all day, and stay red at night');
  assert.ok(alwaysLit('SW_coat_interior_f6f7fb') > 0.8 && litSurface('SW_coat_interior_f6f7fb') > 0 && !alwaysLit('SW_coat_interior_f2f3f5'), 'the light panels in the ceilings of the rooms are on all day');
  assert.ok(!alwaysLit(phone) && !litSurface(phone) && !alwaysLit(undefined), 'the red phone beside them does not');
  assert.ok(litSurface('SW_plastic_burger_golden_arch') > 1); assert.equal(lampKind('SW_plastic_lamp_canopy_lens', 'SW_Route46_Station_canopy_canopy_lamp').id, 'canopy');
  assert.equal(lampKind('SW_plaster_deck_lit_tube', 'SW_Red_Hawk_Deck_lamps'), null); // it throws no light on the ground map
});

test('groundLit: the ground lights the ceiling over the pumps by day, and no wall, sign or lamp', () => {
  assert.ok(groundLit('SW_metal_station_lit_ceiling_delta') > 0.2 && groundLit('SW_metal_station_lit_ceiling') > 0.2);
  assert.ok(litSurface('SW_metal_station_lit_ceiling') > 0, 'the lamps in it light it after dark');
  for (const name of ['SW_metal_station_lit_white', 'SW_plastic_lamp_canopy_lens', 'SW_concrete_deck_lit_slab', undefined]) assert.equal(groundLit(name), 0);
});

// the TV tower's red lamps (blender/scripted/tvmast/mast.json): three at each of four heights on its legs, one on its top
const MAST = [[163, 8.2], [206, 4.7], [249, 3.1], [292.2, 1.6]].flatMap(([y, r]) => [0, 1, 2].map(k => [-270 + r * Math.cos(k * 2.0944), y, 549 + r * Math.sin(k * 2.0944)])).concat([[-270, 320.5, 549]]);

test('a red obstruction lamp is a kind of its own: it glows red and throws no light on the ground', () => {
  const kind = lampKind('SW_glass_lamp_beacon_red', 'SW_TV_Tower_mast_beacons_UNVERIFIED');
  assert.ok(kind.beacon && kind.rgb[0] > 5 * kind.rgb[1] && kind.rgb[0] > 5 * kind.rgb[2]);
  const rod = ([x, y, z]) => [0, 0.3].flatMap(h => [0, 1, 2].map(i => [x + 0.11 * Math.cos(i * 2.0944), y + h, z + 0.11 * Math.sin(i * 2.0944)])), xyz = [], index = [];
  for (const at of MAST) { const b = xyz.length / 3; xyz.push(...rod(at).flat()); index.push(...[0, 1, 4, 0, 4, 3, 1, 2, 5, 1, 5, 4, 2, 0, 3, 2, 3, 5].map(i => b + i)); }
  const found = lampsOf([{ name: 'SW_TV_Tower_mast_beacons_UNVERIFIED', glass: 'SW_glass_lamp_beacon_red', xyz, index }]);
  assert.equal(found.glows.length, 13, 'every lamp, though one leg has four of them nearly in a line'); assert.equal(found.lights.length, 0);
  const back = unpackLamps(JSON.parse(JSON.stringify(packLamps(found))));
  assert.equal(back.glows.length, 13); assert.ok(back.glows.every(g => g.kind === kind)); assert.equal(back.lights.length, 0);
});
test('flashing: the top and the middle of a tower flash, the lamps between and below burn steadily', () => {
  const heights = (at, on = flashing(at)) => [...new Set(at.filter((_, i) => on[i]).map(p => p[1]))];
  assert.deepEqual(heights(MAST), [249, 320.5]); assert.equal(flashing(MAST).filter(Boolean).length, 4, 'all three of the middle');
  const other = MAST.filter(p => p[1] > 200).map(([x, y, z]) => [x + 900, y - 50, z]), both = flashing([...other, ...MAST]);
  assert.deepEqual(both.slice(-13), flashing(MAST), 'each tower by itself, in whatever order'); assert.deepEqual(heights([...other, ...MAST], both.map((v, i) => v && i < other.length)), [199, 270.5]);
  assert.deepEqual(flashing([[0, 60, 0]]), [true], 'one lamp is the top'); assert.deepEqual(flashing([[0, 60, 0], [0, 30, 0]]), [true, false]); assert.deepEqual(flashing([]), []);
});
test('flashAt: 20 to 40 times a minute, slowly on and off, in a few steps so that a still view needs few frames', () => {
  assert.ok(60 / FLASH_S >= 20 && 60 / FLASH_S <= 40);
  const at = Array.from({ length: 2000 }, (_, i) => flashAt(i / 2000 * FLASH_S)), changes = at.filter((v, i) => v !== at[(i + 1999) % 2000]).length;
  assert.equal(Math.max(...at), 1); assert.equal(Math.min(...at), 0); assert.ok(changes >= 6 && changes <= 10, `${changes} steps in one flash`);
  at.forEach((v, i) => assert.ok(Math.abs(v - at[(i + 1999) % 2000]) <= 0.4, 'no jump from dark to full'));
  assert.equal(flashAt(12345 * FLASH_S + 0.3), flashAt(0.3)); assert.ok(at.filter(v => v === 1).length > 300 && at.filter(v => v === 0).length > 300);
});
test('beaconsUp: from sunset to sunrise, and by day in weather that hides the tower', async () => {
  const { STATES } = await import('../viewer/weather-math.js');
  for (const name of ['clear', 'cloudy', 'overcast']) assert.equal(beaconsUp(40, STATES[name]), 0, name);
  for (const name of ['rain', 'storm', 'snow', 'fog']) assert.equal(beaconsUp(40, STATES[name]), 1, name);
  assert.equal(beaconsUp(-5, STATES.clear), 1); assert.equal(beaconsUp(-1, STATES.clear), lampsUp(-1), 'with the campus lamps');
});

test('the floodlights on the roof of the Student Center light the plaza from their own height', () => {
  const { lights } = lampsOf([{ name: 'SW_Student_Center_front_lamps', glass: 'SW_glass_lamp_lens', own: [{ at: [0, 154, 0], size: 0.6 }, { at: [6, 147, 0], size: 0.11 }] }]);
  assert.deepEqual(lights.map(l => [l.kind.id, l.kind.h]), [['roof', 13], ['wall', 3]]);
});

test('a neon tube glows along all its length, has its lights on the tube and none for the map of the ground', () => {
  // two thin strips with a corner between them, 12 m and 9 m long
  const strip = (a, b) => [...a, ...b, a[0], a[1] + 0.04, a[2], ...b, b[0], b[1] + 0.04, b[2], a[0], a[1] + 0.04, a[2]];
  const xyz = [...strip([0, 4, 0], [12, 4, 0]), ...strip([12, 4, 0], [12, 4, -9])], on = ([x, , z]) => Math.abs(z) < 0.01 || Math.abs(x - 12) < 0.01;
  const { glows, lights } = lampsOf([{ name: 'SW_Red_Hawk_Diner_band', glass: 'SW_metal_red_diner_blue_tube', xyz }]);
  assert.ok(glows.length > 30 && glows.length < 60, String(glows.length));
  assert.ok(glows.every(g => on(g.at)) && lights.length > 1 && lights.length < 6 && lights.every(l => on(l.at) && l.kind.tint));
  const red = lampsOf([{ name: 'SW_Red_Hawk_Diner_band', glass: 'SW_metal_red_diner_red_tube', xyz }]);
  assert.ok(red.glows.length > 30 && red.lights.length === 0);
  const back = unpackLamps(packLamps({ glows, lights })); assert.equal(back.lights.length, lights.length); assert.equal(back.glows[0].kind.id, 'neonblue');
});
