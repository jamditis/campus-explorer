// Pure. Trees drawn as camera-facing cards cut from one baked atlas (viewer/treecards.*, baked by tools/treebake/bake.mjs
// from the grown trees): which picture a card shows, which kind a tree with none of its own (a land-cover tree) borrows, and
// the colour of a tree's leaves, on its card and on its meshes.

/** Elevations baked, degrees above the horizon: across a lawn, from the overview, from above. */
export const TREE_EL = [6, 36, 70];
/** Azimuths baked at each of them, evenly round the tree, the first toward +z: a crown looks alike from every side of above. */
export const TREE_AZ = [6, 6, 3];
/** Side of one picture in the atlas, pixels (how the crown is open there has half this). */
export const TREE_FRAME = 128;

/**
 * The atlas column of the picture closest to a view: `toCam` the unit direction from the tree to the eye (world),
 * `yaw` how far this tree is turned from its form, radians. The shader does the same sums
 * (treecards.js cardMaterial); this copy is what the tests hold it to.
 */
export function frameFor(toCam, yaw, az = TREE_AZ, el = TREE_EL) {
  const [x, y, z] = toCam;
  const elev = Math.asin(Math.max(-1, Math.min(1, y))) * 180 / Math.PI;
  let j = 0; for (let i = 1; i < el.length; i++) if (Math.abs(elev - el[i]) < Math.abs(elev - el[j])) j = i;
  const n = az[j], k = ((Math.round((Math.atan2(x, z) - yaw) * n / (2 * Math.PI)) % n) + n) % n;
  return az.slice(0, j).reduce((a, b) => a + b, 0) + k;
}
/** The views of an atlas, column by column: { a, e }, azimuth and elevation in radians. */
export const viewsOf = (az = TREE_AZ, el = TREE_EL) => el.flatMap((e, j) => Array.from({ length: az[j] }, (_, k) => ({ a: k * 2 * Math.PI / az[j], e: e * Math.PI / 180 })));

/** Whether a species stands bare in winter (viewer/tree-grow-math.js grows it then); the evergreens keep their picture. */
export const sheds = name => !/Pine|Spruce|Fir|Hemlock|Cedar/i.test(name);

/** How much darker and browner the wood of a tree is beside its leaves, against its tones on a day of snow (leaves.js woodShade). */
export const JULY = [0.42, 0.37, 0.31];
/** The same for a tree that the season has left bare, with no snow about it: darker and browner than beside snow. UNVERIFIED, by eye beside the photographs of 10 December 2020. */
export const BARE = [0.6, 0.51, 0.42];
/** So many leaves lie behind one another in a crown: where one has come down the next still closes the gap, until few are left. By measure on a grown red maple with 0 to 85 % of its leaves down: card and meshes cover the same within 4 points (UNVERIFIED against real crowns). */
export const LAYERS = 2;
/** The share of a crown that one can see through, or sees as bare wood, when `down` of its leaves have come down. */
export const gapsOf = down => (Math.exp(LAYERS * down) - 1) / (Math.exp(LAYERS) - 1);
const light = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
/** The colour of a trunk on a card: `wood`, the mean of what wood the picture shows, is mostly twigs. The colour of the `bark`, as light as that mean, so that what the bake measured still holds. */
export function trunkTone(bark, wood, leafy = true) { const c = bark.map((v, i) => (leafy ? v * JULY[i] : v)), k = light(wood) / light(c); return c.map(v => v * k); }

/** A small stable hash of a position, 0..1: the same tree picks the same species and tint every load. */
export function hash2(x, z) {
  const s = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453;
  return s - Math.floor(s);
}

/** How far a card may be drawn wider or slimmer than its kind grew. */
const STRETCH = 1.25;
/** The kinds that a tree without one can have: [atlas row, width at height 1] of each broadleaf. Conifers stand only where the model put one. `rows` is treecards.json's list. */
export function farKinds(rows) {
  const all = rows.map((s, i) => [i, s.width]), shed = all.filter(([i]) => sheds(rows[i].name)); return shed.length ? shed : all;
}
/**
 * The town's tree of a crown `across` metres wide and `high` metres high, as the laser scan has it: { row, h, wide }, the atlas row, its height and how much wider than its kind
 * it is drawn. The kind is one of `kinds` (farKinds) that grow in about that shape, chosen by the hash `k`: a slim tall crown is a beech or an oak, a broad one a maple. With any
 * kind for any crown, a tree in a wood had to come down by a sixth, or stand twice as wide as the scan has it.
 */
export function farShape(kinds, k, across, high) {
  const want = across / high; let fit = kinds.filter(([, w]) => w / want < STRETCH && want / w < STRETCH);
  if (!fit.length) { const w = kinds.reduce((b, [, w]) => (Math.abs(w - want) < Math.abs(b - want) ? w : b), Infinity); fit = kinds.filter(q => q[1] === w); }
  const [row, width] = fit[Math.min(fit.length - 1, Math.floor(k * fit.length))], wide = Math.min(STRETCH, Math.max(1 / STRETCH, want / width));
  return { row, wide, h: Math.min(high, across / (width * wide)) };
}
/** Kinds without a picture of their own, and whose they wear: for a few trees of PLACES (tree-grow-math.js) the kind nearest to them in width, for a blue spruce the other spruce. */
const WEARS = { Cherry: 'HoneyLocust', BlueSpruce: 'NorwaySpruce' };
/** The atlas row for a campus tree: its kind at its age, else its kind. */
export function rowOf(rows, { name: own, age }) {
  const name = WEARS[own] ?? own, i = rows.findIndex(r => r.name === name && r.age === age); return i >= 0 ? i : rows.findIndex(r => r.name === name);
}

/**
 * The colour of a leaf (linear albedo) by habit, so that a crown in the viewer's sun measures what photographs of the campus say, against its white walls. From the air: .05 to
 * .07 as a whole, .09 to .12 where a mass is lit, .01 to .02 in the hollows. From the ground, the sun behind the eye: .04 to .06 as a whole. A closed crown needs a lighter leaf than an open one for
 * that, so these are no order of the crowns: planes and locusts look lighter and more yellow, maples and oaks darker, evergreens darkest. The shares between the species: UNVERIFIED.
 */
export const GREEN = {
  AmericanBeech: [0.086, 0.129, 0.028], HoneyLocust: [0.097, 0.129, 0.026], LondonPlane: [0.092, 0.126, 0.027], PinOak: [0.085, 0.124, 0.028], RedMaple: [0.090, 0.129, 0.027], SugarMaple: [0.092, 0.134, 0.027],
  Sweetgum: [0.087, 0.128, 0.027], TulipPoplar: [0.087, 0.122, 0.026], Cherry: [0.085, 0.126, 0.029], WhitePine: [0.068, 0.104, 0.043], NorwaySpruce: [0.066, 0.099, 0.035], OldCedar: [0.084, 0.119, 0.037], BlueSpruce: [0.080, 0.112, 0.090],
};
/** The leaves of one tree: its species' green, each tree a little lighter or darker, more yellow or more blue, by two numbers from 0 to 1. */
export function leafColour(name, a, b, out = [0, 0, 0]) {
  const c = GREEN[name], k = 0.86 + 0.28 * a, w = 0.24 * (b - 0.5);
  out[0] = c[0] * k * (1 + w); out[1] = c[1] * k; out[2] = c[2] * k * (1 - 1.5 * w); return out;
}
