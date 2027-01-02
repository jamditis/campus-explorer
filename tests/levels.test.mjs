import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';
import { GRID, HALF, beamOf, beams, byCell, cellAt, closeJoints, cutAt, dressed, endsOf, hull, isFlight, isSheet, joined, levelOrNot, lockNear, locks,
  normal, parted, piecesOf, rodOf, single, staysWhole, strips, thinRods, together } from '../tools/web-export/level_geom.mjs';
import { SURFACE } from '../viewer/weather-math.js';
import { TONE as WATER } from '../viewer/water-math.js';
import { LAWN_TONE } from '../viewer/farview-math.js';
import { TENDER } from '../viewer/winter-props.js';
import { KINDS, joinKinds, lookOf, sheetTone, vertexColour } from '../tools/web-export/level_look.mjs';
import { closes, faced, forward, glassIn, isPanel, paneMesh, panesAt, panesOf, widened } from '../tools/web-export/level_panes.mjs';
import { beds, bent, dome, extentOf, grown, lumps, planted, reachOf, seenTone } from '../tools/web-export/level_plants.mjs';
import { lostEnds, lostRims, shareFar, skinMarks, skins, soup, spread, treeOf } from '../tools/web-export/level_check.mjs';

register('./three-hook.mjs', import.meta.url); // the page's import map
const THREE = await import('three');

// The pure parts of the detail levels (tools/web-export/levels.mjs). tests/levels-file.test.mjs builds whole files.
const ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], move = (x, y, z) => [...ONE.slice(0, 12), x, y, z, 1];
const part = (P, I, more = {}) => ({ P: Float32Array.from(P.flat()), I: Uint32Array.from(I), T: null, m: ONE, group: 0, tone: [1, 1, 1], tones: null,
  ...more });
const quad = (a, b, c, d, more) => part([a, b, c, d], [0, 1, 2, 0, 2, 3], more);
const box = ([x, y, z], [w, h, d], more) => part([0, 1, 2, 3, 4, 5, 6, 7].map(i => [x + (i & 1) * w, y + (i >> 1 & 1) * h, z + (i >> 2) * d]),
  [0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5], more);
const mesh = (...parts) => joined(parts, [0, 0, 0]);
const at = ({ P }, v) => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]], near = (a, b, e = 1e-4) => a.length === b.length && a.every((v, k) => Math.abs(v - b[k]) <= e);
const area = ({ P, I }) => {
  let s = 0; for (let t = 0; t < I.length; t += 3) s += Math.hypot(...normal(...[0, 1, 2].map(k => at({ P }, I[t + k])))) / 2;
  return s;
};

test('surfaces of two tiles that touch are one mesh, by the place of their corners in the world', () => {
  const a = quad([0, 0, 0], [0, 0, 1], [1, 0, 1], [1, 0, 0]), m = mesh(a, { ...a, m: move(1.001, 0, 0) });
  assert.equal(m.P.length / 3, 6); // four and four corners, two of them shared: a millimetre is within the grid
  assert.equal(mesh(a, { ...a, m: move(1, 0, 0), group: 1 }).P.length / 3, 8, 'two looks keep their own corners');
  assert.ok([...m.P].every(v => Math.abs(v / GRID - Math.round(v / GRID)) < 1e-3));
});

test('a mirrored part turns its triangles, so that its faces look the same way', () => {
  const up = m => {
    const { P, I } = mesh(quad([0, 0, 0], [0, 0, 1], [1, 0, 1], [1, 0, 0], { m })); return normal(...[0, 1, 2].map(k => at({ P }, I[k])))[1] > 0;
  };
  assert.equal(up(ONE), true); assert.equal(up([-1, ...ONE.slice(1)]), true);
});

test('the cut at the line between two cells gives both sides the same points, whatever their material is', () => {
  const g = quad([-3, 0, -1.7], [-2.3, 0, 2], [4, 1, 2.1], [3.1, 0.4, -1.3]), m = mesh(g, { ...g, group: 1 }), c = cutAt(m, 0), sides = byCell(c);
  const line = I => [...new Set([...I].filter(v => c.P[v * 3] === 0).map(v => c.G[v] + ':' + at(c, v).slice(1).map(x => x.toFixed(3))))].sort();
  const west = line([...sides[0], ...sides[2]]), east = line([...sides[1], ...sides[3]]);
  assert.deepEqual(west, east); assert.equal(west.length, 6); // both edges and the diagonal, for each of the two materials
  assert.deepEqual(west.filter(k => k[0] === '0').map(k => k.slice(2)), west.filter(k => k[0] === '1').map(k => k.slice(2)));
  assert.ok(Math.abs(area(c) - area(m)) < 0.02);
  const ends = (I, t) => new Set([0, 1, 2].map(k => Math.sign(c.P[I[t + k] * 3])).filter(Boolean)).size; // 2 for a triangle that crosses the line
  for (const I of sides) for (let t = 0; t < I.length; t += 3) assert.ok(ends(I, t) <= 1);
});

test('cells are numbered east first, then north', () => {
  assert.deepEqual([cellAt(-1, 1), cellAt(1, 1), cellAt(-1, -1), cellAt(1, -1)], [0, 1, 2, 3]);
});

test('points on the lines between the cells and on the outer lines of the square are locked, and those near a clock', () => {
  const m = mesh(quad([0, 0, 1], [5, 0, HALF], [-HALF, 0, 3], [2, 0, 2]), box([20, 5, 20], [1, 1, 1])), lock = locks(m);
  assert.deepEqual([...lock.slice(0, 4)], [1, 1, 1, 0]);
  lockNear(m, m.I, lock, [[20.5, 5.5, 20.9, 20.6, 5.6, 22]]); assert.ok(lock.slice(4).some(Boolean)); assert.equal(lock[3], 0);
});

test('where the tiles of a square end in a jagged line at the next square is known, and no other end of a surface counts', () => {
  // lawn and road, two groups, whose triangles stop up to 1.5 m before the outer line at x = 80, and end at x = 50 to the west
  const row = (z, group) => part([[50, 0, z], [50, 0, z + 2], [78.5 + z % 4 / 2, 0, z], [80.5 - z % 4 / 2, 0, z + 2]], [0, 1, 3, 0, 3, 2], { group });
  const m = mesh(row(0, 0), row(2, 0), row(4, 1), row(6, 1)), ends = endsOf(m, m.I), places = ends.map(v => at(m, v));
  assert.ok(ends.length >= 5 && places.every(p => p[0] > 78)); assert.equal(ends.length, m.P.filter((x, i) => i % 3 === 0 && x > 78).length);
  const inside = mesh(quad([60, 0, 0], [60, 0, 9], [70, 0, 9], [70, 0, 0])); assert.deepEqual(endsOf(inside, inside.I), []);
  assert.deepEqual(lostEnds(m, ends, [[m], []]), []);
  const short = { ...m, I: m.I.slice(6) }; assert.ok(lostEnds(m, ends, [[short]]).length > 0, 'the check sees one that a level lost');
});

