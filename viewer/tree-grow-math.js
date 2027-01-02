// The trees grown in code: how a species grows, a tree of it, its wood as triangles, and where in a tile such trees stand. Pure
// and the same every time. crown-math.js puts the leaves on; growntrees.js grows them in idle time and makes their meshes.
import { random } from './weather-math.js';
import { hash2 } from './treecards-math.js';

const TAU = Math.PI * 2, RAD = Math.PI / 180, GOLDEN = 2.39996;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k;

/**
 * How each species of the model grows. Lengths are shares of the tree's height, angles degrees. `box` (the crown's width),
 * `outline` (its half-width from the ground to the top), `foot` and `to` (x and z of the trunk's axis from the crown's
 * middle, at the ground and a third of the way up) and `ground` (how deep the trunk stands in the ground) are measured on
 * the summer trees of the tiles, so that a tree fills the same place. Where those have not the shape of their species, the
 * outline is set by eye beside photographs of the campus: the beech (a mushroom there), the plane and the pin oak (leaves
 * down to the ground), the honey locust, the old tulip tree; so are the plane's `box` and all of the cherry. The rest is what
 * winter silhouettes of the species look like, set by eye, with no tree of this campus measured, the colours too (linear;
 * `bark` for thick wood, `twigs` for thin): UNVERIFIED.
 *
 * r: the trunk's radius. leader: how far up the trunk goes as one. stems: into how many it divides, between which heights,
 * how far they lean (the last, the first) and bend out. limbs: how many on the trunk (`n`) and on each stem (`per`), between which
 * heights, their angle from upright at the bottom (`low`) and at the top (`high`), how much they bend up toward the tip and down at
 * the base. side: buds in two rows, in a spiral or in pairs. ang: a shoot's angle at the base and at the tip of what
 * bears it. node: from bud to bud on limbs, branches and side shoots. len: a branch against what bears it. rise, wander,
 * knee: how it bends up, strays and turns at each bud. twig: the last shoots. most: the shoots of the three last levels,
 * at most. crowd: how many may end in one place. Where a species has them: limbs.whorl, so many limbs to a ring; limbs.clear, the bare part of each stem (0.12). from: how far out on
 * what bears them the shoots of each of the three last levels begin (0.22, 0.15 and 0.2). hang: how much they are drawn
 * down, 0 to 1, or up (under 0). lobes: how uneven the crown is round about (0.07). young, old: what is different then (AGES). seeds: the forms
 * of each age that were looked at and kept: two of those that stand in rows, so that a row is not one tree again and again (formOf).
 */
