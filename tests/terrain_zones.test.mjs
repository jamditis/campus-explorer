import test from 'node:test';
import assert from 'node:assert/strict';
import { liteZones, passErr, ZONES, MARGIN } from '../tools/web-export/terrain_zones.mjs';

// a path along x at z = 0, points a metre apart; vertices out along +z
const path = []; for (let x = 0; x <= 400; x++) path.push(x, 0);
const at = zs => Float32Array.from(zs.flatMap(z => [200, 0, z]));

test('liteZones: the zone grows with distance from the path, within a raster cell', () => {
  const near = ZONES[0].reach, mid = ZONES[1].reach;
  const z = liteZones(at([0, near - 3, near + 3, mid - 3, mid + 3, 300]), path);
  assert.deepEqual([...z.of], [0, 0, 1, 1, 2, 2]);
});

test('liteZones: a looser pass locks the stricter zones and a margin past them, the first pass nothing', () => {
  const near = ZONES[0].reach;
  const z = liteZones(at([0, near + MARGIN - 1.5, near + MARGIN + 3, 300]), path);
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
