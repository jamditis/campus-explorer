import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { fixTone, finishMetal, fixClayRoofTone, CLAY_ROOF_TONE, MEASURED, takesPaintLayers, hasOwnPaint, asphaltGain, asphaltTone, sheetGain } from '../viewer/tone.js';

const color = (r, g, b) => ({
  r, g, b,
  multiplyScalar(s) { this.r *= s; this.g *= s; this.b *= s; return this; },
});
const lum = c => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;

test('every red roof has the one clay of the photographs', () => {
  const clay = c => assert.deepEqual([c.r, c.g, c.b], CLAY_ROOF_TONE);
  for (const [name, r, g, b] of [
    ['SW_rooftile_roof_eaccc5', 0.823, 0.604, 0.558], ['SW_rooftile_roof_b78e81', 0.474, 0.27, 0.22], // washed out in the export or the ortho
    ['SW_rooftile_cap_898a86', 0.25, 0.254, 0.238], ['Roof_barrel_tile_course', 0.25, 0.254, 0.238], // grey tile courses
    ['SW_rooftile_roof_a5543e', 0.376, 0.089, 0.048], ['Kasser_tile_edge_terracotta_co', 0.38, 0.085, 0.05], ['SW_rooftile_pavilion', 0.413, 0.13, 0.068],
  ]) { const c = color(r, g, b); fixClayRoofTone(name, c); clay(c); }
  for (const [name, r, g, b] of [['light_roof_tile', 0.75, 0.73, 0.71], ['Eave_tile_top_soffit_under', 0.232, 0.072, 0.036]]) {
    const c = color(r, g, b); fixClayRoofTone(name, c); assert.deepEqual([c.r, c.g, c.b], [r, g, b], `${name} keeps its own`);
  }
});

test('walks, brick and mulch have the tones of the photographs, whatever the tile carries', () => {
  const at = (name, r, g, b, map = false) => { const c = color(r, g, b); fixTone(name, c, map); return c; };
  const walk = at('SW_concrete_base', 0.44, 0.43, 0.4), again = at('SW_concrete_base', walk.r, walk.g, walk.b);
  assert.deepEqual([again.r, again.g, again.b], [walk.r, walk.g, walk.b], 'a tile exported with the right tone stays');
  assert.ok(walk.r / walk.g > 1.1 && Math.abs(lum(walk) / 0.43 - 0.9) < 0.05, 'warmer, about as light');
  const brick = at('SW_pavers_red_base', 0.28, 0.155, 0.115); assert.ok(brick.r / brick.g > 2 && lum(brick) > 1.6 * 0.179);
  const mulch = at('SW_mulch_base', 0.09, 0.06, 0.04); assert.ok(mulch.r / mulch.g < 1.25 && mulch.g / mulch.b < 1.5 && lum(mulch) / lum(walk) > 0.1 && lum(mulch) / lum(walk) < 0.2, 'dark and nearly grey');
  assert.ok(lum(at('SPR_roof_membrane_grey', 0.392, 0.392, 0.381)) > 3 * lum(at('SPR_roof_membrane_white', 0.73, 0.73, 0.701)), 'the west roof is the white one');
  assert.equal(at('SW_concrete_base', 1, 1, 1, true).r, 1, 'a texture has its own colours');
});

test('the scripted build paints its paving and mulch in the measured tones', () => {
  const src = readFileSync(new URL('../blender/scripted/ground.py', import.meta.url), 'utf8'), table = src.slice(src.indexOf('COLOUR = {'), src.indexOf('ROUGH = {'));
  for (const [kind, name] of [['concrete', 'concrete'], ['concrete_worn', 'concrete_worn'], ['mulch', 'mulch'], ['pavers', 'pavers'], ['brick_pavers', 'pavers_red']]) {
    const m = table.match(new RegExp(`^    "${kind}": \\(([\\d., ]+)\\)`, 'm'));
    assert.deepEqual(m[1].split(',').map(Number), MEASURED[`SW_${name}_base`], kind);
  }
});

test('fixTone darkens Granite_Curb when the granite image was dropped', () => {
  const c = color(0.8, 0.8, 0.8);
  fixTone('Granite_Curb', c, false);
  const l = lum(c);
  assert.ok(Math.abs(l - 0.8 * 0.44) < 1e-9, `luminance ${l}`);
  assert.ok(l >= 0.25 && l <= 0.36, `mid-grey granite range, got ${l}`);
});

test('fixTone is a no-op when a base-color map is present', () => {
  const c = color(0.8, 0.8, 0.8);
  fixTone('Granite_Curb', c, true);
  assert.equal(lum(c), 0.8);
});

