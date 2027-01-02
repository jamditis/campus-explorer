// The solid parts of the campus filed by ground cell, so a ray or the walker's capsule tests the few near it and not all
// (8,000 on a laptop); how a big mesh comes apart, so its collision tree is built where someone is and never in one
// long task; and which parts a walker comes to next. Pure (no three.js).

/** The material of a handrail that is fixed to a wall. A railing that guards an edge has another name and is solid. */
export const HANDRAIL = /hand_?rail/i;

/**
 * A file of solids, each an object with a `box` ({ min, max } with x, y, z); it gets `n`, its place in the order they were added, and `seen`.
 * `cell`: metres; a solid over more than `wide` cells is kept beside the grid and is part of every answer.
 */
export function createSolids(cell = 32, wide = 64) {
  const all = new Set(), cells = new Map(), broad = new Set(), at = new Map(); // at: solid -> its cells [i0, j0, i1, j1], or null beside the grid
  let next = 0, stamp = 0, x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity; // the ground that has cells, in metres; it only grows
  const key = (i, j) => (i + 32768) * 65536 + j + 32768, floor = v => Math.floor(v / cell);
  function file(s) {
    const { min, max } = s.box, r = [floor(min.x), floor(min.z), floor(max.x), floor(max.z)];
    if (!((r[2] - r[0] + 1) * (r[3] - r[1] + 1) <= wide)) { broad.add(s); at.set(s, null); return; }
    for (let i = r[0]; i <= r[2]; i++) for (let j = r[1]; j <= r[3]; j++) { const k = key(i, j), l = cells.get(k); if (l) l.push(s); else cells.set(k, [s]); }
    at.set(s, r); x0 = Math.min(x0, r[0] * cell); z0 = Math.min(z0, r[1] * cell); x1 = Math.max(x1, (r[2] + 1) * cell); z1 = Math.max(z1, (r[3] + 1) * cell);
  }
  function unfile(s) {
    const r = at.get(s); at.delete(s); if (!r) { broad.delete(s); return; }
    for (let i = r[0]; i <= r[2]; i++) for (let j = r[1]; j <= r[3]; j++) {
      const k = key(i, j), l = cells.get(k); if (l.length === 1) cells.delete(k); else { l[l.indexOf(s)] = l.at(-1); l.pop(); }
    }
  }
  const take = (list, out) => { if (list) for (const s of list) if (s.seen !== stamp) { s.seen = stamp; out.push(s); } };
  return {
    /** `n`: the place in the order, for a part that stands for a solid that was there. */
    add(s, n = next++) { s.n = n; s.seen = 0; all.add(s); file(s); },
    remove(s) { if (all.delete(s)) unfile(s); },
    /** The box of `s` has changed. */
    move(s) { if (all.has(s)) { unfile(s); file(s); } },
    has: s => all.has(s),
    get size() { return all.size; },
    [Symbol.iterator]: () => all[Symbol.iterator](),
    /** Solids that may reach into the rectangle, in the order they were added. */
    inRect(ax, az, bx, bz, out = []) {
      stamp++; take(broad, out);
      const i0 = floor(Math.max(ax, x0)), j0 = floor(Math.max(az, z0)), i1 = floor(Math.min(bx, x1)), j1 = floor(Math.min(bz, z1));
      for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) take(cells.get(key(i, j)), out);
      return out.sort((a, b) => a.n - b.n);
    },
    /** Solids that a ray from `o` along the unit vector `d` may meet within `far`, in no order. */
    onRay(o, d, far, out = []) {
      stamp++; take(broad, out);
      const E = 1e-3; let t0 = 0, t1 = d.x || d.z ? far : 0; // a hair on both sides, so rounding at a cell's edge loses nothing
      for (const [p, v, lo, hi] of [[o.x, d.x, x0, x1], [o.z, d.z, z0, z1]]) {
        if (!v) { if (p < lo - E || p > hi + E) return out; continue; }
        const a = ((v > 0 ? lo - E : hi + E) - p) / v, b = ((v > 0 ? hi + E : lo - E) - p) / v; t0 = Math.max(t0, a); t1 = Math.min(t1, b);
      }
      if (!(t0 <= t1)) return out;
      const xa = o.x + d.x * t0, xb = o.x + d.x * t1, i1 = floor(Math.max(xa, xb) + E);
      for (let i = floor(Math.min(xa, xb) - E); i <= i1; i++) {
        let a = t0, b = t1;
        if (d.x) { const u = (i * cell - E - o.x) / d.x, v = ((i + 1) * cell + E - o.x) / d.x; a = Math.max(a, Math.min(u, v)); b = Math.min(b, Math.max(u, v)); if (a > b) continue; }
        const za = o.z + d.z * a, zb = o.z + d.z * b, j1 = floor(Math.max(za, zb) + E);
        for (let j = floor(Math.min(za, zb) - E); j <= j1; j++) take(cells.get(key(i, j)), out);
      }
      return out;
    },
  };
}