export const HABIT = {
  AmericanBeech: {
    seeds: { young: [24, 26], grown: [4, 1], old: [44] }, box: 0.554, outline: [0, 0, 0, 0.06, 0.15, 0.21, 0.24, 0.26, 0.27, 0.275, 0.275, 0.27, 0.265, 0.25, 0.235, 0.21, 0.18, 0.145, 0.10, 0.04],
    foot: [-0.010, 0.001], to: [-0.004, 0], r: 0.0135, ground: 0.016, leader: 0.9,
    limbs: { n: 44, from: 0.17, till: 0.96, low: 74, high: 36, rise: 0.45, droop: 0.2 },
    side: 'two', ang: [56, 44], node: [0.026, 0.023, 0.026], len: [0.46, 0.50], rise: 0.2, wander: 0.06, knee: 7, twig: 0.036, most: [420, 1150, 3600], crowd: 5,
    bark: [0.55, 0.55, 0.52], twigs: [0.33, 0.29, 0.25],
  },
  HoneyLocust: {
    seeds: { young: [25], grown: [5, 4], old: [45] }, box: 0.694, outline: [0, 0, 0, 0, 0.05, 0.11, 0.16, 0.20, 0.24, 0.27, 0.30, 0.325, 0.34, 0.35, 0.355, 0.35, 0.335, 0.30, 0.235, 0.09],
    foot: [0.021, -0.002], to: [0.002, -0.025], r: 0.0135, ground: 0.02, leader: 0.26,
    stems: { n: 4, from: 0.17, till: 0.27, ang: [14, 34], out: 0.06 },
    limbs: { n: 0, per: 9, from: 0.2, till: 0.92, low: 56, high: 46, rise: 0.12, droop: 0.12 },
    side: 'two', ang: [62, 50], node: [0.034, 0.026, 0.028], len: [0.50, 0.50], rise: 0.05, wander: 0.10, knee: 17, twig: 0.04, most: [280, 800, 2300], crowd: 4, from: [0.40, 0.25, 0.2], lobes: 0.12,
    bark: [0.32, 0.29, 0.27], twigs: [0.21, 0.17, 0.14],
  },
  LondonPlane: {
    seeds: { young: [25], grown: [8, 11], old: [43] }, box: 0.80, outline: [0, 0, 0, 0.02, 0.10, 0.20, 0.27, 0.32, 0.35, 0.37, 0.385, 0.39, 0.39, 0.385, 0.37, 0.345, 0.31, 0.265, 0.20, 0.09],
    foot: [0.004, 0.014], to: [0.006, 0], r: 0.0180, ground: 0.025, leader: 0.34, // open, with heavy stems from low down, as the tall trees before Finley Hall
    stems: { n: 6, from: 0.14, till: 0.34, ang: [10, 46], out: 0.16 },
    limbs: { n: 2, per: 9, from: 0.20, till: 0.94, low: 68, high: 44, rise: 0.30, droop: 0.35 },
    side: 'spiral', ang: [58, 46], node: [0.037, 0.028, 0.030], len: [0.54, 0.52], rise: 0.14, wander: 0.13, knee: 13, twig: 0.042, most: [260, 700, 1800], crowd: 5, from: [0.36, 0.2, 0.2], lobes: 0.24,
    bark: [0.75, 0.73, 0.66], twigs: [0.34, 0.30, 0.23],
  },
  PinOak: {
    seeds: { young: [21, 24], grown: [1, 7], old: [5, 6] }, box: 0.652, outline: [0, 0, 0, 0.03, 0.17, 0.27, 0.30, 0.295, 0.285, 0.27, 0.26, 0.245, 0.23, 0.215, 0.20, 0.18, 0.155, 0.125, 0.09, 0.035],
    foot: [0.004, 0.004], to: [0, 0], r: 0.0165, ground: 0.125, leader: 0.9,
    limbs: { n: 48, from: 0.27, till: 0.975, low: 104, high: 36, rise: 0.10, droop: 0.42 },
    side: 'two', ang: [60, 48], node: [0.026, 0.022, 0.024], len: [0.42, 0.44], rise: 0.1, wander: 0.06, knee: 6, twig: 0.032, most: [430, 1150, 3600], crowd: 6,
    bark: [0.42, 0.40, 0.38], twigs: [0.27, 0.23, 0.19],
    old: { // it forks low into a few heavy limbs and spreads, as the big oaks at Lot 7 and Morehead Hall do
      r: 0.0195, leader: 0.36, outline: [0, 0, 0, 0, 0.05, 0.15, 0.225, 0.27, 0.30, 0.32, 0.33, 0.335, 0.335, 0.325, 0.31, 0.285, 0.25, 0.205, 0.15, 0.07],
      stems: { n: 4, from: 0.21, till: 0.36, ang: [18, 56], out: 0.16 }, limbs: { n: 2, per: 10, from: 0.24, till: 0.94, low: 84, high: 46, rise: 0.30, droop: 0.30 },
      ang: [58, 46], knee: 11, wander: 0.10, most: [320, 1000, 2900], from: [0.32, 0.2, 0.2], lobes: 0.16,
    },
  },
  RedMaple: {
    seeds: { young: [22, 26], grown: [2, 6], old: [45] }, box: 0.919, outline: [0, 0, 0, 0.06, 0.24, 0.34, 0.39, 0.41, 0.42, 0.42, 0.42, 0.41, 0.40, 0.39, 0.37, 0.35, 0.33, 0.30, 0.25, 0.14],
    foot: [0.014, 0.026], to: [0.010, 0.020], r: 0.0168, ground: 0.016, leader: 0.30,
    stems: { n: 5, from: 0.20, till: 0.31, ang: [12, 46], out: 0.20 },
    limbs: { n: 9, per: 7, from: 0.175, till: 0.93, low: 76, high: 40, rise: 0.55, droop: 0.35 },
    side: 'pair', ang: [48, 38], node: [0.044, 0.034, 0.030], len: [0.46, 0.46], rise: 0.4, wander: 0.07, knee: 0, twig: 0.04, most: [340, 1000, 3400], crowd: 5,
    bark: [0.45, 0.43, 0.42], twigs: [0.31, 0.21, 0.18],
  },
  SugarMaple: {
    seeds: { young: [24, 20], grown: [4, 5], old: [45] }, box: 0.954, outline: [0, 0, 0, 0, 0.04, 0.22, 0.31, 0.36, 0.40, 0.42, 0.44, 0.44, 0.44, 0.43, 0.42, 0.39, 0.35, 0.31, 0.24, 0.12],
    foot: [0.016, 0.001], to: [0.014, 0.002], r: 0.0182, ground: 0.012, leader: 0.34,
    stems: { n: 5, from: 0.23, till: 0.35, ang: [12, 44], out: 0.16 },
    limbs: { n: 9, per: 7, from: 0.215, till: 0.94, low: 76, high: 36, rise: 0.5, droop: 0.35 },
    side: 'pair', ang: [46, 36], node: [0.044, 0.033, 0.030], len: [0.46, 0.46], rise: 0.35, wander: 0.06, knee: 0, twig: 0.039, most: [340, 1050, 3600], crowd: 5,
    bark: [0.45, 0.43, 0.42], twigs: [0.29, 0.24, 0.195],
  },
  Sweetgum: {
    seeds: { young: [23], grown: [3, 5], old: [43] }, box: 0.875, outline: [0, 0, 0, 0, 0.03, 0.10, 0.26, 0.33, 0.38, 0.40, 0.40, 0.38, 0.35, 0.32, 0.29, 0.26, 0.23, 0.19, 0.14, 0.05],
    foot: [0.024, 0.050], to: [0.004, 0.006], r: 0.0150, ground: 0.024, leader: 0.9,
    limbs: { n: 36, from: 0.25, till: 0.96, low: 74, high: 34, rise: 0.35, droop: 0.15 },
    side: 'spiral', ang: [56, 44], node: [0.030, 0.026, 0.028], len: [0.46, 0.48], rise: 0.2, wander: 0.07, knee: 7, twig: 0.038, most: [360, 1100, 3300], crowd: 5,
    bark: [0.36, 0.33, 0.30], twigs: [0.27, 0.22, 0.18],
  },
  TulipPoplar: {
    seeds: { young: [25], grown: [5, 1], old: [45] }, box: 0.789, outline: [0, 0.02, 0.10, 0.17, 0.23, 0.28, 0.33, 0.35, 0.36, 0.35, 0.31, 0.27, 0.24, 0.20, 0.16, 0.12, 0.09, 0.06, 0.04, 0.02],
    foot: [0.012, 0.007], to: [0.008, 0.004], r: 0.0142, ground: 0.012, leader: 0.9,
    limbs: { n: 34, from: 0.10, till: 0.96, low: 66, high: 30, rise: 0.55, droop: 0.1 },
    side: 'spiral', ang: [50, 40], node: [0.030, 0.026, 0.028], len: [0.44, 0.48], rise: 0.4, wander: 0.06, knee: 5, twig: 0.037, most: [340, 1050, 3200], crowd: 5,
    bark: [0.42, 0.36, 0.28], twigs: [0.30, 0.24, 0.20],
    old: { outline: [0, 0, 0, 0, 0.05, 0.15, 0.24, 0.30, 0.345, 0.37, 0.385, 0.385, 0.375, 0.35, 0.315, 0.27, 0.22, 0.165, 0.11, 0.04], limbs: { from: 0.21 } }, // it carries its crown high, on a long bare trunk
  },
  Cherry: { // no species of the tiles: a small tree of a garden row, for places that PLACES names
    seeds: { young: [21], grown: [1], old: [41] }, box: 0.72, outline: [0, 0, 0, 0, 0.05, 0.14, 0.22, 0.27, 0.31, 0.33, 0.345, 0.35, 0.345, 0.33, 0.31, 0.28, 0.24, 0.19, 0.13, 0.05],
    foot: [0, 0], to: [0, 0], r: 0.0135, ground: 0.01, leader: 0.34,
    stems: { n: 4, from: 0.24, till: 0.35, ang: [10, 36], out: 0.05 },
    limbs: { n: 4, per: 8, from: 0.26, till: 0.92, low: 62, high: 40, rise: 0.3, droop: 0.1 },
    side: 'spiral', ang: [52, 42], node: [0.046, 0.036, 0.034], len: [0.52, 0.52], rise: 0.12, wander: 0.09, knee: 8, twig: 0.05, most: [170, 480, 1500], crowd: 5, hang: [0, 0.12, 0.25],
    bark: [0.28, 0.22, 0.19], twigs: [0.28, 0.19, 0.15],
    old: { // forked at a man's height into heavy limbs that lie far out, a dense low dome
      r: 0.024, leader: 0.22, outline: [0, 0, 0, 0.06, 0.17, 0.26, 0.31, 0.335, 0.35, 0.35, 0.345, 0.335, 0.32, 0.30, 0.275, 0.245, 0.21, 0.165, 0.115, 0.05],
      stems: { n: 6, from: 0.14, till: 0.22, ang: [14, 62], out: 0.12 }, limbs: { n: 2, per: 10, from: 0.18 }, most: [260, 800, 2600],
    },
  },
};
/**
 * The evergreens, as HABIT; they stay green in snow. Their crowns are set by the photographs of the campus and what the species is
 * known for, not by the summer meshes of the tiles, which are dense columns or too wide: UNVERIFIED by any measured tree. `tile`: how wide those
 * are against their height, all of a kind nearly alike (wideOf).
 */
