import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BufferAttribute, Quaternion, Matrix4, Vector3 } from '../vendor/three.module.js';
import { toNormalizedInt16, linearPart, instanceShift, unitQuats, fewestBits, decodeUnit, isInside, isWhite, hasClock, gridExp } from '../tools/web-export/pack.mjs';

test('instance rotations stored as normalized int16 decode to the same turn in three.js', () => {
  const qs = [[0, 0, 0, 1], [0, 0.3826834, 0, 0.9238795], [0.1, -0.7, 0.2, 0.6782330], [0, -1, 0, 0]];
  const packed = toNormalizedInt16(new Float32Array(qs.flat()));
  assert.ok(packed instanceof Int16Array);
  assert.equal(packed[3], 32767);
  assert.equal(packed[13], -32767);
  // the path GLTFLoader takes for EXT_mesh_gpu_instancing: a normalized attribute read per instance
  const attr = new BufferAttribute(packed, 4, true), q = new Quaternion();
  qs.forEach((want, i) => {
    q.fromBufferAttribute(attr, i);
    const dot = Math.abs(q.x * want[0] + q.y * want[1] + q.z * want[2] + q.w * want[3]);
    const angle = 2 * Math.acos(Math.min(1, dot));
    assert.ok(angle < 1e-4, `instance ${i} turned by ${angle} rad`);
  });
});

test('values outside -1..1 are clamped, not wrapped', () => {
  assert.deepEqual([...toNormalizedInt16(new Float32Array([1.00001, -1.2]))], [32767, -32767]);
});

test('the linear part of an instance matrix is what three.js composes, unit quaternion or not', () => {
  for (const [q, sc] of [[[0, 0, 0, 1], [1, 1, 1]], [[0.1, -0.7, 0.2, 0.678233], [2, 0.5, 3]], [[0.3, 0.2, -0.1, 0.9], [1.5, 1.5, 1.5]]]) {
    const m = new Matrix4().compose(new Vector3(), new Quaternion(...q), new Vector3(...sc)).elements;
    const want = [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]];
    linearPart(q, sc).forEach((v, i) => assert.ok(Math.abs(v - want[i]) < 1e-12, `${q} ${i}`));
  }
});

test('an instance shift bounds how far any vertex within the radius moves', () => {
  const a = { t: [1, 2, 3], q: [0, 0, 0, 1], s: [1, 1, 1] };
  assert.equal(instanceShift(a, a, 10), 0);
  assert.ok(Math.abs(instanceShift(a, { ...a, t: [1.003, 2, 3] }, 10) - 0.003) < 1e-12);
  // a 1 mrad turn moves a vertex 5 m out by 5 mm; the bound may be larger, never smaller
  const turned = { ...a, q: [0, Math.sin(0.0005), 0, Math.cos(0.0005)] };
  const shift = instanceShift(a, turned, 5);
  assert.ok(shift >= 0.005 - 1e-9 && shift < 0.0075, `${shift}`);
  // scale: 1 % larger, 2 m radius: at least 2 cm
  assert.ok(instanceShift(a, { ...a, s: [1.01, 1.01, 1.01] }, 2) >= 0.02 - 1e-9);
  // a quaternion a little off unit length composes to a slightly sheared matrix: making it unit moves vertices
  const off = { ...a, q: [0, 0.3 * 0.99, 0, 0.9539392 * 0.99] }, unit = { ...off, q: unitQuats(new Float32Array(off.q)) };
  assert.ok(instanceShift(off, unit, 1) > 0.005);
});

test('quaternions are made unit length, and decoded from normalized integers', () => {
  const u = unitQuats(new Float32Array([0, 0, 0, 2, 0, 3, 0, 4, 0, 0, 0, 0]));
  assert.deepEqual([...u.slice(0, 8)].map(x => +x.toFixed(6)), [0, 0, 0, 1, 0, 0.6, 0, 0.8]);
  assert.deepEqual([...u.slice(8)], [0, 0, 0, 1]); // a zero quaternion becomes no turn
  assert.deepEqual([...decodeUnit(new Int16Array([32767, -32767, -32768, 0]))], [1, -1, -1, 0]);
  assert.deepEqual([...decodeUnit(new Int8Array([127, -128]))], [1, -1]);
  assert.deepEqual([...decodeUnit(new Uint8Array([255, 0]))], [1, 0]);
});