test('the joint between two slabs of a floor closes, a step and the outer line of the square stay as they are', () => {
  const slab = (x, y, w = 2) => quad([x, y, 0], [x, y, 2], [x + w, y, 2], [x + w, y, 0]);
  const floor = closeJoints(mesh(slab(0, 0), slab(2.02, 0), slab(4.02, 0.15)));
  const xs = [...new Set(Array.from(floor.I, v => at(floor, v).join()))].sort();
  const want = [[0, 0], [2.01, 0], [4.02, 0], [4.02, 0.15], [6.02, 0.15]].flatMap(([x, y]) => [0, 2].map(z => [x, y, z]));
  assert.equal(xs.length, want.length, xs.join(' ')); // the two corners at each end of the joint are one place now
  for (const w of want) assert.ok(xs.some(x => near(x.split(',').map(Number), w, 0.006)), `${w} in ${xs.join(' ')}`);
  const edge = mesh(slab(76, 0), slab(78.02, 0, 1.98)); assert.ok(near(closeJoints({ ...edge, P: edge.P.slice() }).P, edge.P));
});

test('a flight of steps is known by its levels, one step above the other; a kerb, a wall, a slope and a box are none', () => {
  const steps = (n, rise) => mesh(...Array.from({ length: n }, (_, i) => box([0, 0, i * 0.35], [3, (i + 1) * rise, 0.35]))), flight = m => isFlight(m, m.I);
  assert.equal(flight(steps(9, 0.16)), true); assert.equal(flight(steps(1, 0.16)), false, 'a kerb');
  const turn = ([x, y, z]) => [x * 0.8 - z * 0.6, y, x * 0.6 + z * 0.8]; // a stair turned in the plan, with corners at the two ends of each step only
  const turned = mesh(...Array.from({ length: 12 }, (_, i) => i).flatMap(i => {
    const [z, y, far, up] = [i * 0.35, i * 0.16, (i + 1) * 0.35, (i + 1) * 0.16], step = line => quad(...line.map(turn));
    return [step([[0, y, z], [0, up, z], [6, up, z], [6, y, z]]), step([[0, up, z], [0, up, far], [6, up, far], [6, up, z]])];
  }));
  assert.equal(flight(turned), true); assert.equal(flight(steps(9, 0.6)), false, 'the seats of a stand');
  assert.equal(flight(mesh(box([0, 0, 0], [6, 3, 0.3]))), false);
  assert.equal(flight(mesh(quad([0, 0, 0], [3, 0, 0], [3, 1, 4], [0, 1, 4]))), false);
});

test('a panel with two faces in one plane keeps one, and a thin box both of its sides', () => {
  const front = quad([0, 0, 0], [2, 0, 0], [2, 1, 0], [0, 1, 0]), back = quad([0, 0, 0], [0, 1, 0], [2, 1, 0], [2, 0, 0], { group: 1 });
  assert.equal(single(mesh(front, back)).I.length, 6);
  const parted = quad([0, 0, 0], [2, 0, 0], [2, 0.6, 0], [0, 0.6, 0], { group: 1 }); parted.I = Uint32Array.from([0, 2, 1, 0, 3, 2]);
  const s = single(mesh(front, parted)); assert.ok(Math.abs(area(s) - 2) < 1e-6, 'the smaller face goes, though it has other corners'); // one edge is shared
  assert.equal(single(mesh(box([0, 0, 0], [2, 1, 0.01]))).I.length, 36);
});

test('ground and flat roofs are sheets, walls and boxes are not', () => {
  assert.equal(isSheet(quad([0, 0, 0], [0, 0, 9], [9, 0.3, 9], [9, 0, 0])), true);
  assert.equal(isSheet(quad([0, 0, 0], [0, 9, 0], [9, 9, 0], [9, 0, 0])), false);
  assert.equal(isSheet(box([0, 0, 0], [9, 3, 9])), false);
});

test('a window frame in a part that is mostly floor goes to the walls, and a painted road never does', () => {
  const floor = quad([0, 0, 0], [0, 0, 9], [9, 0, 9], [9, 0, 0]), frame = quad([0, 1, 0], [0, 3, 0], [2, 3, 0], [2, 1, 0], { group: 1 });
  const m = mesh(floor, frame), at = I => [...new Set(Array.from(I, v => m.G[v]))]; assert.deepEqual(levelOrNot(m, () => false).map(at), [[0], [1]]);
  assert.deepEqual(levelOrNot(m, g => g === 1).map(at), [[0, 1], []]);
  const both = together(mesh(floor), { ...m, I: levelOrNot(m, () => false)[1] }); assert.equal(both.I.length, 12);
  assert.deepEqual([...both.I.slice(6)].map(v => at([v - 4])[0]), Array(6).fill(1));
});

test('pieces: what holds together, how large it is, and how thick when it is closed', () => {
  const m = mesh(box([0, 0, 0], [4, 1, 0.1]), quad([10, 0, 0], [12, 0, 0], [12, 1, 0], [10, 1, 0]));
  const [a, b] = piecesOf(m, m.I).sort((p, q) => p.lo[0] - q.lo[0]);
  assert.ok(near([a.size, a.thick], [4, 0.0889], 1e-3)); assert.equal(b.thick, null);
  const c = cutAt(mesh(box([-3, 0, 1], [6, 1, 0.1])), 0), [half] = piecesOf(c, byCell(c)[1]);
  assert.ok(near([half.size, half.thick], [3, 0.0896], 1e-3), 'the line between two cells opens no board');
  assert.equal(staysWhole(a), true); assert.equal(staysWhole({ lo: [-20, 0, 1], hi: [20, 1, 2] }), false);
  assert.equal(staysWhole({ lo: [1, 0, 1], hi: [70, 1, 2] }), true);
});

