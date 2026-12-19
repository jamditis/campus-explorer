// Pure. Far trees drawn as camera-facing cards cut from one baked atlas (viewer/treecards.*, baked by
// tools/treebake/bake.mjs from the near trees): which picture a card shows, and which species a tree with no
// species of its own (a stand-in or a land-cover tree) borrows.

/** Azimuths baked per elevation, evenly round the tree, the first toward +z. */
export const TREE_AZ = 6;
/** Elevations baked, degrees above the horizon: across a lawn, from the overview, from above. */
export const TREE_EL = [6, 36, 70];
/** Side of one picture in the colour atlas, pixels (the normal atlas is half this). */
export const TREE_FRAME = 128;

/**
 * The atlas column of the picture closest to a view: `toCam` the unit direction from the tree to the eye (world),
 * `yaw` how far this tree is turned from its prototype, radians. The shader does the same sums
 * (trees.js cardMaterial); this copy is what the tests hold it to.
 */
export function frameFor(toCam, yaw, az = TREE_AZ, el = TREE_EL) {
  const [x, y, z] = toCam;
  const elev = Math.asin(Math.max(-1, Math.min(1, y))) * 180 / Math.PI;
  let j = 0; for (let i = 1; i < el.length; i++) if (Math.abs(elev - el[i]) < Math.abs(elev - el[j])) j = i;
  const step = 2 * Math.PI / az;
  const k = ((Math.round((Math.atan2(x, z) - yaw) / step) % az) + az) % az;
  return j * az + k;
}

/** A small stable hash of a position, 0..1: the same tree picks the same species and tint every load. */
export function hash2(x, z) {
  const s = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453;
  return s - Math.floor(s);
}

/**
 * The species index for a tree the model gives no species (a stand-in or a land-cover tree): a broadleaf, chosen by
 * the position hash `h`. Conifers stand only where the model put one. `species` is treecards.json's list.
 */
export function borrowSpecies(species, h) {
  const conifer = s => /Pine|Spruce|Fir|Hemlock|Cedar/i.test(s.name);
  const pool = species.map((s, i) => [s, i]).filter(([s]) => !conifer(s));
  const from = pool.length ? pool : species.map((s, i) => [s, i]);
  return from[Math.min(from.length - 1, Math.floor(h * from.length))][1];
}

/**
 * A tree's tint, linear RGB multipliers, from its position hash `h`: late September, so most trees a little
 * brighter and greener than the baked picture, a few lighter or darker, and about one in ten starting to turn.
 */
export function cardTint(h, h2) {
  const v = 0.95 + 0.2 * h2;
  return h < 0.1 ? [1.06 * v, 0.98 * v, 0.8 * v] : [0.94 * v, 1.1 * v, 0.88 * v];
}
