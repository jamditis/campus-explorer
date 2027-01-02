// The town's trees for the lite profile (tools/web-export/farlite.mjs): fewer, wider, spread like all of them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { liteTrees, offAxis, SHARES } from '../tools/web-export/farlite.mjs';
import { farRows, packFar } from '../viewer/trees-math.js';

const rnd = (s => () => (s = Math.imul(s ^ (s >>> 15), 2246822519) + 1 | 0, (s >>> 0) / 4294967296))(7);
const N = 8000, town = new Float32Array(N * 5);
for (let i = 0; i < N; i++) town.set([rnd() * 3900 - 1950, 100 + rnd(), rnd() * 3900 - 1950, 3 + rnd() * 3, 9 + rnd() * 8], i * 5);
const rows = a => Array.from({ length: a.length / 5 }, (_, i) => [...a.subarray(i * 5, i * 5 + 5)]);

const [NEAR, FAR] = SHARES, near = t => offAxis(t[0], t[2]) < NEAR.reach, full = rows(town);

test('one tree in `keep` stays, more of them near the campus, each at a place where a tree stood', () => {
  const lite = rows(liteTrees(town)), at = new Set(full.map(t => `${t[0]},${t[1]},${t[2]}`));
  assert.equal(lite.filter(near).length, Math.ceil(full.filter(near).length / NEAR.keep));
  assert.equal(lite.filter(t => !near(t)).length, Math.ceil(full.filter(t => !near(t)).length / FAR.keep));
  assert.ok(NEAR.keep < FAR.keep && lite.every(t => at.has(`${t[0]},${t[1]},${t[2]}`)));
});

test('they are spread as the whole town is: no quarter goes bare', () => {
  const cell = 390, count = (list, weigh = () => 1) => { const m = new Map(); for (const t of list) { const k = `${Math.floor(t[0] / cell)},${Math.floor(t[2] / cell)}`; m.set(k, (m.get(k) ?? 0) + weigh(t)); } return m; };
  const all = count(full), lite = count(rows(liteTrees(town)), t => (near(t) ? NEAR : FAR).keep);
  for (const [k, n] of all) assert.ok(Math.abs((lite.get(k) ?? 0) - n) <= Math.max(15, 0.35 * n), `${k}: ${n} -> ${lite.get(k)}`);
});

test('packed, a tree keeps its place to 4 cm and its size, and a page from before the packing refuses the file', () => {
  const bytes = packFar(town), back = farRows(bytes.buffer); assert.equal(back.length, town.length); assert.equal(bytes.length, 4 + 8 * N + 2);
  const most = [0.032, 0.004, 0.032, 0.063, 0.126]; for (let i = 0; i < town.length; i++) assert.ok(Math.abs(back[i] - town[i]) <= most[i % 5], `${i}: ${town[i]} ${back[i]}`);
  assert.throws(() => new Float32Array(bytes.buffer), RangeError);
  assert.deepEqual(farRows(town.buffer.slice(0)), town); // the repository's own file is plain
  assert.equal(farRows(new ArrayBuffer(0)).length, 0); assert.equal(farRows(packFar(new Float32Array(0)).buffer).length, 0);
});

test('a list of another place has a frame of its own', () => {
  const frame = { x: -2530, z: 4590, per: 13 }, list = Float32Array.from([-2529.5, 30, 4590.2, 3, 12, 2470, 60, 9489, 5, 20]), back = farRows(packFar(list, frame).buffer, frame);
  list.forEach((v, i) => assert.ok(Math.abs(back[i] - v) <= 0.13, `${i}: ${v} ${back[i]}`));
});

test('the widest crown and the tallest tree of the lite profile come through the packing', () => {
  const woods = new Float32Array([[0, 120, 1900, 15.5, 45], [1500, 90, 0, 15.5, 45], [40, 110, 40, 15.5, 45]].flat()), lite = liteTrees(woods);
  assert.ok(lite.some((v, i) => i % 5 === 3 && v > 20) && lite.some((v, i) => i % 5 === 4 && v > 53));
  farRows(packFar(lite).buffer).forEach((v, i) => assert.ok(Math.abs(v - lite[i]) < 0.13, `${i}: ${lite[i]} ${v}`));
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
