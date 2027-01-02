import test from 'node:test';
import assert from 'node:assert/strict';
import { TopIndex } from '../tools/web-export/pave.mjs';
import { cracks, openEdges, gapQuads, joined, lips, looks, meetsLook, reaches, risers, WIDE } from '../tools/web-export/gaps.mjs';

/** A flat rectangle as points and triangles, counter-clockwise seen from above. */
const slab = (x0, y0, x1, y1, z = 0) => ({ P: [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], ix: [0, 1, 2, 0, 2, 3] });
function run(slabs, blocked = () => false) {
  const top = new TopIndex(), edges = [];
  for (const s of slabs) {
    for (let t = 0; t < s.ix.length; t += 3) top.add(s.P[s.ix[t]], s.P[s.ix[t + 1]], s.P[s.ix[t + 2]]);
    edges.push(...openEdges(s.P, s.ix));
  }
  return gapQuads(edges, top, blocked);
}
const area = quads => quads.reduce((s, q) => s + Math.abs(q.reduce((a, p, i) => { const r = q[(i + 1) % 4]; return a + p[0] * r[1] - r[0] * p[1]; }, 0)) / 2, 0);

test('openEdges: the outline only, not the diagonal two triangles share', () => {
  const { P, ix } = slab(0, 0, 4, 2);
  assert.equal(openEdges(P, ix).length, 4);
  // the shared diagonal as four points of the same place (a tile splits a corner by its normal)
  const Q = [P[0], P[1], P[2], [...P[0]], [...P[2]], P[3]];
  assert.equal(openEdges(Q, [0, 1, 2, 3, 4, 5]).length, 4);
});

test('gapQuads: a narrow gap between two road surfaces is filled once, edge to edge', () => {
  const quads = run([slab(0, 0, 10, 5), slab(0, 5.3, 10, 10)]);
  const a = area(quads); // the quads run a little under both surfaces
  assert.ok(a > 10 * 0.3 && a < 10 * 0.45, `${a} m2`);
  const fill = new TopIndex();
  for (const [p, q, r, s] of quads) { fill.add(p, q, r); fill.add(p, r, s); }
  for (let x = 0.05; x < 10; x += 0.1) assert.ok(fill.top(x, 5.15) !== null, `open at ${x}`);
});

test('gapQuads: a hairline of a centimetre is a gap too', () => {
  assert.ok(area(run([slab(0, 0, 10, 5), slab(0, 5.012, 10, 10)])) > 0.9);
  assert.equal(run([slab(0, 0, 10, 5), slab(0, 5, 10, 10)]).length, 0);
});