test('fixTone is a no-op for already mid-grey granite and for other stone', () => {
  const grey = color(0.39, 0.385, 0.375);
  const before = lum(grey);
  fixTone('WS35_grey_granite', grey, false);
  assert.equal(lum(grey), before);

  const sill = color(0.86, 0.84, 0.78);
  const sl = lum(sill);
  fixTone('MH_win_sill_cast_stone', sill, false);
  assert.equal(lum(sill), sl);

  const mid = color(0.35, 0.35, 0.35);
  fixTone('Granite_Curb', mid, false);
  assert.equal(lum(mid), 0.35);
});

test('fixTone restores authored amphitheater colours when the export collapsed to white or a pale factor', () => {
  const seat = color(1, 1, 1);
  fixTone('hn_amphi_seat_stone_blocks', seat, false);
  assert.equal(seat.r, 0.215);
  assert.equal(seat.g, 0.176);
  assert.equal(seat.b, 0.141);

  const stage = color(0.797, 0.787, 0.77);
  fixTone('io_amphi_stage_concrete', stage, false);
  assert.equal(stage.r, 0.25);

  const field = color(0.45, 0.45, 0.45);
  fixTone('hn_amphi_base_fieldstone', field, false);
  assert.equal(field.r, 0.22);

  // leave alone when the shipped colour already matches
  const ok = color(0.215, 0.176, 0.141);
  fixTone('hn_amphi_seat_stone_blocks', ok, false);
  assert.equal(ok.r, 0.215);
});

test('fixTone does not invent amphitheater colours when a map is present', () => {
  const c = color(1, 1, 1);
  fixTone('hn_amphi_seat_stone_blocks', c, true);
  assert.equal(lum(c), 1);
});

test('fixTone gives turf that lost its colour in the export the scripted turf tone', () => {
  // fs_turf (Pittser Field) ships as the export's neutral 0.45 grey
  const c = color(0.45, 0.45, 0.45);
  fixTone('fs_turf', c, false);
  assert.deepEqual([c.r, c.g, c.b], [0.03, 0.12, 0.04]);
  // an authored turf green is kept
  const own = color(0.029, 0.051, 0.025);
  fixTone('WS186_Sprague_artificial_turf_ortho2020_UNVERIFIEDtone', own, false);
  assert.deepEqual([own.r, own.g, own.b], [0.029, 0.051, 0.025]);
  // a grey lawn, or turf with its own image, is left alone
  const lawn = color(0.45, 0.45, 0.45);
  fixTone('COLE_lawn_post2020_bs', lawn, false);
  assert.equal(lawn.r, 0.45);
  const mapped = color(1, 1, 1);
  fixTone('SW_turf_painted_stadium_p037_0', mapped, true);
  assert.equal(mapped.r, 1);
  // white line paint on turf stays white
  const paint = color(1, 1, 1);
  fixTone('fs_turf_line_paint', paint, false);
  assert.equal(paint.g, 1);
});

import { fixCat } from '../viewer/cat.js';
import { SURFACES } from '../viewer/surfaces.js';

test('fixCat refiles fieldstone and concrete bed curbs, and labels amphitheater nosings as stone', () => {
  assert.equal(fixCat('hn_amphi_base_fieldstone', 'grass'), 'stone');
  assert.equal(fixCat('WS159_bed_edge_concrete_curb', 'mulch'), 'concrete');
  assert.equal(fixCat('ip_amphi_aisle_nosing_worn', ''), 'stone');
  // do not steal real lawn or mulch
  assert.equal(fixCat('CCOM_lawn_grass', 'grass'), 'grass');
  assert.equal(fixCat('WS159_mulch_dark_shredded', 'mulch'), 'mulch');
});


test('fixCat files stainless and aluminium as metal, and a grass plinth as concrete', () => {
  assert.equal(fixCat('OD_stair_rail_satin_stainless_UNVERIFIED', 'concrete'), 'metal');
  assert.equal(fixCat('OD_stair_nosing_aluminium_UNVERIFIED', 'concrete'), 'metal');
  assert.equal(fixCat('fo_cogen_plinth', 'grass'), 'concrete');
  assert.equal(fixCat('CCOM_lawn_grass', 'grass'), 'grass');
});

test('finishMetal restores satin metalness and roughness after a concrete overwrite', () => {
  const rail = { metalness: 0, roughness: 0.85 };
  finishMetal('OD_stair_rail_satin_stainless_UNVERIFIED', rail);
  assert.equal(rail.metalness, 1);
  assert.equal(rail.roughness, 0.22);

  const nose = { metalness: 0, roughness: 0.85 };
  finishMetal('OD_stair_nosing_aluminium_UNVERIFIED', nose);
  assert.equal(nose.metalness, 0.8);
  assert.equal(nose.roughness, 0.38);

  const other = { metalness: 0, roughness: 0.85 };
  finishMetal('Wall_stucco_mission', other);
  assert.equal(other.metalness, 0);
  assert.equal(other.roughness, 0.85);

  const screen = { metalness: 0.2, roughness: 0.3 };
  finishMetal('NZ_screen_case_white_aluminium_UNVERIFIED', screen);
  assert.equal(screen.metalness, 0.2);
  assert.equal(screen.roughness, 0.3);

  const bin = { metalness: 1, roughness: 0.32 };
  finishMetal('OC_bin_brushed_stainless_UNVERIFIED', bin);
  assert.equal(bin.metalness, 1);
  assert.equal(bin.roughness, 0.32);
});