test('pieces: the frame of a window is a lattice of thin bars, a wall with a window in it is not', () => {
  const ring = (a, b) => [[a, a, 0], [b, a, 0], [b, b, 0], [a, b, 0]], bar = k => { const n = (k + 1) % 4; return [k, n, n + 4, k, n + 4, k + 4]; };
  const frame = mesh(part([...ring(0, 3), ...ring(0.05, 2.95)], [0, 1, 2, 3].flatMap(bar)));
  const all = piecesOf(frame, frame.I); assert.equal(all.length, 1); assert.equal(all[0].airy, true); assert.ok(all[0].bar < 0.1);
  const face = (x, y) => quad([x, y, 0], [x + 1, y, 0], [x + 1, 3, 0], [x, 3, 0]);
  const wall = mesh(face(0, 0), face(1, 2), face(2, 0)); assert.equal(piecesOf(wall, wall.I).some(q => q.airy), false);
});

test('a slender piece is a rod, two crossed strips from end to end; a flat one is one strip', () => {
  const rod = size => { const m = mesh(box([1, 2, 3], size)), r = rodOf(m, m.I, 0.06); return r && { ...r, m }; };
  assert.equal(rod([1, 1, 1]), null);
  const pole = rod([0.05, 3, 0.05]); assert.ok(near([pole.long, pole.width], [3, 0.0707], 0.02));
  const s = strips(pole.m, [{ ...pole, for: 1 }], 0.12); assert.equal(s.I.length, 12);
  const y = [...s.P].filter((_, i) => i % 3 === 1); assert.ok(near([Math.min(...y), Math.max(...y)], [2, 5], 0.01));
  const slat = rod([0.1, 3, 0.01]); assert.equal(strips(slat.m, [{ ...slat, for: 1 }], 0.12).I.length, 6);
});

test('the panes of one window, each a little askew, are joined in their plane, far from the middle of the square too', () => {
  const at = (x, y, by) => [30 + Math.cos(0.24) * x, 20 + y, 60 + Math.sin(0.24) * x + by];
  // three panes side by side in one plane, as whole centimetres leave them: the outer ones turned by 3 mm on their 60 cm
  const pane = (x, by) => quad(at(x, 0, by), at(x + 0.6, 0, -by), at(x + 0.6, 1.2, -by), at(x, 1.2, by));
  const m = mesh(pane(0, 0.0015), pane(0.65, 0), pane(1.3, -0.0015));
  const panes = panesOf(m, () => 'glass'), [one, ...more] = panesAt(m, panes, 2); assert.equal(panes.length, 3); assert.deepEqual(more, []);
  const far = panes.map(p => { const c = p.lo.map((v, k) => (v + p.hi[k]) / 2); return one.d - c.reduce((s, v, k) => s + v * one.n[k], 0); });
  assert.ok(far.every(d => Math.abs(d) < 0.02), `the joined pane stands ${far.map(d => d.toFixed(3))} m before them`);
});

test('a bar with the pane in its middle is a strip before the glass, not one inside it', () => {
  const m = mesh(box([0, 0, -0.035], [0.06, 1, 0.07]), box([2, 0, -0.035], [0.06, 1, 0.07]), box([0, 2, -0.2], [3, 1, 0.4])), pieces = piecesOf(m, m.I);
  const pane = { lo: [-1, 0, 0], hi: [1.5, 1, 0], n: [0, 0, 1], d: 0, free: false }; glassIn(m, pieces, [pane]);
  assert.deepEqual(pieces.map(q => q.glass), [pane, undefined, undefined]); // the second stands beside the pane, and the third is a wall
  const rod = { ...rodOf(m, pieces[0].I, 0.06, pane), for: 1 }, deep = list => [...strips(m, list, 0.12).P].filter((_, i) => i % 3 === 2);
  const front = deep([rod]); assert.equal(front.length, 4); assert.ok(front.every(z => z >= 0.035 && z < 0.045), front.join());
  const open = deep([{ ...rod, glass: { ...pane, free: true } }]);
  assert.ok(near([Math.min(...open), Math.max(...open)], [-0.036, 0.036], 0.004), 'one on each side of a glass wall in the open');
  assert.ok(Math.min(...[...strips(m, [rod], 1).P].filter((_, i) => i % 3 === 2)) > 0.25, 'far away it stands farther before the glass, for the depth buffer');
});

test('a steel column of thin plates is the prism round its outline, as wide as it was both ways', () => {
  // an H of two flanges, 0.25 m wide and 0.2 m apart, and a web of 1 cm between them, 3 m high
  const flange = z => box([0, 0, z], [0.25, 3, 0.01]), web = box([0.12, 0, 0.01], [0.01, 3, 0.18]);
  const H = (...more) => { const m = mesh(flange(0), web, flange(0.19), ...more); return [m, m.I]; };
  const b = beamOf(...H(), 0.3), out = beams(H()[0], [{ ...b, capped: true }]); assert.equal(out.I.length / 3, 12);
  const span = k => { const v = [...out.P].filter((_, i) => i % 3 === k); return [Math.min(...v), Math.max(...v)]; };
  assert.ok(near([...span(0), ...span(1), ...span(2)], [0, 0.25, 0, 3, 0, 0.2], 0.006)); assert.equal(piecesOf(out, out.I)[0].open, false);
  assert.equal(beamOf(...H(), 0.1), null, 'a wide one is none');
  assert.equal(beamOf(...H(box([0, 1.4, 0.05], [0.25, 0.2, 0.1])), 0.3), null, 'nor one with a bracket on it');
});

test('of thin pickets one stands for several and is as many times as wide; a long rail stays', () => {
  const pickets = Array.from({ length: 80 }, () => ({ long: 0.9, width: 0.02 })), few = thinRods(pickets, 0.25);
  assert.equal(few.length, 27); assert.equal(few[0].for, 3); assert.equal(thinRods([{ long: 30, width: 0.02 }], 0.25)[0].for, 1);
});

test('new normals: an edge of a box stays sharp, a bent sheet is smooth', () => {
  const [[, sharp]] = dressed(mesh(box([0, 0, 0], [1, 1, 1])), () => 'k'); assert.equal(sharp.V.length, 24);
  const bent = mesh(quad([0, 0, 0], [0, 0, 1], [1, 0, 1], [1, 0, 0]), quad([1, 0, 0], [1, 0, 1], [2, 0.2, 1], [2, 0.2, 0]));
  const [[, soft]] = dressed(bent, () => 'k'); assert.equal(soft.V.length, 6);
  const kinds = dressed(bent, g => (g ? 'a' : 'b')); assert.deepEqual([...kinds.keys()], ['b']);
});

