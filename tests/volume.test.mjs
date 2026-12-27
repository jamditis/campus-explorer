import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { pattern, groundTest, region, cutVolume, inset } from '../tools/web-export/volume.mjs';

const SQ = [[0, 0], [10, 0], [10, 10], [0, 10]];
// a U: the square without a notch on its north side (x 4..6, y 5..10)
const U = [[0, 0], [10, 0], [10, 10], [6, 10], [6, 5], [4, 5], [4, 10], [0, 10]];

const pts = list => ({ X: list.map(p => p[0]), Y: list.map(p => p[1]), Z: list.map(p => p[2]) });
const area = (P, keep) => {
  let s = 0;
  for (let t = 0; t < keep.length; t += 3) {
    const [a, b, c] = [keep[t], keep[t + 1], keep[t + 2]];
    const u = [P.X[b] - P.X[a], P.Y[b] - P.Y[a], P.Z[b] - P.Z[a]], v = [P.X[c] - P.X[a], P.Y[c] - P.Y[a], P.Z[c] - P.Z[a]];
    s += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2;
  }
  return s;
};
const near = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);
const used = (P, keep) => [...new Set(keep)].map(i => [P.X[i], P.Y[i], P.Z[i]]);

test('a pattern of the plan files may ask for any case with a leading (?i)', () => {
  assert.ok(pattern('(?i)lawn|walk').test('Lawn_grass'));
  assert.ok(!pattern('lawn').test('Lawn_grass'));
});

const PATTERNS = JSON.parse(readFileSync(new URL('../blender/scripted/ground_patterns.json', import.meta.url), 'utf8'));

test('ground is told by its names, and an interior keeps its own objects', () => {
  const ground = groundTest(PATTERNS);
  assert.ok(ground('SW_ground_quads_concrete_-1_-1', 'SW_concrete_base'));
  assert.ok(ground('CM Campus plate', 'asphalt'));
  assert.ok(!ground('Retaining wall by the walk', 'brick'));
  // the seating platforms of a lobby and a patch of colour on a wall were taken for ground, and the lobby lost them
  assert.ok(!ground('SW_CCOM_lobby_platform_high_body_UNVERIFIED', 'SW_stone_interior_a3a19d'));
  assert.ok(!ground('SW_CCOM_F2_patch_c4452f_UNVERIFIED', 'SW_coat_interior_c4452f'));
});

test('no object of the College\'s interior is ground in the published tiles', () => {
  const ground = groundTest(PATTERNS), own = [], taken = [];
  for (const t of ['mbmb_t_-1_-1', 'mbpa_t_-1_0', 'pamb_t_0_-1', 'papa_t_0_0']) {
    const b = readFileSync(new URL(`../models/main/sw_ccom${t}.glb`, import.meta.url));
    const g = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)));
    for (const m of g.meshes) if (/^SW_CCOM_(lobby|F\d)_/.test(m.name)) for (const p of m.primitives) {
      own.push(m.name);
      if (ground(m.name, g.materials[p.material]?.name)) taken.push(m.name);
    }
  }
  assert.ok(own.some(n => n.includes('lobby_platform')), 'the seating platforms are in the tiles');
  assert.deepEqual(taken, []);
});

test('a triangle inside goes, one outside stays as it was', () => {
  const P = pts([[1, 1, 0], [3, 1, 0], [1, 3, 0], [20, 1, 0], [22, 1, 0], [20, 3, 0]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 3, 4, 5], region(SQ));
  assert.deepEqual(r.keep, [3, 4, 5]);
  assert.equal(r.removed, 1);
  assert.equal(added.length, 0);
});

test('a wall that runs on past the ring is cut clean on it', () => {
  // a vertical wall along y = 5 from x 5 to 15, z 0..4: two triangles, the ring's east side at x 10
  const P = pts([[5, 5, 0], [15, 5, 0], [15, 5, 4], [5, 5, 4]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ));
  near(area(P, r.keep), 5 * 4, 1e-3);
  for (const [x] of used(P, r.keep)) assert.ok(x >= 10 - 1e-3, `corner at x ${x} inside the ring`);
  // three new corners (bottom, top, and one on the diagonal the two triangles share): no crack
  assert.equal(added.length, 3);
});

test('with a level only what lies above it goes, cut at the level', () => {
  const P = pts([[2, 5, 0], [8, 5, 0], [8, 5, 10], [2, 5, 10]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ), 4);
  near(area(P, r.keep), 6 * 4, 1e-6);
  for (const [, , z] of used(P, r.keep)) assert.ok(z <= 4 + 1e-9);
});

test('above the level and past the ring: the part outside the ring stays above the level too', () => {
  const P = pts([[5, 5, 0], [15, 5, 0], [15, 5, 10], [5, 5, 10]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ), 4);
  // kept: the whole 10 x 4 strip below the level and the 5 x 6 part above it east of the ring
  near(area(P, r.keep), 10 * 4 + 5 * 6, 1e-3);
});

