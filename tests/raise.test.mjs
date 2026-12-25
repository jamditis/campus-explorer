import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { kind, TopIndex } from '../tools/web-export/pave.mjs';
import { climb, EDGE, meshName, SIDE, sheet, triangulate } from '../tools/web-export/raise.mjs';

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

test('a sheet that climbs a wall is found: a rim that meets the tiles over a new arcade pulled a walk 14 m up', () => {
  const eaves = x => (x > 4 && x < 6 ? 154.4 : 140), up = sheet([[0, 0], [10, 0], [10, 2], [0, 2]], eaves), found = climb(up);
  assert.ok(found && found.rise > 5 && found.at[0] > 3 && found.at[0] < 7, JSON.stringify(found));
  // a steep bank, 2 m up on 2 m, is ground
  assert.equal(climb(sheet([[0, 0], [10, 0], [10, 4], [0, 4]], x => 140 + Math.min(2, Math.max(0, x - 4)))), null);
});

test('raise_ground.json: every place has a name, a reason, its source, an UNVERIFIED mark and a ring that does not cross itself', () => {
  const { places } = JSON.parse(readFileSync(new URL('../tools/web-export/raise_ground.json', import.meta.url), 'utf8'));
  assert.ok(places.length);
  for (const p of places) {
    assert.ok(p.name && p.why && p.source && p.tile && p.material, p.name);
    assert.match(`${p.name} ${p.why}`, /UNVERIFIED/);
    triangulate(p.ring);
    // later steps read what a sheet is from its name: 'wall' in the name of a plaza would keep it from being paving
    assert.equal(kind(meshName(p), p.material, p.paving ? 'concrete' : 'grass'), p.paving ? 'paving' : 'soft', p.name);
  }
});

test('a corner with a height of its own holds it, and the side between two such corners runs straight between them', () => {
  // the side at y = 4 runs along a wall: the ground there is the pit, so the rim must not be read
  const rim = (x, y) => { assert.ok(y < 4 || x === 0 || x === 10); return 100; };
  const { P } = sheet([[0, 0], [10, 0], [10, 4, 101], [0, 4, 100]], rim);
  for (const [x, y, z] of P) if (y === 4) assert.ok(Math.abs(z - (100 + x / 10)) < 1e-9);
  assert.ok(P.filter(p => p[1] === 0).every(p => p[2] === 100));
});

test('every ring of raise_ground.json gives a sheet that covers it once', () => {
  const { places } = JSON.parse(readFileSync(new URL('../tools/web-export/raise_ground.json', import.meta.url)));
  for (const { name, ring, side } of places) {
    assert.ok(side === undefined || (side > SIDE && side <= 4), `${name}: side`);
    const { P, tris } = sheet(ring, () => 100, side);
    const area = r => Math.abs(r.reduce((s, [x, y], i) => { const [u, v] = r[(i + 1) % r.length]; return s + x * v - u * y; }, 0)) / 2;
    let sum = 0;
    for (let t = 0; t < tris.length; t += 3) {
      const [a, b, c] = [P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]], up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
      assert.ok(up > -1e-9, `${name}: a triangle faces down`);
      sum += up / 2;
    }
    assert.ok(Math.abs(sum - area(ring)) < 1e-6, name);
  }
});

test('just inside a long side the sheet still has the height of the ground it meets there', () => {
  const rim = x => 100 + Math.sin(x / 3), { P, tris } = sheet([[0, 0], [35, 0], [35, 6], [0, 6]], rim), top = new TopIndex();
  for (let t = 0; t < tris.length; t += 3) top.add(P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]);
  for (let x = 0.5; x < 35; x += 0.25) for (const y of [0.05, 5.95]) assert.ok(Math.abs(top.top(x, y) - rim(x)) < 0.05, `${x} ${y}: ${top.top(x, y) - rim(x)}`);
});
