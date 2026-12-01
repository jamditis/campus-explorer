// Pure geometry for pave_ground.mjs (#269): soft ground is cut exactly at the paving's outline before it goes under,
// so a triangle across the paving's edge no longer rises from a lowered corner inside to an unchanged one outside (a
// band up to pave.LMIN wide that stood over the paving). The outline is the boundary edges of the paving triangles
// (pave.TopIndex: edges one triangle uses, merged by position across meshes and tiles). Each soft triangle the outline
// crosses, where some of it over the paving goes under, is split at the crossings: new vertices on the outline, the
// paving's height there kept for them, and its neighbours split on the same edges, so the mesh stays closed. No
// dependencies but pave.mjs; unit-tested from node --test.
import { REACH, refine, under } from './pave.mjs';

const CELL = 2, COARSE = 64; // metres: the outline's grid, and a coarser one that rules out big triangles quickly
// metres: an outline point this near a soft triangle's corner or edge is on it; paving corners this near are one
export const EPS = 1e-4, MERGE = 1e-3;
// a triangle whose outline pieces are not plain runs from edge to edge (two runs that cross or branch, a loop of paving
// inside it) is first split at its edges' middles, down to CUT_LMIN in at most CUT_ROUNDS halvings
export const CUT_LMIN = 0.05, CUT_ROUNDS = 4;
// what the cuts did, for the log: vertices the finer split added, and triangles to cut that were split only at their
// edges' crossings, not along the outline (runs that still were not plain)
export const stats = { fine: 0, plain: 0 };

// metres out from a paving edge at which `top` is asked whether other paving lies beside it, and in from it whether
// higher paving stands over it there (more than SILL over the edge)
export const OUT = 0.02, IN = 0.05, SILL = 0.05;

/** The outline of paving triangles `tris` ([[x, y, z] x3], model frame): its corners and its segments, each an edge
 * that one triangle uses (corners merged within MERGE), found by plan position. Its corners are then merged by plan
 * position, at the highest one's height. With `top(x, y)` (the top paving's height there, null where there is none),
 * an edge is left out that has paving all along its outer side, OUT from it (a walk that meets a plaza with no shared
 * vertices: soft ground there goes under on both sides, so a cut there would only add triangles), or higher paving
 * all along its inner side, IN from it (a sliver of a lower level that runs out a little past a plaza's edge: the
 * plaza's own edge is the one that shows, and ground cut down to the sliver would leave it standing over a trench). */
