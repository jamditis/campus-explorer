// The town's trees for the lite profile (tools/web-export/farlite.mjs): fewer, wider, spread like all of them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { liteTrees, KEEP } from '../tools/web-export/farlite.mjs';

const rnd = (s => () => (s = Math.imul(s ^ (s >>> 15), 2246822519) + 1 | 0, (s >>> 0) / 4294967296))(7);
const N = 8000, town = new Float32Array(N * 5);
for (let i = 0; i < N; i++) town.set([rnd() * 3900 - 1950, 100 + rnd(), rnd() * 3900 - 1950, 3 + rnd() * 3, 9 + rnd() * 8], i * 5);
const rows = a => Array.from({ length: a.length / 5 }, (_, i) => [...a.subarray(i * 5, i * 5 + 5)]);

test('one tree in KEEP stays, each at a place where a tree stood', () => {
  const lite = liteTrees(town), at = new Set(rows(town).map(t => `${t[0]},${t[1]},${t[2]}`));
  assert.equal(lite.length / 5, Math.ceil(N / KEEP));
  assert.ok(rows(lite).every(t => at.has(`${t[0]},${t[1]},${t[2]}`)));
});

test('they are spread as the whole town is: no quarter goes bare', () => {
  const cell = 390, count = a => { const m = new Map(); for (const [x, , z] of rows(a)) { const k = `${Math.floor(x / cell)},${Math.floor(z / cell)}`; m.set(k, (m.get(k) ?? 0) + 1); } return m; };
  const all = count(town), lite = count(liteTrees(town));
  for (const [k, n] of all) assert.ok(Math.abs((lite.get(k) ?? 0) * KEEP - n) <= Math.max(12, 0.3 * n), `${k}: ${n} -> ${lite.get(k)}`);
});

test('a crown grows so that they cover most of what all covered, and no tree becomes a bush or a giant', () => {
  const area = a => rows(a).reduce((s, t) => s + t[3] ** 2, 0);
  const share = area(liteTrees(town)) / area(town);
  assert.ok(share > 0.6 && share < 1, String(share));
  assert.ok(rows(liteTrees(town)).every(([, , , r, h]) => r < 0.75 * h && h < 21));
});

test('the same file gives the same trees, and an empty one none', () => {
  assert.deepEqual(liteTrees(town), liteTrees(town));
  assert.equal(liteTrees(new Float32Array(0)).length, 0);
});