export const EVERGREENS = {
  WhitePine: { // level boughs in whorls, a storey of air between them, their ends turned up
    seeds: { young: [22, 25], grown: [3], old: [43] }, box: 0.60, tile: 0.68, outline: [0, 0, 0, 0.12, 0.24, 0.29, 0.30, 0.31, 0.30, 0.31, 0.29, 0.27, 0.26, 0.22, 0.19, 0.16, 0.125, 0.09, 0.06, 0.025],
    foot: [0, 0], to: [0, 0], r: 0.0150, ground: 0.012, leader: 0.965,
    limbs: { n: 54, whorl: 6, from: 0.18, till: 0.95, low: 92, high: 44, rise: 0.30, droop: 0.26 },
    side: 'two', ang: [52, 42], node: [0.030, 0.026, 0.028], len: [0.40, 0.46], rise: 0.25, wander: 0.05, knee: 5, twig: 0.030, most: [400, 1050, 2500], crowd: 12, from: [0.40, 0.32, 0.32], hang: [0, 0, -0.12], lobes: 0.12,
    bark: [0.15, 0.125, 0.105], twigs: [0.15, 0.11, 0.08],
    young: { outline: [0.02, 0.17, 0.25, 0.29, 0.305, 0.31, 0.30, 0.29, 0.275, 0.255, 0.235, 0.21, 0.185, 0.16, 0.135, 0.11, 0.085, 0.06, 0.04, 0.018], limbs: { whorl: 5, from: 0.07 } }, // a pyramid with boughs to near the ground
  },
  NorwaySpruce: { // a cone; the boughs dip and turn up, the twigs hang from them like cords
    seeds: { young: [22], grown: [2], old: [42] }, box: 0.44, tile: 0.80, outline: [0.06, 0.17, 0.21, 0.22, 0.215, 0.21, 0.20, 0.19, 0.18, 0.17, 0.155, 0.145, 0.13, 0.115, 0.10, 0.085, 0.07, 0.05, 0.034, 0.014],
    foot: [0, 0], to: [0, 0], r: 0.0140, ground: 0.012, leader: 0.98,
    limbs: { n: 90, whorl: 5, from: 0.07, till: 0.97, low: 104, high: 56, rise: 0.40, droop: 0.35 },
    side: 'two', ang: [56, 46], node: [0.024, 0.022, 0.024], len: [0.34, 0.5], rise: 0.05, wander: 0.05, knee: 4, twig: 0.030, most: [480, 1150, 2200], crowd: 9, from: [0.25, 0.2, 0.2], hang: [0.10, 0.45, 0.75], lobes: 0.08,
    bark: [0.15, 0.115, 0.095], twigs: [0.17, 0.115, 0.075],
    young: { limbs: { from: 0.04, low: 96, high: 48 }, hang: [0, 0.12, 0.30] }, // its twigs are too short yet to hang like cords
  },
  OldCedar: { // red cedars as old as those before Cole Hall: two or three stems side by side, bare below, long level boughs with tufts all along them and air between
    seeds: { young: [8], grown: [8, 4, 13], old: [14] }, box: 0.55, tile: 0.35, outline: [0.03, 0.03, 0.04, 0.05, 0.13, 0.24, 0.29, 0.29, 0.28, 0.26, 0.24, 0.22, 0.205, 0.19, 0.175, 0.16, 0.145, 0.125, 0.10, 0.05],
    foot: [0, 0], to: [0, 0], r: 0.0170, ground: 0.02, leader: 0.12,
    stems: { n: 3, from: 0.02, till: 0.08, ang: [1.5, 4.5], out: 0.0 },
    limbs: { n: 0, per: 11, clear: 0.24, from: 0.2, till: 0.98, low: 96, high: 72, rise: 0.05, droop: 0.20 },
    side: 'two', ang: [58, 46], node: [0.028, 0.022, 0.020], len: [0.42, 0.60], rise: 0.10, wander: 0.13, knee: 12, twig: 0.026, most: [260, 640, 1800], crowd: 11, from: [0.40, 0.3, 0.3], hang: [0.05, 0, -0.08], lobes: 0.38,
    bark: [0.24, 0.20, 0.165], twigs: [0.17, 0.14, 0.11],
  },
};
{ // a blue spruce of a front lawn: the same cone, stiffer: its boughs stand out and no twig hangs from them
  const N = EVERGREENS.NorwaySpruce, stiff = { hang: [0, 0, 0.05] };
  EVERGREENS.BlueSpruce = { ...N, ...stiff, seeds: { young: [22], grown: [2], old: [42] }, tile: 0.5, limbs: { ...N.limbs, from: 0.03, low: 96, high: 50, rise: 0.25, droop: 0.12 }, young: { limbs: { from: 0.02, low: 92, high: 46 } } };
}
const ALL = { ...HABIT, ...EVERGREENS };
/**
 * A young tree is no small old one: it has fewer shoots, each longer against its height, and an even crown; an old crown falls into
 * lobes. In metres, up to where each age goes: a leaf has nearly the same size on all of them (crown-math.js).
 */
export const AGES = { young: 9.5, grown: 19, old: Infinity };
export const ageOf = h => Object.keys(AGES).find(a => h < AGES[a]);
/** How a species grows at an age. */
export function habitOf(name, age = 'grown') {
  const S = ALL[name], seeds = S.seeds[age]; if (age === 'grown') return { ...S, seeds };
  const { limbs: B, stems: F } = S, own = S[age] ?? {}, T = age === 'old' ? { lobes: Math.max(0.13, S.lobes ?? 0) } : {
    r: S.r * 0.85, lobes: 0.05, node: S.node.map(d => d * 1.4), twig: S.twig * 1.45, most: S.most.map((n, i) => Math.round(n * [0.5, 0.45, 0.4][i])),
    limbs: { ...B, n: Math.round(B.n * 0.7), per: B.per && Math.round(B.per * 0.75) },
  };
  return { ...S, ...T, ...own, seeds, limbs: { ...B, ...T.limbs, ...own.limbs }, stems: own.stems ? { ...F, ...own.stems } : F };
}
/** Trees that are not what the tiles say: `box` [x0, y0, x1, y1] in model metres (y to the north), `of` the species there, `name` what stands there, `age` how old it looks where its height does not say so, `wide` how much wider its crown is than the tile's. */
export const PLACES = [
  { box: [-136, -128, -102, -112], of: /pine/i, name: 'OldCedar' }, // the old red cedars before Cole Hall's south door: photographs of 2024 and 2026
  { box: [-61, -54, -54, -47], of: /oak/i, name: 'PinOak', age: 'old', wide: 1.35 }, // the wide old oak before Morehead Hall, forked low: a photograph of the hall's front, where it is at least as wide as high (which of the two oaks there it is: UNVERIFIED)
  { box: [135, 237, 137, 240], of: /tulip/i, name: 'TulipPoplar', wide: 0.8 }, // it stands close to Stone Hall: a crown of the form's own width would have a part of its leaves inside (UNVERIFIED)
  { box: [-248, -706, -244, -702], of: /maple/i, name: 'Cherry', age: 'old', wide: 1.55 }, // the low wide tree on the church's corner of Valley Road, forked at a man's height: photographs of December 2026 (its species: UNVERIFIED)
  { box: [-230, -718, -226, -714], of: /maple/i, name: 'Cherry', wide: 1.15 }, // the tree of many stems before the same church
  { box: [-204, -703, -199, -698], of: /pine/i, name: 'WhitePine', age: 'old', wide: 1.6 }, // the two broad pines behind its hall
  { box: [-198, -704, -193, -699], of: /pine/i, name: 'WhitePine', age: 'old', wide: 1.6 },
  { box: [-29.2, 229.8, -25.2, 233.8], of: /spruce|pine/i, name: 'SugarMaple', age: 'old', wide: 1.9 }, // the big tree with a wide crown at the wall of the Student Center Quad, bare in a photograph of December 1, 2026 (its species: UNVERIFIED)
  { box: [-208, -727, -203, -722], of: /pine/i, name: 'NorwaySpruce', wide: 1.1 }, // the dark spruce at the hall's round end (its species: UNVERIFIED)
];
/**
 * How a tree of the tiles is grown: its habit, its age and its seed, by its species (the name in the tile), its height and its place (PLACES; model metres,
 * y to the north). `key` names the shape: trees with one key share their meshes.
 */
export function formOf(species, h, x, y) {
  const at = PLACES.find(({ box: [x0, y0, x1, y1], of }) => x >= x0 && x <= x1 && y >= y0 && y <= y1 && of.test(species)), name = at?.name ?? species, age = at?.age ?? ageOf(h), { seeds } = habitOf(name, age);
  const seed = seeds[Math.floor(hash2(Math.round(x), Math.round(y)) * seeds.length)];
  return { name, age, seed, key: `${name}_${age}_${seed}`, ...(at?.wide && { wide: at.wide }) };
}

const norm = (x, y, z) => { const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]; };
/** The way square to `d` at `roll` round it: 0 level with the ground to one side, a quarter turn its upper side. */
function sideOf(d, roll) {
  const l = Math.hypot(d[0], d[2]), s = l > 0.17 ? [-d[2] / l, 0, d[0] / l] : [1, 0, 0]; // d cross up
  const t = l > 0.17 ? [s[1] * d[2] - s[2] * d[1], s[2] * d[0] - s[0] * d[2], s[0] * d[1] - s[1] * d[0]] : [0, 0, 1];
  const c = Math.cos(roll), k = Math.sin(roll);
  return norm(s[0] * c + t[0] * k, s[1] * c + t[1] * k, s[2] * c + t[2] * k);
}
const turn = (d, s, ang) => { const c = Math.cos(ang), k = Math.sin(ang); return norm(d[0] * c + s[0] * k, d[1] * c + s[1] * k, d[2] * c + s[2] * k); };

