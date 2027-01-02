// What a surface of a tile looks like, for the detail levels of a square (levels.mjs). A level joins the surfaces of many
// materials into one mesh for each kind of surface, so it stands for hundreds of materials with about ten. The viewer
// gives a material its look by name and category (viewer/cat.js, tone.js, look.js): the texture, the tone, the snow and
// the rain on it, the light behind a window at night. So each kind keeps the name of a real material of its class, a base
// colour that the viewer leaves alone, and the tone of each surface as a vertex colour.
//
// The tone is counted once. `drawn` is the colour that the viewer gives a material of the full tile, all its own steps
// done. The viewer makes the same steps with the level's material and multiplies by the vertex colour last, so the vertex
// colour is `drawn` divided by what the viewer makes of the kind's own base colour. Pure: no file, no three.js.
import { fixCat, isSeeThroughSolid, shrubPart } from '../../viewer/cat.js';
import { ASPHALT, asphaltGain, sheetGain, fixClayRoofTone, fixTone, takesPaintLayers } from '../../viewer/tone.js';
import { LAWN_TONE, leafGreen, ownLeaf } from '../../viewer/farview-math.js';
import { SURFACES, snowyRoof } from '../../viewer/surfaces.js';
import { lampKind, litSurface } from '../../viewer/lamp-math.js';

const lum = c => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722;
/** What the `warm` of a kind of surface makes of a colour: it loses a share of its hue, then each channel has its gain. */
const warmed = (c, [r, g, b, desat]) => { const l = lum(c); return [r, g, b].map((k, i) => (c[i] + (l - c[i]) * desat) * k); };
const PLAIN = [1, 1, 1, 0], WHITE = [1, 1, 1];
const WATER = [0.012, 0.03, 0.03], TURF = [0.03, 0.12, 0.04]; // water-math.js TONE; tone.js TURF
const PANE = [0.0116, 0.0194, 0.0273]; // look.js: a window's own colour goes four fifths of the way to #1c262e
const SHRUB = leafGreen(0.18); // viewer/shrubs.js GREEN
const paned = c => c.map((v, i) => 0.2 * v + 0.8 * PANE[i]);

/**
 * The kinds of surface of a level: a real material name of the class with its category, the base colour in the file, and
 * what the viewer draws where the vertex colour is white (`drawn`). `ground` lies on the ground.
 */
export const KINDS = {
  asphalt: { name: 'SW_asphalt_base', cat: 'asphalt', drawn: SURFACES.asphalt.warm.slice(0, 3).map(v => v * ASPHALT.high), ground: true },
  // shows the paint layers of paint.json
  lot: { name: 'fn_lot_asphalt', cat: 'asphalt', drawn: SURFACES.asphalt.warm.slice(0, 3).map(v => v * ASPHALT.high), ground: true },
  concrete: { name: 'SW_concrete_carparc_white', cat: 'concrete', drawn: SURFACES.concrete.warm.slice(0, 3), ground: true },
  pavers: { name: 'SW_pavers_977f78', cat: 'pavers', drawn: SURFACES.pavers.warm.slice(0, 3), ground: true },
  brick: { name: 'SW_brick_calcia_brick', cat: 'brick', drawn: SURFACES.brick.warm.slice(0, 3) },
  plaster: { name: 'SW_stucco_student_center_white', cat: 'plaster', drawn: WHITE },
  stone: { name: 'SW_stone_boulder', cat: 'stone', drawn: WHITE },
  gravel: { name: 'SW_gravel_a39480', cat: 'gravel', drawn: WHITE, ground: true },
  mulch: { name: 'SW_mulch_planter_earth', cat: 'mulch', drawn: WHITE, ground: true },
  wood: { name: 'SW_wood_cole_frame', cat: 'wood', drawn: WHITE },
  rooftile: { name: 'SW_rooftile_recreation_clay', cat: 'rooftile', drawn: WHITE },
  metal: { name: 'SW_metal_galvanised', cat: 'metal', drawn: WHITE },
  other: { name: 'SW_plastic_delta_black', cat: '', drawn: WHITE },
  grass: { name: 'SW_lawn_base', cat: 'grass', drawn: LAWN_TONE, ground: true }, // look.js gives every lawn one colour and tones it by place
  turf: { name: 'SW_turf_base', cat: 'turf', base: TURF, drawn: TURF, ground: true },
  water: { name: 'SW_water_base', cat: 'water', drawn: WATER, ground: true },
  glass: { name: 'SW_glass_window', cat: 'glass', drawn: paned(WHITE) },
  lamp: { name: 'SW_glass_lamp_globe', cat: 'glass', base: [0.87, 0.85, 0.79], drawn: [0.87, 0.85, 0.79] }, // shines in its base colour at night
  shrub: { name: 'SW_foliage_hedge_core', cat: 'leaf', drawn: SHRUB }, // its green comes from viewer/shrubs.js
  plant: { name: 'SW_foliage_clump_green', cat: 'leaf', drawn: WHITE },
  tender: { name: 'SW_foliage_clump_bedding', cat: 'leaf', drawn: WHITE }, // plants that are gone in winter: the viewer hides them by this name (viewer/winter-props.js), so they join no other kind
  fence: { name: 'SW_metal_chainlink_black', cat: 'metal', drawn: WHITE, blend: true },
};

