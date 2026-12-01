import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DEPTH, FLUSH, REACH, TERRAIN_REACH, TopIndex, under } from '../tools/web-export/pave.mjs';
import { analyse, cutOutline, earClip, meet, Outline, splitPoly } from '../tools/web-export/pave_cut.mjs';

const near = (a, b, tol = 1e-9) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

// paving from polygons (each a fan of [x, y] at height h), its index and its outline
const paved = (polys, h = 10) => {
  const p = new TopIndex(), tris = [];
  for (const poly of polys) for (let i = 1; i < poly.length - 1; i++) {
    const t = [poly[0], poly[i], poly[i + 1]].map(([x, y]) => [x, y, h]);
    p.add(...t, 'walk');
    tris.push(t);
  }
  return { p, o: new Outline(tris, tris.map(() => 'walk')) };
};

// a soft grid from x0..x1, y0..y1 at spacing d, height z(x, y), each cell as two triangles
const grid = (x0, x1, y0, y1, d, z) => {
  const P = { X: [], Y: [], Z: [] }, tris = [], W = Math.round((x1 - x0) / d) + 1, H = Math.round((y1 - y0) / d) + 1;
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const x = x0 + i * d, y = y0 + j * d; P.X.push(x); P.Y.push(y); P.Z.push(z(x, y)); }
  for (let j = 0; j < H - 1; j++) for (let i = 0; i < W - 1; i++) {
    const q = j * W + i;
    tris.push(q, q + 1, q + W + 1, q, q + W + 1, q + W);
  }
  return { P, tris };
};

// every edge is used by two triangles, or by one on the mesh's own outline (the box x0..x1, y0..y1)
const closed = (P, tris, [x0, x1, y0, y1]) => {
  const edges = new Map();
  for (let t = 0; t < tris.length; t += 3) for (const [i, j] of [[tris[t], tris[t + 1]], [tris[t + 1], tris[t + 2]], [tris[t + 2], tris[t]]]) {
    const k = i < j ? `${i},${j}` : `${j},${i}`;
    edges.set(k, (edges.get(k) ?? 0) + 1);
  }
  for (const [k, n] of edges) {
    const [i, j] = k.split(',').map(Number), mx = (P.X[i] + P.X[j]) / 2, my = (P.Y[i] + P.Y[j]) / 2;
    const rim = Math.abs(mx - x0) < 1e-9 || Math.abs(mx - x1) < 1e-9 || Math.abs(my - y0) < 1e-9 || Math.abs(my - y1) < 1e-9;
    assert.equal(n, rim ? 1 : 2, `edge ${k} at ${mx}, ${my}`);
  }
};
const area = (P, tris) => {
  let s = 0;
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
    s += ((P.X[b] - P.X[a]) * (P.Y[c] - P.Y[a]) - (P.X[c] - P.X[a]) * (P.Y[b] - P.Y[a])) / 2;
  }
  return s;
};
// the new heights pave_ground gives: under() with the paving's top, or the outline's for a vertex the cut put on it
const settleCut = (P, p, onLine, r) => P.Z.map((z, i) => under(z, p.top(P.X[i], P.Y[i]) ?? onLine.get(i)?.[0] ?? null, r));
// the highest the soft ground stands over the paving at points inside its triangles (a grid of each)
const worst = (P, Z, tris, p) => {
  let w = -Infinity;
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
    for (let i = 0; i <= 10; i++) for (let j = 0; i + j <= 10; j++) {
      const [u, v] = [i / 10, j / 10], q = 1 - u - v;
      const top = p.top(u * P.X[a] + v * P.X[b] + q * P.X[c], u * P.Y[a] + v * P.Y[b] + q * P.Y[c]);
      if (top !== null) w = Math.max(w, u * Z[a] + v * Z[b] + q * Z[c] - top);
    }
  }
  return w;
};

test('the outline is the edges one paving triangle uses, merged by position across meshes', () => {
  const { o } = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]]]);
  assert.equal(o.size, 4); // the square's diagonal is used twice
  // two walks that meet along x = 5, as separate meshes: their shared side is not outline
  const two = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]], [[5, -1], [9, -1], [9, 1], [5, 1]]]);
  assert.equal(two.o.size, 6);
  assert.deepEqual(two.o.near(4.9, 0, 5.1, 0.5).map(s => two.o.label[s]).every(l => l === 'walk'), true);
});