export class Outline {
  constructor(tris = [], labels = [], top = null) {
    const ids = new Map(), X = [], Y = [], Z = [];
    const id = p => {
      const k = `${Math.round(p[0] / MERGE)},${Math.round(p[1] / MERGE)},${Math.round(p[2] / MERGE)}`;
      let i = ids.get(k);
      if (i === undefined) { i = X.length; ids.set(k, i); X.push(p[0]); Y.push(p[1]); Z.push(p[2]); }
      return i;
    };
    const V = tris.map(t => t.map(id));
    ids.clear();
    const W = 2 ** 26, uses = new Map(); // edge -> triangle + 1 while one triangle uses it, -1 once two do
    V.forEach((v, t) => {
      for (let e = 0; e < 3; e++) {
        const i = v[e], j = v[(e + 1) % 3];
        if (i === j) continue;
        const k = i < j ? i * W + j : j * W + i;
        uses.set(k, uses.has(k) ? -1 : t + 1);
      }
    });
    this.A = []; this.B = []; this.label = []; this.cells = new Map(); this.coarse = new Set();
    // the kept edges on corners merged by plan position (paving stacked at one place, the treads of a stair, is one run
    // there), each at the highest paving's height, each segment once
    const plan = new Map(), seg = new Set();
    this.X = []; this.Y = []; this.Z = [];
    const pid = i => {
      const k = `${Math.round(X[i] / MERGE)},${Math.round(Y[i] / MERGE)}`;
      let q = plan.get(k);
      if (q === undefined) { q = this.X.length; plan.set(k, q); this.X.push(X[i]); this.Y.push(Y[i]); this.Z.push(Z[i]); }
      else this.Z[q] = Math.max(this.Z[q], Z[i]);
      return q;
    };
    for (const [k, t] of uses) {
      if (t < 0) continue;
      const i = Math.floor(k / W), j = k - i * W, l = Math.hypot(X[i] - X[j], Y[i] - Y[j]);
      if (l < EPS) continue; // upright in plan: crosses nothing
      if (top) {
        // the side away from the triangle's third corner
        const v = V[t - 1], m = v.find(q => q !== i && q !== j);
        let nx = (Y[j] - Y[i]) / l, ny = -(X[j] - X[i]) / l;
        if (m !== undefined && nx * (X[m] - X[i]) + ny * (Y[m] - Y[i]) > 0) [nx, ny] = [-nx, -ny];
        const at = (f, d) => top(X[i] + f * (X[j] - X[i]) + d * nx, Y[i] + f * (Y[j] - Y[i]) + d * ny);
        const F = [0.1, 0.5, 0.9];
        if (!F.some(f => at(f, OUT) === null)) continue;
        if (F.every(f => (at(f, -IN) ?? -Infinity) > Z[i] + f * (Z[j] - Z[i]) + SILL)) continue;
      }
      const [pi, pj] = [pid(i), pid(j)], sk = pi < pj ? pi * W + pj : pj * W + pi;
      if (pi === pj || seg.has(sk)) continue;
      seg.add(sk);
      this.label.push(labels[t - 1] ?? '');
      this.A.push(pi); this.B.push(pj);
    }
    for (let s = 0; s < this.A.length; s++) this.cellsOf(s);
    this.stamp = new Int32Array(this.A.length);
    this.tick = 0;
  }

  get size() { return this.A.length; }

  /** Add segment s to every cell it passes through. */
  cellsOf(s) {
    const i = this.A[s], j = this.B[s];
    const [ax, ay, bx, by] = [this.X[i], this.Y[i], this.X[j], this.Y[j]];
    const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx);
    for (let cx = Math.floor(x0 / CELL); cx <= Math.floor(x1 / CELL); cx++) {
      const lo = Math.max(x0, cx * CELL), hi = Math.min(x1, (cx + 1) * CELL);
      const yAt = x => (bx === ax ? null : ay + ((x - ax) / (bx - ax)) * (by - ay));
      const ys = bx === ax ? [ay, by] : [yAt(lo), yAt(hi)];
      for (let cy = Math.floor(Math.min(...ys) / CELL); cy <= Math.floor(Math.max(...ys) / CELL); cy++) {
        const k = (cx + 1e5) * 4e5 + cy + 1e5;
        this.coarse.add((Math.floor((cx * CELL) / COARSE) + 1e5) * 4e5 + Math.floor((cy * CELL) / COARSE) + 1e5);
        const l = this.cells.get(k);
        if (l) l.push(s); else this.cells.set(k, [s]);
      }
    }
  }

  /** The segments whose cells meet the plan box x0..x1, y0..y1 (each once). */
  near(x0, y0, x1, y1) {
    const out = [];
    let any = false;
    for (let cx = Math.floor((x0 - EPS) / COARSE); !any && cx <= Math.floor((x1 + EPS) / COARSE); cx++) {
      for (let cy = Math.floor((y0 - EPS) / COARSE); !any && cy <= Math.floor((y1 + EPS) / COARSE); cy++) any = this.coarse.has((cx + 1e5) * 4e5 + cy + 1e5);
    }
    if (!any) return out;
    const tick = ++this.tick, take = l => { for (const s of l) if (this.stamp[s] !== tick) { this.stamp[s] = tick; out.push(s); } };
    const cx0 = Math.floor((x0 - EPS) / CELL), cx1 = Math.floor((x1 + EPS) / CELL), cy0 = Math.floor((y0 - EPS) / CELL), cy1 = Math.floor((y1 + EPS) / CELL);
    if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) > this.cells.size) {
      // a box with more cells than the outline has: look at the outline's cells instead
      for (const [k, l] of this.cells) {
        const cx = Math.floor(k / 4e5) - 1e5, cy = (k % 4e5) - 1e5;
        if (cx >= cx0 && cx <= cx1 && cy >= cy0 && cy <= cy1) take(l);
      }
      return out;
    }
    for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) take(this.cells.get((cx + 1e5) * 4e5 + cy + 1e5) ?? []);
    return out;
  }
}