test('the paint layers of the main model stay off the ground that has a plan of its own', () => {
  assert.equal(takesPaintLayers('KY_college_ave_asphalt_UNVERIFIED'), true);
  assert.equal(takesPaintLayers('fn_lot_asphalt'), true);
  assert.equal(takesPaintLayers(undefined), true);
  assert.equal(takesPaintLayers('SW_asphalt_painted_quads_p510_0'), false);
  assert.equal(takesPaintLayers('SW_asphalt_plain'), false);
});

test('asphalt with its own paint keeps the tones it was made with', () => {
  assert.equal(hasOwnPaint('SW_asphalt_painted_bloomfield'), true); assert.equal(hasOwnPaint('SW_asphalt_painted_quads_p510_0'), true);
  assert.equal(hasOwnPaint('freeway_asphalt'), false); assert.equal(hasOwnPaint(undefined), false);
});

test('a surface that stands many times takes its picture by the side that it has where it stands', () => {
  const src = readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8'), from = src.indexOf('vec4 tpW = vec4(transformed, 1.0);'), shader = src.slice(from, src.indexOf('`', from));
  assert.match(shader, /tpW = instanceMatrix \* tpW;/); assert.match(shader, /tpN = mat3\(instanceMatrix\) \* /, 'a trunk that is turned by a quarter showed streaks across it');
  assert.match(shader, /vTpNrm = normalize\(mat3\(modelMatrix\) \* tpN\);/);
});

test('asphalt lies between the old roads and grey lots of the photographs, and keeps the order of its tones', () => {
  const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722, of = v => lum(asphaltTone([v, v, v]));
  assert.ok(Math.abs(of(0.02) - 0.11) < 0.001 && Math.abs(of(0.58) - 0.155) < 0.001);
  assert.ok(of(0.3) < of(0.35) && of(0.35) < of(0.4));
  assert.equal(asphaltGain({ r: 0, g: 0, b: 0 }), 1);
  assert.ok(Math.abs(0.19 * sheetGain(0.19) - 0.155) < 1e-9, 'the asphalt of a paint sheet is no lighter'); assert.deepEqual([0.1, 0.5].map(sheetGain), [1, 1], 'Bloomfield\'s streets and paint stay');
  const [r, g, b] = asphaltTone([0.3, 0.3, 0.3]);
  assert.ok(r > g && g > b, 'a little warm');
});

test('the sky is drawn after everything solid, and what is seen through after the sky', () => {
  const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), look = read('look.js');
  const at = Number(look.match(/^\s*sky\.renderOrder = (\d+);/m)[1]);
  for (const f of ['look.js', 'trees.js', 'tools/teaser/page.mjs', ...readdirSync(new URL('../viewer/', import.meta.url)).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)]) {
    for (const [, n] of read(f).replace(/sky\.renderOrder = \d+;/, '').matchAll(/renderOrder = (-?\d+)/g)) assert.ok(Number(n) < at, `${f}: ${n}`);
  }
  // three draws all that is `transparent` after all that is not: these stay in front of the sky by it
  for (const [f, n] of [['viewer/sky.js', 2], ['viewer/skyline.js', 2], ['viewer/precip.js', 1], ['viewer/beacons.js', 1]]) assert.equal(read(f).match(/transparent: true, (?:opacity: 0, )?depthWrite: false/g)?.length, n, f);
});

test('a see-through sheet with two sides is drawn once: three.js would draw it back and front and work its program out anew for each', () => {
  const look = readFileSync(new URL('../look.js', import.meta.url), 'utf8');
  const fence = look.match(/else if \(m\.transparent\) \{[\s\S]*?\n        \}/)[0]; assert.match(fence, /m\.forceSinglePass = true/, 'fence fabric, netting, stains');
  for (const [line, name] of look.matchAll(/^.*?(\w+)\.transparent = true;.*DoubleSide.*$/gm)) assert.ok(line.includes(`${name}.forceSinglePass = true`), line.trim().slice(0, 120));
});

test('the shader reads only fields that the table of surfaces has: a drawn picture gets no large-scale mix', () => {
  const look = readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8');
  const fields = new Set(Object.values(SURFACES).flatMap(Object.keys));
  for (const [, field] of look.matchAll(/\brow\.(\w+)/g)) assert.ok(fields.has(field), `row.${field}`);
  assert.match(look, /tpMacro = row\.drawn \? \{ value: 0 \}/);
});