/**
 * Grow a tree of a species and an age (AGES), 1 high, its crown's middle over the origin: the same tree for the same seed. The trunk first, then
 * stems, limbs and three levels of branches, each into the emptiest part of the crown and no further than its outline.
 * Returns { name, axes, trunk, S, level }: an axis is a branch with its points x, y, z, its radius r at each, `low` (the
 * lowest point of the way from the trunk to there), its order `lv` (0 the trunk, 5 the last twigs) and its `rank`; `level` is
 * how level the wood runs on the whole. A generator: it stops now and then so that the page can go on.
 */
export function* grow(name, seed = undefined, age = 'grown') {
  const S = habitOf(name, age); seed ??= S.seeds[0]; const rnd = random(seed * 7919 + name.length * 104729 + name.charCodeAt(0) * 31 + name.charCodeAt(1)), g = () => rnd() + rnd() - 1;
  const axes = [], ph = [rnd() * TAU, rnd() * TAU];
  const O = S.outline, n = O.length, uneven = S.lobes ?? 0.07;
  const half = y => { const u = clamp(y * n - 0.5, 0, n - 1), i = Math.min(n - 2, Math.floor(u)); return y > 1 ? 0 : lerp(O[i], O[i + 1], u - i); };
  /** How far out a point is: 1 on the crown's outline. */
  const out = (x, y, z) => {
    if (y > 1) return 9;
    const a = Math.atan2(z, x), R = half(y) * (1 + uneven * (Math.sin(2 * a + ph[0] + 5 * y) + 0.86 * Math.sin(3 * a + ph[1] - 7 * y)));
    return Math.hypot(x, z) / Math.max(R, 0.012);
  };
  // how many shoots end in each cell of the crown: a shoot that would end in a crowd does not grow
  const N = 18, grid = new Uint16Array(N * N * N), cell = (x, y, z) => {
    const i = Math.floor((x + 0.5) * N), j = Math.floor(y * N), k = Math.floor((z + 0.5) * N);
    return i < 0 || j < 0 || k < 0 || i >= N || j >= N || k >= N ? -1 : (i * N + j) * N + k;
  };
  const full = (x, y, z) => { const c = cell(x, y, z); return c < 0 ? 99 : grid[c]; };

  /** `low`: how low the way from the trunk to this node has come. The trunk and its stems count as high (1): nothing cuts them. */
  const dip = (a, stem) => a.low.push(stem ? 1 : Math.min(a.low.at(-1), a.y.at(-1)));
  /** Grow one axis: internodes of `ds`, a knee at each node away from the bud there (`side`), until `want` or the outline. */
  function shoot(parent, at, p, d, want, { lv, ds, stem = false, rise = 0, droop = 0, wander = 0, knee = 0, reach = 1, roll = rnd() * TAU, step = Math.PI }) {
    const steps = Math.max(1, Math.round(want / ds)), s = want / steps, w = wander * Math.sqrt(s / 0.03);
    const was = parent.low[Math.floor(at * (parent.x.length - 1) + 1e-6)], a = { lv, parent, at, low: [stem ? 1 : Math.min(was, p[1])], x: [p[0]], y: [p[1]], z: [p[2]], r: [], side: [null], dir: [d], kids: [], load: 0, len: 0 };
    let [x, y, z] = p, kx = 0, ky = 0, kz = 0, o = out(x, y, z);
    for (let i = 1; i <= steps; i++) {
      kx = kx * 0.5 + g() * w; ky = ky * 0.5 + g() * w; kz = kz * 0.5 + g() * w;
      const level = Math.hypot(d[0], d[2]); // a level branch bends most, up or down
      d = norm(d[0] + kx, d[1] + ky + (rise * (0.35 + i / steps) - droop * (1.2 - i / steps)) * level * s * 10, d[2] + kz);
      const nx = x + d[0] * s, ny = y + d[1] * s, nz = z + d[2] * s, on = out(nx, ny, nz);
      if (on > reach && on > o) { // stop on the outline
        const k = Math.max(0.35, clamp((reach - o) / (on - o), 0, 1));
        if (i === 1 || k > 0.4) { a.x.push(lerp(x, nx, k)); a.y.push(lerp(y, ny, k)); a.z.push(lerp(z, nz, k)); a.side.push(null); a.dir.push(d); a.len += s * k; dip(a, stem); }
        break;
      }
      x = nx; y = ny; z = nz; o = on; a.len += s;
      roll += step + g() * 0.35; const b = sideOf(d, roll);
      a.x.push(x); a.y.push(y); a.z.push(z); a.side.push(b); a.dir.push(d); dip(a, stem);
      if (knee) d = turn(d, b, -knee * RAD * (0.6 + 0.8 * rnd()));
    }
    const e = a.x.length - 1, c = cell(a.x[e], a.y[e], a.z[e]); if (c >= 0) grid[c]++;
    parent.kids.push(a); axes.push(a);
    return a;
  }
  /** Point and direction on an axis at share t of its nodes. */
  function on(a, t) {
    const u = clamp(t, 0, 1) * (a.x.length - 1), i = Math.min(a.x.length - 2, Math.floor(u)), k = u - i;
    return [[lerp(a.x[i], a.x[i + 1], k), lerp(a.y[i], a.y[i + 1], k), lerp(a.z[i], a.z[i + 1], k)], norm(a.x[i + 1] - a.x[i], a.y[i + 1] - a.y[i], a.z[i + 1] - a.z[i])];
  }
  const compass = (az, tilt) => [Math.cos(az) * Math.sin(tilt), Math.cos(tilt), Math.sin(az) * Math.sin(tilt)];
  const step = S.side === 'two' ? Math.PI : S.side === 'pair' ? Math.PI / 2 : GOLDEN;

  // ---- the trunk: its foot under the summer trunk's ----
  const L = S.leader, trunk = { lv: 0, parent: null, at: 0, low: [], x: [], y: [], z: [], r: [], kids: [], load: 0, len: L };
  for (let i = 0, m = Math.max(6, Math.round(L / 0.05)), sx = 0, sz = 0; i <= m; i++) {
    const y = L * i / m, k = clamp(y / 0.35, 0, 1); if (i > 3) { sx += g() * 0.003; sz += g() * 0.003; }
    trunk.x.push(lerp(S.foot[0], S.to[0], k) + sx); trunk.y.push(y); trunk.z.push(lerp(S.foot[1], S.to[1], k) + sz); trunk.low.push(1);
  }
  axes.push(trunk);
  // ---- where the trunk divides ----
  const stems = [], F = S.stems;
  for (let i = 0, a0 = rnd() * TAU; F && i < F.n; i++) {
    const u = i / (F.n - 1), t = Math.min(1, lerp(F.from, F.till, u) / L), [p] = on(trunk, t);
    const tilt = (i === F.n - 1 ? F.ang[0] * 0.6 : lerp(F.ang[1], F.ang[0], u)) * RAD * (1 + 0.15 * g());
    stems.push(shoot(trunk, t, p, compass(a0 + i * GOLDEN + g() * 0.3, tilt), 1.1, { lv: 1, stem: true, ds: 0.045, rise: F.out, wander: S.wander * 0.7, knee: S.knee * 0.4, reach: 0.96, step: GOLDEN }));
  }
  yield;

  // ---- limbs: more where the crown is wide ----
  const B = S.limbs, limbs = [], top = Math.min(B.till, L * 0.975);
  const share = []; let sum = 0; // heights on the trunk, by the crown's width a little above
  for (let i = 0; i <= 40; i++) { sum += 0.05 + half(Math.min(0.97, lerp(B.from, top, i / 40) + 0.06)); share.push(sum); }
  const heightAt = u => { let i = 0; while (i < 40 && share[i] < u * sum) i++; return lerp(B.from, top, i / 40); };
  for (const b of [trunk, ...stems]) {
    const own = b === trunk, count = own ? B.n : B.per; let az = rnd() * TAU;
    for (let i = 0; i < count; i++) {
      const W = own && B.whorl, rings = W && Math.ceil(count / W), u = W ? ((Math.floor(i / W) + 0.5 + 0.12 * g()) / rings) ** 0.92 : (i + 0.5 + 0.35 * g()) / count; // rings stand a little closer toward the top
      const t = W ? lerp(B.from, top, u) / L : own ? heightAt(u) / L : lerp(own ? 0 : B.clear ?? 0.12, B.till, u), [p, d] = on(b, t);
      if (W && i % W === 0) az = rnd() * TAU;
      let best = null;
      for (let c = 0; c < (W ? 2 : 4); c++) { // the emptiest of four ways round
        const roll = W ? az + (i % W + 0.25 * c + 0.3 * g()) * TAU / W : az + c * 1.3 + g() * 0.3, h = own ? clamp((p[1] - B.from) / (0.97 - B.from), 0, 1) : u;
        const tilt = lerp(B.low, B.high, h ** (own ? 0.8 : 1)) * RAD * (1 + 0.10 * g()), v = own ? compass(roll, tilt) : turn(d, sideOf(d, roll), tilt);
        const reach = half(p[1]) * 0.7, q = [p[0] + v[0] * reach, p[1] + v[1] * reach, p[2] + v[2] * reach];
        const cost = full(...q) + (out(...q) > 1.05 ? 3 : 0) + (out(p[0] + v[0] * 0.05, p[1] + v[1] * 0.05, p[2] + v[2] * 0.05) > 1 ? 9 : 0) + c * 0.4
          - (own ? 0 : 2 * (v[0] * p[0] + v[2] * p[2]) / Math.max(0.05, Math.hypot(p[0], p[2]))); // off a stem: away from the others
        if (!best || cost < best.cost) best = { cost, v, roll, h };
      }
      if (!W) az = best.roll + GOLDEN;
      const low = own ? 1 - best.h : 0.5;
      limbs.push(shoot(b, t, p, best.v, own ? 0.7 : 0.42, { lv: own ? 1 : 2, ds: S.node[0], rise: B.rise, droop: B.droop * low * low, wander: S.wander, knee: S.knee, reach: 0.86 + 0.12 * rnd(), roll: S.side === 'pair' ? undefined : (i % 2) * Math.PI, step }));
    }
  }
  if (!F) { const [p, d] = on(trunk, 1); limbs.push(shoot(trunk, 1, p, d, Math.max(0.02, 0.98 - L), { lv: 1, ds: S.node[0], wander: S.wander * 0.5, reach: 1, step })); }
  yield;

  // ---- branches, their branches and the twigs: one bud at a node, or two that face each other ----
  function* bear(parents, k, { lv, lenOf, reach }) {
    const buds = [], kids = [], from = (S.from ?? [0.22, 0.15, 0.2])[k], most = S.most[k], pull = S.hang?.[k] ?? 0; let c = 0;
    for (const a of parents) for (let e = a.x.length - 1, i = Math.max(1, Math.round(from * e)); i <= e; i++) {
      const tip = i === e; if (!a.side[i] && !tip) continue;
      const s = a.side[i] ?? sideOf(a.dir[i], rnd() * TAU); // the end of an axis forks: it goes on between its last buds
      buds.push([a, i, s, tip]); if (S.side === 'pair' || tip) buds.push([a, i, [-s[0], -s[1], -s[2]], tip]);
    }
    const keep = most / buds.length; // no more shoots than the triangles allow
    for (const [a, i, s, tip] of buds) {
      if (rnd() > keep * (tip ? 1.3 : 0.95)) continue;
      const t = i / (a.x.length - 1), p = [a.x[i], a.y[i], a.z[i]];
      let v = turn(a.dir[i], s, lerp(S.ang[0], S.ang[1], t) * RAD * (tip ? 0.55 : 1) * (1 + 0.25 * g())); const want = lenOf(a, t) * (0.7 + 0.6 * rnd());
      if (pull) { const q = (1 - Math.abs(pull)); v = norm(v[0] * q, v[1] * q - pull, v[2] * q); }
      if (full(p[0] + v[0] * want, p[1] + v[1] * want, p[2] + v[2] * want) >= S.crowd * [0, 0, 0, 1, 2, 5][lv]) continue;
      kids.push(shoot(a, t, p, v, want, { lv, ds: S.node[k + 1] ?? 1, rise: S.rise, wander: S.wander, knee: S.knee, reach: reach + 0.06 * rnd(), step, roll: S.side === 'two' ? (rnd() < 0.5 ? 0 : Math.PI) : undefined }));
      if (++c % 100 === 0) yield;
    }
    return kids;
  }
  const lv3 = yield* bear([...limbs, ...stems], 0, { lv: 3, lenOf: (a, t) => clamp(S.len[0] * a.len * (1.25 - t), 0.045, 0.20), reach: 0.94 });
  const lv4 = yield* bear([...lv3], 1, { lv: 4, lenOf: (a, t) => clamp(S.len[1] * a.len * (1.3 - 0.7 * t), 0.032, 0.09), reach: 0.97 });
  yield* bear([...lv4], 2, { lv: 5, lenOf: () => S.twig, reach: 1.0 });

  // ---- thickness: a branch is as thick as the twigs it carries ask for ----
  const P = 2.25; let c = 0;
  for (let i = axes.length - 1; i >= 0; i--) { const a = axes[i]; a.load += a.len / 0.04; if (a.parent) a.parent.load += a.load; }
  yield;
  for (const a of axes) {
    if (++c % 500 === 0) yield;
    const e = a.x.length - 1, kids = a.kids.slice().sort((p, q) => q.at - p.at); let carried = 0, k = 0;
    for (let i = e; i >= 0; i--) {
      const t = i / e - (a.lv ? 0 : 0.6 / e); while (k < kids.length && kids[k].at >= t) carried += kids[k++].load;
      a.r[i] = S.r * Math.min(1, (carried + a.len / 0.04 * (1 - i / e)) / trunk.load) ** (1 / P);
    }
    if (!a.parent) continue; // never thicker than what it grows from; the stem that goes on from the trunk's end, nearly as thick
    const cap = (a.lv === 1 && a.at === 1 ? 0.97 : 0.85) * forkOf(a).w;
    for (let i = 0; i <= e && a.r[i] > cap; i++) a.r[i] = cap;
  }
  // ---- to the size of the crown in leaf: its width and its top ----
  yield;
  const lo = [9, 9], hi = [-9, -9]; let tall = 0;
  for (const a of axes) if (a.lv) for (let i = 0; i < a.x.length; i++) {
    lo[0] = Math.min(lo[0], a.x[i]); hi[0] = Math.max(hi[0], a.x[i]); lo[1] = Math.min(lo[1], a.z[i]); hi[1] = Math.max(hi[1], a.z[i]); tall = Math.max(tall, a.y[i]);
  }
  const wide = 2 * S.box / (hi[0] - lo[0] + hi[1] - lo[1]); let all = 0, level = 0;
  for (const [k, a] of axes.entries()) {
    if (k % 1000 === 0) yield;
    a.rank = a.lv < 3 ? 0 : (k * 0.618034) % 1; // which branches a far eye goes without first, spread evenly (mesh)
    for (let i = 0; i < a.x.length; i++) {
      a.x[i] *= wide; a.y[i] /= tall; a.z[i] *= wide; a.low[i] = Math.min(1, a.low[i] / tall); if (!i) continue;
      const dx = a.x[i] - a.x[i - 1], dy = a.y[i] - a.y[i - 1], dz = a.z[i] - a.z[i - 1], l = Math.hypot(dx, dy, dz) || 1, w = l * a.r[i];
      all += w; level += w * (1 - (dy / l) ** 2);
    }
  }
  yield;
  return { name, age, axes, trunk, S, level: level / all }; // level: how level its wood runs on the whole, for the snow on it
}
/** Run a generator to its end at once. */
export function whole(work) { let r; do r = work.next(); while (!r.done); return r.value; }

