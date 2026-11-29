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
  const s = 0.02, x = Math.min(1, Math.max(0, (n - noiseQuantile(1 - cover) + s) / (2 * s)));
  return x * x * (3 - 2 * x) * detail + cover * (1 - detail);
}

/** Width of a tower cell of the skyline stand-in, in radians of bearing (0.15 degrees, 45 m at 17 km); the night lights use the same cells. */
export const TOWER = 0.0026;

/**
 * Day facades of the skyline's towers, linear albedo, each with the share of towers that use it and how rough it
 * is: pale stone and precast, blue-grey glass (smooth, so it mirrors the sky), grey concrete and steel, brown
 * brick. UNVERIFIED: shares and colours set by eye, not from data.
 */
export const FACADES = [
  { name: 'stone', upTo: 0.3, albedo: [0.46, 0.43, 0.38], rough: 0.9 },
  { name: 'glass', upTo: 0.65, albedo: [0.13, 0.17, 0.21], rough: 0.3 },
  { name: 'concrete', upTo: 0.85, albedo: [0.3, 0.3, 0.29], rough: 0.9 },
  { name: 'brick', upTo: 1, albedo: [0.26, 0.17, 0.12], rough: 0.9 },
];

/**
 * A tower of the skyline stand-in seen at bearing `b` (radians, grid: atan2(x, -z) from the campus origin). The
 * stand-in is a flat curtain facing the campus; each cell of TOWER radians draws as a box seen corner-on: turned
 * by `turn` (-40 to 40 degrees, from a hash of the cell) from square to the campus, so its two visible faces
 * point 45 degrees either side of that. A face's share of the cell's width is its width seen from the campus,
 * the cosine of its angle to the line of sight; the face on the left (smaller bearing) is the one whose normal
 * turns left. Normals are world unit vectors (x east, y up, z south). Mirrors the skyline chunk in look.js.
 */
export function towerFace(b) {
  const cell = Math.floor(b / TOWER), f = b / TOWER - cell;
  const pick = caHash(cell, 21), shade = caHash(cell, 22), turn = (caHash(cell, 23) - 0.5) * 1.4;
  const facade = FACADES.findIndex(d => pick < d.upTo);
  const t = [-Math.sin(b), 0, Math.cos(b)], r = [Math.cos(b), 0, Math.sin(b)]; // toward the campus; screen right
  const face = a => [Math.cos(a) * t[0] + Math.sin(a) * r[0], 0, Math.cos(a) * t[2] + Math.sin(a) * r[2]];
  const aL = turn - Math.PI / 4, aR = turn + Math.PI / 4;
  const split = Math.cos(aL) / (Math.cos(aL) + Math.cos(aR));
  const left = f < split;
  return { cell, facade, shade, split, left, normal: face(left ? aL : aR) };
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