test('gapQuads: faces up, and lies just under both surfaces it joins', () => {
  for (const [p, q, r] of run([slab(0, 0, 10, 5, 1), slab(0, 5.3, 10, 10, 1.1)])) {
    assert.ok((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 0);
    for (const c of [p, q, r]) assert.ok(c[2] < 1.1 && c[2] > 0.98, `${c[2]}`);
  }
});

test('gapQuads: leaves a verge wider than WIDE, a step, and a gap with a curb in it', () => {
  assert.equal(run([slab(0, 0, 10, 5), slab(0, 5 + WIDE + 0.05, 10, 10)]).length, 0);
  assert.equal(run([slab(0, 0, 10, 5), slab(0, 5.3, 10, 10, 0.4)]).length, 0);
  assert.equal(run([slab(0, 0, 10, 5), slab(0, 5.3, 10, 10)], (x, y) => y > 5.1 && y < 5.2).length, 0);
});

test('gapQuads: a speck is left as it is', () => {
  assert.equal(run([slab(0, 0, 10, 5), slab(4, 5.3, 4.2, 6)]).length, 0);
});

test('gapQuads: no speck stays open along a gap at any angle and length', () => {
  const turn = ([x, y, z]) => [x * Math.cos(0.37) - y * Math.sin(0.37) + 3.3, x * Math.sin(0.37) + y * Math.cos(0.37), z];
  const slabs = [slab(0, 0, 9.97, 5), slab(0, 5.3, 4.03, 10), slab(4.03, 5.3, 9.97, 10)].map(({ P, ix }) => ({ P: P.map(turn), ix }));
  const fill = new TopIndex();
  for (const [p, q, r, s] of run(slabs)) { fill.add(p, q, r); fill.add(p, r, s); }
  for (let x = 0.02; x < 9.95; x += 0.03) for (const y of [5.03, 5.15, 5.27]) assert.ok(fill.top(...turn([x, y, 0])) !== null, `open at ${x.toFixed(2)}, ${y}`);
});

test('gapQuads: the fill stays under both surfaces where their heights differ', () => {
  for (const wide of [0.012, 0.3]) {
    const quads = run([slab(0, 0, 10, 5, 100.1), slab(0, 5 + wide, 10, 10, 100)]), fill = new TopIndex();
    for (const q of quads) for (let i = 2; i < q.length; i++) fill.add(q[0], q[i - 1], q[i]);
    for (const y of [4.96, 4.99]) assert.ok((fill.top(3.03, y) ?? 0) < 100.1, `over the upper one at ${y}`);
    for (const d of [0.01, 0.04]) assert.ok((fill.top(3.03, 5 + wide + d) ?? 0) < 100, `${wide}: over the lower one at ${d}`);
  }
});

test('gapQuads: one layer wherever the gap lies on the grid', () => {
  for (const y of [5, 5.04, 5.07]) {
    const a = area(run([slab(0, 0, 10, y), slab(0, y + 0.3, 10, 12)]));
    assert.ok(a > 3.9 && a < 4.2, `${a.toFixed(2)} m2 at ${y}`); // 0.3 m and a lap of 5 cm at each side, 10 m long
  }
});

/** The fill of the ground's slits over `slabs`, with `wall(x, y)` true where something is built. */
function seams(slabs, wall = () => false) {
  const top = new TopIndex(0.05), edges = [];
  for (const s of slabs) {
    for (let t = 0; t < s.ix.length; t += 3) top.add(s.P[s.ix[t]], s.P[s.ix[t + 1]], s.P[s.ix[t + 2]]);
    edges.push(...openEdges(s.P, s.ix));
  }
  return gapQuads(edges, top, () => false, { meets: reaches((x, y) => top.all(x, y).map(([z]) => z), wall), least: 0.02, speck: 0.2 });
}
const open = (quads, x, y) => { const f = new TopIndex(0.05); for (const [p, q, r, s] of quads) { f.add(p, q, r); f.add(p, r, s); } return f.top(x, y) === null; };

test('reaches: ground runs on to a wall that stands a little off, and to nothing where no wall is', () => {
  const to = seams([slab(0, 0, 4, 2)], (x, y) => y > 2.3 && y < 2.6);
  for (let x = 0.1; x < 4; x += 0.2) assert.ok(!open(to, x, 2.15), `open at ${x}`);
  assert.ok(to.flat().every(p => p[2] < 0 && p[2] > -0.02), 'level, just under the ground it runs on from');
  assert.equal(seams([slab(0, 0, 4, 2)]).length, 0);
  assert.equal(seams([slab(0, 0, 4, 2)], (x, y) => y > 2 + WIDE + 0.1).length, 0);
});

test('reaches: a slope to ground up to a metre off in height, level under ground that is higher still', () => {
  const near = seams([slab(0, 0, 4, 2), slab(0, 2.3, 4, 5, 0.6)]);
  assert.ok(near.some(q => Math.max(...q.map(p => p[2])) > 0.5));
  const far = seams([slab(0, 0, 4, 2), slab(0, 2.3, 4, 5, 3)]);
  assert.ok(far.length && far.flat().every(p => p[2] < 0 || p[2] > 2.9), 'no face from one to the other');
});

test('reaches: a floor far below the ground does not count as the fill of a slit at its top', () => {
  const both = [slab(0, 0, 4, 2, -2), slab(0, 2.3, 4, 5)], wall = (x, y) => y > 1.9 && y < 2.15; // the last step of a stair, over the cellar's floor
  for (const slabs of [both, [...both].reverse()]) assert.ok(seams(slabs, wall).some(q => q.every(p => p[2] > -0.1)), 'the upper ground runs on to the step');
});

test('risers: ground that ends over something lower gets a face down to it, unless something upright stands there', () => {
  const { P, ix } = slab(0, 0, 4, 2), edges = openEdges(P, ix), low = (x, y) => (y > 2 ? -0.4 : null), faces = joined(risers(edges, low, () => false));
  assert.equal(faces.length, 1);
  const [a, c, d, b] = faces[0];
  assert.ok([a, b, c, d].every(p => p[1] === 2) && a[2] === 0 && b[2] === 0 && c[2] < -0.4 && d[2] < -0.4);
  const u = c.map((v, k) => v - a[k]), v = d.map((w, k) => w - a[k]);
  assert.ok(u[2] * v[0] - u[0] * v[2] > 0, 'it faces away from the ground, to the north');
  risers(edges, low, (p, q) => { assert.ok(p[1] > 2 && q[1] < 2 && p[2] === -0.2 && q[2] === -0.2); return true; });
  assert.equal(risers(edges, low, () => true).length, 0);
  const part = joined(risers(edges, (x, y) => (y > 2 ? (x > 1.33 ? 0 : -0.4) : null), () => false)); // from 1.33 on something level lies there
  assert.equal(part.length, 1);
  assert.ok(Math.abs(Math.max(...part[0].map(p => p[0])) - 1.33) < 0.011, 'the face ends where the other surface starts');
  assert.equal(risers(edges, (x, y) => (y > 2.05 ? -0.4 : undefined), () => false).length > 0, true, 'a wall that starts 5 cm off');
  assert.equal(risers(edges, (x, y) => (y > 2 ? -0.01 : null), () => false).length, 0);
});

test('joined: pieces in one plane become one, a bend stays', () => {
  const strip = (x, z = 0) => [[x, 0, z], [x, 1, z], [x + 1, 1, z], [x + 1, 0, z]];
  assert.deepEqual(joined([strip(0), strip(1), strip(2)]), [[[0, 0, 0], [0, 1, 0], [3, 1, 0], [3, 0, 0]]]);
  assert.equal(joined([strip(0), strip(2)]).length, 2);
  const up = [[1, 0, 0], [1, 1, 0], [2, 1, 0.1], [2, 0, 0.1]];
  assert.equal(joined([strip(0), up]).length, 2);
});

test('lips: the higher of two sheets that meet in plan gets a face down past the lower one', () => {
  const both = [slab(0, 0, 4, 2, 0.04), slab(0, 2, 4, 5)], edges = both.flatMap(s => openEdges(s.P, s.ix)), out = lips(edges);
  assert.equal(out.length, 1);
  const [a, low, under, b] = out[0];
  assert.ok(a[1] === 2 && b[1] === 2 && a[2] === 0.04 && low[2] < 0);
  const u = low.map((v, k) => v - a[k]), v = under.map((w, k) => w - a[k]);
  assert.ok(u[2] * v[0] - u[0] * v[2] > 0, 'it faces the lower sheet, to the north');
  const part = lips([slab(0, 0, 4, 2, 0.04), slab(1, 2, 2.5, 5)].flatMap(s => openEdges(s.P, s.ix)));
  assert.deepEqual(part.map(q => [q[0][0], q[3][0]].sort()), [[1, 2.5]], 'only where the lower sheet lies');
  assert.equal(lips([slab(0, 0, 4, 2), slab(0, 2, 4, 5)].flatMap(s => openEdges(s.P, s.ix))).length, 0);
  assert.equal(lips([slab(0, 0, 4, 2, 0.04), slab(0, 2.5, 4, 5)].flatMap(s => openEdges(s.P, s.ix))).length, 0);
});

test('looks: from 3 m on both sides of an open place, each through it', () => {
  const all = looks(1, 2, 3, 0, 1);
  assert.equal(all.length, 10);
  for (const r of all) {
    r.from.forEach((v, k) => assert.ok(Math.abs(v + r.dir[k] - [1, 2, 3][k]) < 1e-9));
    assert.ok(Math.abs(meetsLook(r, [-9, -9, 3], [11, -9, 3], [1, 20, 3]) - 1) < 1e-9);
    assert.equal(meetsLook(r, [50, 50, 3], [51, 50, 3], [50, 51, 3]), null);
  }
});

// two sheets: one long edge, and beside it a corner that lies `off` metres away from it
const torn = (off, drop = 0) => [slab(0, 0, 10, 5), { P: [[0, 5, 0], [4, 5 + off, -drop], [10, 5, 0], [10, 8, 0], [0, 8, 0]], ix: [0, 1, 4, 1, 3, 4, 1, 2, 3] }];
const strips = slabs => {
  const top = new TopIndex(), edges = slabs.flatMap(({ P, ix }) => { for (let t = 0; t < ix.length; t += 3) top.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]); return openEdges(P, ix, 5e-4); });
  return cracks(edges, (x, y, z) => top.all(x, y).some(([h]) => Math.abs(h - z) < 0.15));
};

