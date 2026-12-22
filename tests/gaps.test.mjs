import test from 'node:test';
import assert from 'node:assert/strict';
import { TopIndex } from '../tools/web-export/pave.mjs';
import { openEdges, gapQuads, WIDE } from '../tools/web-export/gaps.mjs';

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