const kindOfCat = { ribbed: 'plaster', bark: 'wood' };
const OWN = /lamp|globe|frost|opal|led|^opening$/i; // look.js decorate: glass that keeps its own colour; and the way into a garage, one dark place from afar
const POST = /lamp|acorn|lantern|bollard_light|light_pole|streetlight/i, MADE = /lamp_(globe|slot|bulb|blue|beacon)/i; // look.js LAMP_RE, OWN_GLASS
const OPAL = [0.877, 0.838, 0.76]; // look.js opalFor: a lamp post whose glass is a window's gets this globe
const CLUMP = /^SW_foliage_clump_/; // plants: a tuft of plain blades has no class of its own in the tiles
const LINE = /paint|line|stripe|marking|yellow/i;
const LETTER = /letter(?!_box)/i; // the letters of a sign: their material or their object says so
/** Materials that no level shows: a parked train (the viewer takes it out), a trunk that only stops the walker. */
const NEVER = /^NJT_|^Bark_tree$/;

/**
 * The look of a material on an object of the name `object`: `{ kind, drawn, metal, alpha }`, or null for one that no level shows. `drawn` is the linear
 * colour that the viewer gives it. `cards`: leaves cut out of a picture. A surface with a picture (`map`) has `drawn` as the factor on its picture's colours.
 * `kind` is a key of KINDS, `sheet:<class>` for a picture that lies on the ground, or `lit:<name>` for a surface that is
 * bright at night by its own name (`base`: the colour it shines in, `cat`: its class). `roof`: it holds its snow (viewer/surfaces.js snowyRoof). `line`: a painted line; `letter`: a letter of a sign.
 */
export function lookOf({ name, object = '', cat = '', color = WHITE, blend = false, cards = false, map = false, metal = 0, alpha = 1 }) {
  if (!name || NEVER.test(name)) return null;
  const raw = /(ground|skirt)_ortho/i.test(name) ? 'grass' : cat, own = fixCat(name, raw);
  if (own === 'decal') return null;
  const c = { r: color[0], g: color[1], b: color[2], multiplyScalar(k) { this.r *= k; this.g *= k; this.b *= k; } };
  fixTone(name, c, map);
  if (own === 'rooftile' && !map) fixClayRoofTone(name, c);
  const is = (kind, drawn, more) => ({ kind, drawn, metal: 0, alpha: 1, ...more }), rgb = [c.r, c.g, c.b];
  if (own === 'glass' || (blend && !isSeeThroughSolid(name, raw))) {
    if (POST.test(object) && !MADE.test(name)) return is('other', OPAL);
    const lamp = lampKind(name, object); if (lamp && !lamp.beacon && lamp.id !== 'blue') return is('lamp', rgb);
    return OWN.test(name) ? is('other', rgb) : is('glass', paned(rgb));
  }
  if (blend && own === 'metal') return is('fence', rgb, { alpha });
  if (own === 'water') return is('water', WATER);
  if (shrubPart(name) || (cards && !ownLeaf(name))) return is('shrub', SHRUB); // the viewer gives these leaves its own greens
  if (own === 'leaf' || CLUMP.test(name)) return is('plant', rgb);
  if (map && /_painted_/.test(name)) return is(`sheet:${own}`, rgb);
  if (litSurface(name)) return is(`lit:${name}`, warmed(rgb, SURFACES[own]?.warm ?? PLAIN), { base: rgb, cat: own }); // it shines in its base colour
  if (own === 'grass') return is('grass', LAWN_TONE);
  const row = SURFACES[own];
  const k = own === 'asphalt' && !map ? asphaltGain(c) : 1, toned = warmed(rgb.map(v => v * k), row?.warm ?? PLAIN);
  const roof = snowyRoof(name, own) && { roof: true };
  if (own === 'asphalt') return is(takesPaintLayers(name) ? 'lot' : 'asphalt', toned, roof);
  const kind = kindOfCat[own] ?? (KINDS[own] ? own : 'other');
  return is(kind, toned, { ...roof, ...(kind === 'metal' && { metal }), ...(kind === 'other' && LINE.test(name) && { line: true }),
    ...(LETTER.test(`${name} ${object}`) && { letter: true }) });
}

