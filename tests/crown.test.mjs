import test from 'node:test';
import assert from 'node:assert/strict';
import { LEAVES, SPAN, REACH, FEW, GROWN, thin, opening, leavesOf, cards } from '../viewer/crown-math.js';
import { GREEN, JULY, leafColour, sheds, trunkTone } from '../viewer/treecards-math.js';
import { cellsOf, CELLS, LINES } from '../viewer/leaf-math.js';
import { HABIT, EVERGREENS, AGES, grow, mesh, whole, wideOf } from '../viewer/tree-grow-math.js';

const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, `${m ?? ''} ${a} is not ${b}`), KINDS = [...Object.keys(HABIT), ...Object.keys(EVERGREENS)];
const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], TREES = Object.fromEntries(KINDS.map(k => [k, Object.fromEntries(Object.keys(AGES).map(age => { const tree = whole(grow(k, undefined, age)), s = whole(leavesOf(tree)); return [age, { tree, s }]; }))]));
const each = f => { for (const k of KINDS) for (const age of Object.keys(AGES)) f(TREES[k][age], `${age} ${k}`, k, age); };

test('every habit has leaves with a picture and a green', () => {
  assert.deepEqual(Object.keys(LEAVES).sort(), [...KINDS].sort()); assert.deepEqual(Object.keys(GREEN).sort(), [...KINDS].sort());
  for (const k of KINDS) assert.ok(cellsOf(LEAVES[k].kind).length > 0, k);
});
test('the greens: more yellow for planes, locusts and tulip trees than for oaks and maples, darkest for pines and spruces; no two trees alike', () => {
  for (const [dark, light] of [['WhitePine', 'PinOak'], ['NorwaySpruce', 'WhitePine']]) assert.ok(lum(GREEN[dark]) < 0.97 * lum(GREEN[light]), `${dark} ${light}`);
  for (const y of ['LondonPlane', 'HoneyLocust', 'TulipPoplar']) for (const g of ['PinOak', 'RedMaple', 'SugarMaple']) assert.ok(GREEN[y][0] / GREEN[y][1] > 1.02 * GREEN[g][0] / GREEN[g][1], `${y} ${g}`);
  for (const k of KINDS) { const c = leafColour(k, 0.5, 0.5); c.forEach((v, i) => near(v, GREEN[k][i], 1e-9, k)); assert.ok(lum(leafColour(k, 1, 0.5)) > 1.2 * lum(leafColour(k, 0, 0.5))); const [y, b] = [leafColour(k, 0.5, 1), leafColour(k, 0.5, 0)]; assert.ok(y[0] / y[2] > b[0] / b[2]); near(y[1], b[1], 1e-9); }
});
test('open: all the light where there are no leaves, half of it, from outside, on the face of a dense wall, next to none within', () => {
  const none = whole(opening({ x: [], y: [], z: [], n: 0 }, 0.001)); { const o = none(0, 0.5, 0); near(o[3], 1, 1e-6); near(Math.hypot(o[0], o[1], o[2]), 0, 1e-6); }
  const x = [], y = [], z = []; for (let i = 0; i < 22; i++) for (let j = 0; j < 40; j++) for (let k = 0; k < 40; k++) { x.push(-0.6 + i / 38); y.push(j / 40); z.push(-0.5 + k / 40); } // it fills the half x < 0
  const wall = whole(opening({ x, y, z, n: x.length }, 0.0025)), face = wall(0.01, 0.5, 0), deep = wall(-0.3, 0.5, 0), off = wall(0.3, 0.5, 0);
  near(face[3], 0.5, 0.12, 'half of the ways lead out'); assert.ok(face[0] > 0.4 && Math.abs(face[1]) < 0.1 && Math.abs(face[2]) < 0.1, `it is open to one side: ${face}`); assert.ok(deep[3] < 0.02); assert.ok(off[3] > face[3]);
});
test('a crown: the same every time, on its own twigs, open outside, dark in the hollows of a closed one', () => {
  const again = whole(leavesOf(whole(grow('RedMaple')))), s0 = TREES.RedMaple.grown.s; for (const k of ['x', 'y', 'z', 'd', 'up', 'size', 'low', 'rank', 'tint', 'late', 'flip']) assert.deepEqual(again[k], s0[k], k);
  each(({ tree, s }, m) => {
    assert.ok(s.n > 600 && s.n < 7000, `${m}: ${s.n} sprays`); const on = new Set(), by = new Set(), cell = (v, d = 0) => Math.floor(v / 0.035) + d; for (const a of tree.axes) if (a.lv >= 3 || a === tree.trunk || (a.lv === 1 && a.at === 1)) for (let i = 0; i < a.x.length; i++) { on.add(`${Math.fround(a.x[i])} ${Math.fround(a.y[i])} ${Math.fround(a.z[i])}`); for (let c = 0; c < 27; c++) by.add(`${cell(a.x[i], c % 3 - 1)} ${cell(a.y[i], Math.floor(c / 3) % 3 - 1)} ${cell(a.z[i], Math.floor(c / 9) - 1)}`); }
    let out = 0, wide = 0, deep = 0; const o = [0, 0, 0, 0], sees = [];
    for (let i = 0; i < s.n; i++) {
      assert.ok(s.L.tuft ? by.has(`${cell(s.x[i])} ${cell(s.y[i])} ${cell(s.z[i])}`) : on.has(`${s.x[i]} ${s.y[i]} ${s.z[i]}`), `${m}: spray ${i} hangs in the air`); /* in a tuft it stands a little beside its twig */ near(Math.hypot(...s.d.subarray(i * 3, i * 3 + 3)), 1, 1e-5); near(Math.hypot(...s.up.subarray(i * 3, i * 3 + 3)), 1, 1e-5); near(s.d[i * 3] * s.up[i * 3] + s.d[i * 3 + 1] * s.up[i * 3 + 1] + s.d[i * 3 + 2] * s.up[i * 3 + 2], 0, 1e-5);
      s.open(s.x[i], s.y[i], s.z[i], o); assert.ok(o[3] >= 0 && o[3] <= 1); sees.push(o[3]); if (Math.hypot(s.x[i], s.z[i]) > 0.12) { wide++; if (o[0] * s.x[i] + o[2] * s.z[i] + 0.02 > 0) out++; } if (o[1] < -0.35) deep++;
    }
    assert.ok(out / wide > 0.85, `${m}: ${out} of ${wide} sprays are open outward`); assert.ok(deep / s.n < 0.05, m);
    sees.sort((a, b) => a - b); const [dark, mid, light] = [0.1, 0.5, 0.9].map(q => sees[Math.floor(q * s.n)]), says = `${m}: sprays see ${dark.toFixed(2)}, ${mid.toFixed(2)}, ${light.toFixed(2)} of the light`;
    if (s.L.shade < 0.2) assert.ok(light > 2 * dark && mid < 0.35, says); else assert.ok(light > 1.4 * dark && mid > 0.28, `${says}, and it is an open tree: the light goes through`);
    assert.ok(light < 0.7, says);
  });
});
test('a crown in leaf is as wide as the tree of the tile it stands for, and as high', () => {
  for (const k of Object.keys(HABIT)) for (const age of Object.keys(AGES)) {
    const g = whole(cards(TREES[k][age].s)), lo = [9, 9, 9], hi = [-9, -9, -9]; for (let i = 0; i < g.position.length; i += 4) for (const q of [0, 1, 2]) { const v = g.position[i + q] / 32767 * SPAN + g.spray[i + q] / 127 * REACH; lo[q] = Math.min(lo[q], v); hi[q] = Math.max(hi[q], v); }
    const w = (hi[0] - lo[0] + hi[2] - lo[2]) / 2; near(wideOf(k, w * 10, w * 10, 10), 1, age === 'young' ? 0.14 : 0.08, `${age} ${k}`); near(hi[1], 1.01, 0.05, `${age} ${k}: its top`);
  }
});
test('tufts: the crown keeps its outline and has no more sprays than without them; the tufts outside and high up turn first, and as many sprays before a day as that day says', () => {
  each(({ tree, s }, m) => {
    if (!s.L.tuft) { assert.ok(s.late.every(v => v === 0), m); return; } if (!sheds(tree.name)) return; // needles turn on no day
    const plain = whole(leavesOf(tree, { ...s.L, tuft: 0 })), reach = t => { const r = Array.from({ length: t.n }, (_, i) => Math.hypot(t.x[i], t.z[i])).sort((a, b) => a - b); return [r[Math.floor(0.95 * t.n)], r.at(-1), Math.max(...t.y.subarray(0, t.n))]; }, was = reach(plain);
    assert.ok(s.n <= plain.n && s.n > 0.7 * plain.n, `${m}: ${s.n} of ${plain.n}`); reach(s).forEach((v, k) => near(v / was[k], 1, 0.05, `${m}: how far it goes`));
    const late = [...s.late.subarray(0, s.n)]; for (const q of [0.25, 0.5, 0.75]) near(late.filter(v => v < q).length / s.n, q, 0.17, `${m}: before ${q}`);
    const wide = was[0], mean = f => { let a = 0, n = 0; for (let i = 0; i < s.n; i++) if (f(Math.hypot(s.x[i], s.z[i]) / wide, s.y[i])) { a += late[i]; n++; } return a / n; }, [first, last] = [mean((r, y) => r > 0.6 && y > 0.65), mean((r, y) => r < 0.5 && y < 0.5)]; assert.ok(first < last - 0.2, `${m}: outside and high ${first.toFixed(2)}, inside and low ${last.toFixed(2)}`);
  });
});
test('a leaf has nearly one size on a small tree and a tall one', () => {
  for (const k of Object.keys(HABIT)) { const [a, b, c] = [['young', 7], ['grown', 14], ['old', 25]].map(([age, h]) => { const { s } = TREES[k][age]; return h * s.size.subarray(0, s.n).reduce((t, v) => t + v, 0) / s.n; }); assert.ok(a > 0.45 && c < 1.35, `${k}: sprays of ${a.toFixed(2)}, ${b.toFixed(2)} and ${c.toFixed(2)} m`); assert.ok(c / a < 2.3, k); }
});
test('the cards: two triangles and four points to a spray, about its middle; the ones that a tree some way off keeps come first', () => {
  each(({ s }, m, k, age) => {
    const g = whole(cards(s)), n = g.position.length / 4; assert.equal(n, s.n * 4, m); assert.equal(g.index.length, s.n * 6); assert.ok(n < 65536 && Math.max(...g.index) === n - 1); for (const a of ['spray', 'normal', 'leaf']) assert.equal(g[a].length, n * 4, a);
    const all = Array.from({ length: s.n }, (_, i) => i), order = [...all.filter(i => s.rank[i] < FEW), ...all.filter(i => s.rank[i] >= FEW)], cells = cellsOf(LEAVES[k].kind), { through } = LEAVES[k];
    assert.equal(g.few, 6 * all.filter(i => s.rank[i] < FEW).length, m); near(g.few / g.index.length, FEW, 0.02, m);
    for (let i = 0; i < n; i += 7) {
      const [u, v, rank, t] = g.leaf.subarray(i * 4, i * 4 + 4), [x, y, z] = g.spray.subarray(i * 4, i * 4 + 3), j = order[i >> 2]; near(rank / 255, s.rank[j], 0.003);
      assert.equal(t % 128, Math.round(through * 96) % 128); assert.equal(t > 127, cells.length > 1 && age !== 'old', `${m}: there is a finer picture for the large cards`);
      assert.ok(cells.some(([cx, cy]) => u >= cx * 256 / CELLS && u <= (cx + 1) * 256 / CELLS && v >= Math.floor(cy * 256 / LINES) && v <= Math.ceil((cy + 1) * 256 / LINES)), `${m}: a corner in its own picture`); assert.ok(Math.hypot(x, y, z) / 127 * REACH < 0.7 * s.size[j], m);
      for (const [q, a] of ['x', 'y', 'z'].entries()) near(g.position[i * 4 + q] / 32767 * SPAN, s[a][j] + s.d[j * 3 + q] * s.size[j] / 2, 1e-4, `${m}: the middle of the card`);
    }
  });
});
test('from near to far most sprays close and the rest grow: together they cover the same all the way, without a step', () => {
  const near0 = thin(0), far = thin(1), area = ({ stay, go }) => FEW * stay ** 2 + (1 - FEW) * go ** 2; assert.deepEqual(near0, { stay: 1, go: 1 }); near(far.stay, GROWN, 1e-9); near(far.go, 0, 1e-6);
  for (let k = 0; k <= 1; k += 0.05) { const t = thin(k); near(area(t), 1 + k * (FEW * GROWN ** 2 - 1), 1e-9, `at ${k.toFixed(2)}`); assert.ok(t.stay >= near0.stay && t.stay <= far.stay && t.go <= 1); }
  assert.ok(area(far) > 0.9 && area(far) < 1);
});
test('the sprays that stay stand all over the crown and in the same light as all of them', () => {
  const mean = (g, k, n) => { let sum = 0; for (let i = 0; i < n; i++) sum += g.normal[i * 4 + k]; return sum / n / 127; };
  each(({ s }, m) => { const g = whole(cards(s)), few = g.few / 6 * 4, all = g.normal.length / 4; near(mean(g, 3, few) / mean(g, 3, all), 1, 0.05, `${m} open`); for (const k of [0, 1, 2]) near(mean(g, k, few), mean(g, k, all), 0.03, `${m} way ${k}`); });
});
test('the leaves fall from the whole crown at once, not from one side', () => {
  each(({ s }, m) => { let n = 0, x = 0, y = 0, z = 0, X = 0, Y = 0, Z = 0; for (let i = 0; i < s.n; i++) { X += s.x[i]; Y += s.y[i]; Z += s.z[i]; if (s.rank[i] < 0.5) { n++; x += s.x[i]; y += s.y[i]; z += s.z[i]; } } near(n / s.n, 0.5, 0.01, m); near(x / n, X / s.n, 0.012, m); near(y / n, Y / s.n, 0.012, m); near(z / n, Z / s.n, 0.012, m); });
});
test('the wood is dark where the leaves let little light in', () => {
  for (const k of ['RedMaple', 'WhitePine', 'OldCedar']) for (const mid of [false, true]) {
    const { tree, s } = TREES[k].grown, g = whole(mesh(tree, { mid, open: s.open, leafy: true })), bare = whole(mesh(tree, { mid, leafy: true })), o = [0, 0, 0, 0]; assert.deepEqual(g.index, bare.index);
    for (let i = 0; i < g.position.length / 4; i += 5) { assert.equal(bare.normal[i * 4 + 3], 127); s.open(...[...g.position.subarray(i * 4, i * 4 + 3)].map(v => v / 32767), o); near(g.normal[i * 4 + 3] / 127, o[3], 0.006, k); }
  }
});
test('a trunk on a card has the colour of its bark and is as light as the wood that the bake measured', () => {
  const bark = [0.45, 0.43, 0.42], wood = [0.13, 0.096, 0.073], c = trunkTone(bark, wood), e = trunkTone(bark, wood, false);
  near(lum(c), lum(wood), 1e-9); near(lum(e), lum(wood), 1e-9); near(c[0] / c[2], bark[0] * JULY[0] / bark[2] / JULY[2], 1e-9); near(e[0] / e[2], bark[0] / bark[2], 1e-9, 'an evergreen keeps the tones of its bark all year');
});