// ---- the drawing ----
const HEAVY = 0.3; // a limb thicker than this share of the trunk is a heavy one: the stems, three to six of a tree
/** Where a branch leaves what bears it: how thick that is there (`w`), which way it runs (`d`), and the point on its axis so far below the fork (`before`). */
export function forkOf({ at, parent: p }) {
  const u = at * (p.x.length - 1), j = Math.min(p.x.length - 2, Math.floor(u)), node = i => [p.x[i], p.y[i], p.z[i]], mix = (a, b, k) => a.map((v, i) => lerp(v, b[i], k));
  return {
    w: lerp(p.r[j], p.r[j + 1], u - j), d: norm(p.x[j + 1] - p.x[j], p.y[j + 1] - p.y[j], p.z[j + 1] - p.z[j]),
    before(h) {
      let q = mix(node(j), node(j + 1), u - j);
      for (let i = j; i >= 0; i--) { const a = node(i), l = Math.hypot(q[0] - a[0], q[1] - a[1], q[2] - a[2]); if (l > h) return mix(q, a, h / l); h -= l; q = a; }
      return q; // no more of it: its own start
    },
  };
}
/**
 * A limb with the rings of its base, for an eye that stands before the tree. The trunk divides into its heavy limbs: such a limb starts
 * inside, nearly two of the trunk's widths below the fork, as wide as the trunk and along with it, and bends into its own way (a
 * parabola) and its own width; there it also takes over the trunk's light step by step (`skin`). A lighter limb is wide where it
 * starts, which leaves a collar where it comes out.
 */
