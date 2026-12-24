import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BufferAttribute, Quaternion, Matrix4, Vector3 } from '../vendor/three.module.js';
import { toNormalizedInt16, farImageSize, linearPart, instanceShift, unitQuats, fewestBits, decodeUnit, isInside, isWhite, farWorthIt, hasClock, paneQuads } from '../tools/web-export/pack.mjs';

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

test('far-version images are half size per side, never below one pixel', () => {
  assert.deepEqual(farImageSize([1024, 1024]), [512, 512]);
  assert.deepEqual(farImageSize([1781, 1685]), [891, 843]);
  assert.deepEqual(farImageSize([200, 1]), [100, 1]);
  assert.deepEqual(farImageSize([64, 64]), [64, 64]); // small images are left as they are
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

test('a far version is kept only when it draws clearly less than its full tile', () => {
  assert.equal(farWorthIt({ tris: 600000, draws: 140 }, { tris: 200000, draws: 113 }), true); // a third of the triangles
  assert.equal(farWorthIt({ tris: 1000, draws: 100 }, { tris: 950, draws: 30 }), true); // far fewer draw calls
  assert.equal(farWorthIt({ tris: 100000, draws: 6 }, { tris: 92000, draws: 6 }), false); // nearly a copy
  assert.equal(farWorthIt({ tris: 5000, draws: 3 }, { tris: 0, draws: 0 }), false); // empty
  assert.equal(farWorthIt({ tris: 0, draws: 0 }, { tris: 0, draws: 0 }), false);
});
test('a tile with a clock is drawn whole at every distance', () => {
  assert.equal(hasClock(['SW_clock_uh_north_dial_UNVERIFIED', 'CLOCK_uh_north_hour', 'CLOCK_uh_north_minute']), true);
  assert.equal(hasClock(['UH_Tower', 'KH_NJT_clock_tower_lidar_footprint', '']), false);
});

test('keepSkyline puts back whole the tall pieces simplifying cut down, and only those', async () => {
  const { keepSkyline } = await import('../tools/web-export/pack.mjs');
  const P = [], I = [];
  const quad = (x0, y0, x1, y1) => { const b = P.length / 3; P.push(x0, y0, 0, x1, y0, 0, x1, y1, 0, x0, y1, 0); I.push(b, b + 1, b + 2, b, b + 2, b + 3); return b; };
  quad(0, 0, 0.6, 21.6); // antenna, triangles 0-1
  const post = quad(10, 0, 10.3, 3); // a 3 m post, triangles 2-3: under `tall`
  quad(20, 0, 30, 10); // a wall, triangles 4-5: kept by the simplifier
  const id = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const J = new Uint32Array(I.slice(12, 18)); // the simplifier dropped the antenna and the post
  const { indices, restored } = keepSkyline(new Float32Array(P), new Uint32Array(I), J, id);
  assert.equal(restored, 1);
  assert.deepEqual([...indices], [...I.slice(12, 18), ...I.slice(0, 6)]); // what was kept, then the antenna
  assert.ok(![...indices].some(v => v >= post && v < post + 4)); // the short post stays out
  // a piece cut down by less than `drop` stays as simplified; nothing to put back returns J itself
  const same = keepSkyline(new Float32Array(P), new Uint32Array(I), new Uint32Array(I), id);
  assert.equal(same.restored, 0);
});

test('keepSkyline joins vertices that meet: a hard-edged piece is one piece', async () => {
  const { keepSkyline } = await import('../tools/web-export/pack.mjs');
  // two 3 m panels stacked into a 6 m column, with their own vertices (a hard edge at y 3); the top panel is gone
  const P = new Float32Array([0, 0, 0, 1, 0, 0, 1, 3, 0, 0, 3, 0, 0, 3, 0, 1, 3, 0, 1, 6, 0, 0, 6, 0]);
  const I = new Uint32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
  const { indices, restored } = keepSkyline(P, I, I.slice(0, 6), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  assert.equal(restored, 1);
  assert.deepEqual([...indices], [...I]);
});

test('paneQuads places each instance\'s quad in the world, two triangles a pane, lit by its face', () => {
  const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const world = [...I]; world[12] = 100; // the node: 100 m along x
  const a = [...I]; a[13] = 5; // an instance 5 m up
  const b = [2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 1]; // one twice the size
  const quad = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]];
  const { positions, normals, indices } = paneQuads(world, [a, b], quad, [0, 1, 2, 0, 2, 3]);
  assert.deepEqual(positions.slice(0, 6), [100, 5, 0, 101, 5, 0]);
  assert.deepEqual(positions.slice(12 + 6, 12 + 9), [102, 2, 0]);
  assert.deepEqual(normals.slice(0, 3), [0, 0, 1]);
  assert.deepEqual(indices, [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
});

test('paneQuads moves each pane out from its own room, in world metres, whatever the node scale', () => {
  const S = [10, 0, 0, 0, 0, 10, 0, 0, 0, 0, 10, 0, 0, 0, 0, 1]; // a quantized node: positions scaled 10x
  const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const quad = [[0, 0, 0], [0.1, 0, 0], [0.1, 0.1, 0], [0, 0.1, 0]];
  const { positions } = paneQuads(S, [I], quad, [0, 1, 2, 0, 2, 3], 0.3, [[0.5, 0.5, -2]]); // the room 2 m behind, in the world
  assert.ok(Math.abs(positions[2] - 0.3) < 1e-9, `z ${positions[2]}`); // 0.3 m out along +z, not 3 m
});

test('the far versions leave out rooms, not the floors that lie outdoors', () => {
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

/** A thin round bar with six sides and both ends closed, as blender/scripted/kit.py `tube` makes it, added to `to` ({ P, I }). */
function rod(to, a, b, r) {
  const d = b.map((v, k) => v - a[k]), l = Math.hypot(...d), w = d.map(v => v / l), h = Math.abs(w[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  const cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]];
  let u = cross(w, h); const n = Math.hypot(...u); u = u.map(v => v / n); const v = cross(w, u), base = to.P.length / 3;
  for (const end of [a, b]) for (let i = 0; i < 6; i++) { const t = i * Math.PI / 3; to.P.push(...end.map((c, k) => c + r * (Math.cos(t) * u[k] + Math.sin(t) * v[k]))); }
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; to.I.push(base + i, base + j, base + 6 + j, base + i, base + 6 + j, base + 6 + i); }
  for (let i = 1; i < 5; i++) to.I.push(base, base + i + 1, base + i, base + 6, base + 6 + i, base + 7 + i);
}
/** A lattice mast `tall` metres high in panels of 4 m: three legs, the level bars and two braces a face, painted in two colours by turns, with small rails. */
function mast(tall, { x = 0, wide = 5 } = {}) {
  const one = { P: [], I: [] }, two = { P: [], I: [] }, leg = (k, y) => { const s = (1 - 0.8 * y / tall) * wide, t = k * 2 * Math.PI / 3; return [x + s * Math.cos(t), y, s * Math.sin(t)]; };
  const add = (y, ...bar) => rod(Math.floor(y / 20) % 2 ? two : one, ...bar);
  for (let y = 0; y < tall; y += 4) for (let k = 0; k < 3; k++) {
    const [a, b, c, d] = [leg(k, y), leg((k + 1) % 3, y), leg((k + 1) % 3, y + 4), leg(k, y + 4)], top = c.map((v, i) => (v + d[i]) / 2);
    add(y, a, d, 0.15); add(y, d, c, 0.06); add(y, a, top, 0.07); add(y, b, top, 0.07);
    rod(one, top, [top[0], top[1] + 1, top[2]], 0.03); // a rail's post
  }
  return { prims: [one, two].map(p => ({ P: new Float32Array(p.P), I: new Uint32Array(p.I) })) };
}
const ID = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
const area = l => l.reduce((s, b) => s + 2 * b.r * Math.hypot(...b.a.map((v, k) => v - b.b[k])), 0);

test('a mast of thin bars is known by what it is: bars that touch and together stand tall and slender', async () => {
  const { latticeBars } = await import('../tools/web-export/pack.mjs');
  const of = parts => latticeBars(parts.map(p => ({ ...p, m: ID })));
  const { prims } = mast(60), got = of(prims), kept = got.flatMap(g => g.bars), near = r => kept.filter(b => Math.abs(b.r / r - 1.05) < 0.05).length;
  assert.equal(near(0.15), 9, 'the three legs, each a bar in each of its three bands of paint: pieces that meet end to end are one');
  assert.equal(near(0.07), 90, 'all braces'); assert.ok(near(0.06) >= 25 && near(0.06) <= 45, 'most of the 45 level bars'); assert.equal(near(0.03), 0, 'no post of a rail');
  assert.ok(got.every((g, i) => g.rest.length === 0 && g.bars.length > 20), 'nothing of it is left to the simplifier, and each bar keeps its colour');
  assert.ok(Math.max(...kept.flatMap(b => [b.a[1], b.b[1]])) > 59.9 && Math.min(...kept.flatMap(b => [b.a[1], b.b[1]])) < 0.1, 'to its top and its foot');
  // what is lower, wider or thicker is no such mast, and stays with the simplifier
  const fence = { P: [], I: [] }; for (let x = 0; x < 150; x += 3) { rod(fence, [x, 0, 0], [x, 2, 0], 0.04); rod(fence, [x, 2, 0], [x + 3, 2, 0], 0.04); }
  const front = { P: [], I: [] }; for (let x = 0; x <= 60; x += 3) for (let y = 0; y < 48; y += 4) { rod(front, [x, y, 0], [x, y + 4, 0], 0.05); if (x < 60) rod(front, [x, y, 0], [x + 3, y, 0], 0.05); }
  const pole = { P: [], I: [] }; rod(pole, [0, 0, 0], [0, 50, 0], 0.3);
  const chimney = { P: [], I: [] }; for (let y = 0; y < 60; y += 5) for (let k = 0; k < 3; k++) rod(chimney, [k, y, 0], [k, y + 5, 0], 0.8);
  for (const [name, p] of Object.entries({ fence, 'the mullions of a wide front': front, 'one pole': pole, chimney, 'a goal frame': mast(12, { wide: 1 }).prims[0] })) {
    const [g] = of([{ P: new Float32Array(p.P), I: new Uint32Array(p.I) }]); assert.equal(g.bars.length, 0, name); assert.equal(g.rest.length, p.I.length, name);
  }
});
test('the pole on top of a mast is a bar of it, collar and all', async () => {
  const { latticeBars } = await import('../tools/web-export/pack.mjs'), { P, I } = mast(60).prims[0], two = mast(60).prims[1], top = { P: [...P], I: [...I] };
  // one closed body of rings, as the plan's `profile` turns it: a wide collar at its foot and a thin pole of 20 m above
  const rings = [[0.3, 59], [0.3, 60], [0.95, 60.02], [0.95, 60.2], [0.29, 60.22], [0.24, 80]], base = P.length / 3;
  for (const [r, y] of rings) for (let i = 0; i < 6; i++) top.P.push(r * Math.cos(i * Math.PI / 3), y, r * Math.sin(i * Math.PI / 3));
  for (let k = 0; k < rings.length - 1; k++) for (let i = 0; i < 6; i++) { const a = base + 6 * k + i, b = base + 6 * k + (i + 1) % 6; top.I.push(a, a + 6, b, b, a + 6, b + 6); }
  const got = latticeBars([{ P: new Float32Array(top.P), I: new Uint32Array(top.I), m: ID }, { ...two, m: ID }]), pole = got[0].bars.find(b => Math.max(b.a[1], b.b[1]) > 79.9);
  assert.ok(pole, 'to its tip'); assert.ok(pole.r > 0.24 && pole.r < 0.35, `as thick as most of it is: ${pole.r}`);
});
test('a wall beside the mast stays with the simplifier, triangle for triangle', async () => {
  const { latticeBars } = await import('../tools/web-export/pack.mjs'), { P, I } = mast(60).prims[0], base = P.length / 3;
  const wall = [30, 0, 0, 40, 0, 0, 40, 8, 0, 30, 8, 0], quad = [0, 1, 2, 0, 2, 3].map(i => base + i);
  const [g] = latticeBars([{ P: new Float32Array([...P, ...wall]), I: new Uint32Array([...I, ...quad]), m: ID }]); // a mast in one colour's bands alone does not touch itself
  assert.deepEqual([...g.rest.slice(-6)], quad);
});
test('the bars that stay cover as much sky as all did, and each is a prism of three sides', async () => {
  const { latticeBars, barPrisms } = await import('../tools/web-export/pack.mjs'), { prims } = mast(60), got = latticeBars(prims.map(p => ({ ...p, m: ID })));
  const all = []; for (const { P, I } of prims) for (let v = 0; v < P.length / 3; v += 12) { const mid = o => [0, 1, 2].map(k => [0, 1, 2, 3, 4, 5].reduce((s, i) => s + P[3 * (v + o + i) + k], 0) / 6), a = mid(0); all.push({ a, b: mid(6), r: Math.hypot(...a.map((c, k) => c - P[3 * v + k])) }); }
  assert.ok(Math.abs(area(got.flatMap(g => g.bars)) / area(all) - 1) < 0.02, `${area(got.flatMap(g => g.bars))} for ${area(all)} m2`);
  const bars = got[0].bars, { positions, normals, indices } = barPrisms(bars);
  assert.equal(indices.length, bars.length * 18); assert.equal(positions.length, normals.length); assert.ok(Math.max(...indices) < positions.length / 3);
  for (let t = 0; t < indices.length; t += 3) { // every face looks away from its bar's middle line
    const [p, q, s] = [0, 1, 2].map(k => positions.slice(3 * indices[t + k], 3 * indices[t + k] + 3)), u = q.map((v, k) => v - p[k]), w = s.map((v, k) => v - p[k]);
    const n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], bar = bars[Math.floor(t / 18)], mid = bar.a.map((v, k) => (v + bar.b[k]) / 2), c = p.map((v, k) => (v + q[k] + s[k]) / 3 - mid[k]);
    const d = bar.b.map((v, k) => v - bar.a[k]), l = Math.hypot(...d), along = c.reduce((sum, v, k) => sum + v * d[k] / l, 0), out = c.map((v, k) => v - along * d[k] / l);
    assert.ok(n.reduce((sum, v, k) => sum + v * out[k], 0) > 0 && n.reduce((sum, v, k) => sum + v * normals[3 * indices[t] + k], 0) > 0);
  }
  // its width, seen from all sides in the mean, is the round bar's: the prism's girth is pi times that
  const [a, b] = [positions.slice(0, 3), positions.slice(3, 6)]; assert.ok(Math.abs(3 * Math.hypot(...a.map((v, k) => v - b[k])) / (2 * Math.PI * bars[0].r) - 1) < 0.01 || Math.abs(3 * Math.hypot(...a.map((v, k) => v - positions[6 + k])) / (2 * Math.PI * bars[0].r) - 1) < 0.01);
});