test('every kind has a real material name that the viewer puts into that kind, and `drawn` is what it makes of its base colour', () => {
  for (const [kind, { name, cat, base = [1, 1, 1], drawn, blend = false }] of Object.entries(KINDS)) {
    const look = lookOf({ name, cat, color: base, blend: blend || cat === 'glass' });
    assert.equal(look.kind, kind === 'tender' ? 'plant' : kind, name); assert.ok(near(look.drawn, drawn), `${kind}: ${look.drawn} ${drawn}`);
  }
});

test('the colours that look.js gives lawns, water and panes are the ones repeated for the levels', () => {
  const look = readFileSync(new URL('../look.js', import.meta.url), 'utf8');
  assert.ok(look.includes('const LAWN = new THREE.Color(...LAWN_TONE);') && near(lookOf({ name: 'SW_lawn_base', cat: 'grass' }).drawn, LAWN_TONE));
  assert.ok(near(lookOf({ name: 'SW_water_base', cat: 'water' }).drawn, WATER));
  const [, pane, share] = /m\.color\.lerp\(new THREE\.Color\('(#\w+)'\), ([\d.]+)\)/.exec(look), color = [0.2, 0.3, 0.4];
  const glass = new THREE.Color(...color).lerp(new THREE.Color(pane), +share);
  assert.ok(near(lookOf({ name: 'SW_glass_window', cat: 'glass', color }).drawn, glass.toArray(), 1e-3));
  const way = lookOf({ name: 'opening', cat: 'glass', color }); assert.equal(way.kind, 'other', 'the way into a garage is no window, which would be lit at night'); assert.ok(near(way.drawn, color));
});

test('the tone of a surface is counted once: the kind\'s own colour times the vertex colour is the colour of the full tile', () => {
  const some = [['SW_brick_calcia_brick', 'brick', [0.35, 0.2, 0.1]], ['SW_concrete_walk', 'concrete', [0.5, 0.48, 0.42]],
    ['SW_asphalt_base', 'asphalt', [0.05, 0.05, 0.06]], ['SW_pavers_977f78', 'pavers', [0.3, 0.2, 0.18]], ['SW_stucco_white', 'plaster', [0.7, 0.7, 0.66]],
    ['SW_wood_cole_frame', 'wood', [0.2, 0.1, 0.05]], ['SW_lawn_base', 'grass', [0.1, 0.2, 0.05]], ['SW_glass_window', 'glass', [0.2, 0.3, 0.4]]];
  for (const [name, cat, color] of some) {
    const look = lookOf({ name, cat, color }), c = vertexColour(look.kind, look.drawn, look.metal, look.metal);
    assert.ok(near(c.map((v, k) => v * KINDS[look.kind].drawn[k]), look.drawn, 1e-3), name);
  }
});

test('what lights up at night keeps a name that does: lit decks, lamp globes, windows', () => {
  assert.equal(lookOf({ name: 'SW_concrete_deck_lit_tee', cat: 'concrete' }).kind, 'lit:SW_concrete_deck_lit_tee');
  assert.equal(lookOf({ name: 'SW_glass_lamp_globe', cat: 'glass', blend: true }).kind, 'lamp');
  assert.equal(lookOf({ name: 'SW_glass_window', cat: 'glass', blend: true }).kind, 'glass');
  assert.equal(lookOf({ name: 'SW_glass_window', cat: 'glass', blend: true, object: 'SW_lamp_post_12' }).kind, 'other', 'a lamp post has no window');
});

test('a roof keeps its kind and its tone on every level, and says that it holds its snow', () => {
  for (const [name, cat] of [['SW_concrete_bond_flat_roof', 'concrete'], ['HouseProxy_Roof_Asphalt_20261014ad', 'asphalt'], ['SW_rubber_service_roof', '']]) {
    const { roof, ...look } = lookOf({ name, cat }); assert.equal(roof, true, name);
    assert.deepEqual(look, lookOf({ name: name.replace(/roof/i, 'ledge'), cat }), name);
  }
  for (const [name, cat] of [['clove_red_roof', 'metal'], ['SW_concrete_walk', 'concrete'], [KINDS.other.name, '']]) assert.ok(!lookOf({ name, cat }).roof, name);
});

test('what no level shows: parked trains, trunks that only stop the walker, stains', () => {
  for (const name of ['NJT_multilevel_side', 'Bark_tree']) assert.equal(lookOf({ name, cat: 'metal' }), null, name);
});

test('hedges and shrubs have the green that the viewer gives them, whatever their category is', () => {
  assert.equal(lookOf({ name: 'SW_foliage_hedge_core' }).kind, 'shrub');
  assert.equal(lookOf({ name: 'ShrubLeafCard', cat: 'leaf', cards: true }).kind, 'shrub');
  assert.equal(lookOf({ name: 'SW_foliage_clump_green', cat: 'leaf', cards: true }).kind, 'plant');
  assert.equal(lookOf({ name: 'SW_foliage_clump_4d5a2c_blade' }).kind, 'plant', 'a tuft of blades without a picture');
  const letter = (name, object) => !!lookOf({ name, object, cat: 'metal' }).letter;
  assert.ok(letter('SW_metal_kasser_letter') && letter('SW_metal_life_gold', 'SW_Life_Hall_tower_letters'));
  assert.ok(!letter('SW_metal_grey', 'SW_letter_boxes'));
});

test('little surfaces join the kind beside them; windows, lawn and water never do; one lit surface stands for the others far away', () => {
  const near1 = joinKinds(new Map([['plaster', 900], ['wood', 5], ['brick', 300], ['glass', 1], ['grass', 1], ['lit:a', 30], ['lit:b', 90]]), 1);
  const own = { plaster: 'plaster', glass: 'glass', 'lit:b': 'lit:b' };
  assert.deepEqual(Object.fromEntries(near1), { ...own, wood: 'plaster', brick: 'brick', grass: 'grass', 'lit:a': 'lit:a' });
  const far = joinKinds(new Map([['plaster', 900], ['brick', 300], ['glass', 1], ['asphalt', 5000], ['lit:a', 30], ['lit:b', 90], ['sheet:asphalt', 3]]), 3);
  assert.deepEqual(Object.fromEntries(far), { ...own, brick: 'plaster', asphalt: 'concrete', 'lit:a': 'lit:b', 'sheet:asphalt': 'sheet:asphalt' });
});

