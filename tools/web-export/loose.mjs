// Pure. What of the old terrain hangs loose over the ground (loose_ground.mjs). The old terrain of the campus (one LiDAR
// mesh of the whole site) is cut wherever newer ground took its place, and a few pieces are left in the air at the cuts.
import { upness } from './pave.mjs';

export const OLD = /^(Terrain_LiDAR|North_terrain)/; // the old terrain's meshes
const NEW = /lawn|^SW_ground_|patch/; // ground that took its place (a seam fill is no ground: it hangs below an edge of the old terrain)
const LONG = 10, THIN = 0.5; // metres: a thread is longer and thinner than these
const AIR = 1; // metres of air under a thread or a flap
const OUT = 0.6; // metres out from a thread where ground at its own height is looked for
const STEEP = 0.5, TALL = 0.6; // a sheet stands steeper than 60 degrees and its top is more than 0.6 m over the ground on each side
const BESIDE = [0.25, 0.6], UNDER = 0.25; // metres out from a sheet on each side, and how far the ground there lies under its middle

/**
 * Why triangle a, b, c (model frame) of the old terrain is loose, or null. `ground(x, y)`: every [height, mesh name] there.
 *  thread: some metres long, some centimetres wide, over air, with no ground at its height beside it. ground_edges.mjs hung a wall of grass down from each side.
 *  flap: over air, with newer ground under it and nothing above.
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
  const at = p => ground(p[0], p[1]).filter(([z]) => Math.abs(z - p[2]) > 0.02), below = (p, g) => g.filter(([z]) => z < p[2]);
  const air = (p, g = below(p, at(p))) => g.length > 0 && p[2] - Math.max(...g.map(([z]) => z)) >= AIR;
  if (run > LONG && 2 * area / run < THIN) { // a thread can start on the ground and run out over a place with none: look along it
    const i = T.findIndex((p, i) => Math.hypot(p[0] - T[(i + 1) % 3][0], p[1] - T[(i + 1) % 3][1]) === run), p = T[i], q = T[(i + 1) % 3];
    const side = [(q[1] - p[1]) / run * OUT, (p[0] - q[0]) / run * OUT];
    const level = (m, s) => ground(m[0] + s * side[0], m[1] + s * side[1]).some(([z]) => Math.abs(z - m[2]) < AIR);
    // ground at its own height beside it: a narrow strip of that ground, and without it there is a crack
    const free = m => air(m) && !level(m, 1) && !level(m, -1);
    if ([mid, ...[0.25, 0.5, 0.75].map(k => p.map((v, j) => v + (q[j] - v) * k))].some(free)) return 'thread';
  }
  const here = at(mid), under = below(mid, here);
  if (!air(mid, under)) return null;
  return here.length === under.length && under.every(([, name]) => NEW.test(name) && !OLD.test(name)) ? 'flap' : null;
}
