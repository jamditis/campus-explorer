import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { along, bank, damAt, gatehouse, surface } from '../tools/web-export/lake.mjs';
import { fixCat } from '../viewer/cat.js';

const { lakes, gatehouse: house } = JSON.parse(readFileSync(new URL('../tools/web-export/lakes.json', import.meta.url), 'utf8')), [big] = lakes;
const area = r => r.reduce((s, a, i) => s + a[0] * r[(i + 1) % r.length][1] - r[(i + 1) % r.length][0] * a[1], 0) / 2, SQUARE = [[0, 0], [100, 0], [100, 60], [0, 60]];
const inside = ([x, y], r) => r.reduce((is, a, i) => { const b = r[(i + 1) % r.length]; return (a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] ? !is : is; }, false);
const cross = (P, [a, b, c]) => { const [u, v] = [b, c].map(k => P[k].map((q, i) => q - P[a][i])); return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; };
const three = t => Array.from({ length: t.length / 3 }, (_, i) => t.slice(3 * i, 3 * i + 3));

test('the points along a shore: every corner, no gap over the step, outward to the right of the way', () => {
  const p = along(SQUARE, 7); for (const c of SQUARE) assert.ok(p.some(q => q.x === c[0] && q.y === c[1])); p.forEach((q, i) => { const n = p[(i + 1) % p.length]; assert.ok(Math.hypot(n.x - q.x, n.y - q.y) <= 7 + 1e-9); });
  assert.ok(p.every(q => !inside([q.x + q.n[0] * 0.1, q.y + q.n[1] * 0.1], SQUARE))); const corner = p.find(q => q.x === 100 && q.y === 0); assert.ok(corner.n.every((v, i) => Math.abs(v - [1, -1][i]) < 1e-9), 'a line 1 m out stays 1 m out at a corner');
});
test('the dam goes the short way round between its two ends, and runs out there', () => {
  const p = along(SQUARE, 5), dam = { from: [80, 60], to: [10, 60], taper: 10 }, k = damAt(p, dam, 320); p.forEach((q, i) => { if (q.y !== 60 || q.x > 80 || q.x < 10) assert.equal(k[i], 0); else if (q.x <= 70 && q.x >= 20) assert.equal(k[i], 1); });
  assert.deepEqual(damAt(p, { ...dam, from: dam.to, to: dam.from }, 320), k); assert.ok(damAt(p, undefined, 320).every(v => v === 0));
});
test('the bank faces up, starts under the water, meets the land and goes on under it, and never lies under the water at the shore', () => {
  const lake = { ring: SQUARE, level: 10 }, { P, tris } = bank(lake, x => (x > 50 ? 14 : 8)); for (const t of three(tris)) assert.ok(cross(P, t)[2] > 0);
  for (const l of lakes) for (const land of [() => null, () => l.level + 3]) { const b = bank(l, land); assert.ok(three(b.tris).every(t => cross(b.P, t)[2] > 0), `${l.name}: no fold`); }
  const rows = P.length / along(SQUARE).length; for (let i = 0; i < P.length; i += rows) { assert.ok(P[i][2] < 10 && inside(P[i], SQUARE)); const [x, , z] = P[i + 1]; assert.ok(Math.abs(z - (x > 50 ? 13.97 : 10.2)) < 1e-9); const back = P.slice(i + 1, i + rows).filter(q => q[0] > 50); assert.ok(back.every(q => q[2] < 14 && q[2] > 13), 'it goes on under the land'); }
});
test('the reservoir and its dam lie as measured', () => {
  assert.ok(Math.abs(area(big.ring) - 374156) < 400, `${area(big.ring)} square metres, as OpenStreetMap has it`); for (const l of lakes) { assert.ok(area(l.ring) > 0, `${l.name} anticlockwise`); assert.ok(three(surface(l.ring, l.level).tris).every(t => cross(surface(l.ring, l.level).P, t)[2] >= 0)); }
  const p = along(big.ring), k = damAt(p, big.dam, 3489); let long = 0; p.forEach((q, i) => { const n = p[(i + 1) % p.length]; if (k[i] > 0) long += Math.hypot(n.x - q.x, n.y - q.y); }); assert.ok(long > 700 && long < 850, `a dam of ${long} m`);
  const { P } = bank(big, () => null), rows = P.length / p.length, i = k.indexOf(1) * rows; for (const [d, high] of big.dam.profile) assert.ok(P.slice(i + 1, i + rows).some((q, j) => j < big.dam.profile.length && Math.abs(q[2] - big.level - high) < 1e-9 && d >= 0));
});
test('the gatehouse stands in the water with its bridge on the dam, and every face looks out', () => {
  assert.ok(inside(house.at, big.ring)); const parts = gatehouse(house), all = Object.values(parts).flat(); assert.deepEqual(Object.keys(parts).sort(), ['concrete', 'door', 'glass', 'roof', 'trim', 'wall']);
  const z = all.flat().map(p => p[2]); assert.ok(Math.max(...z) === house.roof.peak && Math.min(...z) < big.level - 2, 'its foot is in the water');
  for (const f of parts.roof) assert.ok(cross(f, [0, 1, 2])[2] > 0); // walls: away from the middle of the house
  for (const f of [...parts.wall, ...parts.glass, ...parts.door]) { const n = cross(f, [0, 1, 2]), m = [0, 1, 2].map(i => f.reduce((s, p) => s + p[i], 0) / f.length - [...house.at, 126.6][i]); assert.ok(n[0] * m[0] + n[1] * m[1] + n[2] * m[2] > 0); }
  assert.equal(parts.door.length, 1); assert.equal(parts.glass.length, 6);
  const a = house.turn * Math.PI / 180, u = house.bridge.u[0], end = [house.at[0] + u * Math.cos(a) - house.bridge.v * Math.sin(a), house.at[1] + u * Math.sin(a) + house.bridge.v * Math.cos(a)]; assert.ok(!inside(end, big.ring), 'the bridge ends on land');
});
test('the viewer takes its surfaces for what they are', () => { for (const [name, cat, is] of [['SW_water_lake', '', 'water'], ['SW_concrete_gatehouse', 'concrete', 'concrete'], ['SW_stone_gatehouse_UNVERIFIED', 'stone', 'stone'], ['SW_metal_roof_gatehouse', 'metal', 'metal']]) assert.equal(fixCat(name, cat), is); });