const area2 = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);

/** Where the outline's segments `segs` cross the plan segment p-q: [{ f, top, segs: [[s, u]] }] sorted by f, the
 * fraction from p; f is 0 or 1 where a segment meets p or q (within EPS). Crossings within EPS of each other are one. */
export function crossEdge(o, p, q, segs) {
  const dx = q[0] - p[0], dy = q[1] - p[1], len = Math.hypot(dx, dy), out = [];
  if (len < EPS) return out;
  for (const s of segs) {
    const ax = o.X[o.A[s]], ay = o.Y[o.A[s]], ex = o.X[o.B[s]] - ax, ey = o.Y[o.B[s]] - ay, sl = Math.hypot(ex, ey);
    const den = dx * ey - dy * ex;
    if (Math.abs(den) < 1e-9 * len * sl) continue; // parallel: the segments beside it meet the edge at its ends
    const t = ((ax - p[0]) * ey - (ay - p[1]) * ex) / den, u = ((ax - p[0]) * dy - (ay - p[1]) * dx) / den;
    if (t * len < -EPS || t * len > len + EPS || u * sl < -EPS || u * sl > sl + EPS) continue;
    const uc = Math.min(1, Math.max(0, u)), top = o.Z[o.A[s]] + uc * (o.Z[o.B[s]] - o.Z[o.A[s]]);
    const f = t * len <= EPS ? 0 : t * len >= len - EPS ? 1 : t;
    out.push({ f, top, segs: [[s, uc]] });
  }
  out.sort((a, b) => a.f - b.f);
  const merged = [];
  for (const c of out) {
    const last = merged[merged.length - 1];
    if (last && (c.f - last.f) * len <= EPS) { last.segs.push(...c.segs); last.top = Math.max(last.top, c.top); }
    else merged.push(c);
  }
  return merged;
}

// the canonical direction of an edge, so both triangles that share it find the same crossings in the same order
const before = (p, q) => p[0] < q[0] || (p[0] === q[0] && p[1] < q[1]);

/**
 * How the outline crosses soft triangle a, b, c ([x, y, z]): `edges[k]` the crossings of the edge from corner k to k+1
 * in that edge's canonical direction (flip: it runs from k+1 to k), `inner` the outline's corners inside it, `cut`
 * whether there is anything to cut (a crossing inside an edge or a corner inside), `goes` whether any of its corners,
 * crossings or inner corners goes under the paving (`top(x, y)`, for ground that goes under up to `r` over it), and
 * `paths`, the outline's runs across it from edge to edge (each a list of nodes), or null when they are not plain runs.
 * Nodes: { c: k } corner k; { e: k, i } crossing i of edge k; { v } outline corner v inside it.
 */
