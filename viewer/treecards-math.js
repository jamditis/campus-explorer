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

/** Whether a species sheds its leaves, and stands bare in snow; pines and spruces keep them. */
export const sheds = name => !/Pine|Spruce|Fir|Hemlock|Cedar/i.test(name);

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
  const pool = species.map((s, i) => [s, i]).filter(([s]) => sheds(s.name));
  const from = pool.length ? pool : species.map((s, i) => [s, i]);
  return from[Math.min(from.length - 1, Math.floor(h * from.length))][1];
}

/**
 * A tree's tint, linear RGB multipliers, from its position hashes `h` and `h2`, as look.js leafLight varies the near
 * leaves: 0.85 to 1.15 tree to tree, and about one tree in ten starting to turn (x [1.9, 1.15, 0.55], 80 % of the way).
 */
export function cardTint(h, h2) {
  const v = 0.85 + 0.3 * h2;
  return h < 0.1 ? [1.72 * v, 1.12 * v, 0.64 * v] : [v, v, v];
}
