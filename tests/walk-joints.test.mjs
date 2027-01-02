// The joints of the concrete walks (viewer/walk-math.js): where they lie, and that the shader says the same numbers. And which way those of the campus run (tools/web-export/walk_lines.mjs).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { HALF, KEEP, NO_WAY, PAVE_GLSL, PAVE_POINT, PAVE_VERTEX, paveAt, paveOf, toJoint, unpack } from '../viewer/walk-math.js';
import { SURFACES } from '../viewer/surfaces.js';
import { NONE, byWay, createWalks } from '../tools/web-export/walk_lines.mjs';

const { squares: { pave: { slab } }, slabs: { pave: slabs }, kerb, concrete } = SURFACES, LONG = slab[0];

test('the way of a walk and its breadth come back from one number', () => {
  for (const turn of [0, 1, 45, 90, 179]) for (const broad of [false, true]) {
    const way = (turn + 180 * broad) / 360, stored = Math.round(way * 65535) / 65535;
    assert.deepEqual(unpack(stored), { turn, broad });
  }
});

test('a slim walk has joints across it alone, a broad one along it too', () => {
  const east = 0, broad = 180 / 360;
  assert.ok(toJoint(LONG, 0.4, east, slab) < 1e-9);
  assert.ok(Math.abs(toJoint(LONG / 2, 0, east, slab) - LONG / 2) < 1e-9);
  assert.ok(toJoint(LONG / 2, slab[1], broad, slab) < 1e-9);
  const c = Math.SQRT1_2 * LONG; // north-east on the plan: x grows and z falls
  assert.ok(toJoint(c, -c, 45 / 360, slab) < 1e-9);
  assert.ok(toJoint(slabs.slab[0], 0.4, east, slabs.slab) < 1e-9 && toJoint(1, slabs.slab[1], broad, slabs.slab) < 1e-9, 'the slabs of the campus are longer');
});

test('the shader has the same measures, and a walk, a kerb and plain concrete are one kind of draw', () => {
  assert.ok(PAVE_GLSL.includes(String(HALF)) && PAVE_GLSL.includes(String(1 - KEEP)) && PAVE_VERTEX.main.includes('_way > 0.999 ? 0.0') && NO_WAY > 0.999 && NONE / 65535 === NO_WAY);
  assert.ok(PAVE_VERTEX.head.includes(PAVE_POINT.way) && PAVE_VERTEX.head.includes(PAVE_POINT.kind), 'parts.js finds both and puts its table there');
  assert.match(readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8'), /pave \? '_pave' : ''/);
  const without = ({ kind, pave, ...row }) => row; for (const kind of ['squares', 'slabs', 'kerb']) assert.deepEqual(without(SURFACES[kind]), without(concrete), kind);
});

test('each point gets the numbers of its kind: slabs and their tones, the dirt of a kerb, or nothing', () => {
  const walk = paveOf(slabs); assert.deepEqual(walk, [...slabs.slab, slabs.tone]);
  assert.deepEqual(paveAt(walk, 30 / 360), [slabs.slab[0], slabs.tone]); assert.deepEqual(paveAt(walk, 210 / 360), [slabs.slab[1], slabs.tone]); assert.deepEqual(paveAt(walk, NO_WAY), [0, 0], 'a pad is one slab');
  assert.deepEqual(paveAt(paveOf(kerb.pave), NO_WAY), [0, -kerb.pave.dirt]); assert.deepEqual(paveAt(paveOf(concrete.pave), NO_WAY), [0, 0]);
});

/** Two triangles on each box [x0, z0, x1, z1]. */
const boxes = (...list) => list.flatMap(([a, b, c, d]) => [[a, b, c, b, c, d], [a, b, c, d, a, d]]);
const turned = (tris, deg) => { const c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180); return tris.map(t => [0, 2, 4].flatMap(k => [t[k] * c + t[k + 1] * s, t[k + 1] * c - t[k] * s])); };
const say = n => unpack(n / 65535);

