import test from 'node:test';
import assert from 'node:assert/strict';
import { CELL, CELLS, LINES, LEVELS, CUT, KITE, leafAtlas, cellsOf, shown, scatter, inKite } from '../viewer/leaf-math.js';
import { LEAVES } from '../viewer/crown-math.js';
import { whole } from '../viewer/tree-grow-math.js';

const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, `${m ?? ''} ${a} is not ${b}`), KINDS = [...new Set(Object.values(LEAVES).map(l => l.kind))];
let stops = 0; const work = leafAtlas(); let r; do { r = work.next(); stops++; } while (!r.done); const { width, height, levels, share } = r.value;
/** One picture of the atlas at a level: alpha 0 to 1, and its other numbers. */
function picture([cx, cy], level) {
  const n = CELL >> level, w = width >> level, p = { n, a: new Float32Array(n * n), lean: [], tone: [], wood: 0 };
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const [u, v, t, a] = levels[level].subarray(((cy * n + y) * w + cx * n + x) * 4); p.a[y * n + x] = a / 255; if (a / 255 >= CUT) { if (t < 12) p.wood++; else { p.lean.push([u - 128, v - 128]); p.tone.push(t); } } }
  return p;
}
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;

test('the atlas: its own smaller sizes, two pictures side by side for every kind of leaf, the same every time', () => {
  assert.deepEqual([width, height, levels.length], [CELL * CELLS, CELL * LINES, LEVELS]); levels.forEach((l, i) => assert.equal(l.length, (width >> i) * (height >> i) * 4)); assert.ok(levels.reduce((n, l) => n + l.length, 0) < 2.2e6);
  for (const k of KINDS) { const [[x, y], [u, v], ...more] = cellsOf(k); assert.deepEqual([u, v, more], [x + 1, y, []], `${k}: the shader finds the second to the right of the first`); }
  assert.deepEqual(Object.keys(share).sort(), [...KINDS].sort(), 'no picture without a tree, no tree without a picture');
  const again = whole(leafAtlas()); levels.forEach((l, i) => assert.deepEqual(again.levels[i], l));
  assert.ok(stops > 600, `it stops ${stops} times: no long task`);
});
test('every picture of a kind, at every size, shows the same share of leaves: a crown gets neither thin nor full with distance', () => {
  for (const k of KINDS) for (const [i, at] of cellsOf(k).entries()) for (let l = 0; l < LEVELS; l++) { const p = picture(at, l); near(shown(p.a, p.n), share[k][0], 0.015, `${k} ${i} at ${p.n} pixels`); }
  for (const k of KINDS) for (const s of share[k]) assert.ok(s > 0.38 && s < 0.75, `${k}: ${s}`);
});
test('all pictures are as light as each other at every size, a bough a little darker, and their leaves lean no way on the mean', () => {
  for (const k of KINDS) for (const [i, at] of cellsOf(k).entries()) {
    const p = picture(at, 0); for (const l of [0, 1, 2, 3]) near(mean(picture(at, l).tone), i ? 121 : 127, 7, `${k} ${i} tone at size ${l}`); near(mean(p.lean.map(v => v[0])), 0, 5, `${k} to the side`); near(mean(p.lean.map(v => v[1])), 0, 5, `${k} up`);
    assert.ok(mean(p.tone.map(t => Math.abs(t - 128))) > 12, `${k}: some leaves are lighter than others`); assert.ok(p.wood > 20 && p.wood < p.tone.length * 0.25, `${k}: ${p.wood} pixels of twig`);
  }
});
test('nothing is drawn where the card does not reach', () => {
  for (const k of KINDS) for (const at of cellsOf(k)) { const { a, n } = picture(at, 0); let out = 0, all = 0; for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (a[y * n + x] >= CUT) { all++; if (inKite((x + 0.5) / n, (y + 0.5) / n) < -0.02) out++; } assert.ok(out / all < 0.03, `${k}: ${out} of ${all}`); }
  assert.ok(inKite(0.5, 0.5) > 0.2 && inKite(0.05, 0.05) < 0); for (const [x, y] of KITE) near(inKite(x, y), 0, 1e-9);
});
test('the second picture of a broad leaf has the smaller leaves', () => {
  const steps = ([cx, cy]) => { let e = 0; const at = (x, y) => { const o = ((cy * CELL + y) * width + cx * CELL + x) * 4; return levels[0][o + 3] < 128 ? 0 : levels[0][o + 2]; }; for (let y = 1; y < CELL; y++) for (let x = 1; x < CELL; x++) e += (Math.abs(at(x, y) - at(x - 1, y)) > 24) + (Math.abs(at(x, y) - at(x, y - 1)) > 24); return e; };
  for (const k of KINDS.filter(k => !['locust', 'pine', 'spruce', 'cedar'].includes(k))) { const [a, b] = cellsOf(k).map(steps); assert.ok(b > 1.15 * a, `${k}: ${b} edges against ${a}`); }
});
test('a small picture is as rough as the leaves: its pixels are full or empty, evenly scattered, and as light and dark as in the large one', () => {
  for (const share of [0.15, 0.3, 0.5, 0.8]) { // an even veil of leaves: cut at one half it would be nothing, or a closed patch
    const n = 32, on = scatter(new Float32Array(n * n).fill(share), n); assert.ok(on.every(v => v === 0 || v === 1)); near(mean([...on]), share, 0.02);
    for (let y = 0; y < n; y += 8) for (let x = 0; x < n; x += 8) { let c = 0; for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) c += on[(y + j) * n + x + i]; near(c / 64, share, 0.1, `${share} at ${x}, ${y}`); }
  }
  const hole = new Float32Array(64).fill(0.5); hole[27] = 0; assert.equal(scatter(hole, 8)[27], 0, 'no leaf where there is none');
  for (const k of KINDS) for (const at of cellsOf(k)) { const s = l => { const { tone } = picture(at, l), m = mean(tone); return Math.sqrt(mean(tone.map(t => (t - m) ** 2))); }; for (const l of [1, 2, 3]) near(s(l) / s(0), 1, 0.3, `${k}: light and dark at size ${l}`); }
});
