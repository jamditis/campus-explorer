// Pure geometry for sweep.mjs: grouping flagged sample points into one finding each, a bed's height over its own
// rim, whether a roof point has walls round it, the distance from a point to a triangle, and what the walker passes
// through (#295). Model frame: x east, y north, z up, metres. Unit-tested from node --test.
import { isSeeThroughSolid } from '../../viewer/cat.js';

/** Sample points ({x, y, ...}) on a grid of `step` metres, grouped by 8-connectivity: [[point, ...], ...]. */
export function clusters(samples, step) {
  const cell = v => Math.round(v / step);
  const at = new Map(); // cell -> every sample in it
  samples.forEach((s, i) => { const k = `${cell(s.x)},${cell(s.y)}`, l = at.get(k); if (l) l.push(i); else at.set(k, [i]); });
  const seen = new Uint8Array(samples.length), out = [];
  for (let i = 0; i < samples.length; i++) {
    if (seen[i]) continue;
    const stack = [i], c = [];
    seen[i] = 1;
    while (stack.length) {
      const j = stack.pop();
      c.push(samples[j]);
      const gx = cell(samples[j].x), gy = cell(samples[j].y);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
        for (const k of at.get(`${gx + dx},${gy + dy}`) ?? []) if (!seen[k]) { seen[k] = 1; stack.push(k); }
      }
    }
    out.push(c);
  }
  return out;
}

/** A cluster's mean plan position, its point with the largest f(point), and the label most of its points carry. */
export function summarize(c, f) {
  const n = c.length;
  const x = c.reduce((s, p) => s + p.x, 0) / n, y = c.reduce((s, p) => s + p.y, 0) / n;
  const top = c.reduce((b, p) => (f(p) > f(b) ? p : b), c[0]);
  const count = new Map();
  for (const p of c) count.set(p.label, (count.get(p.label) ?? 0) + 1);
  const label = [...count].sort((a, b) => b[1] - a[1])[0][0];
  return { x, y, top, label };
}

/** How far a bed (points P, [x, y, z] each) rises over the ground round it: `around` holds [x, y, height] of the
 * ground just outside its rim, and each point is measured against those heights weighted by the inverse square of
 * their distance, so a bed laid over a curved bank is read against the bank. {h, p} for its highest point among
 * those `keep` accepts, or null with fewer than 3 ground points. */
export function humpOverGround(P, around, keep = () => true) {
  if (around.length < 3) return null;
  let best = null;
  for (const p of P) {
    if (!keep(p)) continue;
    let w = 0, g = 0;
    for (const [x, y, z] of around) {
      const d2 = (p[0] - x) ** 2 + (p[1] - y) ** 2;
      if (d2 < 1e-6) { w = 1; g = z; break; }
      w += 1 / d2; g += z / d2;
    }
    const h = p[2] - g / w;
    if (!best || h > best.h) best = { h, p };
  }
  return best;
}

// walls are plan segments [x0, y0, x1, y1, zmin, zmax]; the index holds each one in the WALL_CELL metre cells its
// plan box meets, unless that is more than WALL_SPAN cells (a long sloped face, no use for finding walls nearby)
export const WALL_CELL = 2;
const WALL_SPAN = 400;
// a wall counts under a roof at height z when its top is no more than 1 m under the roof and its foot at least
// 0.2 m under it; a roof point is outside its walls when one of RAYS rays RAY metres long meets none of them
const RAYS = 8, RAY = 80;
const reaches = (s, z) => s[5] >= z - 1.0 && s[4] <= z - 0.2;

/** The cell index of wall segments `segs`: Map 'cx,cy' -> [segment index, ...]. */
export function indexWalls(segs) {
  const cells = new Map();
  segs.forEach((s, id) => {
    const x0 = Math.floor(Math.min(s[0], s[2]) / WALL_CELL), x1 = Math.floor(Math.max(s[0], s[2]) / WALL_CELL);
    const y0 = Math.floor(Math.min(s[1], s[3]) / WALL_CELL), y1 = Math.floor(Math.max(s[1], s[3]) / WALL_CELL);
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > WALL_SPAN) return;
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const k = `${x},${y}`, l = cells.get(k);
      if (l) l.push(id); else cells.set(k, [id]);
    }
  });
  return cells;
}

/** Plan distance from (x, y) to segment s. */
export function segDist(x, y, s) {
  const dx = s[2] - s[0], dy = s[3] - s[1], L = dx * dx + dy * dy;
  const u = L ? Math.max(0, Math.min(1, ((x - s[0]) * dx + (y - s[1]) * dy) / L)) : 0;
  return Math.hypot(x - s[0] - u * dx, y - s[1] - u * dy);
}