test('a straight walk has its joints square to its edges, whichever way it lies and whatever the map says', () => {
  for (const deg of [0, 30, 74, 120]) {
    const walks = createWalks(turned(boxes([0, 0, 40, 2.5]), deg), [turned([[0, 1, 40, 5, 0, 0]], deg)[0].slice(0, 4)]), c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180);
    const { turn, broad } = say(walks.wayAt(20 * c + 1.2 * s, 1.2 * c - 20 * s)); assert.ok(Math.abs(turn - deg) <= 1 && !broad, `${deg}: ${turn}`);
  }
});

test('both arms of a corner have joints across them, and a plaza both ways', () => {
  const walks = createWalks(boxes([0, 0, 20, 2], [0, 2, 2, 20], [40, 0, 60, 15]), []);
  assert.deepEqual(say(walks.wayAt(12, 1)), { turn: 0, broad: false }); assert.deepEqual(say(walks.wayAt(1, 12)), { turn: 90, broad: false }); assert.equal(say(walks.wayAt(50, 7)).broad, true);
});

test('a small corner keeps the way of both its arms', () => {
  const walks = createWalks(boxes([0, 0, 10, 2], [0, 2, 2, 10]), [[1, 1, 10, 1], [1, 1, 1, 10]]); assert.deepEqual(say(walks.wayAt(1, 7)), { turn: 90, broad: false }); assert.deepEqual(say(walks.wayAt(7, 1)), { turn: 0, broad: false });
});

test('a small pad is one slab, and off the walks there is no joint', () => {
  const walks = createWalks(boxes([0, 0, 2, 2], [10, 0, 30, 2]), []); assert.equal(walks.wayAt(1, 1), NONE); assert.equal(walks.wayAt(20, 9), NONE);
});

test('a walk that bends turns its joints with the line of the map, and the way changes at a joint of each arm: between them lies one slab', () => {
  // three runs of 12 m, each 30 degrees on, 2 m wide
  const mid = [[0, 0]]; for (const d of [0, 30, 60]) mid.push([mid.at(-1)[0] + 12 * Math.cos(d * Math.PI / 180), mid.at(-1)[1] - 12 * Math.sin(d * Math.PI / 180)]);
  const side = s => mid.map(([x, z], i) => { const d = Math.min(60, Math.max(0, i * 30 - 15)) * Math.PI / 180 * (i === 0 ? 0 : 1); return [x - s * Math.sin(d), z - s * Math.cos(d)]; }), l = side(1), r = side(-1);
  const tris = [0, 1, 2].flatMap(i => [[...l[i], ...r[i], ...r[i + 1]], [...l[i], ...r[i + 1], ...l[i + 1]]]), walks = createWalks(tris, [0, 1, 2].map(i => [...mid[i], ...mid[i + 1]]));
  const at = i => say(walks.wayAt((mid[i][0] + mid[i + 1][0]) / 2, (mid[i][1] + mid[i + 1][1]) / 2)).turn;
  assert.ok(Math.abs(at(0)) <= 4 || at(0) >= 176, String(at(0))); assert.ok(Math.abs(at(1) - 30) <= 4, String(at(1))); assert.ok(Math.abs(at(2) - 60) <= 4, String(at(2)));
  assert.equal(walks.wayAt(...mid[1]), NONE, 'no joint in the bend'); assert.equal(walks.wayAt(...mid[2]), NONE);
  for (const t of tris) {
    const p = [0, 2, 4].map(k => [t[k], t[k + 1]]), parts = byWay(walks, p), area = ([a, b, c]) => Math.abs((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]));
    assert.ok(new Set(parts.map(q => q[1])).size > 1); assert.ok(Math.abs(parts.reduce((s, [q]) => s + area(q), 0) - 1) < 1e-6, 'no hole and nothing twice');
    for (const [q] of parts) for (const b of q) assert.ok(Math.abs(b[0] + b[1] + b[2] - 1) < 1e-9);
  }
  for (const i of [0, 1, 2]) for (const beside of [-0.8, 0, 0.8]) { // along each arm: a way ends and begins at one of its own joints
    const u = [0, 1].map(k => (mid[i + 1][k] - mid[i][k]) / 12), p = d => [mid[i][0] + d * u[0] - beside * u[1], mid[i][1] + d * u[1] + beside * u[0]]; let was = walks.wayAt(...p(1)), changes = 0;
    for (let d = 1; d < 11; d += 0.01) { const way = walks.wayAt(...p(d)); if (way !== was) { changes++; assert.ok((way === NONE) !== (was === NONE)); assert.ok(toJoint(...p(d), Math.min(way, was) / 65535, slabs.slab) < 0.05); } was = way; }
    assert.ok(changes > 0);
  }
});

