// Pure. How far the foot of a tree in the tile lists (viewer/trees-math.js treeRows) comes down when it hangs over the ground; trees_ground.mjs finds the ground.
import { ROW } from '../../viewer/trees-math.js';
import { ageOf, feetOf, habitOf } from '../../viewer/tree-grow-math.js';

/** Metres that a foot may stand over the ground: from an eye beside it more shows as air under the trunk. */
export const HANG = 0.05;
/** Metres that the foot of a tree that came down stands in the ground, as those of the tiles do. */
export const SUNK = 0.25;
/** Metres over the foot up to which a surface is the tree's ground, not a deck over it. */
const OVER = 1;
/** A greater drop than this says that the ground is missing there, not that the tree hangs. */
const MOST = 25;

/** Half as much again as the trunk is thick: how wide it stands where it meets the ground (tree-grow-math.js flared). */
const FLARE = 1.5;
/** A fall of the ground steeper than this from the middle of the trunk to its edge is a wall beside the tree, not a bank. */
const STEEP = 1.5;

/** The edge of a tree's trunk on the ground: its radius `r`, metres, and eight points of it, [x, z] each. */
export function rimOf({ name, h, wide, base: [x, , z] }) {
  const r = FLARE * habitOf(name, ageOf(h)).r * h * wide;
  return { r, at: Array.from({ length: 8 }, (_, i) => [x + r * Math.cos(i * Math.PI / 4), z + r * Math.sin(i * Math.PI / 4)]) };
}

/**
 * How far a foot at height `foot` comes down, metres, 0 for one that stands; `heights`: every surface over and under its middle; `rim`: the same for
 * points of the trunk's edge, `r` metres out. On a bank the lowest of them counts: the foot of a trunk is flat, and its lower side stood in the air.
 */
export function fallOf(foot, heights, rim = [], r = 0) {
  const topOf = all => Math.max(...all.filter(h => h <= foot + OVER)), top = topOf(heights); // nothing there: no gap is finite
  const gap = foot - Math.min(top, ...rim.map(topOf).filter(h => h >= top - STEEP * r));
  return gap > HANG && gap < MOST ? Math.round((gap + SUNK) * 1e3) / 1e3 : 0;
}

/**
 * The list with the foot of tree i lower by falls[i] metres; its crown stays where it is, so the tree and its trunk are that much taller. The tops
 * are measured: of the trees that hung by more than a metre, 46 of 55 had theirs nearer to the 2023 scan's so than after a move of the whole tree. A new list.
 */
export function rooted({ kinds, rows }, falls) {
  const out = rows.slice(), mm = v => Math.round(v * 1e3) / 1e3;
  falls.forEach((fall, i) => {
    if (!fall) return;
    const o = i * ROW; out[o + 9] = mm(out[o + 9] - fall); for (const k of [11, 13]) out[o + k] = mm(out[o + k] + fall); // the foot; the height and the trunk's
    out[o + 12] = Math.max(out[o + 12], out[o + 11] / 2); // the ball that culls it
  });
  return { kinds, rows: out };
}

/** Where a tree's wood (points P, triangles I, metres) meets the ground: the foot of its lowest trunk; with no trunk that stands, the middle of it at its lowest point. */
export function footOfWood(P, I) {
  let r; const g = feetOf(P, I); do r = g.next(); while (!r.done);
  if (r.value.length) return r.value[0];
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < P.length; i++) { const k = i % 3; lo[k] = Math.min(lo[k], P[i]); hi[k] = Math.max(hi[k], P[i]); }
  return [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2];
}

const NEAR = 2, LEVEL = 0.5; // metres on the map and in height
/** The place in `trees` ({ x, y, z } of each foot, as the list had it) of the tree whose wood stands at `foot`, -1 for none. */
export function treeAt(foot, trees) {
  let best = -1, d = NEAR;
  trees.forEach((t, i) => { const e = Math.hypot(t.x - foot[0], t.z - foot[2]); if (e < d && Math.abs(t.y - foot[1]) < LEVEL) { d = e; best = i; } });
  return best;
}