export function analyse(o, a, b, c, top, r = REACH) {
  const T = [a, b, c];
  const segs = o.near(Math.min(a[0], b[0], c[0]), Math.min(a[1], b[1], c[1]), Math.max(a[0], b[0], c[0]), Math.max(a[1], b[1], c[1]));
  const res = { T, edges: [], inner: [], cut: false, goes: false, paths: [] };
  if (!segs.length) return res;
  const s0 = area2(a, b, c);
  if (Math.abs(s0) < 1e-6) { res.paths = null; return res; } // upright in plan
  for (let k = 0; k < 3; k++) {
    const p = T[k], q = T[(k + 1) % 3], flip = !before(p, q);
    const list = flip ? crossEdge(o, q, p, segs) : crossEdge(o, p, q, segs);
    res.edges.push({ list, flip });
    for (const x of list) if (x.f > 0 && x.f < 1) res.cut = true;
  }
  // the outline's corners inside the triangle, more than EPS from its edges
  const seen = new Set(), len = [0, 1, 2].map(k => Math.hypot(T[(k + 1) % 3][0] - T[k][0], T[(k + 1) % 3][1] - T[k][1]));
  for (const s of segs) for (const v of [o.A[s], o.B[s]]) {
    if (seen.has(v)) continue;
    seen.add(v);
    const pv = [o.X[v], o.Y[v]];
    if ([0, 1, 2].every(k => (area2(T[k], T[(k + 1) % 3], pv) * Math.sign(s0)) / len[k] > EPS)) res.inner.push(v);
  }
  if (res.inner.length) res.cut = true;
  if (!res.cut) return res;
  // whether any of it over the paving goes under
  const sinks = (z, t) => t !== null && under(z, t, r) !== z;
  const zAt = (x, y) => {
    const l1 = area2([x, y], b, c) / s0, l2 = area2(a, [x, y], c) / s0;
    return l1 * a[2] + l2 * b[2] + (1 - l1 - l2) * c[2];
  };
  res.goes = T.some(p => sinks(p[2], top(p[0], p[1]))) ||
    res.edges.some(({ list, flip }, k) => list.some(x => {
      const f = flip ? 1 - x.f : x.f, p = T[k], q = T[(k + 1) % 3];
      return sinks(p[2] + f * (q[2] - p[2]), x.top);
    })) ||
    res.inner.some(v => sinks(zAt(o.X[v], o.Y[v]), o.Z[v]));
  res.paths = paths(o, res);
  return res;
}

/** The nodes of `an` (analyse) joined by the outline's segments, walked into runs from edge to edge (a run that ends
 * inside taken on to the nearest corner); null when a run branches or loops. */
function paths(o, an) {
  const bySeg = new Map();
  const at = (n, s, u) => { const l = bySeg.get(s); if (l) l.push([u, n]); else bySeg.set(s, [[u, n]]); };
  an.edges.forEach(({ list, flip }, k) => list.forEach((x, i) => {
    const f = flip ? 1 - x.f : x.f;
    const node = f === 0 ? { c: k } : f === 1 ? { c: (k + 1) % 3 } : { e: k, i };
    for (const [s, u] of x.segs) at(node, s, u);
  }));
  const innerSet = new Set(an.inner);
  const key = n => (n.v !== undefined ? `v${n.v}` : n.c !== undefined ? `c${n.c}` : `e${n.e},${n.i}`);
  const adj = new Map(), add = (n, m) => {
    const kn = key(n), km = key(m);
    if (kn === km) return;
    if (!adj.has(kn)) adj.set(kn, { n, to: new Map() });
    if (!adj.has(km)) adj.set(km, { n: m, to: new Map() });
    adj.get(kn).to.set(km, m); adj.get(km).to.set(kn, n);
  };
  // the segments that touch the triangle: those with a crossing, and those that end at an inner corner
  const touching = new Set(bySeg.keys());
  for (const s of o.near(...box(an.T))) if (innerSet.has(o.A[s]) || innerSet.has(o.B[s])) touching.add(s);
  for (const s of touching) {
    const l = (bySeg.get(s) ?? []).slice();
    if (innerSet.has(o.A[s])) l.push([0, { v: o.A[s] }]);
    if (innerSet.has(o.B[s])) l.push([1, { v: o.B[s] }]);
    l.sort((x, y) => x[0] - y[0]);
    for (let i = 1; i < l.length; i++) add(l[i - 1][1], l[i][1]);
  }
  const sides = n => (n.c !== undefined ? [n.c, (n.c + 2) % 3] : [n.e]);
  // a run that ends inside (where the outline meets other paving whose corner it does not share) goes on to the nearest
  // corner of the triangle, so it still splits it
  for (const [, { n, to }] of [...adj]) {
    if (n.v === undefined || to.size !== 1) continue;
    const d = an.T.map(p => Math.hypot(p[0] - o.X[n.v], p[1] - o.Y[n.v]));
    add(n, { c: d.indexOf(Math.min(...d)) });
  }
  for (const [, { n, to }] of adj) if (n.v !== undefined && to.size !== 2) return null; // branches
  const used = new Set(), out = [];
  const ek = (x, y) => (x < y ? `${x}|${y}` : `${y}|${x}`);
  for (const [k0, { n, to }] of adj) {
    if (n.v !== undefined) continue;
    for (const [k1] of to) {
      if (used.has(ek(k0, k1))) continue;
      const path = [n];
      let prev = k0, cur = k1;
      used.add(ek(prev, cur));
      while (adj.get(cur).n.v !== undefined) {
        path.push(adj.get(cur).n);
        const next = [...adj.get(cur).to.keys()].find(x => x !== prev);
        prev = cur; cur = next;
        if (used.has(ek(prev, cur))) return null;
        used.add(ek(prev, cur));
      }
      path.push(adj.get(cur).n);
      // a run along the triangle's own side needs no cut
      if (path.length === 2 && sides(path[0]).some(x => sides(path[1]).includes(x))) continue;
      out.push(path);
    }
  }
  let edgesTotal = 0;
  for (const [, { to }] of adj) edgesTotal += to.size;
  if (used.size !== edgesTotal / 2) return null; // a loop of inner corners
  return out;
}

