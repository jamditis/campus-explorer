// The far view's maps (viewer/canopy.webp from the USFS Tree Canopy Cover, viewer/farcover.webp from the NLCD
// Land Cover, both built by tools/farview/build_farview.py): where they lie in the viewer frame, how a cover share
// becomes visible crowns, and the skyline's towers by day. Pure, no imports from three; look.js draws them.

/** The canopy map: file and its box in viewer metres [x0, z0, x1, z1] (canopy.json's Blender box, y north -> -z). */
export const CANOPY = { file: './viewer/canopy.webp', box: [-10000, -10000, 21980, 20000] };

/**
 * The land cover map of the far ground: red how built up a 120 m cell is, green its share of open water; its box
 * as CANOPY's (farcover.json), and the built-up mean over the box, which the ground takes past it.
 */
export const FARCOVER = { file: './viewer/farcover.webp', box: [-10000, -10000, 21920, 20000], mean: { built: 0.418 } };

/**
 * Far ground albedo (linear) of open land (fields, lawns, marsh), built-up land (roofs, roads, car parks, as a mean
 * seen from kilometres away) and water. UNVERIFIED: set by eye; the canopy's crowns go over the first two.
 */
export const FAR_OPEN = [0.06, 0.08, 0.04];
export const FAR_BUILT = [0.13, 0.125, 0.115];
export const FAR_WATER = [0.02, 0.03, 0.035];

/**
 * The land cover map (landcover.webp, linear) times this is the open ground's albedo, near and far alike: a sunlit lawn is
 * about a seventh as light as the white walls beside it, in the green of summer (docs/VIEWER.md, "Daylight against the photographs").
 * WATER_LIFT is the same for the map's water: UNVERIFIED, set by eye.
 */
export const LAND_LIFT = [0.87, 0.98, 0.68], WATER_LIFT = [1.75, 1.95, 1.75];
/** The land cover map's open-land colour (landcover.py PAL base, linear): what grey in the map becomes on the model's ground. */
export const LAND_BASE = [0.098, 0.141, 0.048];
/** The street map (streetmap.webp, tools/web-export/streetmap.py): the pixel value at a street's edge and per metre from it, and the
 * asphalt's albedo (linear): the old roads of the photographs, the lowest tone look.js gives the modelled ones. */
export const STREET = { zero: 128, scale: 31.75, tone: [0.115, 0.11, 0.103] };
/** Crown albedo (linear): two greens mixed crown to crown, and a yellower one for some. UNVERIFIED: set by eye. */
/** Near leaf greens, linear (UNVERIFIED, set by eye: a September oak or maple crown in sun, deep inside to mid outside). */
export const LEAF_DEEP = [0.04, 0.08, 0.022], LEAF_MID = [0.085, 0.2, 0.035];
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** A leaf texel's green (look.js leafLight) from its linear luminance: its light and dark, drawn deep to mid. */
export function leafGreen(lum) {
  const t = sstep(0.02, 0.32, Math.min(0.45, Math.max(0, lum)));
  return LEAF_DEEP.map((d, i) => d + (LEAF_MID[i] - d) * t);
}
/** True for the leaves that keep the colour of their file: a scripted plan's bed plants (blender/scripted/plants.py), whose colour
 * tells the plant (red barberry, silver lavender, straw grass). A tree or an older shrub draws in the greens above. */
export const ownLeaf = name => /^SW_foliage_clump_/i.test(name ?? '');
export const CROWN_GREEN = [[0.055, 0.08, 0.03], [0.045, 0.072, 0.04], [0.085, 0.09, 0.035]];

/** Map coordinates (0 to 1, row 0 north) of a viewer point, or null outside the map. */
export function canopyUv(x, z, box = CANOPY.box) {
  const u = (x - box[0]) / (box[2] - box[0]), v = (z - box[1]) / (box[3] - box[1]);
  return u < 0 || v < 0 || u > 1 || v > 1 ? null : [u, v];
}

