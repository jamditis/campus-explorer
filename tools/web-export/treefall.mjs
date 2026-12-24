// Pure. How far the foot of a tree in the tile lists (viewer/trees-math.js treeRows) comes down when it hangs over the ground; trees_ground.mjs finds the ground.
import { ROW } from '../../viewer/trees-math.js';

/** Metres that a foot may stand over the ground: the flare of a trunk hides so much on a slope. */
export const HANG = 0.3;
/** Metres that the foot of a tree that came down stands in the ground, as those of the tiles do. */
export const SUNK = 0.25;
/** Metres over the foot up to which a surface is the tree's ground, not a deck over it. */
const OVER = 1;
/** A greater drop than this says that the ground is missing there, not that the tree hangs. */
const MOST = 25;

/** How far a foot at height `foot` comes down, metres, 0 for one that stands; `heights`: every surface over and under it. */
export function fallOf(foot, heights) {
  const top = Math.max(...heights.filter(h => h <= foot + OVER)), gap = foot - top; // nothing there: no gap is finite
  return gap > HANG && gap < MOST ? gap + SUNK : 0;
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
