import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { EDGE, SIDE, sheet, triangulate } from '../tools/web-export/raise.mjs';

const area = (P, t) => { let s = 0; for (let i = 0; i < t.length; i += 3) { const [a, b, c] = [P[t[i]], P[t[i + 1]], P[t[i + 2]]]; const d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); assert.ok(d > 0, 'faces up'); s += d / 2; } return s; };
const ELL = [[0, 0], [10, 0], [10, 4], [4, 4], [4, 10], [0, 10]]; // an L: 64 m2

test('triangulate covers a ring with a notch once, either way round', () => {
  assert.ok(Math.abs(area(ELL, triangulate(ELL)) - 64) < 1e-9);
  const back = [...ELL].reverse();
  assert.ok(Math.abs(area(back, triangulate(back)) - 64) < 1e-9);
  assert.throws(() => triangulate([[0, 0], [4, 4], [4, 0], [0, 4]]), /crosses itself/);
});

test('a sheet meets its rim exactly and is smooth inside: a pit in the old ground does not show in it', () => {
  const rim = (x, y) => 138 + 0.1 * x - 0.05 * y, { P, tris } = sheet(ELL, rim);
  assert.ok(Math.abs(area(P, tris) - 64) < 1e-9);
  for (let i = 0; i < tris.length; i += 3) for (let k = 0; k < 3; k++) {
    const a = P[tris[i + k]], b = P[tris[i + (k + 1) % 3]];
    assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1]) <= SIDE + 0.2);
  }
  // no corner stands over the rim's highest point or under its lowest, and none is far off the plane the rim lies in
  const zs = P.map(p => p[2]);
  assert.ok(Math.min(...zs) >= 137.5 - 1e-6 && Math.max(...zs) <= 139 + 1e-6);
  assert.ok(P.every(([x, y, z]) => Math.abs(z - rim(x, y)) < 0.15));
});

test('a sheet follows a rim that bends between the ring\'s corners', () => {
  const rim = x => 100 + 0.3 * Math.sin(x), { P } = sheet([[0, 0], [10, 0], [10, 4], [0, 4]], rim);
  const edge = P.filter(p => p[1] === 0).sort((a, b) => a[0] - b[0]);
  for (let i = 1; i < edge.length; i++) assert.ok(edge[i][0] - edge[i - 1][0] <= EDGE + 1e-9);
  assert.ok(edge.every(p => Math.abs(p[2] - rim(p[0])) < 1e-9));
});

test('a stretch of rim that meets nothing takes its height from the rest; a rim that meets nothing at all is an error', () => {
  const { P } = sheet(ELL, x => (x > 9.9 ? null : 100));
  assert.ok(P.every(p => Math.abs(p[2] - 100) < 1e-3));
  assert.throws(() => sheet(ELL, () => null), /meets no ground/);
});

test('raise_ground.json: every place has a name, a reason, its source, an UNVERIFIED mark and a ring that does not cross itself', () => {
  const { places } = JSON.parse(readFileSync(new URL('../tools/web-export/raise_ground.json', import.meta.url), 'utf8'));
  assert.ok(places.length);
  for (const p of places) {
    assert.ok(p.name && p.why && p.source && p.tile && p.material, p.name);
    assert.match(`${p.name} ${p.why}`, /UNVERIFIED/);
    triangulate(p.ring);
  }
});
