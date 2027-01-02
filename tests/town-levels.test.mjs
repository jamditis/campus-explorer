// The site build's lighter triangle lists for the squares of Bloomfield (tools/web-export/town_levels.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';

const skip = !existsSync(new URL('../tools/web-export/node_modules/meshoptimizer', import.meta.url)) && 'the export\'s node tools are not installed';
const { LISTS, byRadius, facesOf, goneAt, listsOf, near, partsOf, smears } = skip ? {} : await import('../tools/web-export/town_levels.mjs');
if (!skip) await (await import('../tools/web-export/node_modules/meshoptimizer/index.js')).MeshoptSimplifier.ready;

/** Flat cells of 1 m that share no points: { P, N, C, list }; `at(x, y)` gives a cell's corner and color. */
function cells(n, at) {
  const P = [], N = [], C = [], list = [];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const { x: u = x, y: v = y, w = 1, color = 1 } = at(x, y), i = P.length / 3; for (const [a, b] of [[0, 0], [w, 0], [0, 1], [w, 1]]) { P.push(u + a, 0, v + b); N.push(0, 1, 0); C.push(color, color, color, 1); } list.push(i, i + 2, i + 1, i + 1, i + 2, i + 3); }
  return { P, N, C: Float32Array.from(C), list: Uint32Array.from(list) };
}
const area = (list, P) => { let a = 0; for (let t = 0; t < list.length; t += 3) { const [p, q, r] = [0, 1, 2].map(k => [P[3 * list[t + k]], P[3 * list[t + k] + 2]]); a += Math.abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2; } return a; };

test('a flat wall of loose panels gets lighter and keeps its whole face', { skip }, () => {
  const { P, N, list } = cells(12, () => ({})), got = listsOf(list, P, N).filter(Boolean); assert.ok(got.length); for (const l of got) { assert.ok(l.length < list.length); assert.ok(Math.abs(area(l, P) - 144) < 1, `${area(l, P)} of 144 m2`); }
});
test('no triangle of a list runs from one color into another', { skip }, () => {
  const { P, N, C, list } = cells(12, x => ({ color: x < 6 ? 1 : 0.2 })), got = listsOf(list, P, N, { colors: C }).filter(Boolean); assert.ok(got.length); for (const l of got) assert.equal(smears(l, C), false);
});
test('a bar narrower than a third of a pixel goes, a row of pickets stays', { skip }, () => {
  const { P, N, list } = cells(8, (x, y) => ({ x: 2 * x, y: 2 * y, w: 0.1 })), last = LISTS.length - 1; assert.equal(listsOf(list, P, N)[last].length, 0); assert.equal(listsOf(list, P, N)[0], null); assert.deepEqual(listsOf(list, P, N, { rows: true }), LISTS.map(() => null));
});

/** A sheet of cells of `step` metres, n by n, without the cells that `gone` names. */
function sheet(n, step, gone = () => false) {
  const P = [], list = []; for (let y = 0; y <= n; y++) for (let x = 0; x <= n; x++) P.push(x * step, 0, y * step);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!gone(x, y)) { const a = y * (n + 1) + x, b = a + 1, c = a + n + 1, d = c + 1; list.push(a, c, b, b, c, d); }
  return { P: Float32Array.from(P), list };
}

test('a flat sheet and the same sheet in two triangles are in one place', { skip }, () => {
  const { P, list } = sheet(10, 1), two = [0, 110, 10, 10, 110, 120]; assert.ok(near(list, two, P, 0.01));
});
test('a hole that closes and a strip that goes are found from both sides, unless they are narrower than twice the reach', { skip }, () => {
  const whole = sheet(10, 0.4), hole = sheet(10, 0.4, (x, y) => x === 5 && y === 5), strip = sheet(10, 0.4, x => x === 9);
  for (const less of [hole, strip]) { assert.equal(near(whole.list, less.list, whole.P, 0.1), false); assert.equal(near(less.list, whole.list, whole.P, 0.1), false); }
  assert.ok(near(whole.list, hole.list, whole.P, 0.25), 'a hole of 40 cm is no more than 20 cm from its edge');
});
test('a small hole in a wide sheet is not closed', { skip }, () => {
  // 100 m wide with a hole of half a metre in the middle: eight triangles round it against two over it
  const P = Float32Array.from([0, 0, 0, 100, 0, 0, 100, 0, 100, 0, 0, 100, 50.1, 0, 47.2, 50.6, 0, 47.2, 50.6, 0, 47.7, 50.1, 0, 47.7]), ring = [0, 1, 2, 3].flatMap(i => { const j = (i + 1) % 4; return [i, 4 + i, j, j, 4 + i, 4 + j]; });
  assert.equal(near(ring, [0, 2, 1, 0, 3, 2], P, 0.06), false);
});
test('a wide list is measured right in its wide cells', { skip }, () => {
  const { P, list } = sheet(20, 50), two = [0, 420, 20, 20, 420, 440]; assert.ok(near(list, two, P, 0.25)); assert.equal(near(list, two.slice(0, 3), P, 0.25), false);
});
test('triangles that meet at a place are one part, also with points of their own', { skip }, () => {
  const P = Float32Array.from([0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 9, 0, 0, 10, 0, 0, 9, 0, 1]), { of, count } = partsOf([0, 1, 2, 3, 4, 5, 6, 7, 8], P); assert.equal(count, 2); assert.equal(of[0], of[5]); assert.notEqual(of[0], of[6]);
});

/** Boxes without a floor, each [x, z, wide, high, long], and a list over their points. */
function boxes(...all) {
  const P = [], list = [];
  for (const [x, z, w, h, l] of all) {
    const i = P.length / 3; for (const [a, b, c] of [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1], [0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]]) P.push(x + a * w, b * h, z + c * l);
    for (const [a, b, c, d] of [[4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]) list.push(i + a, i + b, i + c, i + a, i + c, i + d);
  }
  return [Uint32Array.from(list), Float32Array.from(P)];
}
test('a face is as wide as the strip of its area and outline', { skip }, () => {
  const faces = facesOf(...boxes([0, 0, 0.15, 0.15, 100])); assert.equal(faces.length, 5); assert.ok(Math.abs(faces[0].wide - 0.15) < 0.001, `${faces[0].wide} m`); assert.ok(Math.abs(faces[0].a - 15) < 0.01);
});
test('kerbs go long before a roof does, however far they run', { skip }, () => {
  const kerb = goneAt(...boxes([0, 0, 0.15, 0.15, 100])), hut = goneAt(...boxes([0, 0, 3, 3, 3])), roof = goneAt(...boxes([0, 0, 20, 8, 30])), both = goneAt(...boxes([0, 0, 0.15, 0.15, 100], [5, 5, 3, 3, 3]));
  assert.ok(kerb < 0.3, `kerb ${kerb}`); assert.ok(hut >= 1 && hut < 1.5, `hut ${hut}`); assert.ok(roof > 5, `roof ${roof}`); assert.ok(both >= hut, 'the kerbs wait for the hut in their mesh');
});
test('a clock goes whole: its dial and its hands both by the radius that they share', { skip }, () => {
  for (const name of ['SW_clock_bloomfield_green_east_dial', 'CLOCK_bloomfield_green_east_hour', 'CLOCK_bloomfield_green_east_minute']) assert.ok(byRadius(name, 'stone'), name);
  assert.ok(byRadius('BF_lamp', 'lamp_glass')); assert.ok(!byRadius('BF_kerb_1', 'kerb'));
});