test('a metal keeps what it mirrors of the sky as a tint, in another kind\'s place and in the one metal of a cell; coloured paint keeps its hue', () => {
  const grey = [0.6, 0.6, 0.6], roof = vertexColour('plaster', grey, 0.9, 0, 1), wall = vertexColour('plaster', grey, 0.9, 0, 0);
  assert.ok(roof[2] > 1.2 * roof[0] && roof[2] < 0.36, 'a bright bench is blue grey, and darker than white plaster'); assert.ok(wall[0] > wall[2] && wall[0] < roof[0], 'an upright one mirrors the ground too');
  assert.ok(near(vertexColour('plaster', grey), grey)); assert.ok(near(vertexColour('metal', grey, 1, 1, 1), grey));
  // the metals of a cell are one material, half a mirror here: a painted one is as light as before, and a polished one no lighter
  const paint = vertexColour('metal', [0.4, 0, 0], 0, 0.5, 1), bare = vertexColour('metal', grey, 0.9, 0.2, 1);
  assert.ok(paint[0] > 0.5 && !paint[1] && !paint[2]); assert.ok(bare[2] > 1.15 * bare[0] && bare[2] < 0.6);
  const [r, g] = sheetTone('concrete', [0.6, 0.1, 0.1]), pale = sheetTone('concrete', [0.3, 0.29, 0.28]); assert.ok(r > 5 * g);
  assert.ok(Math.max(...pale) / Math.min(...pale) < 1.2);
});

test('a large paving stays one, whatever little roads and pavers come to it, and in whatever order', () => {
  const at = (areas, level) => Object.fromEntries(joinKinds(new Map(Object.entries(areas)), level));
  assert.deepEqual(at({ lot: 3, asphalt: 135, concrete: 1800, plaster: 5000 }, 2), { lot: 'concrete', asphalt: 'concrete', concrete: 'concrete', plaster: 'plaster' });
  assert.deepEqual(at({ concrete: 100, pavers: 5000, plaster: 900 }, 2), { concrete: 'concrete', pavers: 'concrete', plaster: 'plaster' });
  assert.deepEqual(at({ asphalt: 816, lot: 5, mulch: 9, concrete: 7136 }, 3), { asphalt: 'concrete', lot: 'concrete', mulch: 'plaster', concrete: 'concrete' });
});

test('plants that go in winter stay a kind of their own at every level, and the viewer knows it by its name', () => {
  for (const level of [1, 2, 3]) assert.equal(joinKinds(new Map([['plaster', 900], ['plant', 30], ['tender', 2]]), level).get('tender'), 'tender');
  assert.match(KINDS.tender.name, TENDER); assert.doesNotMatch(KINDS.plant.name, TENDER);
});

test('mulch and gravel hold as much snow in another kind\'s place as they did', () => {
  for (const kind of ['mulch', 'gravel']) for (const level of [1, 2, 3]) {
    const at = joinKinds(new Map([['concrete', 900], ['plaster', 900], [kind, 30]]), level).get(kind);
    assert.equal(SURFACE[KINDS[at].cat][3], SURFACE[kind][3], `${kind} is ${at} at level ${level}`);
  }
});

const window = (x, y, more) => quad([x, y, 0], [x + 1, y, 0], [x + 1, y + 1.4, 0], [x, y + 1.4, 0],
  { group: 0, rooms: Uint8Array.from({ length: 16 }, (_, i) => [9, 9, 100, 0][i % 4]), ...more });

test('a window stays the flat shape it is; far away the panes of one window are one', () => {
  assert.deepEqual(hull([[0, 0, 'a'], [1, 0, 'b'], [0.5, 0.5, 'c'], [1, 1, 'd'], [0, 1, 'e'], [0.5, 0, 'f']]).map(p => p[2]).sort(), ['a', 'b', 'd', 'e']);
  const m = mesh(window(0, 0), window(1.1, 0), window(6, 0)), panes = panesOf(m, () => 'room'); assert.equal(panes.length, 3);
  assert.ok(panes.every(p => p.ring.length === 4));
  assert.equal(panesAt(m, panes, 1).length, 3); assert.equal(panesAt(m, panes, 2).length, 2, 'the two that have only a frame between them');
  assert.equal(panesAt(m, panes.map((p, i) => ({ ...p, key: i })), 2).length, 3, 'not those of two rooms');
});

test('a window looks out of the wall, and comes forward where a simplified wall closed over it', () => {
  const m = mesh(window(0, 0)), wall = treeOf(soup([mesh(box([-2, -2, -0.3], [6, 6, 0.2]))])), [pane] = faced(m, panesOf(m, () => 'r'), wall.ray);
  assert.ok(near(pane.n, [0, 0, 1])); assert.equal(pane.free, false);
  // the wall now ends 0.1 m before the pane
  const closed = treeOf(soup([mesh(box([-2, -2, -0.3], [6, 6, 0.4]))])), by = forward(m, pane, wall.ray, closed.ray, 0.03, 0.12);
  assert.ok(Math.abs(by - 0.12) < 1e-6); assert.equal(forward(m, pane, wall.ray, wall.ray, 0.03, 0.12), 0);
  // a frame lies on the pane, and the wall closed 0.2 m before both
  const frame = treeOf(soup([mesh(box([-2, -2, -0.3], [6, 6, 0.31]), box([-2, -2, 0.1], [6, 6, 0.1]))]));
  assert.ok(Math.abs(forward(m, pane, wall.ray, frame.ray, 0.03, 1) - 0.23) < 0.01);
  // the bars of the window stand 0.07 m before the pane; at the level they are gone, or there, with a wall that now lies on the pane
  const bars = tree => treeOf(soup([mesh(...tree)])), bar = box([-2, -2, 0.07], [6, 6, 0.02]), on = box([-2, -2, -0.3], [6, 6, 0.32]);
  assert.ok(Math.abs(forward(m, pane, bars([bar]).ray, bars([on]).ray, 0.3, 1) - 0.31) < 0.02, 'the wall covers the pane');
  assert.equal(forward(m, pane, bars([bar]).ray, bars([on, bar]).ray, 0.3, 1), 0, 'the bars do not');
  assert.equal(forward(m, pane, bars([bar]).ray, bars([on]).ray, 0.03, 0.12, 0), 0, 'the first level keeps its bars before the panes');
  const out = paneMesh(m, [pane], () => by); assert.equal(out.I.length, 6);
  assert.ok([...out.P].filter((_, i) => i % 3 === 2).every(z => Math.abs(z - 0.12) < 0.01)); assert.equal(out.R.length, 16);
});