const box = T => [Math.min(...T.map(p => p[0])), Math.min(...T.map(p => p[1])), Math.max(...T.map(p => p[0])), Math.max(...T.map(p => p[1]))];

/** Triangles of the polygon `poly` (plan points `xy(i)`, wound as sign `s`), cutting off ears that hold no other
 * corner of it, even on their sides; null when it cannot. */
export function earClip(poly, xy, s) {
  const v = poly.slice(), out = [];
  const on = (w, p, c, n) => [[p, c], [c, n], [n, p]].every(([x, y]) => area2(xy(x), xy(y), xy(w)) * s >= -1e-10);
  while (v.length > 3) {
    let found = false;
    for (let i = 0; i < v.length && !found; i++) {
      const p = v[(i + v.length - 1) % v.length], c = v[i], n = v[(i + 1) % v.length];
      if (area2(xy(p), xy(c), xy(n)) * s <= 1e-10) continue;
      if (v.some(w => w !== p && w !== c && w !== n && on(w, p, c, n))) continue;
      out.push(p, c, n);
      v.splice(i, 1);
      found = true;
    }
    if (!found) return null;
  }
  if (area2(xy(v[0]), xy(v[1]), xy(v[2])) * s <= 1e-10) return null;
  out.push(...v);
  return out;
}

function inPoly(poly, xy, [x, y]) {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, ay] = xy(poly[i]), [bx, by] = xy(poly[j]);
    if ((ay > y) !== (by > y) && x < ax + ((y - ay) * (bx - ax)) / (by - ay)) hit = !hit;
  }
  return hit;
}

/** The polygon `poly` (ids, plan points `xy(i)`) split along the runs `runs` (each a list of ids, from one corner of
 * the polygon to another through new points inside it): a list of polygons, or null when a run does not lie in one
 * piece (two runs that cross). */