/**
 * The triangles of a mesh in groups of at most `most`, each compact: halved at the middle of the longest side until they are small enough.
 * `corners`: x, y, z of corner i at array[i * step + at]. `index`: three corners a triangle, or null when they stand in line; `count`: triangles.
 * Returns [{ index, min, max }] with each group's own index and its bounds, [x, y, z] in the numbers of `array`.
 */
export function groupTriangles({ array, step = 3, at = 0 }, index, count, most) {
  // the first corner of a triangle is enough to group by
  const c = new Float32Array(count * 3), order = new Uint32Array(count), out = [];
  for (let t = 0; t < count; t++) { const i = (index ? index[t * 3] : t * 3) * step + at; order[t] = t; c[t * 3] = array[i]; c[t * 3 + 1] = array[i + 1]; c[t * 3 + 2] = array[i + 2]; }
  const group = (from, to) => {
    const own = new Uint32Array((to - from) * 3); let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let n = from, k = 0; n < to; n++) for (let v = order[n] * 3, end = v + 3; v < end; v++) {
      const i = index ? index[v] : v, w = i * step + at, x = array[w], y = array[w + 1], z = array[w + 2]; own[k++] = i;
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
    }
    out.push({ index: own, min: [x0, y0, z0], max: [x1, y1, z1] });
  };
  const halve = (from, to) => {
    if (to - from <= most) { if (to > from) group(from, to); return; }
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let i = from; i < to; i++) {
      const t = order[i] * 3, x = c[t], y = c[t + 1], z = c[t + 2];
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
    }
    const w = [x1 - x0, y1 - y0, z1 - z0], axis = w[0] >= w[1] && w[0] >= w[2] ? 0 : w[2] >= w[1] ? 2 : 1, cut = [x0 + x1, y0 + y1, z0 + z1][axis] / 2;
    let mid = from;
    for (let i = from; i < to; i++) { const t = order[i]; if (c[t * 3 + axis] < cut) { order[i] = order[mid]; order[mid++] = t; } }
    if (mid === from || mid === to) mid = (from + to) >> 1; // all in one place
    halve(from, mid); halve(mid, to);
  };
  halve(0, count); return out;
}

/** How far off a box is for a walker at `p` who goes along the ground direction (vx, vz), in metres: what lies to the side counts three times, what lies behind six. */
export function aheadOf({ min, max }, p, vx, vz) {
  const dx = Math.max(min.x - p.x, 0) + Math.min(max.x - p.x, 0), dz = Math.max(min.z - p.z, 0) + Math.min(max.z - p.z, 0), v = Math.hypot(vx, vz);
  if (!v) return Math.hypot(dx, dz);
  const along = (dx * vx + dz * vz) / v, side = (dx * vz - dz * vx) / v;
  return Math.hypot(along < 0 ? along * 6 : along, side * 3);
}