// The shader's hash and value noise, mirrored so the crown pattern's spread can be measured here
const fract = x => x - Math.floor(x);
export const caHash = (x, y) => fract(Math.sin(x * 127.1 + y * 311.7) * 43758.5453);
function valueNoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y);
  let fx = x - ix, fy = y - iy;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  const a = caHash(ix, iy), b = caHash(ix + 1, iy), c = caHash(ix, iy + 1), d = caHash(ix + 1, iy + 1);
  const top = a + (b - a) * fx;
  return top + (c + (d - c) * fx - top) * fy;
}

/** Crown noise at a ground point (viewer x, z): two octaves of value noise at 9 m, rounded crowns, 0 to 1. */
export function crownNoise(x, z) {
  const qx = x / 9, qz = z / 9;
  return 0.65 * valueNoise(qx, qz) + 0.35 * valueNoise(qx * 2.7 + 13.1, qz * 2.7 + 13.1);
}

/**
 * crownNoise's quantiles at every 5 % (measured over 8.3 million points, 40 km square): value noise bunches
 * round 0.5, so the threshold for a cover share comes from these, not from 1 - cover.
 */
export const NOISE_Q = [0.0083, 0.2397, 0.2908, 0.3277, 0.3583, 0.3854, 0.4103, 0.4337, 0.4563, 0.4783, 0.5001, 0.5218, 0.5438, 0.5664, 0.5899, 0.6148, 0.6419, 0.6724, 0.7093, 0.7603, 0.9918];

/** The noise value below which a share `u` (0 to 1) of the ground lies: NOISE_Q, linear between steps. */
export function noiseQuantile(u) {
  const t = Math.min(1, Math.max(0, u)) * 20, i = Math.min(19, Math.floor(t));
  return NOISE_Q[i] + (NOISE_Q[i + 1] - NOISE_Q[i]) * (t - i);
}

/**
 * Share of a ground pixel drawn as tree crown, 0 to 1. `cover` is the map's canopy share, `n` the crown noise
 * there and `detail` how much of that noise a pixel can still show (0 far, 1 near). Near, crowns are where the
 * noise is above its (1 - cover) quantile, so the covered area matches the map; far, the pixel takes the cover
 * share itself. Mirrors the canopy chunk in look.js.
 */
export function crownShare(cover, n, detail) {
  if (cover <= 0) return 0;
  if (cover >= 1) return 1;
  const s = 0.05, x = Math.min(1, Math.max(0, (n - noiseQuantile(1 - cover) + s) / (2 * s))); // a soft rim
  return x * x * (3 - 2 * x) * detail + cover * (1 - detail);
}

/**
 * Towers of the skyline stand-in by bearing: units of 0.05 degrees (15 m at 17 km), in blocks of TOWER_BLOCK units
 * that a hash splits into towers 2 to 5 units wide (30 to 75 m at 17 km), so the towers are not one even grid.
 * The night lights group their windows by the same towers.
 */
export const TOWER_UNIT = 0.05 * Math.PI / 180;
export const TOWER_BLOCK = 12;

/**
 * Day facades of the skyline's towers, linear albedo, each with the share of towers that use it and how rough it
 * is: pale stone and precast, blue-grey glass (smooth, so it mirrors the sky), grey concrete and steel, brown
 * brick. Close in tone, so a cluster reads as one mass at 17 to 25 km. UNVERIFIED: shares and colours set by eye.
 */
export const FACADES = [
  { name: 'stone', upTo: 0.3, albedo: [0.36, 0.34, 0.31], rough: 0.9 },
  { name: 'glass', upTo: 0.65, albedo: [0.17, 0.2, 0.23], rough: 0.3 },
  { name: 'concrete', upTo: 0.85, albedo: [0.28, 0.28, 0.27], rough: 0.9 },
  { name: 'brick', upTo: 1, albedo: [0.25, 0.19, 0.15], rough: 0.9 },
];
/** The facades' mean albedo, weighted by their shares: what a farther tower and a gap between towers tend to. */
export const FACADE_MEAN = [0, 1, 2].map(c => FACADES.reduce((s, d, i) => s + d.albedo[c] * (d.upTo - (i ? FACADES[i - 1].upTo : 0)), 0));
/** How far a face's normal turns from square to the campus toward its own, for the nearest and farthest towers. */
export const FACET = { near: 0.5, far: 0.15 };
/** Share of towers with a gap at their right edge, and the gap's width in units. */
export const GAP = { share: 0.25, width: 0.3 };

