// Pure geometry for ground_edges.mjs: an open edge of a ground mesh (an edge one triangle uses) with lower ground
// beside it, or none, shows as a gap: the ground seems to float, a dark line where it meets lower ground (#244). Such
// an edge gets a face down from it, facing away from the mesh, in the mesh's own material, so the step reads as a
// bank. Unit-tested from node --test.

import { meet, sumCells } from './cells.mjs';
import { upness } from './pave.mjs';

// metres: ground beside an edge less than STEP under it meets it (a tile seam, a material seam, a flush neighbour)
// and gets no face; a face reaches PAST under the ground beside it, or DROP when there is none
export const STEP = 0.02, PAST = 0.1, DROP = 1.0;
// metres out from the edge at which the ground beside it is read
export const OUT = 0.05;
export const UP = 0.34; // a triangle less upright-facing than this stands (steeper than about 70 degrees)

/** The open edges of triangles `tris` (indices into points P, [x, y, z] each, model frame), merged by position
 * (EPS metres), so two copies of a point on a material seam meet: [[i, j, k], ...] with i, j the edge's ends in
 * the winding of its triangle and k that triangle's third corner. */
export function openEdges(P, tris, eps = 1e-3) {
  const at = new Map(), K = new Int32Array(P.length);
  P.forEach(([x, y, z], i) => { const k = `${Math.round(x / eps)},${Math.round(y / eps)},${Math.round(z / eps)}`; let n = at.get(k); if (n === undefined) at.set(k, n = at.size); K[i] = n; });
  const slot = new Map(), first = new Int32Array(3 * tris.length), count = new Uint32Array(tris.length); // each edge in the order it came
  for (let t = 0; t < tris.length; t += 3) for (let q = 0; q < 3; q++) {
    const i = tris[t + q], j = tris[t + (q + 1) % 3], e = K[i] < K[j] ? K[i] * at.size + K[j] : K[j] * at.size + K[i]; let n = slot.get(e);
    if (n === undefined) { slot.set(e, n = slot.size); first[3 * n] = i; first[3 * n + 1] = j; first[3 * n + 2] = tris[t + (q + 2) % 3]; }
    count[n]++;
  }
  const out = [];
  for (let n = 0; n < slot.size; n++) if (count[n] === 1) out.push([first[3 * n], first[3 * n + 1], first[3 * n + 2]]);
  return out;
}

/** The triangles that lie as ground does, not up as a bank's face or a skirt does (steeper than about 70 degrees). */
export function flat(P, tris) {
  const out = [];
  for (let t = 0; t < tris.length; t += 3) if (upness(P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]) >= UP) out.push(tris[t], tris[t + 1], tris[t + 2]);
  return out;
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

// A step of LOW or less down to lower lawn also gets a slope of 1 in LEAN out from the edge: an upright face there, a few
// centimetres high, showed as a dark dash across the lawn (#244). The slope is a design choice, UNVERIFIED: the real
// lawn's shape between two sources' heights was not measured
export const LOW = 0.3, LEAN = 4;
export const RUN = LOW * LEAN; // metres: the farthest a slope runs

/** Where the slope from the edge's point p, out along the plan direction n, meets the lower lawn: [x, y, z], 2 cm
 * under it, LEAN times the step away. Null where the lawn lies more than LOW under p, or ends, or `hard` ground
 * (paving, water) shows on the way. */
export function foot(p, n, lawn, hard) {
  const at = d => [p[0] + n[0] * d, p[1] + n[1] * d], g0 = lawn.top(...at(OUT));
  if (g0 === null || p[2] - g0 > LOW) return null;
  const run = Math.max(OUT, (p[2] - g0) * LEAN);
  for (let d = OUT; ; d = Math.min(d + OUT, run)) {
    const [x, y] = at(d), g = lawn.top(x, y), h = hard.top(x, y);
    if (g === null || (h !== null && h > g - STEP)) return null;
    if (d >= run) return [x, y, g - STEP];
  }
}

/** Where the slope's side comes down at an edge's end p that no other slope goes on from: the feet along the slope's
 * direction n, half way round and along the unit direction `along`, which leaves the edge. Null where one has none. */
export function fan(p, n, along, lawn, hard) {
  const l = Math.hypot(n[0] + along[0], n[1] + along[1]) || 1;
  const feet = [n, [(n[0] + along[0]) / l, (n[1] + along[1]) / l], along].map(d => foot(p, d, lawn, hard));
  return feet.every(Boolean) ? feet : null;
}

/** The plan direction at an edge's end: the mean of the outward directions of the open edges that meet there. `edges`
 * are [end, end, outward]. */
export function corners(edges) {
  const key = p => p.map(v => Math.round(v * 1000)).join(), sum = new Map();
  for (const [a, b, n] of edges) for (const p of [a, b]) { const s = sum.get(key(p)) ?? [0, 0]; sum.set(key(p), [s[0] + n[0], s[1] + n[1]]); }
  return p => { const [x, y] = sum.get(key(p)), l = Math.hypot(x, y); return l < 0.2 ? null : [x / l, y / l]; };
}

const CELL = 2; // metres: the index's grid
const cellOf = (x, y) => (Math.floor(x / CELL) + 1e5) * 4e5 + Math.floor(y / CELL) + 1e5;

/** Cells (CELL metres) that query points fall in. */
export class Cells {
  constructor() { this.s = new Set(); this.full = null; }
  add(x, y) { this.s.add(cellOf(x, y)); this.full = null; }
  /** Every cell within r of (x, y), as a square: wherever a query up to r away can fall. */
  around(x, y, r) {
    for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++)
      for (let j = Math.floor((y - r) / CELL); j <= Math.floor((y + r) / CELL); j++) this.add(i * CELL, j * CELL);
  }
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
  /** Every height at plan point (x, y), in no order. */
  all(x, y) {
    const out = [], v = this.v;
    for (const t of this.cells.get(cellOf(x, y)) ?? []) {
      const o = 9 * t, ax = v[o], ay = v[o + 1], bx = v[o + 3], by = v[o + 4], cx = v[o + 6], cy = v[o + 7];
      const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
      if (!d) continue;
      const wa = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, wb = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d, wc = 1 - wa - wb;
      if (wa >= 0 && wb >= 0 && wc >= 0) out.push(wa * v[o + 2] + wb * v[o + 5] + wc * v[o + 8]);
    }
    return out;
  }
  /** The top height at plan point (x, y), or null where there is none. */
  top(x, y) { return this.all(x, y).reduce((best, z) => (best === null || z > best ? z : best), null); }
}
