import test from 'node:test';
import assert from 'node:assert/strict';
import { liteZones, passErr, worthIt, ZONES, MARGIN } from '../tools/web-export/terrain_zones.mjs';

// a path along x at z = 0, points a metre apart; vertices out along +z
const path = []; for (let x = 0; x <= 400; x++) path.push(x, 0);
const at = zs => Float32Array.from(zs.flatMap(z => [200, 0, z]));

test('liteZones: the zone grows with distance from the path', () => {
  const near = ZONES[0].reach, mid = ZONES[1].reach;
  const z = liteZones(at([0, near - 3, near + 8, mid - 3, mid + 12, 300]), path);
  assert.deepEqual([...z.of], [0, 0, 1, 1, 2, 2]);
});

test('liteZones: the distance is never more than the true one, so no zone ends early (diagonal past a path end too)', () => {
  const end = []; for (let x = -100; x <= 0; x++) end.push(x, 0); // a path ending at (0, 0)
  const P = []; for (let x = 0; x <= 120; x += 3) for (let z = 0; z <= 120; z += 3) P.push(x + 0.7, 0, z + 0.4);
  P.push(54, 0, 24);
  const z = liteZones(Float32Array.from(P), end);
  for (let i = 0; i < P.length / 3; i++) {
    const x = P[i * 3], zz = P[i * 3 + 2], d = x > 0 ? Math.hypot(x, zz) : Math.abs(zz);
    assert.ok(z.dist[i] <= d + 1e-6, `${x}, ${zz}: ${z.dist[i]} > ${d}`);
  }
  const k = P.length / 3 - 1; // 59.1 m from the path's end: in the 15 cm zone, locked in the loosest pass
  assert.equal(z.of[k], 1); assert.equal(z.lockedIn(k, 2), true);
  // a path point outside the terrain: (18, 40) is 58.7 m from (-25, 0)
  const o = liteZones(Float32Array.from([0, 0, 0, 18, 0, 40, 100, 0, 100]), [-25, 0]);
  assert.ok(o.dist[1] <= Math.hypot(43, 40)); assert.equal(o.of[1], 1); assert.equal(o.lockedIn(1, 2), true);
});

test('liteZones: a looser pass locks the stricter zones and a margin past them, the first pass nothing', () => {
  const near = ZONES[0].reach;
  const z = liteZones(at([0, near + MARGIN - 1.5, near + MARGIN + 6, 300]), path);
  assert.deepEqual([0, 1, 2, 3].map(i => z.lockedIn(i, 0)), [false, false, false, false]);
  assert.deepEqual([0, 1, 2, 3].map(i => z.lockedIn(i, 1)), [true, true, false, false]);
  assert.deepEqual([0, 1, 2, 3].map(i => z.lockedIn(i, 2)), [true, true, true, false]);
});

test('liteZones: a path just past the terrain\'s edge still counts', () => {
  const z = liteZones(Float32Array.from([50, 0, 2, 100, 0, 2, 0, 0, 300]), [50, -3]);
  assert.equal(z.of[0], 0);
  assert.ok(z.dist[0] < ZONES[0].reach);
});

test('passErr: the passes\' steps add up to each zone\'s error from the full ground', () => {
  let sum = 0;
  for (let z = 0; z < ZONES.length; z++) { sum += passErr(z); assert.ok(Math.abs(sum - ZONES[z].err) < 1e-9); assert.ok(passErr(z) > 0); }
});

test('worthIt: a phone gets no short strip under a crack, but the long ones and every wider piece', () => {
  const P = [0, 0, 0, 0.3, 0, 0, 0, 0, 0.02, /* 0.3 m by 2 cm */ 5, 0, 0, 6, 0, 0, 5, 0, 0.02, /* 1 m by 2 cm */ 9, 0, 0, 9.3, 0, 0, 9, 0, 0.1 /* 0.3 m by 10 cm */];
  assert.deepEqual(worthIt(P, [0, 1, 2, 3, 4, 5, 6, 7, 8]), [3, 4, 5, 6, 7, 8]);
  assert.deepEqual(worthIt([0, 0, 0, 0.3, 0, 0, 0, 0.02, 0 /* 0.3 m by 2 cm, upright */], [0, 1, 2]), [0, 1, 2], 'a face down stays');
});