test('cracks: a corner that lies a little beside another sheet\'s edge gets a strip under the crack, along the whole edge', () => {
  for (const [off, drop] of [[0.003, 0], [0.007, 0.006], [0.019, 0]]) {
    const under = new TopIndex(), list = strips(torn(off, drop));
    assert.equal(list.length, 2, 'from each end of the edge to the corner');
    for (const [p, q, r, s] of list) {
      assert.ok((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 0, 'it faces up');
      for (const c of [p, q, r, s]) assert.ok(c[2] < 0 && c[2] > -0.01, 'just under the ground');
      under.add(p, q, r); under.add(p, r, s);
    }
    for (let x = 0.05; x < 10; x += 0.1) assert.ok(under.top(x, 5 + 0.5 * off * (x < 4 ? x / 4 : (10 - x) / 6)) !== null, `open at ${x}`);
  }
});

test('cracks: none where the corner lies on the edge, over the other sheet, farther off, or where ground lies under it', () => {
  for (const off of [0, 0.001, -0.01, 0.03]) assert.equal(strips(torn(off)).length, 0, `${off}`);
  assert.equal(strips([...torn(0.01), slab(-1, 4, 11, 6, -0.05)]).length, 0);
});

test('cracks: a strip ends with the sheet beside it, so open ground gets no ledge', () => {
  const list = strips([slab(0, 0, 10, 5), slab(4, 5.01, 4.2, 6)]), at = list.flat().map(p => p[0]);
  assert.ok(list.length); assert.ok(Math.min(...at) >= 3.99 && Math.max(...at) <= 4.21, `${Math.min(...at)} ${Math.max(...at)}`);
  const two = strips([slab(0, 0, 10, 5), slab(1, 5.01, 1.4, 6), slab(7, 5.01, 7.4, 6)]).flat().map(p => p[0]); // and none from the one to the other
  assert.ok(two.length && two.every(x => x < 1.41 || x > 6.99));
});