/**
 * The tower of the skyline stand-in seen at bearing `b` (radians, grid: atan2(x, -z) from the campus origin).
 * Mirrors the skyline chunk in look.js.
 * - `id`: the tower (block * 8 + its place in the block); `start` and `width` in units; `f` 0 to 1 across it.
 * - `depth` 0 to 1 from a hash: a farther tower sits back in a cluster, so its faces differ less (FACET) and its
 *   facade is nearer FACADE_MEAN. `gap`: the right edge of a quarter of the towers, where a deeper building shows.
 * - The stand-in is a flat curtain facing the campus; a tower draws as a box seen corner-on, turned by `turn` (-40
 *   to 40 degrees) from square to the campus, its two visible faces 45 degrees either side of that. A face's share
 *   of the width is its width seen from the campus (the cosine of its angle to the line of sight); the face on the
 *   left (smaller bearing) is the one that turns left. `normal` (world unit vector, x east, y up, z south) is the
 *   face's normal turned back toward the campus by the tower's depth; a gap takes the curtain's own.
 */
export function towerFace(b) {
  const u = b / TOWER_UNIT, block = Math.floor(u / TOWER_BLOCK), at = u - block * TOWER_BLOCK;
  let start = 0, width = 0, k = 0;
  for (; k < 6; k++) {
    width = k === 5 ? TOWER_BLOCK - start : Math.min(2 + Math.floor(caHash(block, k + 40) * 4), TOWER_BLOCK - start);
    if (at < start + width || k === 5) break;
    start += width;
  }
  const id = block * 8 + k, f = (at - start) / width;
  const pick = caHash(id, 21), shade = caHash(id, 22), turn = (caHash(id, 23) - 0.5) * 1.4, depth = caHash(id, 31);
  const gap = caHash(id, 30) < GAP.share && f > 1 - GAP.width / width;
  const facade = FACADES.findIndex(d => pick < d.upTo);
  const t = [-Math.sin(b), 0, Math.cos(b)], r = [Math.cos(b), 0, Math.sin(b)]; // toward the campus; screen right
  const aL = turn - Math.PI / 4, aR = turn + Math.PI / 4;
  const split = Math.cos(aL) / (Math.cos(aL) + Math.cos(aR));
  const left = f < split;
  const a = left ? aL : aR, k2 = gap ? 0 : FACET.near + (FACET.far - FACET.near) * depth;
  const n = [t[0] + k2 * (Math.cos(a) * t[0] + Math.sin(a) * r[0] - t[0]), 0, t[2] + k2 * (Math.cos(a) * t[2] + Math.sin(a) * r[2] - t[2])];
  const len = Math.hypot(n[0], n[2]);
  return { id, start, width, f, facade, shade, depth, gap, split, left, normal: [n[0] / len, 0, n[2] / len] };
}

/** The tallest towers of the skyline, which carry a red aviation light after dark. */
export const LANDMARKS = [
  { name: 'Empire State Building', lat: 40.74844, lon: -73.98566 },
  { name: 'One World Trade Center', lat: 40.71274, lon: -74.01338 },
  { name: 'Chrysler Building', lat: 40.75162, lon: -73.97545 },
];

/**
 * The highest point of the skyline stand-in within `tolDeg` of a bearing seen from the campus origin, from its
 * world positions (x, y, z, ...): where a tower's top light goes. Bearing in degrees, grid (atan2(x, -z)).
 * @returns {number[]|null} [x, y, z]
 */
export function towerTop(pos, bearingDeg, tolDeg = 0.06) {
  let best = -1, top = -Infinity;
  for (let i = 0; i < pos.length; i += 3) {
    const b = Math.atan2(pos[i], -pos[i + 2]) * 180 / Math.PI;
    if (Math.abs(((b - bearingDeg + 540) % 360) - 180) <= tolDeg && pos[i + 1] > top) { top = pos[i + 1]; best = i; }
  }
  return best < 0 ? null : [pos[best], pos[best + 1], pos[best + 2]];
}
