// Pure. What of the old terrain hangs loose over the ground, and the scraps of the first model's ground between newer areas (loose_ground.mjs). The old terrain of the campus (one LiDAR
// mesh of the whole site) is cut wherever newer ground took its place, and a few pieces are left in the air at the cuts.
import { upness } from './pave.mjs';

export const OLD = /^(Terrain_LiDAR|North_terrain)/; // the old terrain's meshes
export const TILES = /^(\w+_)?(t_-?\d+_-?\d+|context)\.glb$/; // the campus's tiles, with any prefix (\w takes underscores too)
export const APRON = /^WS60_terrain_edge_apron/; // the slope that closed the old terrain's edge
const LONG = 10, THIN = 0.5; // metres: a thread is longer and thinner than these
const AIR = 1; // metres of air under a thread
const OUT = 0.6; // metres out from a thread where ground at its own height is looked for
const STEEP = 0.5, TALL = 0.6; // a sheet stands steeper than 60 degrees and its top is more than 0.6 m over the ground on each side
const BESIDE = [0.25, 0.6], UNDER = 0.25; // metres out from a sheet on each side, and how far the ground there lies under its middle

/**
 * Why triangle a, b, c (model frame) of the old terrain is loose, or null. `ground(x, y)`: every ground [height, mesh name] there.
 *  thread: some metres long, some centimetres wide, over air, with no ground at its height beside it.
 *   ground_edges.mjs hung a wall of grass down from each side.
 *  sheet: stands up, with lower ground on both sides.
 */
export function loose(a, b, c, ground) {
  const T = [a, b, c], mid = [0, 1, 2].map(k => (a[k] + b[k] + c[k]) / 3), up = Math.abs(upness(a, b, c));
  const run = Math.max(...T.map((p, i) => Math.hypot(p[0] - T[(i + 1) % 3][0], p[1] - T[(i + 1) % 3][1])));
  if (up < STEEP) {
    const over = Math.min(mid[2] - UNDER, Math.max(a[2], b[2], c[2]) - TALL);
    const u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2]], l = Math.hypot(...n);
    if (!l) return null;
    const lower = d => { const g = ground(mid[0] + n[0] / l * d, mid[1] + n[1] / l * d); return g.length > 0 && g.every(([z]) => z < over); };
    return BESIDE.every(d => lower(d) && lower(-d)) ? 'sheet' : null;
  }
  const area = Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2;
  if (run <= LONG || 2 * area / run >= THIN) return null;
  // a thread can start on the ground and run out over a place with none: look along it. With ground at its own height
  // beside it, it is a narrow strip of that ground, and without it there is a crack.
  const i = T.findIndex((p, i) => Math.hypot(p[0] - T[(i + 1) % 3][0], p[1] - T[(i + 1) % 3][1]) === run), p = T[i], q = T[(i + 1) % 3];
  const side = [(q[1] - p[1]) / run * OUT, (p[0] - q[0]) / run * OUT];
  const air = m => { const z = ground(m[0], m[1]).map(([h]) => h).filter(h => h < m[2] - 0.02); return z.length > 0 && m[2] - Math.max(...z) >= AIR; };
  const level = (m, s) => ground(m[0] + s * side[0], m[1] + s * side[1]).some(([h]) => Math.abs(h - m[2]) < AIR);
  return [mid, ...[0.25, 0.5, 0.75].map(k => p.map((v, j) => v + (q[j] - v) * k))].some(m => air(m) && !level(m, 1) && !level(m, -1)) ? 'thread' : null;
}

/** Whether triangle a, b, c of the old terrain's apron hangs over newer ground: other ground lies at every metre of it, and
 *  somewhere that ground is lower. Taken out, it leaves no gap. `ground(x, y)` as above. */
export function overhangs(a, b, c, ground) {
  const n = Math.max(4, Math.ceil(Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(b[0] - c[0], b[1] - c[1]), Math.hypot(c[0] - a[0], c[1] - a[1]))));
  let hangs = false;
  for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) {
    const u = (i + 0.01) / (n + 0.03), v = (j + 0.01) / (n + 0.03), [x, y, z] = a.map((p, k) => p * u + b[k] * v + c[k] * (1 - u - v));
    const other = ground(x, y).filter(([, name]) => !APRON.test(name)).map(([h]) => h);
    if (!other.length) return false;
    hangs ||= z - Math.max(...other) > UNDER;
  }
  return hangs;
}

export const FIRST = /^(n_)?t_-?\d+_-?\d+\.glb$/; // the tiles of the first model, which newer areas replaced nearly whole
const SCRAP = 0.5, SLIM = 0.15; // square metres of a scrap, and its metres across

/**
 * The scraps of the first model's ground: what is left where the outlines of two newer areas do not quite meet. `tris`: all its triangles,
 * of every tile, three corners each (model frame). Corners within a centimetre are one, so a piece that a tile's edge cuts stays whole.
 * @returns {boolean[]} for each triangle, whether it belongs to a loose piece that is small and slim
 */
export function scraps(tris) {
  const ids = new Map(), up = [], find = a => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; };
  const id = p => { const k = p.map(v => Math.round(v * 100)).join(); if (!ids.has(k)) { ids.set(k, up.length); up.push(up.length); } return ids.get(k); };
  const root = tris.map(t => { const [a, b, c] = t.map(id); up[find(a)] = find(b); up[find(b)] = find(c); return a; }), pieces = new Map();
  tris.forEach(([a, b, c], i) => {
    const r = find(root[i]), u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]), area = Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2;
    if (!pieces.has(r)) pieces.set(r, { area: 0, box: [Infinity, Infinity, -Infinity, -Infinity] }); const o = pieces.get(r); o.area += area;
    for (const [x, y] of [a, b, c]) o.box = [Math.min(o.box[0], x), Math.min(o.box[1], y), Math.max(o.box[2], x), Math.max(o.box[3], y)];
  });
  return root.map(r => { const { area, box: [x0, y0, x1, y1] } = pieces.get(find(r)); return area < SCRAP && area < SLIM * Math.hypot(x1 - x0, y1 - y0); });
}
