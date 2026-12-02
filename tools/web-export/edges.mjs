// Pure geometry for ground_edges.mjs: an open edge of a ground mesh (an edge one triangle uses) with lower ground
// beside it, or none, shows as a gap: the ground seems to float, a dark line where it meets lower ground (#244). Such
// an edge gets a face down from it, facing away from the mesh, in the mesh's own material, so the step reads as a
// bank. No dependencies; unit-tested from node --test.

import { meet, sumCells } from './cells.mjs';

// metres: ground beside an edge less than STEP under it meets it (a tile seam, a material seam, a flush neighbour)
// and gets no face; a face reaches PAST under the ground beside it, or DROP when there is none
export const STEP = 0.02, PAST = 0.1, DROP = 1.0;
// metres out from the edge at which the ground beside it is read
export const OUT = 0.05;

/** The open edges of triangles `tris` (indices into points P, [x, y, z] each, model frame), merged by position
 * (EPS metres), so two copies of a point on a material seam meet: [[i, j, k], ...] with i, j the edge's ends in
 * the winding of its triangle and k that triangle's third corner. */
export function openEdges(P, tris, eps = 1e-3) {
  const key = i => `${Math.round(P[i][0] / eps)},${Math.round(P[i][1] / eps)},${Math.round(P[i][2] / eps)}`;
  const K = P.map((_, i) => key(i));
  const count = new Map(), first = new Map();
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
    for (const [i, j, k] of [[a, b, c], [b, c, a], [c, a, b]]) {
      const e = K[i] < K[j] ? `${K[i]}|${K[j]}` : `${K[j]}|${K[i]}`;
      count.set(e, (count.get(e) ?? 0) + 1);
      if (!first.has(e)) first.set(e, [i, j, k]);
    }
  }
  return [...count].filter(([, n]) => n === 1).map(([e]) => first.get(e));
}

/** The unit plan normal of edge i-j pointing away from its triangle's third corner k. */
export function outward(P, i, j, k) {
  const dx = P[j][0] - P[i][0], dy = P[j][1] - P[i][1], l = Math.hypot(dx, dy);
  if (!l) return null;
  let n = [dy / l, -dx / l];
  const mx = (P[i][0] + P[j][0]) / 2, my = (P[i][1] + P[j][1]) / 2;
  if (n[0] * (P[k][0] - mx) + n[1] * (P[k][1] - my) > 0) n = [-n[0], -n[1]];
  return n;
}

/** How far a face goes down from an edge at height z with ground at `beside` next to it (null: none), or 0 for no
 * face. */
export function drop(z, beside) {
  if (beside === null) return DROP;
  return z - beside > STEP ? z - beside + PAST : 0;
}

const CELL = 2; // metres: the index's grid
const cellOf = (x, y) => (Math.floor(x / CELL) + 1e5) * 4e5 + Math.floor(y / CELL) + 1e5;

/** Cells (CELL metres) that query points fall in. */
export class Cells {
  constructor() { this.s = new Set(); this.full = null; }
  add(x, y) { this.s.add(cellOf(x, y)); this.full = null; }
  /** Whether the plan box of triangle a, b, c meets a cell that holds a point. */
  meets(a, b, c) {
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    return meet(this.full ??= sumCells(this.s), x0, x1, y0, y1);
  }
}

/** Triangles found by plan position, held compactly (a few million fit): the top height at a point. */
export class Ground {
  constructor() { this.v = new Float64Array(9 * 1024); this.n = 0; this.cells = new Map(); }
  add(a, b, c) {
    if (9 * (this.n + 1) > this.v.length) { const w = new Float64Array(this.v.length * 2); w.set(this.v); this.v = w; }
    this.v.set([...a, ...b, ...c], 9 * this.n);
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const k = (x + 1e5) * 4e5 + y + 1e5, l = this.cells.get(k);
      if (l) l.push(this.n); else this.cells.set(k, [this.n]);
    }
    this.n++;
  }
  /** The top height at plan point (x, y), or null where there is none. */
  top(x, y) {
    const l = this.cells.get(cellOf(x, y));
    if (!l) return null;
    let best = null; const v = this.v;
    for (const t of l) {
      const o = 9 * t, ax = v[o], ay = v[o + 1], bx = v[o + 3], by = v[o + 4], cx = v[o + 6], cy = v[o + 7];
      const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
      if (!d) continue;
      const wa = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, wb = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d, wc = 1 - wa - wb;
      if (wa < 0 || wb < 0 || wc < 0) continue;
      const z = wa * v[o + 2] + wb * v[o + 5] + wc * v[o + 8];
      if (best === null || z > best) best = z;
    }
    return best;
  }
}