export function joined(a, S, thick) {
  if (a.lv > 2) return a; const { x, y, z, r, low } = a, { w, d, before } = forkOf(a);
  if (r[0] <= HEAVY * S.r) return { ...a, r: [Math.max(r[0], Math.min(1.7 * r[0], 0.7 * w, r[0] > thick ? 1 : thick)), ...r.slice(1)] };
  const l = Math.hypot(x[1] - x[0], y[1] - y[0], z[1] - z[0]), m = Math.min(3 * w, 0.9 * l) / l, from = before(3.5 * w), T = [0, 0.25, 0.5, 0.75, 1];
  const bend = (q, k) => T.map(t => (1 - t) ** 2 * from[k] + 2 * t * (1 - t) * q[0] + t * t * lerp(q[0], q[1], m)).concat(q.slice(1));
  return { ...a, x: bend(x, 0), y: bend(y, 1), z: bend(z, 2), r: T.map(t => lerp(0.9 * w, r[0], t * t * (3 - 2 * t))).concat(r.slice(1)), skin: low[0] === 1 && T.map(t => Math.max(0, 1 - 1.4 * t)), d, low: T.map(() => low[0]).concat(low.slice(1)) };
}
/** How far the trunk runs out into roots round about, one number for each side of its tube: shares of its radius. */
const ROOTS = [1.15, 0.1, 0.55, 0.95, 0, 0.7, 1.2, 0.15, 0.3];
/** The trunk with rings for its flare: it widens a little all the way down, and to half as much again where it meets the ground. Where it goes on in a stem its end lies inside that. `root`: how high a ring is over the ground. */
function flared({ x, y, z, r, kids }, S) {
  const ys = [0, S.ground, S.ground + 0.006, S.ground + 0.014, S.ground + 0.028].filter(h => h < y.at(-1) * 0.98).concat(y.filter(h => h > S.ground + 0.045)), o = { x: [], y: ys, z: [], r: [], low: ys.map(() => 1), root: ys.map(h => Math.max(-0.005, h - S.ground)) };
  for (const h of ys) {
    let i = 0; while (i < y.length - 2 && y[i + 1] < h) i++;
    const k = clamp((h - y[i]) / (y[i + 1] - y[i]), 0, 1);
    o.x.push(lerp(x[i], x[i + 1], k)); o.z.push(lerp(z[i], z[i + 1], k)); o.r.push(lerp(r[i], r[i + 1], k) * (1 + 0.5 * Math.exp(-Math.max(0, h - S.ground) / 0.011) + 0.15 * Math.max(0, 1 - h / 0.2)));
  }
  if (r.at(-1) > HEAVY * S.r && kids.some(k => k.at === 1)) o.r[o.r.length - 1] *= 0.8;
  return o;
}
const KEEP = 0.36; // the middle version keeps the twigs of the lowest ranks, this share of them, each wider by what the others leave open
const spray = a => { while (a.lv > 4 && a.parent.lv > 3) a = a.parent; return a.rank; }; // a twig's rank there is that of the branch it grows on: both stay or both go
const BENDS = 1.16; // and by what its limbs lose: they run straight past every second bud and end in a point (measured, tests: both versions show as much wood)
/**
 * A grown tree as triangles. Thick wood is a tube. Thin wood is a ribbon two points wide that the shader (growntrees.js)
 * turns to the eye: `limb` is the way the branch runs and, in w, how far this edge stands from its middle (0: a tube's
 * point, which stands where it is; its x is the tube's radius). A ribbon's normal is the shader's to make, so `normal` x
 * holds the branch's rank, 0 to 0.9. `normal` w: how much of the light gets there through the leaves, by `open` (crown-math.js opening; 1
 * without it). `mid`: about a quarter of the triangles, for a tree some 50 m off and more. `leafy`: the wood of a tree in leaf, a third of it: the pictures
 * of the leaves have their own twigs, so the last ones are left out, and the branches that bear them are one triangle each.
 * Returns { position, normal, limb, color, index } as typed arrays, all but the last of four numbers a point and normalized (`position` w is not used). A generator: it
 * stops now and then so that the page can go on.
 */
