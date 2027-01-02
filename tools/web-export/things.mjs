// What stands on the ground, for level_curbs.mjs and curb_check.mjs: lamps, benches, signs, bins and other small things as groups
// of parts that touch, each with its foot. A thing that touches a building, a wall or a stair is part of it. Pure; unit-tested.
// Model frame: x east, y north, z up, metres.

import { cellId, meet, Places, sumCells } from './cells.mjs';

export const PLANT = /^(SW_foliage|SW_blossom|Leaf_|Bark_)/; // by material: they stand on the ground one by one
export const FENCE = /rail|fence|guard|gate|hedge|chain/i; // long things that follow the ground along their length
const SMALL = 4, TOUCH = 0.03, VOXEL = 0.15; // metres: a thing's most in plan; parts this near are one thing; the grid of what is built
const FINE = 3; // squares a metre, in which mark() looks for small parts
const vox = v => Math.floor(v / VOXEL);

/** The box of a list of triangles: [[least, most] in x, y, z]. */
export function boxOf(tris) {
  const b = [0, 1, 2].map(() => [Infinity, -Infinity]);
  for (const t of tris) for (const p of t) for (let k = 0; k < 3; k++) { if (p[k] < b[k][0]) b[k][0] = p[k]; if (p[k] > b[k][1]) b[k][1] = p[k]; }
  return b;
}
export const long = b => Math.max(b[0][1] - b[0][0], b[1][1] - b[1][0]) > SMALL;

/** Collects parts, then tells which of them stand together. */
export class Things {
  constructor() { this.parts = []; this.walls = []; this.built = new Places(); }
  /** A small part, `id` whatever its owner finds it by again. */
  add(id, tris) { this.parts.push({ id, tris, box: boxOf(tris) }); }
  /** Something built that is no small thing (a wall, a floor): what touches it does not stand on the ground. */
  build(tris) { for (const t of tris) this.walls.push(t); }
  // the grid cells of what is built, only in the squares of 1 / FINE metres where a small part is
  mark() {
    const at = new Places(), lo = [], hi = [], keys = [], n0 = Math.floor, { min, max, hypot, ceil } = Math;
    for (const { box: [x, y, z] } of this.parts) for (let i = n0((x[0] - 0.3) * FINE); i <= (x[1] + 0.3) * FINE; i++) for (let j = n0((y[0] - 0.3) * FINE); j <= (y[1] + 0.3) * FINE; j++) {
      const k = at.id(i, j, 0);
      if (k < lo.length) { lo[k] = min(lo[k], z[0]); hi[k] = max(hi[k], z[1]); } else { lo.push(z[0]); hi.push(z[1]); keys.push(cellId(i, j)); }
    }
    const sums = sumCells(keys), far = (p, q) => hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), on = v => n0(v * FINE);
    for (const t of this.walls) {
      const ends = f => [0, 1].map(k => on(f(t[0][k], t[1][k], t[2][k]))), [i0, j0] = ends(min), [i1, j1] = ends(max);
      if (!meet(sums, i0, i1, j0, j1)) continue;
      // rows from a corner to the side that lies across from it, the shortest: a long thin face has few points then
      const sides = [0, 1, 2].map(k => far(t[(k + 1) % 3], t[(k + 2) % 3])), q = sides.indexOf(min(...sides)), a = t[q], b = t[(q + 1) % 3], c = t[(q + 2) % 3], n = max(1, ceil(max(...sides) / VOXEL));
      if (n > 400) continue;
      let la = NaN, lb = NaN, lc = NaN, ci = NaN, cj = NaN, h; // the last cell and the last square, for the points come close together
      for (let i = 0; i <= n; i++) {
        const u = i / n, m = max(1, ceil(sides[q] * u / VOXEL)), x0 = a[0] + (b[0] - a[0]) * u, y0 = a[1] + (b[1] - a[1]) * u, z0 = a[2] + (b[2] - a[2]) * u, dx = (c[0] - b[0]) * u / m, dy = (c[1] - b[1]) * u / m, dz = (c[2] - b[2]) * u / m;
        for (let j = 0; j <= m; j++) {
          const x = x0 + dx * j, y = y0 + dy * j, mx = on(x), my = on(y);
          if (mx !== ci || my !== cj) { ci = mx; cj = my; h = at.get(mx, my, 0); }
          if (h < 0) continue;
          const z = z0 + dz * j; if (z <= lo[h] - VOXEL || z >= hi[h] + VOXEL) continue;
          const u = vox(x), v = vox(y), w = vox(z); if (u !== la || v !== lb || w !== lc) this.built.id(la = u, lb = v, lc = w);
        }
      }
    }
  }
  /** The groups: { ids, box, foot: [x, y, z], fixed: touches something built, or longer than a small thing }. */
  groups() {
    this.mark();
    const up = this.parts.map((_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, cells = new Map();
    this.parts.forEach(({ box: b }, i) => {
      for (let x = Math.floor(b[0][0] - TOUCH); x <= b[0][1] + TOUCH; x++) for (let y = Math.floor(b[1][0] - TOUCH); y <= b[1][1] + TOUCH; y++) {
        const k = `${x} ${y}`, l = cells.get(k);
        if (!l) { cells.set(k, [i]); continue; }
        for (const j of l) if (find(i) !== find(j) && [0, 1, 2].every(k => b[k][0] < this.parts[j].box[k][1] + TOUCH && b[k][1] > this.parts[j].box[k][0] - TOUCH)) up[find(i)] = find(j);
        l.push(i);
      }
    });
    const out = new Map();
    this.parts.forEach((p, i) => { const r = find(i), l = out.get(r); if (l) l.push(p); else out.set(r, [p]); });
    return [...out.values()].map(l => {
      const tris = l.flatMap(p => p.tris), box = boxOf(tris), low = tris.flat().filter(p => p[2] < box[2][0] + 0.1);
      const foot = [0, 1].map(k => (Math.min(...low.map(p => p[k])) + Math.max(...low.map(p => p[k]))) / 2);
      return { ids: l.map(p => p.id), box, foot: [...foot, box[2][0]], fixed: long(box) || this.touches(tris) };
    });
  }
  touches(tris) {
    for (const t of tris) for (const p of t) for (const dx of [-VOXEL, 0, VOXEL]) for (const dy of [-VOXEL, 0, VOXEL]) if (this.built.get(vox(p[0] + dx), vox(p[1] + dy), vox(p[2])) >= 0) return true;
    return false;
  }
}
