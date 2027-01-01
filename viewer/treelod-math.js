// Pure. Where a tree goes over from its meshes to its card and the shrubs' thinned leaf cards (trees.js, growntrees.js), without three.js.
//
// Trees: a grown tree has two versions (tree-grow-math.js mesh, crown-math.js cards) and a card (treecards.js). Where it crosses the distance, meshes and
// card share its pixels by one screen dither for SWAP_S, each tree by itself, so that a tree changes evenly and nobody sees it, and an eye at rest sees none half changed.
//
// Shrubs: each shrub is a core and thousands of instanced leaf cards of 2 x 5 cm. Past SHRUB_REACH (from the
// camera to the box of a card batch) one card in SHRUB_THIN is drawn, grown by sqrt(SHRUB_THIN) about its own
// origin: the same covered area from fewer cards, where a card is under a pixel either way.

/**
 * Where a tree's leaves go over to its card, metres from the eye to its foot, by quality level, and on the lite profile: past `at` + `half` it becomes a card, and nearer than
 * `at` - `half` it has its meshes again, so that an eye that sways on the spot changes nothing.
 * A tree of 15 m is about 120, 70 and 40 pixels high there (1280 x 800, the orbit view's 50 degrees); a picture in the atlas has 128. UNVERIFIED, by eye and by count.
 */
export const SWAP = { low: { at: 110, half: 3 }, medium: { at: 180, half: 5 }, high: { at: 320, half: 8 }, lite: { at: 40, half: 1.5 } };
/**
 * The same for the branches of a bare tree on the lite profile: farther out, because a picture 128 pixels high shows twigs as a blur that near leaves
 * hide, and because a bare tree some way off is 2 600 triangles, a fifth of a tree in leaf near by. UNVERIFIED, by eye and by count: 60 to 80 trees stand in one view of the campus within 150 m.
 */
export const BARE_SWAP = { at: 150, half: 4 };
/** Past this distance (m) a tree in leaf draws its middle version: the shader has closed most of its sprays by then (leaves.js LEAF_FAR). */
export const TREE_NEAR = 58;
/** The same for a bare tree up to BARE_TALL m high, by quality level: it has no leaves that hide the change. */
export const BARE_NEAR = { low: 50, medium: 70, high: 100 };
export const BARE_TALL = 15;
/** `near` for a bare tree `h` metres high: its twigs are thicker as it is taller, and the middle version's fewer and wider ones show so much farther off. UNVERIFIED, by eye. */
export const nearFor = (near, h) => near * Math.min(1.6, Math.max(1, h / BARE_TALL));
/** That for a level (or `lite`), and for the bare wood: on lite it moves out as the share `bare` of the leaves that is down grows, so that they hide the move. */
export function swapBand(level, bare = 0) {
  const s = SWAP[level] ?? SWAP.medium; if (level !== 'lite' || !(bare > 0)) return s;
  const k = bare * bare * (3 - 2 * bare); return { at: s.at + (BARE_SWAP.at - s.at) * k, half: s.half + (BARE_SWAP.half - s.half) * k };
}
/** Whether a tree `d` metres off is to draw its meshes (1) or its card (0); `was`: which it is on its way to already. */
export const swapTo = (was, d, { at, half }) => (d < (was ? at + half : at - half) ? 1 : 0);
/** So long a tree takes to go over, s (UNVERIFIED, by eye), and the share of its pixels that its meshes draw `dt` seconds later on the way from `share` to `to`. */
export const SWAP_S = 0.4;
export const swapStep = (share, to, dt) => (to > share ? Math.min(to, share + dt / SWAP_S) : Math.max(to, share - dt / SWAP_S));

/** Distance (m) from the camera to a shrub leaf-card batch's box past which its cards are thinned, per quality. */
export const SHRUB_REACH = { low: 35, medium: 45, high: 60 };
/** One shrub leaf card in this many is drawn past SHRUB_REACH. */
export const SHRUB_THIN = 8;

/**
 * About one in `k` of `n` instances, picked by a hash of the index (instances often come in runs per shrub, so
 * every k-th would follow their order), ascending. Never empty when n > 0.
 */
export function thinPick(n, k) {
  if (k <= 1) return Uint32Array.from({ length: n }, (_, i) => i);
  const out = [];
  for (let i = 0; i < n; i++) {
    let h = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16;
    if ((h >>> 0) % k === 0) out.push(i);
  }
  if (!out.length && n > 0) out.push(0);
  return Uint32Array.from(out);
}

/** Scale the 3x3 part of the column-major 4x4 matrix at `offset` in `m` by `f`, in place (about the instance origin). */
export function scaleLinear(m, offset, f) {
  for (let c = 0; c < 3; c++) for (let r = 0; r < 3; r++) m[offset + c * 4 + r] *= f;
  return m;
}

/** On-screen size in pixels of `size` metres at `d` metres, for a vertical field of view `fov` degrees over `height` px. */
export function pixels(size, d, fov, height) {
  return size / d / (2 * Math.tan(fov * Math.PI / 360)) * height;
}

/** Run `build(geo)` with the geometry's whole index range in place, then put the drawn range back.
 *  A collision structure is built from the range drawn now (three-mesh-bvh reads `drawRange`): built while
 *  only a part is drawn, the rest would be missing from picking and measuring for good. */
export function withFullRange(geo, build) {
  const { start, count } = geo.drawRange;
  geo.drawRange.start = 0; geo.drawRange.count = Infinity;
  try { return build(geo); } finally { geo.drawRange.start = start; geo.drawRange.count = count; }
}