test('a triangle that lies wholly below the level stays whole', () => {
  const P = pts([[2, 2, 0], [4, 2, 0], [2, 4, 1]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2], region(SQ), 4);
  assert.deepEqual(r.keep, [0, 1, 2]);
  // above the level but outside the ring: whole too, without pieces
  const Q = pts([[20, 5, 0], [22, 5, 0], [22, 5, 10]]), more = [];
  assert.deepEqual(cutVolume(Q, more, [0, 1, 2], region(SQ), 4).keep, [0, 1, 2]);
});

test('between two levels a door goes through a wall: the wall stays round it', () => {
  // a wall along y = 5 from x -5 to 15, z 0..10; the ring takes x 0..10; the door band z 1..3.4
  const P = pts([[-5, 5, 0], [15, 5, 0], [15, 5, 10], [-5, 5, 10]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ), 1, 3.4);
  near(area(P, r.keep), 20 * 10 - 10 * 2.4, 1e-3);
  // no kept piece lies inside the opening
  for (let t = 0; t < r.keep.length; t += 3) {
    const c = [r.keep[t], r.keep[t + 1], r.keep[t + 2]].map(i => [P.X[i], P.Z[i]]);
    const [x, z] = [(c[0][0] + c[1][0] + c[2][0]) / 3, (c[0][1] + c[1][1] + c[2][1]) / 3];
    assert.ok(!(x > 1e-3 && x < 10 - 1e-3 && z > 1 + 1e-3 && z < 3.4 - 1e-3), `piece at ${x}, ${z} in the door`);
  }
});

test('with only an upper level what lies above it stays', () => {
  const P = pts([[2, 5, 0], [8, 5, 0], [8, 5, 10], [2, 5, 10]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ), null, 4);
  near(area(P, r.keep), 6 * 6, 1e-6);
  for (const [, , z] of used(P, r.keep)) assert.ok(z >= 4 - 1e-9);
  // wholly above it: whole
  const Q = pts([[2, 2, 5], [4, 2, 5], [2, 4, 6]]), more = [];
  assert.deepEqual(cutVolume(Q, more, [0, 1, 2], region(SQ), null, 4).keep, [0, 1, 2]);
});

test('a wall whose ends both lie inside keeps the part in a notch of the ring', () => {
  // a wall along y = 8 from x 1 to 9: both ends inside the U, the middle (x 4..6) in the notch
  const P = pts([[1, 8, 0], [9, 8, 0], [9, 8, 3], [1, 8, 3]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(U));
  near(area(P, r.keep), 2 * 3, 0.02);
  for (const [x] of used(P, r.keep)) assert.ok(x >= 4 - 0.01 && x <= 6 + 0.01, `x ${x}`);
});

test('a ground triangle round a ring corner keeps its part outside', () => {
  const P = pts([[8, 8, 1], [14, 8, 1], [8, 14, 1]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2], region(SQ));
  near(area(P, r.keep), 18 - 4, 1e-3); // the triangle less the 2 x 2 corner of the square in it
});

test('a volume with a top keeps what lies over it, cut exactly at the top', () => {
  // a sloping sheet inside the ring from z 0 (x 2) to z 10 (x 8): rooms from z 1 to z 6
  const P = pts([[2, 2, 0], [8, 2, 10], [8, 8, 10], [2, 8, 0]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 0, 2, 3], region(SQ), 1, 6);
  const zs = used(P, r.keep).map(p => p[2]);
  assert.ok(zs.every(z => z <= 1 + 1e-9 || z >= 6 - 1e-9), `a corner between the levels: ${zs}`);
  // what stays: x 2..2.6 under the floor and x 5.6..8 over the top, 6 m deep
  near(area(P, r.keep), (0.6 + 2.4) * 6 * Math.hypot(1, 10 / 6), 1e-6);
});

test('a triangle beside the ring is not split at the top', () => {
  const P = pts([[20, 0, 0], [30, 0, 0], [20, 10, 8]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2], region(SQ), null, 4);
  assert.deepEqual([r.keep, r.removed, r.cut, added.length], [[0, 1, 2], 0, 0, 0]);
});

test('a roof over the top and a floor under the bottom stay whole', () => {
  const P = pts([[1, 1, 7], [9, 1, 7], [1, 9, 7], [1, 1, 0.5], [9, 1, 0.5], [1, 9, 0.5]]), added = [];
  const r = cutVolume(P, added, [0, 1, 2, 3, 4, 5], region(SQ), 1, 6);
  assert.deepEqual(r.keep.sort(), [0, 1, 2, 3, 4, 5]);
  assert.equal(added.length, 0);
});

test('an outline moved inward lies its distance inside every side, either winding', () => {
  for (const ring of [U, [...U].reverse()]) {
    const r = inset(ring, 0.5);
    assert.equal(r.length, ring.length);
    const reg = region(ring);
    for (const [x, y] of r) assert.ok(reg.within(x, y), `${x} ${y} outside`);
  }
  assert.deepEqual(inset(SQ, 1).map(p => p.map(v => Math.round(v * 1e9) / 1e9)), [[1, 1], [9, 1], [9, 9], [1, 9]]);
});