test('a window of a hollow hall looks out to the sky, and a rail of glass has no outer side', () => {
  // a roof and a back wall behind the window, a bar and another house before it
  const solids = [box([-9, 6, -20], [18, 0.3, 20.5]), box([-9, -2, -20], [18, 8, 0.2]), box([-9, 0.7, 0.04], [18, 0.1, 0.1]), box([-9, -2, 12], [18, 8, 0.2])];
  const m = mesh(window(0, 0)), hall = treeOf(soup([mesh(...solids)]));
  for (const turned of [m, { ...m, I: m.I.slice().reverse() }]) {
    const [pane] = faced(turned, panesOf(turned, () => 'r'), hall.ray); assert.ok(near(pane.n, [0, 0, 1])); assert.equal(pane.free, false);
  }
  assert.equal(faced(m, panesOf(m, () => 'r'), (from, to, far) => far)[0].free, true);
});

test('a blind behind an open window is a pane of its own colour; a sign on a wall and a board on posts are none', () => {
  // a roof, and the back wall `side` behind
  const board = (z, y = 0) => mesh(box([0, y, z], [1, 1, 0.02])), hall = box([-9, 2, -9], [18, 0.3, 9]);
  const house = side => treeOf(soup([mesh(hall, box([-9, -2, side], [18, 4, 0.2]))]));
  const none = (from, to, far) => far, shut = (m, tree, glass = none) => closes(m, panesOf(m, () => 'b')[0], tree.ray, glass);
  assert.equal(shut(board(-0.1), house(-8)), true); assert.equal(shut(board(-0.1), house(-0.4)), false, 'a sign on a wall');
  assert.equal(shut(board(5), house(-8)), false, 'a board on posts');
  assert.equal(shut(mesh(box([0, 0, -0.5], [1, 1, 0.4])), house(-8)), false, 'a box');
  const panes = mesh(box([0.05, 0.05, -0.06], [0.42, 0.9, 0.02]), box([0.53, 0.05, -0.06], [0.42, 0.9, 0.02])), glass = treeOf(soup([panes])).ray;
  assert.equal(shut(board(-0.1), house(-8), glass), false, 'the dark plate that two panes stand on: it would come before them');
});

test('a coloured panel on a front is a pane of its own colour, but not a blind behind glass, nor one that lies flat or is large', () => {
  const at = (P, size = 1) => { const m = mesh(quad(...P.map(p => p.map(v => v * size)))); return [m, panesOf(m, () => 'b')[0]]; };
  const up = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], none = (from, to, far) => far;
  const glass = treeOf(soup([mesh(quad(...up.map(([x, y]) => [x, y, 0.1])))])).ray;
  assert.equal(isPanel(...at(up), true, none), true); assert.equal(isPanel(...at(up), false, none), false, 'nothing of another colour behind it');
  const two = treeOf(soup([mesh(...[0, 0.55].map(x => quad(...up.map(([a, y]) => [x + a * 0.45, y, 0.1]))))])).ray;
  assert.equal(isPanel(...at(up), true, two), false, 'two panes with a bar between them, before its middle');
  assert.equal(isPanel(...at(up), true, glass), false); assert.equal(isPanel(...at(up, 5), true, none), false);
  assert.equal(isPanel(...at(up.map(([x, y]) => [x, 0, y])), true, none), false);
});

test('far away the panes of a window are one, a grid with a panel in it is its rows, and panes far apart stay two', () => {
  const at = (x, y, w = 1) => quad([x, y, 0], [x + w, y, 0], [x + w, y + 1, 0], [x, y + 1, 0], { group: x * 100 + y });
  const left = (...parts) => { const m = mesh(...parts); return panesAt(m, faced(m, panesOf(m, () => 'r'), (from, to, far) => far), 2); };
  const grid = [0, 1.05, 2.1].flatMap(x => [0, 1.05].map(y => [x, y])), box3 = p => [...p.lo, ...p.hi].map(v => +v.toFixed(2)).join();
  assert.equal(left(...grid.map(p => at(...p))).length, 1); assert.equal(left(at(0, 0, 0.5), at(0.78, 0, 0.5)).length, 2);
  assert.deepEqual(left(...grid.filter(([x, y]) => !(x && y)).map(p => at(...p))).map(box3).sort(), ['0,0,0,3.1,1,0', '0,1.05,0,1,2.05,0']);
});

test('far away a pane grows behind its wall to where the frame was, and half as far in the opening', () => {
  const m = mesh(window(0.1, 0.1)), pane = panesOf(m, () => 'r')[0], n = [0, 0, 1], d = 0; // the opening goes from 0 to 1.2 across, and up to 3
  const face = (x0, x1, y1, z) => quad([x0, -9, z], [x1, -9, z], [x1, y1, z], [x0, y1, z]), own = { ...pane, n, d };
  const wall = treeOf(soup([mesh(face(-9, 0, 9, 0.2), face(1.2, 9, 9, 0.2), face(0, 1.2, 0, 0.2))])), grown = widened(m, own, wall.ray, 0.25);
  const span = out => [0, 1].flatMap(k => { const v = [...out.P].filter((_, i) => i % 3 === k); return [Math.min(...v), Math.max(...v)]; });
  assert.ok(near(span(paneMesh(m, [own], () => 0, () => grown)), [-0.15, 1.35, -0.15, 1.625], 0.01));
  assert.ok(near(span(paneMesh(m, [own], () => 0.1, () => grown)), [0.1, 1.1, 0.1, 1.5], 0.01), 'one that came forward stays');
  const flush = widened(m, own, treeOf(soup([mesh(face(-9, 9, 9, -0.02))])).ray, 0.25); assert.ok(near(flush(0), [0, 0, 0]), 'glass on a wall stays');
});

