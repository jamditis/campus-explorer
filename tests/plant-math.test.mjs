import test from 'node:test';
import assert from 'node:assert/strict';
import { PLANT_BANDS, PLANT_KEEP, PLANT_SEEN, plantBand, thinPlant } from '../viewer/plant-math.js';

const GOLDEN = Math.PI * (3 - Math.sqrt(5));
/** A mesh from pieces [{ v: [[x, y, z], ...], f: [[a, b, c], ...] }]. */
const mesh = pieces => {
  const position = [], index = [];
  for (const { v, f } of pieces) { const n = position.length / 3; position.push(...v.flat()); index.push(...f.flat().map(i => i + n)); }
  return { position: Float32Array.from(position), index: Uint32Array.from(index) };
};
/** A closed barrel of eight sides, 0.8 m high: 32 triangles. */
const core = () => {
  const v = [], f = [];
  for (const y of [0, 0.8]) for (let i = 0; i < 8; i++) v.push([0.4 * Math.cos(i * Math.PI / 4), y, 0.4 * Math.sin(i * Math.PI / 4)]);
  v.push([0, 0, 0], [0, 0.8, 0]);
  for (let i = 0; i < 8; i++) { const j = (i + 1) % 8; f.push([i, i + 8, j], [j, i + 8, j + 8], [16, i, j], [17, j + 8, i + 8]); }
  return { v, f };
};
/** `n` upright cards of 0.2 m in a spiral round the core, from the foot to the top. */
const cards = n => Array.from({ length: n }, (_, i) => {
  const a = i * GOLDEN, y = 0.8 * i / (n - 1), c = Math.cos(a), s = Math.sin(a), r = 0.5;
  const at = (u, w) => [r * c - u * s, y + w, r * s + u * c];
  return { v: [at(-0.1, 0), at(0.1, 0), at(0.1, 0.2), at(-0.1, 0.2)], f: [[1, 0, 3], [1, 3, 2]] };
});
/** `n` arching blades, 4 cm wide and about 0.8 m long, each with a front and a back. */
const blades = n => Array.from({ length: n }, (_, i) => {
  const a = i * GOLDEN, c = Math.cos(a), s = Math.sin(a), out = 0.3 + 0.3 * i / n;
  const at = (r, y, u) => [r * c - u * s, y, r * s + u * c];
  const v = [at(0.02, 0, -0.016), at(0.02, 0, 0.016), at(0.4 * out, 0.6, -0.02), at(0.4 * out, 0.6, 0.02), at(out, 0.7, 0)];
  const f = [[0, 1, 3], [0, 3, 2], [2, 3, 4]];
  return { v: [...v, ...v], f: [...f, ...f.map(t => t.map(i => i + 5).reverse())] };
});
const box = p => [0, 1, 2].map(k => { let lo = Infinity, hi = -Infinity; for (let i = k; i < p.length; i += 3) { lo = Math.min(lo, p[i]); hi = Math.max(hi, p[i]); } return [lo, hi]; });
const area = (p, index) => {
  let s = 0; const q = i => [p[i * 3], p[i * 3 + 1], p[i * 3 + 2]];
  for (let t = 0; t < index.length; t += 3) { const [a, b, c] = [q(index[t]), q(index[t + 1]), q(index[t + 2])], u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]); s += Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; }
  return s;
};
const near = (a, b, d, m) => assert.ok(Math.abs(a - b) <= d, `${m ?? ''} ${a} is not ${b} within ${d}`);

test('a shrub keeps its core, one card in six and its outline', () => {
  const { position, index } = mesh([core(), ...cards(150)]), r = thinPlant(position, index, 6);
  assert.equal(r.index.length / 3, 32 + 25 * 2);
  assert.equal(r.position.length, r.vertices.length * 3);
  assert.ok(Math.max(...r.index) < r.vertices.length);
  box(r.position).forEach(([lo, hi], k) => { const [a, b] = box(position)[k]; near(lo, a, 1e-5); near(hi, b, 1e-5); });
  const cardsOnly = mesh(cards(150)), few = thinPlant(cardsOnly.position, cardsOnly.index, 6);
  near(area(few.position, few.index) / area(cardsOnly.position, cardsOnly.index), 1, 0.35, 'covered area');
});

test('the cards that stay go all round the plant and from its foot to its top', () => {
  const { position, index } = mesh(cards(150)), r = thinPlant(position, index, 6), parts = new Set(), heights = new Set();
  for (let i = 0; i < r.position.length; i += 12) {
    parts.add(Math.floor((Math.atan2(r.position[i + 2], r.position[i]) + Math.PI) / (Math.PI / 2) - 1e-9));
    heights.add(Math.floor(r.position[i + 1] / 0.2)); // the lower edge of a card, 0 to 0.65
  }
  assert.equal(parts.size, 4); assert.equal(heights.size, 4);
});

test('a blade grows wider and no longer', () => {
  const { position, index } = mesh(blades(54)), r = thinPlant(position, index, 6);
  assert.equal(r.index.length / 3, 9 * 6);
  const wide = (p, i) => Math.hypot(p[i * 3] - p[i * 3 + 3], p[i * 3 + 1] - p[i * 3 + 4], p[i * 3 + 2] - p[i * 3 + 5]);
  const old = Array.from(r.vertices), at = i => old.indexOf(i);
  const blade = Math.floor(old[0] / 10) * 10; // its ten vertices: two at the foot, two in the middle, the tip, twice
  const grown = wide(r.position, at(blade + 2)) / wide(position, blade + 2); // four times, and a little more where it is fitted to the box
  assert.ok(grown > 3 && grown < 7, `${grown} times as wide`);
  box(r.position).forEach(([lo, hi], k) => { const [a, b] = box(position)[k]; near(lo, a, 1e-5); near(hi, b, 1e-5); });
});

test('a plant with few pieces keeps at least one of each kind', () => {
  const { position, index } = mesh([core(), ...cards(3), ...blades(2)]), r = thinPlant(position, index, 6);
  assert.equal(r.index.length / 3, 32 + 2 + 6);
});

test('the versions follow the distance, and a plant of a pixel is not drawn', () => {
  for (const [q, bands] of Object.entries(PLANT_BANDS)) {
    assert.ok(bands[0] < bands[1], q);
    assert.deepEqual([1, bands[0] + 1, bands[1] + 1].map(d => plantBand(d, 0.5, bands)), [0, 1, 2], q);
    assert.equal(plantBand(0.5 * PLANT_SEEN + 1, 0.5, bands), -1, q);
    // a tall evergreen of 2 m radius changes at twice the distance, where it is as large on the screen
    assert.deepEqual([bands[0] * 2 - 1, bands[0] * 2 + 1, bands[1] * 2 + 1].map(d => plantBand(d, 2, bands)), [0, 1, 2], q);
  }
  assert.ok(PLANT_KEEP[0] < PLANT_KEEP[1]);
  assert.ok(PLANT_BANDS.low[0] < PLANT_BANDS.medium[0] && PLANT_BANDS.medium[0] < PLANT_BANDS.high[0]);
});
