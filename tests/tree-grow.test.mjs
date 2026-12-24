import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { HABIT, EVERGREENS, AGES, PLACES, ageOf, habitOf, formOf, grow, mesh, whole, joined, forkOf, crownsOf, feetOf, parted, treeOf, treesOf, wideOf, clearOf } from '../viewer/tree-grow-math.js';
import { sheds } from '../viewer/treecards-math.js';

const inLeaf = n => HABIT[n].box + 0.055; // a form's crown with its leaves on (tests/crown.test.mjs measures it)
const NAMES = Object.keys(HABIT), GREENS = Object.keys(EVERGREENS), ALL = [...NAMES, ...GREENS], near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, `${m ?? ''} ${a} is not ${b}`);
const TREES = Object.fromEntries(ALL.map(n => [n, whole(grow(n))])), OTHERS = ALL.flatMap(n => ['young', 'old'].map(age => whole(grow(n, undefined, age)))), MESHES = Object.fromEntries(ALL.map(n => [n, { near: whole(mesh(TREES[n])), mid: whole(mesh(TREES[n], { mid: true })) }]));

test('every tree of the card atlas has a habit, the ones that shed among those that stand bare', () => {
  const { rows } = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url)));
  for (const { name } of rows) assert.ok((sheds(name) ? HABIT : EVERGREENS)[name], name);
  for (const n of GREENS) assert.ok(!sheds(n) && !HABIT[n], n);
});
test('a tree grows the same every time, and another seed grows another', () => {
  const again = whole(mesh(whole(grow('PinOak')))), other = whole(mesh(whole(grow('PinOak', 99))));
  for (const k of ['position', 'normal', 'limb', 'color', 'index']) assert.deepEqual(again[k], MESHES.PinOak.near[k], k);
  assert.notDeepEqual(other.position, again.position);
});
test('a tree fills the place it is given: its foot, its height, its width, its outline', () => {
  for (const { name, age, axes, trunk, S } of [...Object.values(TREES), ...OTHERS]) {
    const n = `${age} ${name}`, lo = [9, 9, 9], hi = [-9, -9, -9]; let past = 0, all = 0;
    for (const a of axes) for (let i = 0; i < a.x.length; i++) {
      [a.x[i], a.y[i], a.z[i]].forEach((v, k) => { lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); });
      const half = Math.max(...[-1, 0, 1].map(k => S.outline[Math.max(0, Math.min(19, Math.floor(a.y[i] * 20) + k))])); all++; if (a.lv && Math.hypot(a.x[i], a.z[i]) > half * (1.12 + 1.86 * (S.lobes ?? 0.07)) + 0.03) past++;
    }
    near(lo[1], 0, 1e-9, n); near(hi[1], 1, 1e-9, n); near((hi[0] - lo[0] + hi[2] - lo[2]) / 2, S.box, 1e-6, n);
    near(trunk.x[0], S.foot[0], 0.004, n); near(trunk.z[0], S.foot[1], 0.004, n);
    assert.ok(past / all < 0.03, `${n}: ${past} of ${all} points stand out of the crown`);
  }
});
test('its limbs carry it: every branch starts on what bears it, no thicker, and thins toward its tip', () => {
  for (const { name: n, axes } of [...Object.values(TREES), ...OTHERS]) for (const a of axes) {
    for (let i = 1; i < a.r.length; i++) assert.ok(a.r[i] <= a.r[i - 1] + 1e-9, `${n} order ${a.lv}`);
    if (!a.parent) continue;
    const p = a.parent, u = a.at * (p.x.length - 1), i = Math.min(p.x.length - 2, Math.floor(u)), k = u - i, on = q => q[i] + (q[i + 1] - q[i]) * k;
    near(a.x[0], on(p.x), 1e-9, n); near(a.y[0], on(p.y), 1e-9, n); near(a.z[0], on(p.z), 1e-9, n); assert.ok(a.r[0] <= on(p.r) + 1e-9);
    for (let j = 1; j < a.low.length; j++) assert.ok(a.low[j] <= a.low[j - 1], 'what is cut low down takes all beyond it');
    if (a.lv > 1) assert.ok(a.low[0] <= Math.max(p.low[i], p.low[i + 1]) + 1e-9, n);
  }
});
test('the triangles: about 10 000 near and a quarter in the middle, whole, each point with its way, its normal and its colour', () => {
  for (const n of ALL) for (const [which, g] of Object.entries(MESHES[n])) {
    const count = g.position.length / 4, tris = g.index.length / 3; assert.ok(which === 'near' ? tris > 5000 && tris < 12000 : tris > 1400 && tris < 3500, `${n} ${which}: ${tris}`);
    assert.ok(count < 65536 && Math.max(...g.index) === count - 1); assert.ok(g.position.every(v => Math.abs(v) < 32767 || v === 32767), 'inside -1 to 1'); assert.ok(g.position.reduce((m, v) => Math.max(m, v)) > 0.98 * 32767, 'its top');
    for (let i = 0; i < count; i++) {
      const [x, y, z, w] = g.limb.subarray(i * 4, i * 4 + 4), nn = g.normal.subarray(i * 4, i * 4 + 3);
      if (w) { near(Math.hypot(x, y, z) / 32767, 1, 1e-3, 'the way of a ribbon'); assert.ok(nn[0] >= 0 && nn[0] <= 0.9 * 127 + 1 && !nn[1] && !nn[2], 'a rank'); } else near(Math.hypot(...nn) / 127, 1, 0.02, 'the normal of a tube');
      for (let k = 0; k < 3; k++) { const c = g.color[i * 4 + k] / 255, { bark, twigs } = TREES[n].S; assert.ok(c >= Math.min(bark[k], twigs[k]) - 0.01 && c <= Math.max(bark[k], twigs[k]) + 0.01); }
    }
  }
});
/** What a version shows, seen from the side: the half widths of its ribbons along their way, a tube's surface over pi without what lies inside a thicker limb. */
function shown({ position: P, limb: L, index: I }, { axes, S }) {
  const thick = axes.filter(a => a.r[0] > 0.3 * S.r), inside = q => thick.some(a => a.r.some((r, i) => { // a corner of a tube stands a little outside its own round, so this is another's
    if (!i) return false; const o = [a.x[i - 1], a.y[i - 1], a.z[i - 1]], v = [a.x[i] - o[0], a.y[i] - o[1], a.z[i] - o[2]], k = Math.max(0, Math.min(1, v.reduce((s, c, j) => s + c * (q[j] - o[j]), 0) / v.reduce((s, c) => s + c * c, 0)));
    return Math.hypot(...v.map((c, j) => q[j] - o[j] - c * k)) < 0.995 * (a.r[i - 1] + (r - a.r[i - 1]) * k); }));
  const p = i => [...P.subarray(i * 4, i * 4 + 3)].map(v => v / 32767), w = i => L[i * 4 + 3] / 32767, sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; let area = 0;
  for (let t = 0; t < I.length; t += 3) {
    let [a, b, c] = I.subarray(t, t + 3); const u = sub(p(b), p(a)), v = sub(p(c), p(a));
    if (!w(a)) { if (![a, b, c].every(i => inside(p(i)))) area += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2 / Math.PI; continue; }
    if (Math.hypot(...u)) [a, b, c] = Math.hypot(...v) ? [b, c, a] : [a, c, b]; // a and b the two edges of one node, c on the next
    area += Math.abs(w(a) - w(b)) * Math.hypot(...sub(p(c), p(a))) / 2;
  }
  return area;
}
test('the middle version shows as much wood as the near one, so that a tree keeps its shade when they swap', () => {
  for (const n of ALL) near(shown(MESHES[n].mid, TREES[n]) / shown(MESHES[n].near, TREES[n]), 1, 0.05, n);
});
test('no twig hangs loose: what the middle version keeps grows on wood that it keeps as well', () => {
  for (const { name, age, axes, ...rest } of [...Object.values(TREES), ...OTHERS]) {
    const { position: P } = whole(mesh({ name, age, axes, ...rest }, { mid: true })), at = new Set(); for (let i = 0; i < P.length; i += 4) at.add(P.subarray(i, i + 3).join());
    const drawn = a => at.has([a.x, a.y, a.z].map(q => Math.round(Math.max(-1, Math.min(1, q.at(-1))) * 32767)).join()), twigs = axes.filter(a => a.lv > 4 && drawn(a));
    assert.ok(twigs.length > 100, `${age} ${name}: ${twigs.length} twigs`); assert.equal(twigs.filter(a => !drawn(a.parent)).length, 0, `${age} ${name}: loose twigs`);
  }
});
test('the wood of a tree in leaf: the same limbs, no last twigs, half the triangles', () => {
  for (const n of ALL) for (const mid of [false, true]) {
    const bare = MESHES[n][mid ? 'mid' : 'near'], leafy = whole(mesh(TREES[n], { mid, leafy: true })), at = new Set(); assert.ok(leafy.index.length < (mid ? 0.6 : 0.58) * bare.index.length, `${n}: ${leafy.index.length / 3} of ${bare.index.length / 3}`);
    for (let i = 0; i < bare.position.length; i += 4) at.add(bare.position.subarray(i, i + 3).join()); let own = 0; for (let i = 0; i < leafy.position.length; i += 4) if (!at.has(leafy.position.subarray(i, i + 3).join())) own++;
    assert.equal(own, 0, `${n}: it stands where the bare tree stands`); assert.equal(Math.max(...leafy.index), leafy.position.length / 4 - 1);
  }
});
test('a limb that was cut leaves nothing: the points of a tube close up on its axis', () => {
  const { position: P, normal: N, limb: L, color: C, index: I } = MESHES.PinOak.near; let rings = 0;
  for (let t = 0; t < I.length; t += 3) {
    const [a, b] = [I[t], I[t + 1]]; if (L[a * 4 + 3] || L[b * 4 + 3] || b !== a + 1 || C[a * 4 + 3] === 255) continue; // two neighbours on one ring; the trunk and its stems are never cut
    const on = i => { const l = Math.hypot(...N.subarray(i * 4, i * 4 + 3)); return [0, 1, 2].map(k => P[i * 4 + k] / 32767 - N[i * 4 + k] / l * L[i * 4] / 32767); }; // as growntrees.js limbAt does
    rings++; assert.ok(Math.hypot(...on(a).map((v, k) => v - on(b)[k])) < 0.03 * L[a * 4] / 32767 + 1e-4);
  }
  assert.ok(rings > 90, `${rings}`);
});
/** The corners of a mesh's thick tubes that stand on an open end (above the ground; a ribbon that goes on there closes it), and the tubes' triangles. */
function ends({ position: P, normal: N, limb: L, index: I }, R) {
  const tris = [], edges = new Map(), at = i => [0, 1, 2].map(k => P[i * 4 + k] / 32767), axis = i => at(i).map((v, k) => v - N[i * 4 + k] / 127 * L[i * 4] / 32767), on = [];
  for (let i = 0; i < I.length; i += 3) {
    const t = [I[i], I[i + 1], I[i + 2]]; if (t.some(k => L[k * 4 + 3] !== 0)) continue; // a ribbon
    tris.push(t.map(at)); for (let k = 0; k < 3; k++) { const e = [t[k], t[(k + 1) % 3]].sort((p, q) => p - q).join(); edges.set(e, (edges.get(e) ?? 0) + 1); }
  }
  for (let i = 0; i < L.length; i += 4) if (Math.abs(L[i + 3]) / 32767 > 0.15 * R) on.push(at(i / 4)); // where thick ribbons have their points
  const open = new Set([...edges].filter(([, n]) => n === 1).flatMap(([e]) => e.split(',').map(Number)));
  return { tris, open: [...open].filter(i => L[i * 4] / 32767 > 0.3 * R && P[i * 4 + 1] > 400 && !on.some(q => Math.hypot(...minus(q, axis(i))) < 0.1 * R)).map(at) };
}
const minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
/** Whether an eye sees a point: no triangle that shows it its face stands between them. */
function seen(eye, p, tris) {
  const d = minus(p, eye);
  return !tris.some(([a, b, c]) => {
    const e = minus(b, a), f = minus(c, a), n = cross(e, f), det = -dot(d, n); if (det < 1e-12) return false; // it shows its back: not drawn
    const o = minus(eye, a), t = dot(o, n) / det; if (t < 0 || t > 0.9999) return false;
    const q = cross(o, d), v = dot(f, q) / det, w = -dot(e, q) / det; return v >= -1e-3 && w >= -1e-3 && v + w <= 1.001;
  });
}
test('no thick limb shows an open end near by, from the ground or from the air: it begins inside what bears it, and a trunk ends inside the stem that goes on', () => {
  for (const t of [...Object.values(TREES), ...OTHERS]) {
    const { tris, open } = ends(whole(mesh(t, { leafy: true })), t.S.r); let shows = 0;
    for (let i = 0; i < 24; i++) { const a = i * 2.4, eye = [0.45 * Math.cos(a), [0.1, 0.35, 0.8][i % 3], 0.45 * Math.sin(a)]; for (const p of open) if (seen(eye, p, tris)) shows++; }
    assert.equal(shows, 0, `${t.name}, ${t.age}: ${shows} of ${open.length * 24} looks at the corners of its open ends see one`);
  }
});
test('a heavy limb leaves the trunk in a bend, as wood grows, and a lighter one from a collar', () => {
  let heavy = 0, light = 0; for (const t of [...Object.values(TREES), ...OTHERS]) for (const a of t.axes) {
    if (a.lv !== 1 && a.lv !== 2) continue; const j = joined(a, t.S, 0.2 * t.S.r), { w, d } = forkOf(a), way = i => { const v = [j.x[i + 1] - j.x[i], j.y[i + 1] - j.y[i], j.z[i + 1] - j.z[i]]; return v.map(k => k / Math.hypot(...v)); };
    assert.ok(j.x.length === j.r.length && j.x.length === j.low.length && j.r.every(Number.isFinite)); near(j.x.at(-1), a.x.at(-1), 1e-12); 
    if (a.r[0] <= 0.3 * t.S.r) { light++; assert.ok(j.x.length === a.x.length && j.r[0] >= a.r[0] && j.r[0] < 0.98 * w); continue; }
    heavy++; assert.ok(j.r[0] < 0.91 * w && Math.hypot(j.x[0] - a.x[0], j.y[0] - a.y[0], j.z[0] - a.z[0]) > Math.min(2 * w, 0.8 * a.y[0]), `${t.name}: it starts inside what bears it, below the fork`); const turns = [0, 1, 2, 3].map(i => Math.acos(Math.min(1, dot(i ? way(i - 1) : d, way(i)))) * 180 / Math.PI), all = Math.acos(Math.min(1, dot(d, way(4)))) * 180 / Math.PI;
    assert.ok(Math.max(...turns) < Math.max(8, 0.6 * all), `${t.name}: it turns by ${turns.map(Math.round)} of ${Math.round(all)} degrees`);
  }
  assert.ok(heavy > 60 && light > 1000, `${heavy} ${light}`);
});
test('no twig hangs loose: a branch that bears more at its tip ends as wide as it is there', () => {
  const { axes } = TREES.RedMaple, { position: P, limb: L } = MESHES.RedMaple.near, ends = new Set();
  for (let i = 0; i < P.length / 4; i++) if (Math.abs(L[i * 4 + 3]) > 1) ends.add(P.subarray(i * 4, i * 4 + 3).join()); // a ribbon's point that is no tip
  let forks = 0; for (const a of axes) if (a.lv >= 3 && a.kids.some(k => k.at === 1)) { forks++; const e = a.x.length - 1; assert.ok(ends.has([a.x[e], a.y[e], a.z[e]].map(v => Math.round(v * 32767)).join())); }
  assert.ok(forks > 300);
});
test('the habit shows: a pin oak runs level, a tulip poplar and a maple steep', () => {
  for (const n of NAMES) assert.ok(TREES[n].level > 0.4 && TREES[n].level < 0.85, n);
  assert.ok(TREES.PinOak.level > TREES.RedMaple.level + 0.15 && TREES.PinOak.level > TREES.TulipPoplar.level + 0.15);
});
test('the habit of the evergreens: a pine has storeys, a spruce hangs its twigs, the old cedars are bare low down', () => {
  const up = (n, lv) => { const d = TREES[n].axes.filter(a => a.lv === lv).map(a => (a.y.at(-1) - a.y[0]) / Math.hypot(a.x.at(-1) - a.x[0], a.y.at(-1) - a.y[0], a.z.at(-1) - a.z[0])); return d.reduce((s, v) => s + v, 0) / d.length; };
  const at = TREES.WhitePine.axes.filter(a => a.lv === 1 && a.at < 1).map(a => a.y[0]).sort((a, b) => a - b), gaps = at.slice(1).map((y, i) => y - at[i]).filter(g => g > 0.03); assert.ok(gaps.length >= 6 && gaps.length <= 11, `${gaps.length + 1} whorls`);
  assert.ok(up('NorwaySpruce', 5) < -0.55 && up('WhitePine', 5) > -0.05, `${up('NorwaySpruce', 5)} ${up('WhitePine', 5)}`);
  const low = (n, y) => { let wood = 0, all = 0; for (const a of TREES[n].axes) if (a.lv === 5) { all++; if (a.y[0] < y) wood++; } return wood / all; }; assert.ok(low('OldCedar', 0.2) < 0.03 && low('NorwaySpruce', 0.2) > 0.12, 'the spruce is green to the ground');
  assert.equal(TREES.OldCedar.axes.filter(a => a.lv === 1 && a.y[0] < 0.15 && a.y.at(-1) > 0.5).length, 3, 'three stems');
});
test('a young tree has fewer shoots, each longer against its height (a young spruce\'s twigs do not hang like cords yet); an old oak forks low into heavy limbs', () => {
  for (const n of ALL) { const [young, old] = ['young', 'old'].map(age => OTHERS.find(t => t.name === n && t.age === age)), last = t => t.axes.filter(a => a.lv === 5), len = t => last(t).reduce((s, a) => s + a.len, 0) / last(t).length; assert.ok(last(young).length < 0.65 * last(TREES[n]).length && (n === 'NorwaySpruce' || len(young) > 1.15 * len(TREES[n])), n); assert.ok(last(old).length > 0.8 * last(TREES[n]).length, n); }
  const oak = OTHERS.find(t => t.name === 'PinOak' && t.age === 'old'); assert.ok(oak.trunk.len < 0.5 && TREES.PinOak.trunk.len > 0.85); assert.ok(oak.axes.some(a => a.lv === 1 && a.y.at(-1) > 0.7 && a.r[0] > 0.5 * oak.trunk.r[0]), 'a stem half as thick as the trunk');
});
test('formOf: a tree\'s age is its height, its form is its species, and at some places what the photographs show', () => {
  assert.deepEqual([3, 9.4, 9.5, 18.9, 19, 40].map(ageOf), ['young', 'young', 'grown', 'grown', 'old', 'old']);
  const cole = [[-104.5, -125.5, 17.5], [-132.5, -120.5, 21], [-110.1, -119.9, 17.5], [-126.9, -114.9, 18.8], [-108.5, -123.5, 17]].map(([x, y, h]) => formOf('WhitePine', h, x, y)); for (const f of cole) { assert.equal(f.name, 'OldCedar'); assert.ok(EVERGREENS.OldCedar.seeds[f.age].includes(f.seed)); }
  assert.ok(new Set(cole.map(f => f.seed)).size > 1, 'they are no clones'); assert.equal(formOf('WhitePine', 18, 40, 200).name, 'WhitePine'); assert.equal(formOf('RedMaple', 12, -110, -120).name, 'RedMaple', 'a maple stays one');
  const oak = formOf('PinOak', 18.7, -57.4, -50.4); assert.deepEqual([oak.name, oak.age, oak.wide > 1.2], ['PinOak', 'old', true], 'the wide old oak at Morehead Hall is just under the height of an old tree, and the tile has it as a column'); assert.equal(formOf('PinOak', 18.7, -68.8, -48).age, 'grown', 'the tree beside it is no copy of it');
  for (const n of ALL) for (const [age, h] of [['young', 7], ['grown', 12], ['old', 25]]) { // trees of one form share their meshes; a row of a common species is not one tree again and again
    const row = Array.from({ length: 40 }, (_, i) => formOf(n, h, 200 + i * 8, 90)), { seeds } = habitOf(n, age); assert.deepEqual([...new Set(row.map(f => f.key))].sort(), seeds.map(s => `${n}_${age}_${s}`).sort());
  }
  assert.deepEqual(formOf('RedMaple', 12, 5, 5), formOf('RedMaple', 12, 5.2, 4.9), 'a far version of the tile gives the same form');
  for (const { box: [x0, y0, x1, y1], name, age } of PLACES) { assert.ok(x0 < x1 && y0 < y1); assert.ok(habitOf(name), name); assert.ok(!age || age in AGES, age); }
});