export function splitPoly(poly, runs, xy) {
  let polys = [poly];
  for (const run of runs) {
    const u = run[0], w = run[run.length - 1], probe = [(xy(u)[0] + xy(run[1])[0]) / 2, (xy(u)[1] + xy(run[1])[1]) / 2];
    if (u === w) return null;
    // a piece of a run along a polygon's own side (from a crossing to the next) splits nothing
    if (run.length === 2 && polys.some(q => { const i = q.indexOf(u), n = q.length; return i >= 0 && (q[(i + 1) % n] === w || q[(i + n - 1) % n] === w); })) continue;
    const k = polys.findIndex(q => q.includes(u) && q.includes(w) && inPoly(q, xy, probe));
    if (k < 0) return null;
    const q = polys[k], iu = q.indexOf(u), iw = q.indexOf(w), n = q.length, mid = run.slice(1, -1);
    const A = [], B = [];
    for (let i = iu; i !== iw; i = (i + 1) % n) A.push(q[i]);
    A.push(w, ...mid.slice().reverse());
    for (let i = iw; i !== iu; i = (i + 1) % n) B.push(q[i]);
    B.push(u, ...mid);
    if (A.length < 3 || B.length < 3) return null;
    polys.splice(k, 1, A, B);
  }
  return polys;
}

/** The runs `runs` (lists of ids, plan points `xy(i)`) with a new point where two of them cross (`at(run1, i1, f1, run2,
 * i2, f2)` makes it, on segment i1 of run1 at fraction f1 and segment i2 of run2), in both; each run then split at the
 * points it shares with an earlier one, so that each piece runs from a polygon's edge to another when taken in order. */
export function meet(runs, xy, at) {
  const ins = runs.map(r => r.map(() => [])); // per run, per segment: [fraction, id]
  for (let r1 = 0; r1 < runs.length; r1++) for (let r2 = r1 + 1; r2 < runs.length; r2++) {
    const A = runs[r1], B = runs[r2];
    for (let i = 0; i + 1 < A.length; i++) for (let j = 0; j + 1 < B.length; j++) {
      const [p, q, m, n] = [xy(A[i]), xy(A[i + 1]), xy(B[j]), xy(B[j + 1])];
      const dx = q[0] - p[0], dy = q[1] - p[1], ex = n[0] - m[0], ey = n[1] - m[1], den = dx * ey - dy * ex;
      if (Math.abs(den) < 1e-12) continue;
      const f = ((m[0] - p[0]) * ey - (m[1] - p[1]) * ex) / den, g = ((m[0] - p[0]) * dy - (m[1] - p[1]) * dx) / den;
      const lp = Math.hypot(dx, dy), lm = Math.hypot(ex, ey);
      if (f * lp <= EPS || (1 - f) * lp <= EPS || g * lm <= EPS || (1 - g) * lm <= EPS) continue;
      const v = at(A, i, f, B, j, g);
      ins[r1][i].push([f, v]);
      ins[r2][j].push([g, v]);
    }
  }
  const full = runs.map((r, k) => r.flatMap((v, i) => [v, ...ins[k][i].sort((x, y) => x[0] - y[0]).map(([, w]) => w)]));
  const seen = new Set(), out = [];
  for (const r of full) {
    let cur = [r[0]];
    for (let i = 1; i < r.length; i++) {
      cur.push(r[i]);
      if (i < r.length - 1 && seen.has(r[i])) { out.push(cur); cur = [r[i]]; }
    }
    out.push(cur);
    for (const v of r) seen.add(v);
  }
  return out;
}

// whether two runs cross (plan points)
function runsCross(runs, xy) {
  const segs = [];
  runs.forEach((r, k) => { for (let i = 1; i < r.length; i++) segs.push([k, xy(r[i - 1]), xy(r[i])]); });
  for (let i = 0; i < segs.length; i++) for (let j = i + 1; j < segs.length; j++) {
    if (segs[i][0] === segs[j][0]) continue;
    const [, p, q] = segs[i], [, m, n] = segs[j];
    const d1 = area2(p, q, m), d2 = area2(p, q, n), d3 = area2(m, n, p), d4 = area2(m, n, q);
    if (d1 * d2 < -1e-12 && d3 * d4 < -1e-12) return true;
  }
  return false;
}