test('a plant becomes a dome as wide and as high as its leaves, and a stray leaf none', () => {
  const leaf = i => { const a = i * 2.4, r = Math.sqrt(i / 400); return [5 + r * Math.cos(a), 1 + (i % 20) / 20, 7 + r * Math.sin(a)]; };
  const leaves = Array.from({ length: 400 }, (_, i) => leaf(i)).flat();
  const e = extentOf(leaves), d = dome(e, 1); assert.ok(near(e.middle, [5, 7], 0.05)); assert.ok(near([e.foot, e.top], [1, 1.95], 0.06));
  assert.ok(e.half.every(h => h > 0.75 && h < 1));
  assert.ok(d.N.every((n, i) => i % 3 !== 1 || n > 0.5), 'a leaf is lit from the sky'); assert.equal(dome({ ...e, half: [0.1, 0.1], top: 1.2 }, 3), null);
  assert.equal(planted([{ extent: e, group: 4 }], () => [0.1, 0.2, 0.1], 2).I.length, 45);
  const { P } = dome({ ...e, half: [1, 1], top: e.foot + 2 }, 1), out = i => Math.hypot(P[i - 1] - 5, P[i + 1] - 7);
  const wide = y => Math.max(...P.flatMap((v, i) => (i % 3 === 1 && Math.abs(v - e.foot - y) < 0.3 ? [out(i)] : [])));
  assert.ok(wide(0) < wide(1) && wide(2) < wide(1), 'a large round bush is widest at its middle');
  assert.equal(planted([{ extent: { ...e, half: [0.3, 0.3], top: 1.5 }, group: 4 }], () => [0, 0, 0], 2).I.length, 15);
  for (const level of [1, 2, 3]) { // the foot of a small one covers the round it stands for, however few its sides
    const { P: q } = dome({ middle: [0, 0], u: [1, 0], half: [0.52, 0.52], foot: 0, top: 0.6 }, level), foot = [];
    for (let i = 0; i < q.length; i += 3) if (q[i + 1] === 0) foot.push([q[i], q[i + 2]]);
    const area = foot.reduce((sum, [x, z], i) => { const [X, Z] = foot[(i + 1) % foot.length]; return sum + (x * Z - X * z) / 2; }, 0);
    const r = Math.sqrt(Math.abs(area) / Math.PI) / 0.52;
    assert.ok(r > 0.85 && r < 1.1, `level ${level}: ${r.toFixed(2)} of the round one's radius`);
  }
  assert.equal(lumps(leaves, Array.from({ length: 6 }, (_, i) => i)).length, 0);
});

test('the body of a hedge grows to where most of its leaves reach, and has their light, half from the sky', () => {
  const body = mesh(box([0, 0, 0], [4, 1, 0.6])), wide = { ...body, P: grown(body, 0.15) };
  const [lo, hi] = [Math.min, Math.max].map(end => [0, 1, 2].map(k => end(...Array.from(body.I, v => wide.P[v * 3 + k]))));
  assert.ok(near(lo, [-0.15, -0.15, -0.15]) && near(hi, [4.15, 1.15, 0.75]), `${lo} to ${hi}`); // each of its edges is an edge still
  // ten leaves over the top: nine of them 0.1 m high, a stray one 0.5 m
  const leaves = Array.from({ length: 10 }, (_, i) => [0.3 + i * 0.35, i === 9 ? 1.5 : 1.1, 0.3]);
  const reach = reachOf(leaves, treeOf(soup([body])).near); assert.ok(Math.abs(reach - 0.1) < 1e-3, `${reach}`);
  const skins = bent(new Map([['plant', { V: [0], N: [1, 0, 0], I: [] }], ['brick', { V: [0], N: [1, 0, 0], I: [] }]]));
  const [x, y] = skins.get('plant').N; assert.ok(Math.abs(y / x - 0.65 / 0.35) < 1e-3); assert.deepEqual(skins.get('brick').N, [1, 0, 0]);
});

test('a plant has the tone of what one sees of it from the air: petals over leaves hide them, and a leaf hides only where its picture is solid', () => {
  const lie = (y, tone, solid = null) => ({ ...quad([0, y, 0], [0, y, 1], [1, y, 1], [1, y, 0]), T: [0, 0, 0, 1, 1, 1, 1, 0], tone, solid });
  const green = [0.1, 0.2, 0.05], red = [0.5, 0, 0];
  assert.ok(near(seenTone([lie(0, green)]), green)); assert.ok(near(seenTone([lie(0, green), lie(0.02, red)]), red, 0.03), 'the petals lie on top');
  const half = seenTone([lie(0.02, green, u => u > 0.5), lie(0, red)]); assert.ok(near(half, [0.3, 0.1, 0.025], 0.03), `${half}`);
});

test('a bed of small plants stays as a low block where each of them is too small to draw, and one that stands alone goes', () => {
  const small = (x, z, group = 1) => ({ extent: { middle: [x, z], u: [1, 0], half: [0.15, 0.15], foot: 2 + x / 10, top: 2.2 + x / 10 }, group });
  const bed = Array.from({ length: 100 }, (_, i) => small(0.15 + (i % 10) * 0.3, 0.15 + Math.floor(i / 10) * 0.3));
  assert.equal(dome(bed[0].extent, 2), null);
  const list = beds(bed, 2), of = k => list.flatMap(b => b.P.filter((_, i) => i % 3 === k)); assert.ok(list.length >= 1 && list.length <= 4);
  assert.ok(near([Math.min(...of(0)), Math.max(...of(0)), Math.min(...of(2)), Math.max(...of(2))], [0, 3, 0, 3], 0.05));
  assert.ok(near([Math.max(...of(1))], [2.5], 0.1), 'as high as its plants, also on a slope');
  const high = ({ extent: { middle: [x, z] } }) => 1 - Math.hypot(x - 1.25, z - 1.25) / 3;
  const mound = beds(bed.map(p => ({ ...p, extent: { ...p.extent, foot: high(p), top: high(p) + 0.2 } })), 2);
  assert.ok(Math.max(...mound.flatMap(b => b.P.filter((_, i) => i % 3 === 1))) > 1.15, 'and on a mound, whose middle is higher than its rim');
  for (const b of list) for (let t = 0; t < b.I.length; t += 3) {
    const v = b.I.slice(t, t + 3), n = normal(...v.map(j => at(b, j)));
    assert.ok(v.some(i => n.reduce((s, x, k) => s + x * b.N[i * 3 + k], 0) > 0), 'its faces look out');
  }
  const m = planted(bed, () => [0.5, 0, 0], 2); assert.ok(m.I.length / 3 < 120 && m.I.length === list.reduce((s, b) => s + b.I.length, 0));
  assert.ok(area({ P: m.P, I: m.I.filter((_, k) => m.N[m.I[k - k % 3] * 3 + 1] > 0.99) }) > 8.5, 'no gap between its parts');
  assert.deepEqual(beds([small(0, 0)], 2), []); assert.deepEqual(beds([[0.2, 0.2], [2.2, 0.2], [0.2, 2.2]].map(p => small(...p)), 2), [], 'far apart');
  const loose = bed.map(p => ({ ...p, extent: { ...p.extent, half: [0.1, 0.1] }, under: [0.1, 0.1, 0.1] })), { A } = planted(loose, () => [0.5, 0, 0], 2);
  assert.ok(A[0] > 0.25 && A[0] < 0.45 && A[1] > 0.02, 'the ground between its plants counts in its tone'); assert.equal(m.A[0], 0.5);
  const striped = beds(bed.map((p, i) => ({ ...p, group: i % 10 < 5 ? 1 : 2 })), 2); assert.deepEqual([...new Set(striped.map(b => b.group))].sort(), [1, 2]);
});