// ---- where they stand ----
const v3 = (x, y, z) => [x, y, z];
/** The leaves of a crown that fills the box `lo` to `hi`, one about every metre. */
function leaves(lo, hi) {
  const P = [], n = lo.map((v, k) => Math.ceil(hi[k] - v)), at = (k, i) => lo[k] + (hi[k] - lo[k]) * i / n[k];
  for (let i = 0; i <= n[0]; i++) for (let j = 0; j <= n[1]; j++) for (let k = 0; k <= n[2]; k++) P.push(at(0, i), at(1, j), at(2, k));
  return P;
}
/** A branch of six sides from a to b, radius r at a and q at b, a ring at every metre as bark has them. */
function branch(G, a, b, r, q) {
  const d = b.map((v, i) => v - a[i]), l = Math.hypot(...d), n = Math.ceil(l), s = Math.abs(d[1]) > 0.9 * l ? v3(1, 0, 0) : v3(-d[2] / Math.hypot(d[0], d[2]), 0, d[0] / Math.hypot(d[0], d[2])), t = [d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0]].map(v => v / l), at = G.P.length / 3;
  for (let m = 0; m <= n; m++) for (let j = 0; j < 6; j++) { const w = r + (q - r) * m / n, c = Math.cos(j * Math.PI / 3) * w, k = Math.sin(j * Math.PI / 3) * w; G.P.push(...a.map((v, i) => v + d[i] * m / n + s[i] * c + t[i] * k)); }
  for (let m = 0; m < n; m++) for (let j = 0; j < 6; j++) { const o = at + m * 6, k = (j + 1) % 6; G.I.push(o + j, o + k, o + 6 + j, o + 6 + j, o + k, o + 6 + k); }
  return G;
}
/** A summer tree's wood at (x, z), its ground at y: a trunk, limbs that spread to all sides, one that hangs lower than the trunk's foot. */
function wood(G, x, y, z, h) {
  branch(G, [x, y, z], [x, y + 0.8 * h, z], 0.02 * h, 0.004 * h);
  for (const [i, k] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) branch(G, [x, y + 0.3 * h, z], [x + 0.35 * h * i, y + 0.5 * h, z + 0.35 * h * k], 0.01 * h, 0.002 * h);
  return branch(G, [x + 0.1 * h, y + 0.3 * h, z], [x + 0.2 * h, y - 0.05 * h, z], 0.02 * h, 0.004 * h);
}