/** The colour of a painted sheet's picture where a sheet becomes a plain surface: paint in colour keeps its hue (look.js `painted`). */
export function sheetTone(cls, rgb) {
  const l = lum(rgb), chroma = (Math.max(...rgb) - Math.min(...rgb)) / Math.max(l, 0.001), t = Math.min(1, Math.max(0, (chroma - 0.15) / 0.3));
  const [r, g, b, desat] = SURFACES[cls]?.warm ?? PLAIN;
  const k = cls === 'asphalt' ? sheetGain(l) : 1;
  return warmed(rgb.map(v => v * k), [r, g, b, desat * (1 - t * t * (3 - 2 * t))]);
}

// The kind that takes another one in, from the first level on where there is little of it. Mulch and gravel go to plaster, for it holds as much snow
// as they do (viewer/weather-math.js SURFACE) and paving half of it: a white bed would turn brown where the level starts.
const NEAR = {
  lot: 'asphalt', pavers: 'concrete', stone: 'concrete', gravel: 'plaster', mulch: 'plaster', turf: 'concrete', brick: 'plaster', wood: 'plaster',
  metal: 'plaster', other: 'plaster', shrub: 'plant', plant: 'plaster', lamp: 'plaster', rooftile: 'plaster', asphalt: 'concrete', concrete: 'plaster',
};
/** The area in square metres under which a kind joins its neighbour, by level (at the third three eighths of a cell), and the kinds that always join there. */
const LITTLE = [0, 40, 150, 2400];
const RARE = ['pavers', 'stone', 'gravel', 'mulch', 'wood', 'brick', 'other', 'metal', 'shrub', 'lot'];
const JOINED = [[], [], RARE, [...RARE, 'asphalt', 'turf', 'plant', 'rooftile', 'lamp']];
const KEPT = new Set(['glass', 'grass', 'water', 'fence', 'plaster', 'tender']);

/** Which kind each kind of a cell is drawn as at a level: `areas` is a Map from kind to square metres. A Map from kind to kind. */
export function joinKinds(areas, level) {
  const to = new Map(), sum = new Map(areas), at = kind => { let k = kind; while (to.has(k)) k = to.get(k); return k; }; // where a kind is by now
  // from the second level on, one stands for all
  const lit = [...areas.keys()].filter(k => k.startsWith('lit:')).sort((a, b) => areas.get(b) - areas.get(a))[0];
  const near = kind => (kind.startsWith('lit:') ? lit : kind.startsWith('sheet:') ? null : NEAR[kind]);
  const always = k => JOINED[level].includes(k) || (level > 1 && k.startsWith('lit:'));
  const stays = k => KEPT.has(k) || k === lit || !near(k) || (!always(k) && (k.startsWith('lit:') || sum.get(k) >= LITTLE[level]));
  // those that always join first, for a little paving must not join the walls before a plaza of pavers came to it; then the smallest, so that two small
  // kinds that go the same way can be large enough together
  for (const kind of [...areas.keys()].sort((a, b) => always(b) - always(a) || areas.get(a) - areas.get(b))) {
    for (let k = at(kind); !stays(k); k = at(k)) { const n = at(near(k)); sum.set(n, (sum.get(n) ?? 0) + sum.get(k)); to.set(k, n); }
  }
  return new Map([...areas.keys()].map(k => [k, at(k)]));
}

/**
 * What bare metal gives back of the sky by day, as shares of the light on a plain surface of its colour: a flat one the blue above it, an upright one more of
 * the warm ground. Medians over the sun from 25 to 60 degrees high and the eye from 8 to 50, by the light of look.js (UNVERIFIED: a model, not a measurement).
 */
const FLAT = [0.35, 0.41, 0.49], UPRIGHT = [0.27, 0.23, 0.18];
/**
 * A vertex colour for `drawn` on a kind of surface whose own colour the viewer draws as `by`. `metal` of a surface's light is mirrored, and another kind
 * mirrors none, so it gets that share as a tint. `mean` is the metal of the kind itself, one for all of a cell; `up`: how far up the surface looks.
 */
export function vertexColour(kind, drawn, metal = 0, mean = 0, up = 0, by = (KINDS[kind] ?? KINDS.other).drawn) {
  const sky = Math.max(0, up), light = (share, i) => 1 - share + share * (UPRIGHT[i] + (FLAT[i] - UPRIGHT[i]) * sky);
  return drawn.map((v, i) => Math.min(1, Math.max(0, v * light(metal, i) / light(mean, i) / by[i])));
}