test('fewestBits takes the first candidate within tolerance, else null', () => {
  const err = b => 2 ** -b;
  assert.equal(fewestBits([8, 10, 12, 14], err, 0.001), 10);
  assert.equal(fewestBits([8, 10], err, 1e-6), null);
});

test('a vertex colour is dropped only when every vertex is opaque white, which multiplies by one', () => {
  assert.equal(isWhite(new Uint8Array([255, 255, 255, 255, 255, 255, 255, 255]), true), true);
  assert.equal(isWhite(new Uint16Array([65535, 65535, 65535]), true), true);
  assert.equal(isWhite(new Float32Array([1, 1, 1, 1]), false), true);
  assert.equal(isWhite(new Uint8Array([255, 255, 254, 255]), true), false);
  assert.equal(isWhite(new Uint8Array([255, 255, 255, 128]), true), false); // see-through
  assert.equal(isWhite(new Float32Array([1, 0.99, 1]), false), false);
  assert.equal(isWhite(new Uint8Array([]), true), false);
});

test('a tile with a clock is drawn whole at every distance', () => {
  assert.equal(hasClock(['SW_clock_uh_north_dial_UNVERIFIED', 'CLOCK_uh_north_hour', 'CLOCK_uh_north_minute']), true);
  assert.equal(hasClock(['UH_Tower', 'KH_NJT_clock_tower_lidar_footprint', '']), false);
});

test('the detail levels leave out rooms, not the floors that lie outdoors', () => {
  for (const name of ['SW_CCOM_hall_floor_UNVERIFIED', 'QU_G_floor_UNVERIFIED', 'SW_adopt_dd_SOUTH0_ceiling_tile', 'SW_CCOM_lobby_newsroom_glass_panels_UNVERIFIED', 'SW_CCIS_F1_ceiling_UNVERIFIED', 'CCOM_int_newsroom_G_20261014v', 'SW_wood_interior_door']) {
    assert.ok(isInside(name), name);
  }
  for (const name of [
    'SW_Kasser_entry_access_floor', // the terrace before the theatre: without it a hole is left in the plaza
    'SW_Kasser_theater_arcade_floor',
    'CM_Partridge_E_arcade_floor_and_walk_UNVERIFIED',
    'Partridge_loggia_floor_plain',
    'WS173_driveway_D3_S_of_NormalAve_W_LiDAR2023_int_UNVERIFIED',
    'SW_ground_quads_concrete_0',
    'SW_Stone_Hall_lounge', // a whole wing of the hall, from outside
    'SW_Calcia_Hall_walls_body_west_ground_floor_UNVERIFIED',
    'SW_Panzer_center_gable_ground_floor',
    'SW_concrete_dickson_entrance_floor',
    '',
  ]) assert.ok(!isInside(name), name);
});

test('positions on the grid decode to within half a step, and a second run moves nothing', () => {
  const values = Float32Array.from({ length: 3000 }, (_, i) => Math.sin(i * 12.9898) * 1400);
  const { words, floats } = gridExp(values, 11);
  // as the EXPONENTIAL filter of EXT_meshopt_compression decodes a word: 24 bits of mantissa, 8 of exponent, both signed
  assert.deepEqual(Float32Array.from(words, w => ((w << 8) >> 8) * 2 ** (w >> 24)), floats);
  values.forEach((v, i) => assert.ok(Math.abs(floats[i] - v) <= 2 ** -12, `${v} -> ${floats[i]}`));
  assert.deepEqual(gridExp(floats, 11).words, words);
});

test('a far point moves no more than the last step of its own float, and equal points stay equal', () => {
  const ulp = v => 2 ** (Math.floor(Math.log2(Math.abs(v))) - 23);
  const far = Float32Array.of(9000.123, -70000.5, 123456.789, 4095.9999, 5200.77);
  gridExp(far, 11).floats.forEach((v, i) => assert.ok(Math.abs(v - far[i]) <= ulp(far[i]), `${far[i]} -> ${v}`));
  const seam = Float32Array.of(12.3456789, 98.7654321), other = Float32Array.of(98.7654321, 12.3456789);
  assert.equal(gridExp(seam, 11).floats[0], gridExp(other, 11).floats[1], 'two tiles that share an edge still share it');
});