test('crownsOf: joined trees are told apart, a leaf that blew away is none', () => {
  const c = crownsOf(new Float32Array([...leaves([0, 5, 0], [8, 15, 8]), ...leaves([20, 3, 0], [26, 12, 7]), 40, 6, 40]));
  assert.deepEqual(c.map(({ lo, hi }) => [lo, hi]), [[[0, 5, 0], [8, 15, 8]], [[20, 3, 0], [26, 12, 7]]]); assert.deepEqual(crownsOf([]), []);
});
test('feetOf: the trunks, not the limb that hangs lowest nor the one that spreads', () => {
  const G = { P: [], I: [] }; wood(G, 10, 100, -5, 12); wood(G, 40, 97, -5, 9); const f = whole(feetOf(G.P, G.I));
  assert.equal(f.length, 2); near(f[0][0], 40, 1e-6); near(f[0][1], 97, 1e-6); near(f[1][0], 10, 1e-6); near(f[1][1], 100, 1e-6); near(f[1][2], -5, 1e-6);
});
test('treeOf: on the trunk, as high and as wide as the summer tree, turned as it is; without a trunk under the middle', () => {
  const crown = { lo: [0, 103, 0], hi: [10, 114, 10] };
  for (const n of NAMES) {
    const foot = [5.6, 100, 5.2], t = treeOf(n, crown, foot), S = HABIT[n], c = Math.cos(t.yaw) * t.h * t.wide, s = Math.sin(t.yaw) * t.h * t.wide;
    near(t.h, 14, 1e-9); near(t.wide * inLeaf(n) * t.h, 10, 1e-9, 'its width'); near(t.base[1], 100, 1e-9);
    near(t.base[0] + S.foot[0] * c + S.foot[1] * s, 5.6, 1e-9, n); near(t.base[2] - S.foot[0] * s + S.foot[1] * c, 5.2, 1e-9, n); // as three.js turns it: the bare trunk on the summer trunk
    if (Math.hypot(...S.foot) > 0.015) assert.ok(Math.hypot(t.base[0] - 5, t.base[2] - 5) < Math.hypot(0.6, 0.2), 'turned, its crown lies nearer to the summer crown');
    const m = treeOf(n, crown, null, null, 1); assert.deepEqual([m.base[0], m.base[2], m.yaw], [5, 5, 1]); assert.ok(m.base[1] <= 103 && m.base[1] > 98, 'its crown starts where the species\' does');
  }
});
test('treeOf: where a far version keeps a tuft of the leaves the branches tell the width, and a trunk without leaves is a tree', () => {
  const box = { lo: [0, 100, 0], hi: [10, 112, 10] }, tuft = treeOf('AmericanBeech', { lo: [4, 111, 4], hi: [6, 113, 6] }, [5, 100, 5], box), none = treeOf('AmericanBeech', null, [5, 100, 5], box);
  near(tuft.wide * inLeaf('AmericanBeech') * 13, 12, 1e-9); assert.equal(tuft.clear, 0); assert.equal(tuft.leafless, false); near(none.wide * inLeaf('AmericanBeech') * 12, 12, 1e-9); assert.equal(none.leafless, true);
});
test('parted: a trunk far to one side has a neighbour; its own part lies evenly about it', () => {
  const c = { lo: [0, 5, 0], hi: [20, 20, 12] }; assert.deepEqual(parted(c, null), [c]); assert.deepEqual(parted(c, [11, 0, 5]), [c]);
  assert.deepEqual(parted(c, [15, 0, 6]), [{ lo: [10, 5, 0], hi: [20, 20, 12] }, { lo: [0, 5, 0], hi: [10, 20, 12] }]);
  assert.deepEqual(parted(c, [4, 0, 6]), [{ lo: [0, 5, 0], hi: [8, 20, 12] }, { lo: [8, 5, 0], hi: [20, 20, 12] }]);
});
test('treesOf: one bare tree for each crown and for each trunk that lost its leaves, each on its own foot', () => {
  const G = { P: [], I: [] }, L = []; wood(G, 5, 100, 5, 14); L.push(...leaves([0, 103, 0], [10, 114, 10])); wood(G, 40, 97, 5, 10); wood(G, 65, 99, 5, 14); L.push(...leaves([55, 102, 0], [71, 113, 10]));
  const T = whole(treesOf('RedMaple', L, G.P, G.I)), foot = t => { const S = HABIT.RedMaple, c = Math.cos(t.yaw) * t.h * t.wide, s = Math.sin(t.yaw) * t.h * t.wide; return [t.base[0] + S.foot[0] * c + S.foot[1] * s, t.base[1], t.base[2] - S.foot[0] * s + S.foot[1] * c]; };
  assert.deepEqual(T.map(t => t.leafless), [false, false, false, true]); // the wide crown is two trees
  assert.deepEqual(T.map(t => t.guessed), [false, false, true, false], 'the one without a trunk has its height from its neighbour: it goes down to its own ground');
  for (const [t, f] of [[T[0], [5, 100, 5]], [T[1], [65, 99, 5]], [T[3], [40, 97, 5]]]) foot(t).forEach((v, k) => near(v, f[k], 1e-6));
  near(T[2].base[0], 57, 1e-6); near(T[2].base[1], 99, 1e-6); assert.deepEqual(whole(treesOf('RedMaple', L, G.P, G.I)), T);
  assert.equal(whole(treesOf('RedMaple', L)).length, 2, 'leaves alone will do');
});
test('wideOf and clearOf: a narrow tree is drawn narrow, limbs that were taken off low down stay off', () => {
  const w = 10 * inLeaf('SugarMaple'); near(wideOf('SugarMaple', w, w, 10), 1, 1e-9); near(wideOf('SugarMaple', w / 2, w, 10), 0.75, 1e-9); near(wideOf('SugarMaple', 1, 1, 10), 0.4, 1e-9); near(wideOf('SugarMaple', 90, 90, 10), 2.5, 1e-9);
  assert.equal(clearOf('SugarMaple', 0.2), 0); near(clearOf('SugarMaple', 0.4), 0.38, 1e-9);
});
test('an evergreen keeps its own form: a tree of the tiles as wide as they all are changes nothing, and none loses its low boughs', () => {
  for (const [n, { tile, box }] of Object.entries(EVERGREENS)) { near(wideOf(n, 10 * tile, 10 * tile, 10), 1, 1e-9, n); near(wideOf(n, 11 * tile, 11 * tile, 10), 1.1, 1e-9, n); assert.equal(clearOf(n, 0.5), 0); assert.ok(box > 0.4 && box < 0.65, n); }
  near(wideOf('OldCedar', 6.1, 6.1, 17.5), 1, 0.01, 'the columns before Cole Hall stand for cedars of their own width');
});