/**
 * Cut the soft triangles `tris` (indices into P = {X, Y, Z}, model frame) at the paving's outline `o` (Outline) where
 * any of them over the paving (`top(x, y)`: its height, null where there is none) goes under it, for ground that goes
 * under up to `r` over it. New vertices are added to P and their [index, weight] pairs (over earlier vertices) to
 * `added` (glbcut.rewrite's, in order). Returns the triangles, `onLine` (new vertex -> [paving height there, label])
 * and `cut`, the number of triangles cut along the outline.
 */
export function cutOutline(P, tris, o, top, r = REACH, added = []) {
  const pt = i => [P.X[i], P.Y[i], P.Z[i]];
  const push = parents => {
    const m = P.X.length;
    added.push(parents);
    P.X.push(parents.reduce((s, [i, w]) => s + P.X[i] * w, 0));
    P.Y.push(parents.reduce((s, [i, w]) => s + P.Y[i] * w, 0));
    P.Z.push(parents.reduce((s, [i, w]) => s + P.Z[i] * w, 0));
    return m;
  };
  // triangles whose runs are not plain are first split finer, so they are
  if (o.size) {
    const want = (a, b, c) => { const an = analyse(o, a, b, c, top, r); return an.cut && an.goes && !an.paths; };
    const fine = refine(P, tris, want, CUT_LMIN, CUT_ROUNDS);
    for (const w of fine.added) added.push(w);
    stats.fine += fine.added.length;
    tris = fine.tris;
  }
  const onLine = new Map();
  if (!o.size) return { tris, onLine, cut: 0 };
  // 1. the triangles to cut, and new vertices at the crossings of each of their edges (shared with the neighbour)
  const W = 2 ** 26, ekey = (i, j) => (i < j ? i * W + j : j * W + i), onEdge = new Map(), cuts = new Map();
  for (let t = 0; t < tris.length; t += 3) {
    const ids = [tris[t], tris[t + 1], tris[t + 2]];
    const an = analyse(o, pt(ids[0]), pt(ids[1]), pt(ids[2]), top, r);
    if (!an.cut || !an.goes) continue;
    cuts.set(t, an);
    an.edges.forEach(({ list, flip }, k) => {
      const i = ids[k], j = ids[(k + 1) % 3], key = ekey(i, j);
      if (onEdge.has(key)) return;
      const [p, q] = flip ? [j, i] : [i, j], vs = [];
      for (const x of list) {
        if (x.f <= 0 || x.f >= 1) continue;
        const m = push([[p, 1 - x.f], [q, x.f]]);
        onLine.set(m, [x.top, o.label[x.segs[0][0]]]);
        vs.push(m);
      }
      onEdge.set(key, vs);
    });
  }
  // 2. every triangle with new vertices on its edges is split there; those cut along the outline keep its runs as edges
  const out = [];
  let cut = 0;
  for (let t = 0; t < tris.length; t += 3) {
    const ids = [tris[t], tris[t + 1], tris[t + 2]], an = cuts.get(t);
    const side = k => {
      const i = ids[k], j = ids[(k + 1) % 3], vs = onEdge.get(ekey(i, j)) ?? [];
      // stored from the canonical start: reversed when this side runs the other way
      if (!vs.length) return vs;
      const flip = an ? an.edges[k].flip : !before(pt(i), pt(j));
      return flip ? vs.slice().reverse() : vs;
    };
    const S = [side(0), side(1), side(2)];
    if (!an && !S.some(s => s.length)) { out.push(...ids); continue; }
    const poly = [ids[0], ...S[0], ids[1], ...S[1], ids[2], ...S[2]];
    if (an && an.paths) {
      // the nodes of the runs as vertices: corners, crossings (in this side's order), new ones at inner corners
      const s0 = area2(an.T[0], an.T[1], an.T[2]);
      const inner = new Map();
      const id = nd => {
        if (nd.c !== undefined) return ids[nd.c];
        if (nd.e !== undefined) {
          const { list, flip } = an.edges[nd.e];
          const inside = list.filter(x => x.f > 0 && x.f < 1), q = inside.indexOf(list[nd.i]);
          return flip ? S[nd.e][inside.length - 1 - q] : S[nd.e][q];
        }
        if (!inner.has(nd.v)) {
          const pv = [o.X[nd.v], o.Y[nd.v]], [a, b, c] = an.T;
          const l1 = area2(pv, b, c) / s0, l2 = area2(a, pv, c) / s0;
          const m = push([[ids[0], l1], [ids[1], l2], [ids[2], 1 - l1 - l2]]);
          onLine.set(m, [o.Z[nd.v], o.label[o.near(pv[0], pv[1], pv[0], pv[1]).find(s => o.A[s] === nd.v || o.B[s] === nd.v)] ?? '']);
          inner.set(nd.v, m);
        }
        return inner.get(nd.v);
      };
      const xy = i => [P.X[i], P.Y[i]];
      // where two runs cross (the outlines of two pavings that overlap in plan), a vertex of both, at the higher
      // outline's height there
      const lineTop = i => onLine.get(i)?.[0] ?? top(P.X[i], P.Y[i]);
      const runs = meet(an.paths.map(p => p.map(id)), xy, (r1, i1, f1, r2, i2, f2) => {
        const [a1, b1, a2, b2] = [r1[i1], r1[i1 + 1], r2[i2], r2[i2 + 1]];
        const x = P.X[a1] + f1 * (P.X[b1] - P.X[a1]), y = P.Y[a1] + f1 * (P.Y[b1] - P.Y[a1]), [a, b, c] = an.T;
        const l1 = area2([x, y], b, c) / s0, l2 = area2(a, [x, y], c) / s0;
        const m = push([[ids[0], l1], [ids[1], l2], [ids[2], 1 - l1 - l2]]);
        const along = (p, q, f) => { const [tp, tq] = [lineTop(p), lineTop(q)]; return tp === null || tq === null ? (tp ?? tq) : tp + f * (tq - tp); };
        const t1 = along(a1, b1, f1), t2 = along(a2, b2, f2);
        onLine.set(m, [Math.max(t1 ?? -Infinity, t2 ?? -Infinity), onLine.get(a1)?.[1] ?? '']);
        return m;
      });
      const polys = !runsCross(runs, xy) && splitPoly(poly, runs, xy);
      const pieces = polys && polys.map(q => earClip(q, xy, Math.sign(s0)));
      if (pieces && pieces.every(Boolean)) { for (const q of pieces) out.push(...q); cut++; continue; }
    }
    if (an) stats.plain++;
    // points on one side only: a fan from the corner across from it; else a fan from a new vertex at the centre
    const sidesWith = [0, 1, 2].filter(k => S[k].length);
    if (sidesWith.length > 1 && S.every(x => x.length <= 1)) {
      // one point a side on two or three sides: pave.refine's patterns, no new vertex
      let k = 0;
      while (sidesWith.length === 2 && !(S[k].length && S[(k + 1) % 3].length)) k++;
      const [a, b, c] = [ids[k], ids[(k + 1) % 3], ids[(k + 2) % 3]], [ab, bc, ca] = [S[k][0], S[(k + 1) % 3][0], S[(k + 2) % 3][0]];
      if (sidesWith.length === 2) out.push(a, ab, bc, ab, b, bc, a, bc, c);
      else out.push(a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca);
    } else if (sidesWith.length === 1) {
      const k = sidesWith[0], run = [ids[k], ...S[k], ids[(k + 1) % 3]], opp = ids[(k + 2) % 3];
      for (let i = 1; i < run.length; i++) out.push(opp, run[i - 1], run[i]);
    } else {
      const g = push([[ids[0], 1 / 3], [ids[1], 1 / 3], [ids[2], 1 / 3]]);
      for (let i = 0; i < poly.length; i++) out.push(g, poly[i], poly[(i + 1) % poly.length]);
    }
  }
  return { tris: out, onLine, cut };
}
