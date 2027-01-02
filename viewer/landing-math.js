// Pure. Where a walker can be put down (landing.js): the public walks before a building, and whether a spot is shut in. The
// model is asked through functions, so node --test needs no three.
import { CROSSING, STEEP, STEPS, STREET } from './route-math.js';

export const SEE_M = 3.5; // metres: a wall nearer than this is all that the walker would see
export const WALKS_M = 45; // metres: how far from the building a walk is looked for
const VIEW_M = 6.5; // metres: from nearer than this a front fills a phone's picture
const EVERY = 2; // metres from one spot on a walk to the next
const ROAD_M = 8; // metres that a walk beside a street may be farther off than the street itself
const AWAY_M = 25, CELLS = 500, RISE = 0.7, DROP = 3; // metres on foot that prove a way out; spots looked at; the highest step up and down

/**
 * Spots on the walking paths of `graph` (route-math.js parsePaths) round (x, z), the nearest first: [{ x, z, far, road }]. No stairs, no
 * steep way and no crossing; `road`: the path is the street itself. `toward`: only on this side of (x, z), a bearing in radians, within `spread`.
 */
export function walksNear(graph, x, z, { reach = WALKS_M, toward = null, spread = Math.PI / 3 } = {}) {
  const out = [];
  for (const e of graph?.edges ?? []) {
    if (e.blocked || e.flags & (STEPS | STEEP | CROSSING)) continue;
    const ax = graph.x[e.a], az = graph.z[e.a], bx = graph.x[e.b], bz = graph.z[e.b];
    if (Math.min(ax, bx) > x + reach || Math.max(ax, bx) < x - reach || Math.min(az, bz) > z + reach || Math.max(az, bz) < z - reach) continue;
    const len2 = e.length * e.length, near = len2 > 0 ? Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / len2)) : 0;
    const n = Math.max(1, Math.ceil(e.length / EVERY)), road = !!(e.flags & STREET);
    for (const t of [near, ...Array.from({ length: n + 1 }, (_, i) => i / n)]) {
      const px = ax + t * (bx - ax), pz = az + t * (bz - az), far = Math.hypot(px - x, pz - z); if (far > reach || far < 0.5) continue;
      if (toward !== null) { const turn = Math.atan2(px - x, z - pz) - toward; if (Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) > spread) continue; }
      out.push({ x: px, z: pz, far, road });
    }
  }
  return out.sort((a, b) => a.far + (a.road ? ROAD_M : 0) - b.far - (b.road ? ROAD_M : 0));
}

/**
 * Whether a walker at (x, y, z) is shut in: no way on foot leads AWAY_M away. `ground(x, z, from)`: the walkable height under `from`, or null;
 * `wall(x, y, z, dx, dz)`: whether something solid stands within a step that way. It looks first where it gets farthest, so open ground is told after 25 steps.
 * `wide`: that many times as far, for a spot under a roof, which can be a large shell. `known`: a Set that keeps the metres of ground found shut in, so that the next spot among them needs no steps.
 */
export function shutIn(x, y, z, { ground, wall }, { wide = 1, known = null } = {}) {
  const metre = (i, j) => `${Math.round(x + i)} ${Math.round(z + j)}`; if (known?.has(metre(0, 0))) return true;
  const rings = [[[0, 0, y]]], seen = new Set(['0 0']); let n = 0; // rings: the spots still to look at, by their distance in whole metres
  for (;;) {
    const ring = rings.findLast(r => r?.length); if (!ring) { if (known) for (const c of seen) known.add(metre(...c.split(' ').map(Number))); return true; }
    const [i, j, h] = ring.pop(); if (Math.hypot(i, j) >= AWAY_M * wide || ++n > CELLS * wide ** 2) return false;
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const a = i + di, b = j + dj, key = `${a} ${b}`; if (seen.has(key)) continue;
      const g = ground(x + a, z + b, h + 1.2); if (g === null || g - h > RISE || h - g > DROP || wall(x + i, h + 0.9, z + j, di, dj)) continue;
      seen.add(key); (rings[Math.floor(Math.hypot(a, b))] ??= []).push([a, b, g]);
    }
  }
}

/**
 * The way to look from a spot: { turn, clear }, `turn` in radians from the building. Straight at it where there are `want` metres between, else
 * as little along its front as gives the eye as much; with no such way the one with the most room. `free(turn)`: metres that are free that way.
 */
export function glance(free, want = VIEW_M) {
  let best = { turn: 0, clear: free(0) };
  for (const turn of [0.5, 0.8, 1.05, 1.25]) {
    if (best.clear >= want) break;
    for (const t of [turn, -turn]) { const clear = free(t); if (clear > best.clear + 0.5) best = { turn: t, clear }; }
  }
  return best;
}