/** Whether the ray from (x, y) to (ex, ey) crosses segment s (its start excluded). */
export function crosses(x, y, ex, ey, s) {
  const d = (ex - x) * (s[3] - s[1]) - (ey - y) * (s[2] - s[0]);
  if (!d) return false;
  const u = ((s[0] - x) * (s[3] - s[1]) - (s[1] - y) * (s[2] - s[0])) / d;
  const v = ((s[0] - x) * (ey - y) - (s[1] - y) * (ex - x)) / d;
  return u > 0 && u <= 1 && v >= 0 && v <= 1;
}

/** Plan distance from (x, y) to the nearest wall that reaches a roof at height z, within 2 cells; Infinity for none. */
export function nearestWall(x, y, z, segs, cells) {
  let best = Infinity;
  const cx = Math.floor(x / WALL_CELL), cy = Math.floor(y / WALL_CELL);
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (const id of cells.get(`${cx + i},${cy + j}`) ?? []) {
    if (reaches(segs[id], z)) best = Math.min(best, segDist(x, y, segs[id]));
  }
  return best;
}

/** Whether a roof point (x, y, z) is outside its walls: a ray in one of RAYS directions meets no wall that reaches
 * it. */
export function outside(x, y, z, segs, cells) {
  for (let k = 0; k < RAYS; k++) {
    const dx = Math.cos(k * 2 * Math.PI / RAYS), dy = Math.sin(k * 2 * Math.PI / RAYS);
    const ex = x + RAY * dx, ey = y + RAY * dy;
    let hit = false;
    const seen = new Set();
    // walk the ray a cell at a time, reading the cells round it
    for (let q = 0; q <= RAY / WALL_CELL && !hit; q++) {
      const cx = Math.floor((x + WALL_CELL * q * dx) / WALL_CELL), cy = Math.floor((y + WALL_CELL * q * dy) / WALL_CELL);
      for (let i = -1; i <= 1 && !hit; i++) for (let j = -1; j <= 1 && !hit; j++) {
        for (const id of cells.get(`${cx + i},${cy + j}`) ?? []) {
          if (seen.has(id)) continue;
          seen.add(id);
          if (reaches(segs[id], z) && crosses(x, y, ex, ey, segs[id])) { hit = true; break; }
        }
      }
    }
    if (!hit) return true;
  }
  return false;
}

/** Distance from point p to triangle [a, b, c] (closest point by Voronoi region, Ericson 5.1.5). */
export function pointTriangle(p, [a, b, c]) {
  const sub = (u, v) => [u[0] - v[0], u[1] - v[1], u[2] - v[2]];
  const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a);
  const d1 = dot(ab, ap), d2 = dot(ac, ap);
  if (d1 <= 0 && d2 <= 0) return Math.hypot(...ap);
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp);
  if (d3 >= 0 && d4 <= d3) return Math.hypot(...bp);
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) {
    const v = d1 / (d1 - d3);
    return Math.hypot(ap[0] - v * ab[0], ap[1] - v * ab[1], ap[2] - v * ab[2]);
  }
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp);
  if (d6 >= 0 && d5 <= d6) return Math.hypot(...cp);
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) {
    const w = d2 / (d2 - d6);
    return Math.hypot(ap[0] - w * ac[0], ap[1] - w * ac[1], ap[2] - w * ac[2]);
  }
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
    const w = (d4 - d3) / ((d4 - d3) + (d5 - d6));
    return Math.hypot(p[0] - (b[0] + w * (c[0] - b[0])), p[1] - (b[1] + w * (c[1] - b[1])), p[2] - (b[2] + w * (c[2] - b[2])));
  }
  const den = 1 / (va + vb + vc), v = vb * den, w = vc * den;
  return Math.hypot(p[0] - (a[0] + ab[0] * v + ac[0] * w), p[1] - (a[1] + ab[1] * v + ac[1] * w), p[2] - (a[2] + ab[2] * v + ac[2] * w));
}

/** Whether the walker passes through a primitive, as the viewer's collision leaves it out (look.js tile materials,
 * world.js collect): glass, and see-through textured parts that are not drawn as leaves. Fence fabric and netting
 * (cat.isSeeThroughSolid), decals and baked cutouts stay solid. `alpha` is the glTF alpha mode, `tex` whether the
 * material has a base colour texture. */
export function passable({ mat, cat, node, alpha, tex, cutout }) {
  if (cat === 'decal' || cutout) return false;
  if (alpha === 'MASK' || (alpha === 'BLEND' && tex)) return !/bark|leaf|tree|shrub|hedge/i.test(`${cat} ${mat} ${node}`);
  return alpha === 'BLEND' && !isSeeThroughSolid(mat, cat);
}