export function* mesh(tree, { mid = false, open = null, leafy = false } = {}) {
  const { S } = tree, axes = leafy ? tree.axes.filter(a => a.lv <= (mid ? 3 : 4)) : tree.axes, one = a => a.lv >= 4 && (mid || leafy || a.x.length === 2); // one triangle does for it
  const R = S.r, thick = R * (mid ? 0.42 : 0.2), seen = [0, 0, 0, 1];
  const goesOn = a => a.kids.some(k => k.at === 1), forks = a => !mid && goesOn(a) && !(leafy && a.lv >= 4); // it does not end in a point, or its last twigs would hang loose
  const shown = a => { const e = a.r.length - 1; let w = 0; for (let i = 0; i < e; i++) w += a.r[i] + (i + 1 < e || goesOn(a) ? a.r[i + 1] : 0); return a.len * w / e; }; // what the near version shows of it
  let cap = 0, all = 0, kept = 0; const twigs = [];
  for (const a of axes) {
    cap += (a.x.length + (a.parent ? 4 : 5)) * (a.r[0] > thick ? 11 : 2) + 2;
    if (mid && a.lv >= 4) { all += shown(a); if (spray(a) < KEEP) { kept += a.len * a.r[0]; twigs.push(a); } }
    if (!mid && one(a)) twigs.push(a);
  }
  const P = new Int16Array(cap * 4), N = new Int8Array(cap * 4), L = new Int16Array(cap * 4), C = new Uint8Array(cap * 4), I = new Uint16Array(cap * 6);
  let n = 0, m = 0, c = 0; yield;
  function put(x, y, z, nx, ny, nz, dx, dy, dz, w, r, low) {
    const k = clamp((r / R - 0.05) / 0.35, 0, 1), j = n * 4;
    P[j] = Math.round(clamp(x, -1, 1) * 32767); P[j + 1] = Math.round(clamp(y, -1, 1) * 32767); P[j + 2] = Math.round(clamp(z, -1, 1) * 32767);
    if (open) open(x, y, z, seen);
    N[j] = Math.round(nx * 127); N[j + 1] = Math.round(ny * 127); N[j + 2] = Math.round(nz * 127); N[j + 3] = Math.round(127 * clamp(seen[3], 0, 1));
    L[j] = Math.round(dx * 32767); L[j + 1] = Math.round(dy * 32767); L[j + 2] = Math.round(dz * 32767); L[j + 3] = w === 0 ? 0 : Math.round(w * 32767) || Math.sign(w);
    for (let i = 0; i < 3; i++) C[j + i] = Math.round(255 * lerp(S.twigs[i], S.bark[i], k));
    C[j + 3] = Math.round(255 * clamp(low, 0, 1));
    return n++;
  }
  const tri = (a, b, c) => { I[m++] = a; I[m++] = b; I[m++] = c; };
  const TIP = 1 / 32767, wide = mid ? BENDS * all / Math.max(kept, 1e-9) : 1;
  for (const a of axes) {
    if (++c % 300 === 0) yield;
    if (one(a)) continue;
    const { x, y, z, r, low, skin, d, root } = !a.parent ? flared(a, S) : mid ? a : joined(a, S, thick), e = x.length - 1, h = 0.9 * a.rank, hop = !mid || !a.parent ? 1 : a.lv === 3 ? Math.max(1, (e + 1) >> 1) : 2, fork = forks(a);
    let ring = -1, sides = 0, sx = 0, sy = 0, sz = 0, edge = -1;
    for (let i = 0, was = 0; ; was = i, i = Math.min(e, i + hop)) {
      const next = Math.min(e, i + hop); let dx = x[next] - x[was], dy = y[next] - y[was], dz = z[next] - z[was]; const l = Math.hypot(dx, dy, dz) || 1; dx /= l; dy /= l; dz /= l;
      if (r[i] > thick && edge < 0) { // a ring of the tube, turned as little as can be from the ring before
        if (!sides) { sides = mid ? (a.lv ? 4 : 6) : a.r[0] > R * 0.6 ? 9 : a.r[0] > R * HEAVY ? 7 : 5; [sx, sy, sz] = sideOf([dx, dy, dz], 0); }
        const k = sx * dx + sy * dy + sz * dz; sx -= dx * k; sy -= dy * k; sz -= dz * k; const q = Math.hypot(sx, sy, sz); sx /= q; sy /= q; sz /= q;
        const tx = dy * sz - dz * sy, ty = dz * sx - dx * sz, tz = dx * sy - dy * sx, at = n, wd = r[i] * Math.PI / (sides * Math.sin(Math.PI / sides)); // few sides look narrower than a round branch: out to the same mean width
        for (let j = 0; j < sides; j++) {
          const c = Math.cos(j / sides * TAU), s = Math.sin(j / sides * TAU), nx = sx * c + tx * s, ny = sy * c + ty * s, nz = sz * c + tz * s, out = wd * (root ? 1 + 0.2 * Math.exp(-root[i] / 0.03) + 0.75 * ROOTS[j % ROOTS.length] * Math.exp(-root[i] / 0.0075) : 1), X = x[i] + nx * out, Y = y[i] + ny * out, Z = z[i] + nz * out;
          if (!skin?.[i]) { put(X, Y, Z, nx, ny, nz, wd, 0, 0, 0, r[i], low[i]); continue; }
          const q = [X - a.x[0], Y - a.y[0], Z - a.z[0]], up = q[0] * d[0] + q[1] * d[1] + q[2] * d[2], bark = norm(q[0] - d[0] * up, q[1] - d[1] * up, q[2] - d[2] * up); // how the trunk's bark lies there
          put(X, Y, Z, ...norm(...[nx, ny, nz].map((v, k) => lerp(v, bark[k], skin[i]))), wd, 0, 0, 0, r[i], low[i]);
        }
        if (ring >= 0) for (let j = 0; j < sides; j++) { const j1 = (j + 1) % sides; tri(ring + j, ring + j1, at + j); tri(at + j, ring + j1, at + j1); }
        ring = at;
        if (!a.parent && (i === e || (next === e && !fork && r[i] > HEAVY * R))) { // the trunk ends in a cone: no open end between its stems
          const h = i === e ? r[i] : l, top = put(x[i] + dx * h, y[i] + dy * h, z[i] + dz * h, dx, dy, dz, 0, 0, 0, 0, r[i], low[i]); for (let j = 0; j < sides; j++) tri(at + j, at + (j + 1) % sides, top); break;
        }
        if (i === e) break;
        if (r[next] > thick) continue;
      }
      if (i === e && !fork) { const at = put(x[i], y[i], z[i], h, 0, 0, dx, dy, dz, TIP, r[i], low[i]); if (edge >= 0) tri(edge, edge + 1, at); break; }
      const at = put(x[i], y[i], z[i], h, 0, 0, dx, dy, dz, -r[i], r[i], low[i]); put(x[i], y[i], z[i], h, 0, 0, dx, dy, dz, r[i], r[i], low[i]);
      if (edge >= 0) { tri(edge, edge + 1, at); tri(at, edge + 1, at + 1); }
      if (i === e) break;
      edge = at;
    }
  }
  for (const a of twigs) {
    if (++c % 500 === 0) yield;
    const { x, y, z, r, low } = a, e = x.length - 1, l = Math.hypot(x[e] - x[0], y[e] - y[0], z[e] - z[0]) || 1, w = r[0] * wide, h = 0.9 * (mid ? spray(a) / KEEP : a.rank);
    const at = (i, v) => put(x[i], y[i], z[i], h, 0, 0, (x[e] - x[0]) / l, (y[e] - y[0]) / l, (z[e] - z[0]) / l, v, r[0], low[e]), p = at(0, -w), q = at(0, w);
    if (forks(a)) { const s = at(e, -r[e]); tri(p, q, s); tri(s, q, at(e, r[e])); } else tri(p, q, at(e, TIP));
  }
  return { position: P.slice(0, n * 4), normal: N.slice(0, n * 4), limb: L.slice(0, n * 4), color: C.slice(0, n * 4), index: I.slice(0, m) };
}

// ---- where the bare trees stand ----
const GAP = 1.5; // metres: crowns nearer to each other than this (and up to twice this) count as one
/** The crowns in a mesh of leaves that holds one tree or several joined: { lo, hi } boxes, from its points `P` (x, y, z, metres). */
export function crownsOf(P) {
  const cells = new Map(), key = (i, k) => i * 65536 + k, sets = [];
  for (let i = 0; i < P.length; i += 3) {
    const a = key(Math.floor(P[i] / GAP) + 32768, Math.floor(P[i + 2] / GAP) + 32768), c = cells.get(a);
    if (c) c.push(i); else cells.set(a, [i]);
  }
  while (cells.size) {
    const set = { lo: [Infinity, Infinity, Infinity], hi: [-Infinity, -Infinity, -Infinity], n: 0 }, todo = [cells.keys().next().value];
    while (todo.length) {
      const a = todo.pop(), pts = cells.get(a); if (!pts) continue;
      cells.delete(a); set.n += pts.length;
      for (const i of pts) for (let k = 0; k < 3; k++) { set.lo[k] = Math.min(set.lo[k], P[i + k]); set.hi[k] = Math.max(set.hi[k], P[i + k]); }
      for (let i = -1; i <= 1; i++) for (let k = -1; k <= 1; k++) if (i || k) todo.push(a + i * 65536 + k);
    }
    sets.push(set);
  }
  const most = Math.max(...sets.map(s => s.n)); return sets.filter(s => s.n > most * 0.05); // a leaf or two that lies apart is no tree
}
const FIRST = Object.fromEntries(Object.entries(ALL).map(([k, S]) => [k, S.outline.findIndex(v => v > 0.05) / S.outline.length])); // where the crown starts
/** The limbs a tree of this species lost low down, for a crown that starts at share `low` of its height: branches under the height returned are left out. An evergreen keeps them all: the tiles' own are no measure for it. */
export const clearOf = (name, low) => (!EVERGREENS[name] && low > FIRST[name] + 0.05 ? low - 0.02 : 0);
const LEAF = 0.055; // how much wider the leaves of a grown tree stand than its twigs, both sides together, a share of its height (measured on the twelve)
/** How wide a tree is against its form in leaf: `x` and `z` its crown's sides, `h` its height, metres. An evergreen against the tiles' trees of its kind (`tile`), so that it keeps its own form and only differs from it as they do from each other. */
export const wideOf = (name, x, z, h) => clamp((x + z) / 2 / h / (ALL[name].tile ?? ALL[name].box + LEAF), 0.4, 2.5);
/**
 * Where the trunks of a tree, or of several joined, meet the ground: [x, y, z] of each, the lowest first, from the points `P`
 * and triangles `I` of its wood (metres). Of the pieces the mesh falls into, a trunk is one that stands upright and is
 * thicker below than above: a limb that hangs to the ground is not, nor is one that spreads. The stems of a forked trunk are
 * in the list too, above its foot.
 */
