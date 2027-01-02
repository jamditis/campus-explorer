// The far view's maps (viewer/canopy.webp from the USFS Tree Canopy Cover, viewer/farcover.webp from the NLCD
// Land Cover, both built by tools/farview/build_farview.py): where they lie in the viewer frame and how a cover share
// becomes visible crowns. Pure, no imports from three; look.js draws them. The towers past them: viewer/skyline.js.
import { cellDice } from './noise-math.js';
import { ROAD_ASPHALT, asphaltTone } from './tone.js';

const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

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
 * The land round a town that is modelled: over `reach` metres from the camera its lawn takes FAR_BUILT on the share that the land
 * cover map calls built up, in patches of `cell` metres (about a house), whose tones differ by `vary`. Near the camera the houses
 * are bodies. Mirrored in look.js. Where each patch lies is UNVERIFIED, how many there are is the map's.
 */
export const SUBURB = { reach: [450, 900], cell: 14, vary: 0.5 };
/**
 * The model's own ground and the skirt end in a square of 4 km; there the far ground has their tone (LAND_BASE and
 * LAND_LIFT with a suburb's grey: `open`, `built`) and goes over to its own over `reach` metres from the campus. Without
 * it the square lay on the plain as a brighter lawn with a sharp edge, in every view from the air.
 */
export const FAR_RIM = { open: [0.103, 0.14, 0.058], built: [0.125, 0.135, 0.085], reach: [2000, 8000] };
/** The far ground's albedo where a share `built` of it is built up, `d` metres from the campus. Mirrors look.js. */
export function farTone(built, d) {
  const t = sstep(...FAR_RIM.reach, d), mix = (a, b, k) => a + (b - a) * k;
  return [0, 1, 2].map(i => mix(mix(FAR_RIM.open[i], FAR_OPEN[i], t), mix(FAR_RIM.built[i], FAR_BUILT[i], t), built));
}
/**
 * Almost edge on one sees little of a plain's ground and much of what stands on it: walls, crowns and reeds, whose side
 * toward the eye takes a low sun that the flat ground hardly gets. So the far ground's normal leans toward the eye by this
 * much, from where it has its own tone (FAR_RIM). UNVERIFIED: set by eye beside the drone photograph of 2020-02-17.
 */
export const FAR_LEAN = 0.45;
/** The share of the sun that ground takes: sun `el` degrees up, `off` degrees between its bearing and the way to the eye; `lean` as FAR_LEAN. */
export function farSun(el, off, lean = FAR_LEAN) {
  const r = Math.PI / 180, l = Math.hypot(1, lean);
  return Math.max(0, (Math.sin(el * r) + lean * Math.cos(el * r) * Math.cos(off * r)) / l);
}
/**
 * The far ground goes on to where the haze hides it, past the edge of both maps (10 km west and north). There it takes what the
 * map has at its edge, out of focus: from 1 km before the edge (`reach`, metres past it) the picture grows softer by so many
 * levels (`blur`, each halves it), up to cells of 4 km. What is built and what is wooded so far out is UNVERIFIED.
 */
export const FAR_PAST = { reach: [-1000, 2000], blur: { built: 5, woods: 6 } };
/** How far (0 to 1) a point lies past the edge of a map: `u`, `v` its place in it, `wide`, `high` the map's metres. Mirrors look.js caPast. */
export const farPast = (u, v, wide, high) => sstep(...FAR_PAST.reach, Math.max(Math.max(-u, u - 1) * wide, Math.max(-v, v - 1) * high));
/**
 * After dark the lamps of streets, yards and car parks light the ground between them: `tone`, the light (linear) a wholly
 * built-up cell gives off with the lamps on. Single lamps are points in plain.glb. It begins past the skirt, which has
 * the streets' own (STREET_GLOW), over `reach` metres. UNVERIFIED: set by eye beside the night photograph of 2019-11-13.
 */
export const FAR_GLOW = { tone: [0.03, 0.021, 0.0125], reach: [2000, 4500] };
/** The share of that light a place gives: more where more is built, less under crowns, none on water. Mirrors look.js. */
export const farGlow = (built, cover, wet, d) => built ** 1.5 * (1 - 0.7 * cover) * (1 - wet) * sstep(...FAR_GLOW.reach, d);
/**
 * In the square round the campus the street map knows the streets: `into` metres into one (below 0: beside it) their lamps
 * light this share of it, `away` metres from the campus, whose own streets are modelled and have their own lamps.
 */
export const STREET_GLOW = { edge: [-4, 1], reach: [600, 1500] };
export const streetGlow = (into, away) => sstep(...STREET_GLOW.edge, into) * sstep(...STREET_GLOW.reach, away);

/**
 * The land cover map (landcover.webp, linear) times this is the open ground's albedo, near and far alike: a sunlit lawn is
 * about a seventh as light as the white walls beside it, in the green of summer (docs/VIEWER.md, "Daylight against the photographs").
 * WATER_LIFT is the same for the map's water: UNVERIFIED, set by eye.
 */
