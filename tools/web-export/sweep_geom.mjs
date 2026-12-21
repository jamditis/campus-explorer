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
// 0.2 m under it; a roof point is outside its walls when one of RAYS rays, each run to the edge of the indexed
// walls, meets none of them
const RAYS = 8;
const reaches = (s, z) => s[5] >= z - 1.0 && s[4] <= z - 0.2;
// a cell's key, a number (a string key slows the long rays)
const wallKey = (x, y) => (x + 1e5) * 4e5 + y + 1e5;

/** The cell index of wall segments `segs`: Map cell key -> [segment index, ...], with `extent` [x0, y0, x1, y1] the
 * plan box of the indexed segments. */
export function indexWalls(segs) {
  const cells = new Map(), e = [Infinity, Infinity, -Infinity, -Infinity];
  cells.extent = e;
  segs.forEach((s, id) => {
    const x0 = Math.floor(Math.min(s[0], s[2]) / WALL_CELL), x1 = Math.floor(Math.max(s[0], s[2]) / WALL_CELL);
    const y0 = Math.floor(Math.min(s[1], s[3]) / WALL_CELL), y1 = Math.floor(Math.max(s[1], s[3]) / WALL_CELL);
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > WALL_SPAN) return;
    e[0] = Math.min(e[0], s[0], s[2]); e[1] = Math.min(e[1], s[1], s[3]); e[2] = Math.max(e[2], s[0], s[2]); e[3] = Math.max(e[3], s[1], s[3]);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const k = wallKey(x, y), l = cells.get(k);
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
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (const id of cells.get(wallKey(cx + i, cy + j)) ?? []) {
    if (reaches(segs[id], z)) best = Math.min(best, segDist(x, y, segs[id]));
  }
  return best;
}

/** Whether a roof point (x, y, z) is outside its walls: a ray in one of RAYS directions meets no wall that reaches
 * it. */
export function outside(x, y, z, segs, cells) {
  const e = cells.extent;
  // how far a ray runs along (d) from v before it leaves [lo, hi]
  const run = (v, lo, hi, d) => (d > 1e-9 ? (hi - v) / d : d < -1e-9 ? (lo - v) / d : Infinity);
  for (let k = 0; k < RAYS; k++) {
    const dx = Math.cos(k * 2 * Math.PI / RAYS), dy = Math.sin(k * 2 * Math.PI / RAYS);
    // to the far side of every indexed wall, so a long building's far wall is reached
    const ray = Math.max(0, Math.min(run(x, e[0], e[2], dx), run(y, e[1], e[3], dy))) + WALL_CELL;
    const ex = x + ray * dx, ey = y + ray * dy;
    let hit = false;
    const seen = new Set();
    // walk the cells the ray passes through (Amanatides and Woo): a wall it crosses is filed in the cell of the crossing
    let cx = Math.floor(x / WALL_CELL), cy = Math.floor(y / WALL_CELL);
    const sx = dx > 0 ? 1 : -1, sy = dy > 0 ? 1 : -1;
    const stepX = Math.abs(dx) > 1e-9 ? WALL_CELL / Math.abs(dx) : Infinity, stepY = Math.abs(dy) > 1e-9 ? WALL_CELL / Math.abs(dy) : Infinity;
    let tx = stepX === Infinity ? Infinity : ((cx + (dx > 0 ? 1 : 0)) * WALL_CELL - x) / dx;
    let ty = stepY === Infinity ? Infinity : ((cy + (dy > 0 ? 1 : 0)) * WALL_CELL - y) / dy;
    for (;;) {
      for (const id of cells.get(wallKey(cx, cy)) ?? []) {
        if (seen.has(id)) continue;
        seen.add(id);
        if (reaches(segs[id], z) && crosses(x, y, ex, ey, segs[id])) { hit = true; break; }
      }
      if (hit || Math.min(tx, ty) > ray) break;
      if (tx < ty) { cx += sx; tx += stepX; } else { cy += sy; ty += stepY; }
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

/** The nearest a part (triangles `tris`, [a, b, c] each) comes to other triangles. `near(lo, hi)` gives the other
 * triangles filed in the cells the box lo..hi meets. First the part's corners, edge middles and centroids against
 * the triangles within 1 m of each, stopping under `stop`; then, if that leaves it over `reach` away, the corners of
 * the triangles within `reach` of each of its own triangles against that triangle, so a face resting on a post or an
 * edge on a face counts as contact. Infinity when nothing is near. */
export function partGap(tris, near, stop = 0.02, reach = 0.15) {
  let best = Infinity;
  const mid = (u, v) => [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2, (u[2] + v[2]) / 2], done = new Set();
  for (const [a, b, c] of tris) {
    // a corner shared by several triangles (the same array) is read once
    const ps = [a, b, c].filter(p => !done.has(p) && done.add(p));
    ps.push(mid(a, b), mid(b, c), mid(c, a), [(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3]);
    for (const p of ps) {
      for (const t of near(p.map(v => v - 1), p.map(v => v + 1))) best = Math.min(best, pointTriangle(p, t));
      if (best < stop) return best;
    }
  }
  if (best <= reach) return best;
  for (const T of tris) {
    const lo = [0, 1, 2].map(q => Math.min(T[0][q], T[1][q], T[2][q]) - reach), hi = [0, 1, 2].map(q => Math.max(T[0][q], T[1][q], T[2][q]) + reach);
    for (const t of near(lo, hi)) for (const p of t) best = Math.min(best, pointTriangle(p, T));
    if (best < stop) return best;
  }
  return best;
}

// a 4x4 column-major matrix from an instance's translation, rotation (quaternion x, y, z, w) and scale, and the
// product of two (as tools/evidence/dump_tiles.mjs)
const trs = (t, q, s) => {
  const [x, y, z, w] = q, [sx, sy, sz] = s;
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0, 2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, t[0], t[1], t[2], 1];
};
const compose = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };

/** The lowest point, in the model frame, of an instanced mesh (`local`, flat x, y, z in the viewer frame: y up) under
 * its node's world matrix `w` and one instance's translation t, rotation q and scale s; null for no points. With a
 * `reach` (metres), only points that far or less across from the mesh's own vertical axis count: a tree's trunk, not
 * a drooping branch that hangs lower beside it (#307). A mesh with no point that near keeps its lowest point. */
export function instanceLow(local, w, t, q = [0, 0, 0, 1], s = [1, 1, 1], reach = Infinity) {
  const m = compose(w, trs(t, q, s));
  let lo = null, near = null;
  for (let i = 0; i < local.length; i += 3) {
    const x = local[i], y = local[i + 1], z = local[i + 2];
    const up = m[1] * x + m[5] * y + m[9] * z + m[13];
    const p = () => [m[0] * x + m[4] * y + m[8] * z + m[12], -(m[2] * x + m[6] * y + m[10] * z + m[14]), up];
    if (!lo || up < lo[2]) lo = p();
    // across from the axis: the point's offset from the axis, x and z in the mesh's frame, as the world sees it
    if (reach !== Infinity && (!near || up < near[2]) && Math.hypot(m[0] * x + m[8] * z, m[2] * x + m[10] * z) <= reach) near = p();
  }
  return near ?? lo;
}

/** The lowest point of flat model-frame points P (x, y, z up) within `reach` metres across from the vertical through
 * (ax, ay): a plain tree's trunk base, as instanceLow does for an instance (#307). No point that near: the lowest
 * point; no points: null. */
export function axisLow(P, ax, ay, reach) {
  let lo = null, near = null;
  for (let i = 0; i < P.length; i += 3) {
    const p = [P[i], P[i + 1], P[i + 2]];
    if (!lo || p[2] < lo[2]) lo = p;
    if ((!near || p[2] < near[2]) && Math.hypot(p[0] - ax, p[1] - ay) <= reach) near = p;
  }
  return near ?? lo;
}

/**
 * Grid points (every `step` metres) over the paving index's triangles where the other index's top lies `lo` to `hi`
 * metres under the paving's top: { x, y, z (paving), gap, label (of the other surface) }. Each grid point once;
 * `inBox(x, y)` keeps a sweep to its region. `paving`: { t: [[a, b, c]], top(x, y) }; `other`: { at(x, y) -> [z, label] }.
 */
export function gapSamples(paving, other, lo, hi, inBox, step = 0.5) {
  const out = [], done = new Set();
  for (const [a, b, c] of paving.t) {
    const x0 = Math.ceil(Math.min(a[0], b[0], c[0]) / step), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / step);
    const y0 = Math.ceil(Math.min(a[1], b[1], c[1]) / step), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / step);
    for (let gx = x0; gx <= x1; gx++) for (let gy = y0; gy <= y1; gy++) {
      const k = `${gx},${gy}`, x = gx * step, y = gy * step;
      if (done.has(k) || !inBox(x, y)) continue;
      const pz = paving.top(x, y);
      if (pz === null) continue;
      done.add(k);
      const [oz, label] = other.at(x, y);
      if (oz === null) continue;
      const gap = pz - oz;
      if (gap >= lo && gap <= hi) out.push({ x, y, z: pz, gap, label });
    }
  }
  return out;
}

/**
 * A trench beside a paving edge at height z: `ground` is the soft ground's height at distances out from the edge,
 * [[d, g]] nearest first (g null where there is none). A trench drops at least 0.15 m under the edge, steeper than
 * 1 in 2 on the way down to its low point, and rises again further out by at least 0.15 m and at least half its depth:
 * { depth, at (its low point's distance), rise }. A deck's edge over the ground far under it does not come back. A
 * bank that only falls away is edge_over_ground's, not a trench. Null for none (#307).
 */
export function trench(z, ground) {
  const g = ground.filter(([, h]) => h !== null && h !== undefined);
  if (!g.length) return null;
  let k = 0;
  for (let i = 1; i < g.length; i++) if (g[i][1] < g[k][1]) k = i;
  const [at, low] = g[k], depth = z - low;
  if (depth < 0.15 || depth / at <= 0.5) return null;
  const rise = Math.max(-Infinity, ...g.slice(k + 1).map(([, h]) => h)) - low;
  return rise >= Math.max(0.15, depth / 2) ? { depth, at, rise } : null;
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

// ---- roofs as cells of S metres: what stands under them (tree_walls.mjs) ----
const S = 0.25, cell = (i, j) => (i + 40000) * 100000 + j + 40000;
/** Adds the triangle a, b, c to the Map `top` (cell -> [highest z, name]) when it is flatter than about 66 degrees. */
export function addTop(top, a, b, c, name) {
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  const det = ux * vy - uy * vx, l = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, det);
  if (l < 1e-6 || Math.abs(det) / l < 0.4) return; // either side up: imported roofs are not all wound up
  const i1 = Math.max(a[0], b[0], c[0]), j0 = Math.ceil(Math.min(a[1], b[1], c[1]) / S), j1 = Math.max(a[1], b[1], c[1]);
  for (let i = Math.ceil(Math.min(a[0], b[0], c[0]) / S); i * S <= i1; i++) for (let j = j0; j * S <= j1; j++) {
    const X = i * S - a[0], Y = j * S - a[1], r = (X * vy - Y * vx) / det, q = (ux * Y - uy * X) / det;
    if (r < 0 || q < 0 || r + q > 1) continue;
    const z = a[2] + r * uz + q * vz, k = cell(i, j), o = top.get(k);
    if (!o || z > o[0]) top.set(k, [z, name]);
  }
}
/**
 * The share of a tree's points that lie inside a building: under a roof 2.5 m or more over the tree's foot, and at least
 * 1 m in from that roof's edge on all four sides (an eave over a branch is no fault). Returns { share, name }.
 */
export function shareUnderRoof(points, foot, top) {
  const high = (i, j) => { const o = top.get(cell(i, j)); return o && o[0] > foot + 2.5 ? o : null; };
  let n = 0; const names = {};
  for (const [x, y, z] of points) {
    const i = Math.round(x / S), j = Math.round(y / S), o = high(i, j);
    if (!o || z > o[0] - 0.2 || ![[4, 0], [-4, 0], [0, 4], [0, -4]].every(([a, b]) => high(i + a, j + b))) continue;
    n++; names[o[1]] = (names[o[1]] ?? 0) + 1;
  }
  return { share: n / (points.length || 1), name: Object.entries(names).sort((a, b) => b[1] - a[1])[0]?.[0] };
}

/**
 * Holes in the ground: grid points (step metres) in the plan box [x0, y0, x1, y1] where `top(x, y)` (the highest
 * ground, paving or built top there, or null) finds nothing, but finds ground within `ring` metres on each of the four
 * sides. The viewer shows the clear colour through such a hole: a white floor in a pit, a gap along a seam (#307).
 * Returns [{ x, y, z }], z the mean height of the ground found round it.
 */
export function holes(top, [x0, y0, x1, y1], ring = 4, step = 0.5) {
  const out = [], dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  for (let gx = Math.ceil(x0 / step); gx * step <= x1; gx++) for (let gy = Math.ceil(y0 / step); gy * step <= y1; gy++) {
    const x = gx * step, y = gy * step;
    if (top(x, y) !== null) continue;
    let sum = 0;
    const ringed = dirs.every(([dx, dy]) => {
      for (let d = step; d <= ring; d += step) { const z = top(x + d * dx, y + d * dy); if (z !== null) { sum += z; return true; } }
      return false;
    });
    if (ringed) out.push({ x, y, z: sum / 4 });
  }
  return out;
}

// the eight compass directions as unit vectors
const DIRS8 = [0, 1, 2, 3, 4, 5, 6, 7].map(k => [Math.cos(k * Math.PI / 4), Math.sin(k * Math.PI / 4)]);

/**
 * Pits in the lawn: grid points (step metres) in the plan box [x0, y0, x1, y1] where the soft ground `soft(x, y)` is
 * the top surface (`top(x, y)` no more than 5 cm over it) and the open ground `open(x, y)` (lawn or paving with no
 * floor or roof over it) stands at least `depth` metres higher `ring` metres away in at least six of eight
 * directions: a long gap blocks only the two along it. A seam gap between two sources' ground shows the terrain far
 * under it this way (#307: a pit by Schmitt Hall, its sides the banks hung from the open edges). A slope is higher on
 * one side only. Returns [{ x, y, z }].
 */
export function pits(soft, top, open, [x0, y0, x1, y1], ring = 3, depth = 0.4, step = 0.5) {
  const out = [];
  for (let gx = Math.ceil(x0 / step); gx * step <= x1; gx++) for (let gy = Math.ceil(y0 / step); gy * step <= y1; gy++) {
    const x = gx * step, y = gy * step, z = soft(x, y);
    if (z === null || top(x, y) > z + 0.05) continue;
    const higher = DIRS8.filter(([dx, dy]) => { const h = open(x + ring * dx, y + ring * dy); return h !== null && h - z >= depth; });
    if (higher.length >= 6) out.push({ x, y, z });
  }
  return out;
}
