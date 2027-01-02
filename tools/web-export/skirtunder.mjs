// Pure. The coarse far ground (skirt.glb) goes under a finer patch of terrain that a tile lays over it: skirt_under.mjs reads and writes the files.

/** Metres that the far ground goes under the patch where it is less than CLEAR under it: more, for the heights in its file have steps of up to 6 cm. */
export const DEEP = 0.15, CLEAR = 0.05;
/** Metres under the patch below which no corner goes: one far from the place that is covered would fall deep. */
export const LOWEST = 1.5;
/** Metres over the patch up to which the far ground is the same ground: what stands higher is another thing. */
export const REACH = 3;
const CELL = 4, PASSES = 40;
/** Patches of terrain from the laser scan inside the campus, by the names of their meshes. An apron at the edge of the terrain dips under the far ground on purpose. */
export const isPatch = name => /_(LiDAR|3DEP)_/i.test(`${name}_`) && /patch|fill/i.test(name) && !/apron|skirt|edge/i.test(name);

/**
 * Lowers the corners P ([x, y, height], changed in place) of the triangles `tris` until each lies CLEAR under every place of `spots` ([x, y, height]: the
 * patch). Only corners that lie over the patch move (`top(x, y)`: its height, null beside it), so the rest of the land stays; corners at one
 * place move together, and no slit opens. Returns { moved, most, left, worst }: corners, metres, spots that stay covered
 * (a corner beside the patch holds the land there), and metres over the patch.
 */
export function sinkUnder(P, tris, spots, top) {
  const was = P.map(p => p[2]), twins = new Map(), cells = new Map();
  P.forEach((p, i) => { const k = p.map(v => Math.round(v * 1e3)).join(); if (!twins.has(k)) twins.set(k, []); twins.get(k).push(i); });
  const group = []; for (const all of twins.values()) for (const i of all) group[i] = all;
  const floor = P.map(([x, y, z]) => { const t = top(x, y); return t !== null && z - t < REACH ? t - LOWEST : Infinity; }), free = P.map((p, i) => p[2] > floor[i]); // the corners that may go, and how low
  for (const s of spots) { const k = `${Math.floor(s[0] / CELL)},${Math.floor(s[1] / CELL)}`; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(s); }
  const pairs = []; // [corners, weights, height to stay under]
  for (let t = 0; t < tris.length; t += 3) {
    const ids = [tris[t], tris[t + 1], tris[t + 2]], [a, b, c] = ids.map(i => P[i]), det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(det) < 1e-9 || !ids.some(i => free[i])) continue;
    const lo = [0, 1].map(k => Math.floor(Math.min(a[k], b[k], c[k]) / CELL)), hi = [0, 1].map(k => Math.floor(Math.max(a[k], b[k], c[k]) / CELL));
    for (let i = lo[0]; i <= hi[0]; i++) for (let j = lo[1]; j <= hi[1]; j++) for (const s of cells.get(`${i},${j}`) ?? []) {
      const u = ((b[1] - c[1]) * (s[0] - c[0]) + (c[0] - b[0]) * (s[1] - c[1])) / det, v = ((c[1] - a[1]) * (s[0] - c[0]) + (a[0] - c[0]) * (s[1] - c[1])) / det, w = 1 - u - v;
      if (u < -1e-6 || v < -1e-6 || w < -1e-6) continue;
      const over = u * a[2] + v * b[2] + w * c[2] - s[2]; if (over > -CLEAR && over < REACH) pairs.push([ids, [u, v, w], s[2] - DEEP]);
    }
  }
  const over = ([ids, w, most]) => ids.reduce((z, i, k) => z + w[k] * P[i][2], 0) - most;
  for (let n = 0, again = true; again && n < PASSES; n++) {
    again = false;
    for (const q of pairs) {
      const up = over(q); if (up < DEEP - CLEAR) continue;
      const [ids, w] = q, sum = ids.reduce((s, i, k) => s + (free[i] ? w[k] * w[k] : 0), 0); if (sum < 1e-3) continue;
      again = true; ids.forEach((i, k) => { if (free[i]) { const z = Math.max(floor[i], P[i][2] - up * w[k] / sum); for (const j of group[i]) P[j][2] = z; free[i] = z > floor[i]; } });
    }
  }
  const down = P.map((p, i) => was[i] - p[2]);
  return { moved: down.filter(d => d > 1e-4).length, most: down.reduce((a, d) => Math.max(a, d), 0), left: pairs.filter(q => over(q) > DEEP).length, worst: pairs.reduce((a, q) => Math.max(a, over(q) - DEEP), 0) };
}