export function* feetOf(P, I) {
  const root = Int32Array.from({ length: P.length / 3 }, (_, i) => i), pieces = new Map(), find = i => { while (root[i] !== i) i = root[i] = root[root[i]]; return i; };
  let bottom = Infinity, top = -Infinity;
  for (let t = 0; t < I.length; t += 3) { const r = find(I[t]); root[find(I[t + 1])] = r; root[find(I[t + 2])] = r; }
  yield;
  for (let t = 0; t < I.length; t += 3) {
    const r = find(I[t]), a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3; let p = pieces.get(r);
    if (!p) pieces.set(r, p = { area: 0, at: 0, lo: [Infinity, Infinity, Infinity], hi: [-Infinity, -Infinity, -Infinity], n: 0, x: 0, z: 0 });
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    const area = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx); p.area += area; p.at += area * (P[a + 1] + P[b + 1] + P[c + 1]) / 3;
    for (const i of [a, b, c]) for (let k = 0; k < 3; k++) { const v = P[i + k]; if (v < p.lo[k]) p.lo[k] = v; if (v > p.hi[k]) p.hi[k] = v; }
    bottom = Math.min(bottom, p.lo[1]); top = Math.max(top, p.hi[1]);
  }
  yield;
  for (const [r, { area, at, lo, hi }] of pieces) { // the middle of its bark lies under its own middle: it tapers upward
    const up = hi[1] - lo[1]; if (up < 0.1 * (top - bottom) || Math.max(hi[0] - lo[0], hi[2] - lo[2]) > 1.3 * up || at / area > lo[1] + 0.55 * up) pieces.delete(r);
  }
  for (let i = 0; i < P.length; i += 3) { const p = pieces.get(find(i / 3)); if (p && P[i + 1] < p.lo[1] + 0.05 * (p.hi[1] - p.lo[1])) { p.n++; p.x += P[i]; p.z += P[i + 2]; } }
  return [...pieces.values()].map(p => [p.x / p.n, p.lo[1], p.z / p.n]).sort((a, b) => a[1] - b[1]);
}
const across = ({ lo, hi }) => (hi[0] - lo[0] + hi[2] - lo[2]) / 2;
const over = (a, b) => [0, 2].every(k => { const m = (b.lo[k] + b.hi[k]) / 2; return m > a.lo[k] && m < a.hi[k]; }); // the middle of b lies in a, on the map
const aside = ({ lo, hi }, f) => [0, 2].map(k => f[k] - (lo[k] + hi[k]) / 2); // how far a point stands from the middle of a crown
/** The lowest of the `feet` (feetOf) under a crown, or undefined. */
const footOf = (c, feet) => feet.find(f => Math.hypot(...aside(c, f)) < across(c) / 2);
/**
 * A crown whose trunk stands far to one side is two trees grown into one, the other's trunk missing from the mesh: the part
 * that lies evenly about the trunk, and the rest. Else the crown alone.
 */
export function parted(c, foot) {
  const d = foot ? aside(c, foot) : [0, 0], k = Math.abs(d[0]) > Math.abs(d[1]) ? 0 : 1, i = k * 2; if (Math.abs(d[k]) < 0.15 * (c.hi[1] - c.lo[1])) return [c];
  const cut = 2 * foot[i] - (d[k] > 0 ? c.hi[i] : c.lo[i]), lo = [...c.lo], hi = [...c.hi]; if (d[k] > 0) lo[i] = hi[i] = cut; else hi[i] = lo[i] = cut;
  return d[k] > 0 ? [{ lo, hi: c.hi }, { lo: c.lo, hi }] : [{ lo: c.lo, hi }, { lo, hi: c.hi }];
}
/**
 * The bare tree for a summer crown `{ lo, hi }`: it stands on the trunk's `foot`, else under the crown's middle, as high and
 * as wide, turned as the summer tree is when its trunk stands to one side, else by `yaw`. `wood` is the box of its branches:
 * it tells the ground, and how wide the tree is where the file keeps only a tuft of the leaves or none.
 */
export function treeOf(name, crown, foot = null, wood = null, yaw = 0) {
  const S = ALL[name]; let { lo, hi } = crown ?? wood;
  if (wood && (!crown || across(crown) < 0.9 * across(wood))) { // leaves reach a tenth of the width past the branches on each side
    const x = 0.1 * (wood.hi[0] - wood.lo[0]), z = 0.1 * (wood.hi[2] - wood.lo[2]); lo = [wood.lo[0] - x, wood.lo[1], wood.lo[2] - z]; hi = [wood.hi[0] + x, hi[1], wood.hi[2] + z];
  }
  const y = foot?.[1] ?? wood?.lo[1] ?? lo[1] - (hi[1] - lo[1]) * FIRST[name] / (1 - FIRST[name]), h = hi[1] - y, wide = wideOf(name, hi[0] - lo[0], hi[2] - lo[2], h);
  const [dx, dz] = foot ? aside({ lo, hi }, foot) : [0, 0]; if (Math.hypot(...S.foot) > 0.015 && Math.hypot(dx, dz) > 0.01 * h) yaw = Math.atan2(S.foot[1], S.foot[0]) - Math.atan2(dz, dx);
  const c = Math.cos(yaw) * h * wide, s = Math.sin(yaw) * h * wide;
  const base = foot ? [foot[0] - S.foot[0] * c - S.foot[1] * s, y, foot[2] + S.foot[0] * s - S.foot[1] * c] : [(lo[0] + hi[0]) / 2, y, (lo[2] + hi[2]) / 2];
  return { base, h, yaw, wide, clear: clearOf(name, (lo[1] - y) / h), lo, hi, leafless: !crown };
}
/**
 * The bare trees for a mesh of leaves (points `leaves`) and its wood (points `P`, triangles `I`; none when the file has none),
 * one tree or several joined: one for each crown, and one for each trunk that stands without leaves (`leafless`).
 */
export function* treesOf(name, leaves, P = null, I = null) {
  const crowns = crownsOf(leaves); yield;
  const woods = P ? crownsOf(P) : []; yield;
  const feet = P ? yield* feetOf(P, I) : [], trees = []; yield;
  const turned = ({ lo, hi }) => hash2(Math.round((lo[0] + hi[0]) / 4), Math.round((lo[2] + hi[2]) / 4)) * TAU; // by the place, to 2 m: neighbours differ, and one tree is turned alike in each file that has it
  for (const c of crowns) {
    const foot = footOf(c, feet), [own, rest] = parted(c, foot);
    trees.push(treeOf(name, own, foot, rest ? null : woods.find(w => over(c, w) || over(w, c)), turned(own)));
    if (rest) trees.push(treeOf(name, rest, null, { lo: [rest.lo[0], foot[1], rest.lo[2]], hi: rest.hi }, turned(rest)));
  }
  for (const w of woods) { const foot = footOf(w, feet); if (foot && !crowns.some(c => over(c, w) || over(w, c))) trees.push(treeOf(name, null, foot, w, turned(w))); }
  return trees;
}
