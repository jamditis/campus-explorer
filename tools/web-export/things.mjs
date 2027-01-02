// What stands on the ground, for level_curbs.mjs and curb_check.mjs: lamps, benches, signs, bins and other small things as groups
// of parts that touch, each with its foot. A thing that touches a building, a wall or a stair is part of it. Pure; unit-tested.
// Model frame: x east, y north, z up, metres.

export const PLANT = /^(SW_foliage|SW_blossom|Leaf_|Bark_)/; // by material: they stand on the ground one by one
export const FENCE = /rail|fence|guard|gate|hedge|chain/i; // long things that follow the ground along their length
const SMALL = 4, TOUCH = 0.03, VOXEL = 0.15; // metres: a thing's most in plan; parts this near are one thing; the grid of what is built
const FINE = 3; // squares a metre, in which mark() looks for small parts
const vox = (x, y, z) => (Math.floor(x / VOXEL) + 1e5) * 4e10 + (Math.floor(y / VOXEL) + 1e5) * 2e5 + Math.floor(z / VOXEL) + 5e4;

/** The box of a list of triangles: [[least, most] in x, y, z]. */
export function boxOf(tris) {
  const b = [0, 1, 2].map(() => [Infinity, -Infinity]);
  for (const t of tris) for (const p of t) for (let k = 0; k < 3; k++) { if (p[k] < b[k][0]) b[k][0] = p[k]; if (p[k] > b[k][1]) b[k][1] = p[k]; }
  return b;
}
export const long = b => Math.max(b[0][1] - b[0][0], b[1][1] - b[1][0]) > SMALL;

/** Collects parts, then tells which of them stand together. */
export class Things {
  constructor() { this.parts = []; this.walls = []; this.built = new Set(); }
  /** A small part, `id` whatever its owner finds it by again. */
  add(id, tris) { this.parts.push({ id, tris, box: boxOf(tris) }); }
  /** Something built that is no small thing (a wall, a floor): what touches it does not stand on the ground. */
  build(tris) { for (const t of tris) this.walls.push(t); }
  // the grid cells of what is built, only in the squares of 1 / FINE metres where a small part is
  mark() {
    const at = new Map(), n0 = Math.floor;
    for (const { box: [x, y, z] } of this.parts) for (let i = n0((x[0] - 0.3) * FINE); i <= (x[1] + 0.3) * FINE; i++) for (let j = n0((y[0] - 0.3) * FINE); j <= (y[1] + 0.3) * FINE; j++) {
      const k = i * 1e6 + j, h = at.get(k);
      if (h) { h[0] = Math.min(h[0], z[0]); h[1] = Math.max(h[1], z[1]); } else at.set(k, [...z]);
    }
    const hit = (i, j, lo, hi) => { const h = at.get(i * 1e6 + j); return h !== undefined && hi > h[0] - VOXEL && lo < h[1] + VOXEL; };
    const { min, max, hypot } = Math, far = (p, q) => hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
    for (const [a, b, c] of this.walls) {
      const x1 = max(a[0], b[0], c[0]) * FINE, y0 = min(a[1], b[1], c[1]) * FINE, y1 = max(a[1], b[1], c[1]) * FINE, z0 = min(a[2], b[2], c[2]), z1 = max(a[2], b[2], c[2]);
      let any = false;
      for (let i = n0(min(a[0], b[0], c[0]) * FINE); i <= x1 && !any; i++) for (let j = n0(y0); j <= y1 && !any; j++) any = hit(i, j, z0, z1);
      if (!any) continue;
      const n = max(1, Math.ceil(max(far(a, b), far(b, c), far(c, a)) / VOXEL));
      if (n > 400) continue;
      const [ax, ay, az] = a, bx = b[0] - ax, by = b[1] - ay, bz = b[2] - az, cx = c[0] - ax, cy = c[1] - ay, cz = c[2] - az;
      let last = NaN, ci = NaN, cj = NaN, h; // the last cell and the last square, for the points come close together
      for (let i = 0; i <= n; i++) for (let j = 0, u = i / n; j <= n - i; j++) {
        const v = j / n, x = ax + bx * u + cx * v, y = ay + by * u + cy * v, mx = n0(x * FINE), my = n0(y * FINE);
        if (mx !== ci || my !== cj) { ci = mx; cj = my; h = at.get(mx * 1e6 + my); }
        if (h === undefined) continue;
        const z = az + bz * u + cz * v; if (z <= h[0] - VOXEL || z >= h[1] + VOXEL) continue;
        const k = vox(x, y, z); if (k !== last) this.built.add(last = k);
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
    for (const t of tris) for (const p of t) for (const dx of [-VOXEL, 0, VOXEL]) for (const dy of [-VOXEL, 0, VOXEL]) if (this.built.has(vox(p[0] + dx, p[1] + dy, p[2]))) return true;
    return false;
  }
}