test('lawn across a walk edge is cut at it: the part over the walk goes wholly under, the rest keeps its heights', () => {
  const { p, o } = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]]]);
  const box = [-2, 2.2, -0.3, 2.5];
  const { P, tris } = grid(box[0], box[1], box[2], box[3], 0.7, () => 10.1);
  const n = P.X.length, Z0 = P.Z.slice();
  // without the cut, the triangles across y = 1 stand over the walk
  assert.ok(worst(P, settleCut(P, p, new Map(), REACH), tris, p) > 0.01);
  const added = [], out = cutOutline(P, tris, o, (x, y) => p.top(x, y), REACH, added);
  assert.equal(P.X.length, n + added.length);
  for (const w of added) near(w.reduce((s, [, f]) => s + f, 0), 1);
  assert.ok(out.cut > 0 && out.onLine.size > 0);
  for (const [v, [top]] of out.onLine) { near(P.Y[v], 1, 1e-9); near(top, 10); }
  closed(P, out.tris, box);
  near(area(P, out.tris), area(P, tris), 1e-9);
  const Z = settleCut(P, p, out.onLine, REACH);
  assert.ok(worst(P, Z, out.tris, p) <= -DEPTH + 1e-9, 'nothing over the walk');
  for (let i = 0; i < n; i++) if (P.Y[i] > 1) assert.equal(Z[i], Z0[i], 'ground off the walk keeps its height');
});

test('a paving corner inside a soft triangle becomes a vertex of it', () => {
  // a square plaza 0..3 x 0..3 and one big terrain triangle over its corner (3, 3)
  const { p, o } = paved([[[0, 0], [3, 0], [3, 3], [0, 3]]]);
  const P = { X: [2, 5, 2], Y: [2, 2, 5], Z: [10.5, 10.5, 10.5] }, tris = [0, 1, 2];
  const an = analyse(o, [2, 2, 10.5], [5, 2, 10.5], [2, 5, 10.5], (x, y) => p.top(x, y), TERRAIN_REACH);
  assert.equal(an.inner.length, 1);
  assert.equal(an.paths.length, 1);
  assert.equal(an.paths[0].length, 3); // edge, corner, edge
  const out = cutOutline(P, tris, o, (x, y) => p.top(x, y), TERRAIN_REACH);
  assert.ok([...out.onLine.keys()].some(v => Math.hypot(P.X[v] - 3, P.Y[v] - 3) < 1e-9));
  near(area(P, out.tris), area(P, tris), 1e-9);
  assert.ok(worst(P, settleCut(P, p, out.onLine, TERRAIN_REACH), out.tris, p) <= -DEPTH + 1e-9);
});

test('a round plaza (many outline corners in one triangle) and two walks that cross are cut with the mesh closed', () => {
  const ring = Array.from({ length: 40 }, (_, k) => [3 * Math.cos((k * Math.PI) / 20), 3 * Math.sin((k * Math.PI) / 20)]);
  const { p, o } = paved([ring]);
  const box = [-4.3, 4.1, -4.1, 4.3], g = grid(box[0], box[1], box[2], box[3], 2.1, () => 10.6);
  const before = area(g.P, g.tris), out = cutOutline(g.P, g.tris, o, (x, y) => p.top(x, y), TERRAIN_REACH);
  closed(g.P, out.tris, box);
  near(area(g.P, out.tris), before, 1e-9);
  assert.ok(worst(g.P, settleCut(g.P, p, out.onLine, TERRAIN_REACH), out.tris, p) <= -DEPTH + 1e-9);
  // a walk crossing another at a different height: outlines that cross in plan
  const a = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]]]), b = paved([[[-1, -5], [1, -5], [1, 5], [-1, 5]]], 10.02);
  const both = new TopIndex();
  for (const q of [a.p, b.p]) q.t.forEach((t, k) => both.add(...t, q.label[k]));
  const o2 = new Outline(both.t, both.label), h = grid(box[0], box[1], box[2], box[3], 0.7, () => 10.15);
  const out2 = cutOutline(h.P, h.tris, o2, (x, y) => both.top(x, y), REACH);
  closed(h.P, out2.tris, box);
  near(area(h.P, out2.tris), area(h.P, h.tris), 1e-9);
  // where the two outlines cross inside a triangle, a vertex of both: nothing over either walk (under the lower by
  // less than DEPTH beside the higher one's corner, which went DEPTH under that)
  assert.ok(worst(h.P, settleCut(h.P, both, out2.onLine, REACH), out2.tris, both) < 0);
});