export const LAND_LIFT = [0.87, 0.98, 0.68], WATER_LIFT = [1.75, 1.95, 1.75];
/** The land cover map's open-land colour (landcover.py PAL base, linear): what grey in the map becomes on the model's ground. */
export const LAND_BASE = [0.098, 0.141, 0.048];
/** The lawn of a town outside that map: the map's open land as look.js draws it near the camera, 15 % of its colour off the 40 % that is not LAND_BASE. */
export const LAWN_TONE = LAND_BASE.map((v, i) => (v + 0.4 * 0.15 * (0.2126 * LAND_BASE[0] + 0.7152 * LAND_BASE[1] + 0.0722 * LAND_BASE[2] - v)) * LAND_LIFT[i]);
/** The street map (streetmap.webp, tools/web-export/streetmap.py): the pixel value at a street's edge and per metre from it, and the
 * asphalt's albedo (linear): what look.js makes of a road of the scripted build, so a road that goes on from the model onto
 * the far land keeps its tone. */
export const STREET = { zero: 128, scale: 31.75, tone: asphaltTone(ROAD_ASPHALT) };
/**
 * The greens of the shrubs' leaves, linear, deep inside to mid outside: as light as the trees' (treecards-math.js GREEN) and a little less yellow, as the hedges and bushes before
 * Chapin and Cole Halls are in ground photographs of summer 2026 (red to green .59 to .71, their maples .70). How the light and dark of a leaf's picture runs between the two: UNVERIFIED.
 */
export const LEAF_DEEP = [0.042, 0.070, 0.020], LEAF_MID = [0.112, 0.185, 0.036];
/** A leaf texel's green (look.js leafLight) from its linear luminance: its light and dark, drawn deep to mid. */
export function leafGreen(lum) {
  const t = sstep(0.02, 0.32, Math.min(0.45, Math.max(0, lum)));
  return LEAF_DEEP.map((d, i) => d * (1 - t) + LEAF_MID[i] * t);
}
/** True for the leaves that keep the colour of their file: a scripted plan's bed plants (blender/scripted/plants.py), whose colour
 * tells the plant (red barberry, silver lavender, straw grass). A tree or an older shrub draws in the greens above. */
export const ownLeaf = name => /^SW_foliage_clump_/i.test(name ?? '');
/** The bed plants with a picture of twigs on their cards (plants.py `twig`). It draws a leaf 7 cm long, and a barberry's or a
 * box's has 2 to 3: from near a red shrub looked carved. The viewer draws the picture twice as fine, about the place that the
 * dark core takes its colour from ([u, v] in the file), so that the core stays covered. */
export const twigLeaf = name => /^SW_foliage_clump_(\w*_twig|red|green|cushion|bedding|hedge_evergreen)$/i.test(name ?? '');
export const TWIG = { fine: 2, core: [0.3, 0.81] };
/** Where a leaf material takes its picture: [scale, u, v], for `place * scale + (u, v)`. */
export const leafUv = name => (twigLeaf(name) ? [TWIG.fine, ...TWIG.core.map(v => v * (1 - TWIG.fine))] : [1, 0, 0]);
/**
 * The albedo of woods drawn on the ground (linear): two greens mixed crown to crown, and a yellower one for some. Flat ground in the sun with not quite half the light of a leaf (treecards-math.js
 * GREEN) looks as light as a wood of crowns with the dark between them (treecards.js AMONG), and ground mirrors more of the blue sky than leaves do, so its green has less blue: the trees that stand 800 to 1600 m off and the
 * woods round them then make one wood. The spread from crown to crown: UNVERIFIED, by eye.
 */
export const CROWN_GREEN = [[0.0409, 0.0596, 0.0089], [0.0338, 0.0538, 0.0111], [0.0627, 0.0672, 0.0107]];

/** Map coordinates (0 to 1, row 0 north) of a viewer point, or null outside the map. */
export function canopyUv(x, z, box = CANOPY.box) {
  const u = (x - box[0]) / (box[2] - box[0]), v = (z - box[1]) / (box[3] - box[1]);
  return u < 0 || v < 0 || u > 1 || v > 1 ? null : [u, v];
}

// The shader's value noise, mirrored so the crown pattern's spread can be measured here
function valueNoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y);
  let fx = x - ix, fy = y - iy;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  const a = cellDice(ix, iy), b = cellDice(ix + 1, iy), c = cellDice(ix, iy + 1), d = cellDice(ix + 1, iy + 1);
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
 * share itself. Mirrors the canopy chunk in ground-look.js.
 */
export function crownShare(cover, n, detail) {
  if (cover <= 0) return 0;
  if (cover >= 1) return 1;
  const s = 0.05, x = Math.min(1, Math.max(0, (n - noiseQuantile(1 - cover) + s) / (2 * s))); // a soft rim
  return x * x * (3 - 2 * x) * detail + cover * (1 - detail);
}

/**
 * The share of a wood's crowns that an eye sees: from straight above the map's `cover`, and the flatter the look, the more they close before the ground
 * between them (a line of sight crosses a crown layer about as high as a crown is wide, so the gaps left are (1 - cover) to the number of crowns on its way).
 * `flat`: metres along the ground for each metre down, counted up to FAR_CLOSE.most. `glow`: how little of the lean away from the sun (FAR_LEAN) crowns
 * take, for leaves let the sun through, and `sun`: how far they lean toward it instead, so a low sun behind them still lights them. The numbers are UNVERIFIED: set by eye beside the trees that are drawn.
 */
export const FAR_CLOSE = { most: 4, glow: 0.8, sun: 0.25 };
export const crownsSeen = (cover, flat) => 1 - (1 - cover) ** (1 + Math.min(FAR_CLOSE.most, Math.max(0, flat)));