test('where a walk forks the slab between the arms has no joint, and broad paving that it comes to has one grid', () => {
  const fork = createWalks(boxes([0, 0, 40, 2], [19, 2, 21, 20]).concat(turned(boxes([0, 30, 20, 32]), 20)), [[0, 1, 20, 1], [20, 1, 40, 1], [20, 1, 20, 20]]);
  assert.deepEqual(say(fork.wayAt(10, 1)), { turn: 0, broad: false }); assert.deepEqual(say(fork.wayAt(20, 12)), { turn: 90, broad: false }); assert.equal(fork.wayAt(20, 1), NONE, 'the slab where they meet'); assert.equal(fork.wayAt(20, 1.8), NONE);
  const round = Array.from({ length: 24 }, (_, i) => [i, i + 1].flatMap(k => [30 + 8 * Math.cos(k * Math.PI / 12), 8 * Math.sin(k * Math.PI / 12)])).map(([a, b, c, d]) => [30, 0, a, b, c, d]), plaza = createWalks([...boxes([0, -1, 24, 1]), ...round], [[0, 0, 30, 0], [30, 0, 30, -7], [30, 0, 35, 5]]);
  const on = [[27, 0], [30, -5], [33, 4], [30, 6]].map(p => plaza.wayAt(...p)); assert.equal(new Set(on).size, 1); assert.ok(say(on[0]).broad); assert.equal(say(plaza.wayAt(10, 0)).broad, false);
});

test('a walk ends at a whole joint before broad paving, and what lies between is broad over its whole breadth', () => {
  const round = Array.from({ length: 24 }, (_, i) => [i, i + 1].flatMap(k => [30 + 8 * Math.cos(k * Math.PI / 12), 8 * Math.sin(k * Math.PI / 12)])).map(([a, b, c, d]) => [30, 0, a, b, c, d]);
  const walks = createWalks([...boxes([0, -1, 24, 1]), ...round], [[0, 0, 30, 0], [30, 0, 30, -7], [30, 0, 35, 5]]), rows = [-0.8, -0.4, 0, 0.4, 0.8];
  const first = rows.map(z => { let x = 15; while (!say(walks.wayAt(x, z)).broad) x += 0.01; return x; }), joint = Math.round(first[0] / slabs.slab[0]) * slabs.slab[0];
  for (const x of first) assert.ok(x - joint > 0 && x - joint < 0.05, `${x} past the joint at ${joint}`);
  for (const z of rows) for (let x = joint + 0.1; x < 30; x += 0.25) assert.ok(say(walks.wayAt(x, z)).broad, `${x}, ${z}`);
});

test('a round plate, as round a medallion, has no joints', () => {
  const ring = Array.from({ length: 24 }, (_, i) => [i, i + 1].map(k => [Math.cos(k * Math.PI / 12), Math.sin(k * Math.PI / 12)])).flatMap(([[a, b], [c, d]]) => [[2 * a, 2 * b, 5 * a, 5 * b, 5 * c, 5 * d], [2 * a, 2 * b, 5 * c, 5 * d, 2 * c, 2 * d]]);
  assert.equal(createWalks(ring, [[-9, 0, 0, 0], [0, 0, 9, 0]]).wayAt(3.5, 0), NONE);
});