test('an outline edge with paving beside it is left out, and a run that ends inside a triangle goes on to a corner', () => {
  const sq = [[0, 0, 10], [3, 0, 10], [3, 3, 10]], sq2 = [[0, 0, 10], [3, 3, 10], [0, 3, 10]];
  // paving east of x = 3 (another walk, no shared corners): the east edge is not outline
  const o = new Outline([sq, sq2], ['a', 'a'], (x) => (x < 3 ? null : 10));
  assert.equal(o.size, 3);
  const p = new TopIndex();
  p.add(...sq); p.add(...sq2);
  // a triangle over the corner (3, 3), where the north edge ends
  const an = analyse(o, [2, 2, 10.2], [5, 2, 10.2], [2, 5, 10.2], (x, y) => p.top(x, y), REACH);
  assert.deepEqual(an.inner.length, 1);
  assert.ok(an.paths && an.paths.length === 1);
  const P = { X: [2, 5, 2], Y: [2, 2, 5], Z: [10.2, 10.2, 10.2] };
  const out = cutOutline(P, [0, 1, 2], o, (x, y) => p.top(x, y), REACH);
  assert.equal(out.cut, 1);
  near(area(P, out.tris), 4.5, 1e-9);
});

test('runs that cross get a vertex of both there, and the later run is split at it', () => {
  const pts = [[0, 0], [4, 0], [4, 4], [0, 4]], xy = i => pts[i];
  const runs = meet([[0, 2], [1, 3]], xy, (A, i, f, B, j, g) => {
    near(f, 0.5); near(g, 0.5);
    pts.push([2, 2]);
    return pts.length - 1;
  });
  assert.deepEqual(runs, [[0, 4, 2], [1, 4], [4, 3]]);
});

test('the outer edge of a low sliver that runs out past a higher plaza is not outline', () => {
  // a plaza at 10.2 from x 0 to 3, and a sliver at 10 from x 2.9 to 3.02 along its east edge
  const plaza = [[[0, 0, 10.2], [3, 0, 10.2], [3, 3, 10.2]], [[0, 0, 10.2], [3, 3, 10.2], [0, 3, 10.2]]];
  const sliver = [[[2.9, 0, 10], [3.02, 0, 10], [3.02, 3, 10]], [[2.9, 0, 10], [3.02, 3, 10], [2.9, 3, 10]]];
  const p = new TopIndex();
  for (const t of [...plaza, ...sliver]) p.add(...t);
  const o = new Outline([...plaza, ...sliver], [], (x, y) => p.top(x, y));
  // the sliver's east edge has the plaza 0.12 m higher just inside it: left out (the plaza's own has the sliver beside)
  assert.ok(![...Array(o.size).keys()].some(s => o.X[o.A[s]] > 3.01 && o.X[o.B[s]] > 3.01));
  assert.ok(o.size > 0);
});

test('ground under the paving, or with no paving near, is not cut', () => {
  const { p, o } = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]]]);
  const low = grid(-2, 2.2, -0.3, 2.5, 0.7, () => 9.9);
  const n = low.P.X.length, out = cutOutline(low.P, low.tris, o, (x, y) => p.top(x, y), REACH);
  assert.equal(low.P.X.length, n);
  assert.deepEqual(out.tris, low.tris);
  const far = grid(20, 22, 20, 22, 0.7, () => 10.1);
  assert.deepEqual(cutOutline(far.P, far.tris, o, (x, y) => p.top(x, y), REACH).tris, far.tris);
});

test('polygons split along runs and clipped into ears keep their area and each run as an edge', () => {
  const pts = [[0, 0], [4, 0], [4, 4], [0, 4], [2, 0], [2, 4], [2, 2.5]];
  const xy = i => pts[i];
  const polys = splitPoly([0, 4, 1, 2, 5, 3], [[4, 6, 5]], xy);
  assert.equal(polys.length, 2);
  let s = 0;
  for (const q of polys) {
    const t = earClip(q, xy, 1);
    assert.ok(t);
    for (let k = 0; k < t.length; k += 3) {
      const [a, b, c] = [xy(t[k]), xy(t[k + 1]), xy(t[k + 2])];
      const A = ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2;
      assert.ok(A > 0);
      s += A;
    }
  }
  near(s, 16);
  assert.equal(splitPoly([0, 4, 1, 2, 5, 3], [[4, 4]], xy), null);
});

test('the cut respects FLUSH: ground just over the paving is left, as before', () => {
  const { p, o } = paved([[[-5, -1], [5, -1], [5, 1], [-5, 1]]]);
  const g = grid(-2, 2.2, -0.3, 2.5, 0.7, () => 10 + FLUSH / 2);
  const n = g.P.X.length;
  cutOutline(g.P, g.tris, o, (x, y) => p.top(x, y), REACH);
  assert.equal(g.P.X.length, n);
});