test('a wall that moved a little is lit as the wall of the full tiles, and a face of its own keeps its light', () => {
  const full = treeOf(soup([mesh(quad([0, 0, 0], [4, 0, 0], [4, 3, 0], [0, 3, 0]))])); // looks to +z
  assert.ok(near(full.facing([2, 1, 0.05], [0.2, 0, 1.9], 0.24).map(v => v / Math.hypot(0.2, 1.9)), [0, 0, 1]), 'as long as its own normal');
  assert.ok(full.facing([2, 1, 0.05], [0.2, 0, -1.9], 0.24)[2] < 0, 'the back stays the back');
  assert.deepEqual(full.facing([2, 1, 0.05], [1, 0, 0.1], 0.24), [1, 0, 0.1]); assert.deepEqual(full.facing([2, 1, 2], [0, 0, 1], 0.24), [0, 0, 1]);
});

test('a strip of tiles on a body of another colour is a skin, and the same strip on its own colour or in the air is none', () => {
  const strip = quad([0, 1.03, 0], [9, 1.03, 0], [9, 1.03, 1.5], [0, 1.03, 1.5], { tone: [0.4, 0.1, 0.1] });
  const body = tone => box([0, 0, 0], [9, 1, 1.5], { group: 1, tone });
  const isSkin = (...parts) => {
    const m = mesh(...parts), pieces = piecesOf(m, m.I); skins(m, pieces, treeOf(soup([m])).hit, c => [0, 1, 2].map(k => m.A[m.I[c] * 3 + k]));
    return pieces.map(q => q.skin);
  };
  assert.deepEqual(isSkin(strip, body([0.7, 0.7, 0.7])), [true, false]); assert.deepEqual(isSkin(strip, body([0.4, 0.1, 0.1])), [false, false]);
  assert.deepEqual(isSkin(strip), [false]);
});

test('a skin that touches a sheet that is none is no skin either, so that no gap opens between them', () => {
  const at = (x, tone) => quad([x, 0.05, 0], [x, 0.05, 2], [x + 6, 0.05, 2], [x + 6, 0.05, 0], { tone, group: x });
  const ground = mesh(quad([0, 0, -9], [0, 0, 9], [7.5, 0, 9], [7.5, 0, -9], { tone: [0, 0.2, 0], group: 9 })), marks = (...parts) => {
    const m = mesh(...parts), hit = treeOf(soup([m, ground])).hit, tone = c => (c < m.I.length ? [...m.A.subarray(m.I[c] * 3, m.I[c] * 3 + 3)] : [0, 0.2, 0]);
    return [...skinMarks(m, byCell(m), hit, tone)];
  };
  assert.deepEqual(marks(at(1, [0.5, 0.5, 0.5])), [1, 1, 1, 1]);
  assert.deepEqual(marks(at(1, [0.5, 0.5, 0.5]), at(7, [0.5, 0.5, 0.5])), Array(8).fill(0), 'the one beside it has no ground under it');
});

test('the check sees a wall that moved, and a point that a cell lost at the line to its neighbour', () => {
  const wall = z => soup([mesh(quad([0, 0, z], [9, 0, z], [9, 3, z], [0, 3, z]))]);
  assert.equal(shareFar(wall(0), treeOf(wall(0.1)), 0.12, 500), 0); assert.equal(shareFar(wall(0), treeOf(wall(0.2)), 0.12, 500), 1);
  assert.deepEqual(spread(wall(0), 5), spread(wall(0), 5));
  const west = mesh(quad([-5, 0, 1], [-5, 0, 5], [0, 0, 5], [0, 0, 1])), east = mesh(quad([0, 0, 1], [0, 0, 5], [5, 0, 5], [5, 0, 1]));
  const none = mesh(), was = [[west], [east], [none], [none]]; assert.deepEqual(lostRims(was, was), []);
  const short = mesh(quad([0, 0, 1], [0, 0, 4], [5, 0, 5], [5, 0, 1]));
  assert.deepEqual(lostRims(was, [[west], [short], [none], [none]]), [[1, '0,0,1000']]);
});

test('a board that was pressed flat gets its two sides apart again, but not where both have one tone, and not at a line', () => {
  const P = [0, 0, 0, 4, 0, 0, 4, 0, 4, 0, 0, 4], red = [0.4, 0.1, 0.1], dark = [0.05, 0.03, 0.02];
  const board = under => ({ // the top up, the soffit down, cut along different diagonals
    P: Float32Array.from([...P, ...P]), A: Float32Array.from([red, red, red, red, under, under, under, under].flat()), T: new Float32Array(16),
    G: Uint16Array.from([0, 0, 0, 0, 1, 1, 1, 1]), I: Uint32Array.from([0, 2, 1, 0, 3, 2, 4, 5, 7, 5, 6, 7]) });
  const y = m => [0, 6].map(from => [...m.I.subarray(from, from + 6)].map(v => +m.P[v * 3 + 1].toFixed(3))), none = new Uint8Array(8);
  assert.deepEqual(y(parted(board(dark), 0.02, none)), [Array(6).fill(0), Array(6).fill(-0.02)], 'the soffit goes down, the roof stays');
  assert.deepEqual(y(parted(board(red), 0.02, none)), [Array(6).fill(0), Array(6).fill(0)]);
  const held = none.slice(); held[4] = 1; const [, under] = y(parted(board(dark), 0.02, held));
  assert.equal(under.filter(v => v === 0).length, 1, 'the locked corner of the soffit stays');
  const beside = board(dark); for (let v = 4; v < 8; v++) beside.P[v * 3] -= 4;
  assert.equal(parted(beside, 0.02, none), beside, 'a soffit that only touches the edge of the top is not under it');
});
