// The kinds of surface, one row each: all that the ground and wall shader (ground-look.js `texturize`) knows of a kind. Pure.
// A new kind is one row here, and a line in NAMES when its materials do not come with a category of that name.
//
// picture  the picture's name: textures/<name>.webp, or with `drawn` one that viewer/aside-jobs.js draws and that has its own size
// size     metres for each repeat of the picture
// mix      the picture lies on level ground and never shows its repeat: each place reads it moved by its own number (viewer/mix-math.js). Blue is how long paint stays
// k        how strongly the picture changes the model's own colour
// first    a phone loads the file at once: a walk's first view has it (the others wait, viewer/hold.js)
// relief   the strength of its normal map. Cut stone and painted metal are smooth and have none
// warm     [r, g, b, share of hue lost]: shade lit by the sky reads blue without it. White stucco stays white: a yellow base made its shade green. In tone.js (WARM)
// rough    roughness
// spec     the share of the sun's glint and the sky's sheen that it keeps (1). Blades, bark and porous paving shade their own facets: in full, a
//          sunlit lawn read pale and grey-green at eye level (saturation 0.40, the campus photographs 0.52 to 0.59), paving went cream toward
//          the sun, and turf under floodlights went white far from the eye, like plastic. UNVERIFIED, set by eye against the photographs
// sky      the sky's diffuse light on it (1). White stucco in shade is lit almost only by the sky. UNVERIFIED, set by measuring the plaza arcade against photographs
// env      how much of a material's own sky picture it mirrors
// weather  [colour when wet, roughness when wet, puddle threshold (2: none), snow it holds (over 1: soft ground, where the snow drifts over low steps too)]
// pave     what sets the kinds of plain concrete apart, numbers that the points of a part name with its colour (parts.js), so that all of it is one kind of draw:
//          `slab`, metres between the joints of a walk, [of a narrow one, of broad paving], with `tone`, how far the tones of its slabs differ; or `dirt` on the side of a kerb
// wear     what time leaves on it, a recipe of viewer/wear-math.js and its strengths; none: it stays clean
// winter   what its colour (linear albedo) is taken times in the dead of winter, as far as it is green; season-math.js lawnOn has the days
// of       the row that gives all that this one does not say
import { snowyRoof, WARM } from './tone.js';

// A town's roof: where it lies flat, it has sheets of some metres, and narrow ones when it is dark (tar paper)
const ROOF = { recipe: 'flatroof', dirt: 0.28, sheet: 3, narrow: 1, mends: 0.45 };

const ROWS = {
  asphalt: { picture: 'asphalt', size: 2.2, mix: true, k: 2.2, relief: 1, rough: 0.92, env: 0.22, weather: [0.45, 0.22, 0.660, 0.30] },
  road: { of: 'asphalt', wear: { recipe: 'ground', wide: 0.40, cracks: 0.45 } },
  lot: { of: 'road', wear: { drops: 0.25 } },
  street: { of: 'road', wear: { mends: 0.35 } }, // in a town's grid: a mended place lies along its streets
  yard: { of: 'street', wear: { drops: 0.25 } }, // where the cars of such a street stand

  concrete: { picture: 'concrete', size: 2.5, k: 0.7, first: true, relief: 0.7, rough: 0.85, spec: 0.6, env: 0.28, weather: [0.52, 0.27, 0.704, 0.45], pave: {} },
  squares: { of: 'concrete', pave: { slab: [1.5, 1.5], tone: 0.22 } }, // a walk whose points say how its joints run (walk-math.js)
  slabs: { of: 'concrete', pave: { slab: [2, 2.6], tone: 0.08 } }, // the campus: longer slabs of nearly one tone, after the photographs of its walks and the plaza (2 to 3 m)
  aggregate: { of: 'concrete', picture: 'gravel', size: 0.8, k: 0.6, first: false }, // concrete whose stones show, 5 to 15 mm: the gravel picture, half as large
  kerb: { of: 'concrete', pave: { dirt: 0.2 } },

  pavers: { picture: 'pavers', drawn: true, k: 0.85, relief: 1, rough: 0.85, spec: 0.6, env: 0.28, weather: [0.55, 0.24, 0.680, 0.45] },
  herringbone: { of: 'pavers', picture: 'herringbone' },
  flagstone: { of: 'pavers', picture: 'flagstone' },
  octagon: { of: 'pavers', picture: 'octagon' },

  grass: { picture: 'grass', size: 2.4, k: 0.9, relief: 0.8, rough: 1, spec: 0.3, env: 0.3, weather: [0.85, 0.75, 2, 1.2], winter: [1.08, 0.81, 1.2] },
  turf: { picture: 'grass', size: 1.4, k: 0.45, relief: 0.4, rough: 0.9, spec: 0.3, env: 0.3, weather: [0.85, 0.70, 2, 1.2] }, // artificial: finer and more even than lawn, and it carries painted lines
  mulch: { picture: 'mulch', size: 1.6, k: 0.9, first: true, relief: 1, rough: 1, spec: 0.3, env: 0.25, weather: [0.60, 0.70, 2, 0.85] },
  gravel: { picture: 'gravel', size: 1.5, k: 0.8, relief: 1, rough: 0.95, spec: 0.6, env: 0.25, weather: [0.65, 0.60, 2, 0.85] },
  river: { of: 'gravel', size: 4.5 }, // river stones along the walks: the gravel picture, three times larger

  brick: { picture: 'brick', drawn: true, k: 0.9, relief: 1, rough: 0.88, env: 0.4, weather: [0.70, 0.60, 2, 0.85] },
  square_block: { of: 'brick', picture: 'square_block' },
  plaster: { picture: 'plaster', size: 3, k: 0.6, first: true, relief: 0.6, rough: 0.9, sky: 1.3, env: 0.45, weather: [0.85, 0.70, 2, 0.85] },
  ribbed: { picture: 'ribbed', drawn: true, k: 0.6, relief: 1, rough: 0.9, sky: 1.3, env: 0.45, weather: [0.80, 0.60, 2, 0.85] },
  siding: { picture: 'siding', drawn: true, k: 0.8, relief: 1, rough: 0.7, env: 0.4, weather: [0.80, 0.50, 2, 0.85] },
  stone: { picture: 'stone', size: 1.8, k: 0.6, first: true, rough: 0.7, env: 0.4, weather: [0.65, 0.30, 2, 0.70] },
  terrazzo: { picture: 'terrazzo', drawn: true, k: 0.55, rough: 0.28, env: 0.5, weather: [1, 0.28, 2, 0] }, // the floors inside the college: polished, and always dry
  books: { picture: 'books', drawn: true, k: 1, rough: 0.8, spec: 0.4, env: 0.25, weather: [1, 0.8, 2, 0] }, // the shelves of the library: rows of books
  carpet: { picture: 'carpet', drawn: true, k: 0.9, rough: 1, spec: 0.15, env: 0.15, weather: [1, 1, 2, 0] },
  loops: { picture: 'loops', drawn: true, k: 0.85, rough: 1, spec: 0.15, env: 0.15, weather: [1, 1, 2, 0] }, // a carpet of one colour, and mats
  vinyl: { picture: 'vinyl', drawn: true, k: 0.8, rough: 0.3, env: 0.5, weather: [1, 0.3, 2, 0] }, // pale polished tiles
  rubble: { picture: 'rubble', drawn: true, k: 0.9, relief: 1, rough: 0.9, env: 0.3, weather: [0.65, 0.50, 2, 0.80] },
  metal: { picture: 'metal', size: 1, k: 0.35, rough: 0.45, env: 1, weather: [1, 0.45, 2, 0.60] },
  wood: { picture: 'wood', size: 1.2, k: 0.7, relief: 0.7, rough: 0.8, env: 0.45, weather: [0.65, 0.45, 2, 0.70] },
  bark: { picture: 'bark', size: 1.0, k: 0.8, relief: 1.2, rough: 0.95, env: 0.3, weather: [0.60, 0.70, 2, 0.55] },

  rooftile: { picture: 'rooftile', drawn: true, k: 1, relief: 1, rough: 0.75, env: 0.5, weather: [0.70, 0.45, 2, 1] },
  shingle: { picture: 'shingle', drawn: true, k: 0.9, relief: 0.8, rough: 0.95, env: 0.2, weather: [0.60, 0.60, 2, 1] },
  plaster_roof: { of: 'plaster', wear: ROOF },
  concrete_roof: { of: 'concrete', wear: ROOF },
  metal_roof: { of: 'metal', wear: ROOF },
  ribbed_roof: { of: 'ribbed', wear: ROOF },
  shingle_roof: { of: 'shingle', wear: ROOF },
};

/** Every kind with all its numbers: `base` is the category it belongs to, which shares its shader. */
export const SURFACES = Object.fromEntries(Object.keys(ROWS).map(kind => {
  const whole = k => { const { of, wear, ...own } = ROWS[k]; if (!of) return { spec: 1, sky: 1, warm: WARM[k] ?? [1, 1, 1, 0], ...own, base: k, wear }; const up = whole(of); return { ...up, ...own, wear: wear || up.wear ? { ...up.wear, ...wear } : undefined }; };
  return [kind, { ...whole(kind), kind }];
}));

/** The `weather` of a material from the row of its kind. */
export const weatherOf = (name, { base, weather: [dark, shine, pools, holds] }) => [dark, shine, pools, snowyRoof(name, base) ? Math.max(holds, 1) : holds];

/** The names that say more than their category: [category, name, kind], the first that fits counts. */
const NAMES = [
  ['pavers', /herringbone/i, 'herringbone'], ['pavers', /flagstone/i, 'flagstone'], ['pavers', /octagon/i, 'octagon'], ['brick', /square_block/i, 'square_block'],
  ['gravel', /river/i, 'river'], ['stone', /terrazzo/i, 'terrazzo'], ['stone', /books/i, 'books'], ['stone', /carpet/i, 'carpet'], ['stone', /loops/i, 'loops'], ['stone', /vinyl/i, 'vinyl'],
  ['asphalt', /^drive_worn/, 'yard'], ['asphalt', /painted_bloomfield/, 'street'],
  ['asphalt', /^SW_asphalt_painted_(\w*lot|dormlots)\d*_p|^fn_lot_/, 'lot'], ['asphalt', /^(?!.*roof)/i, 'road'],
  ...['plaster', 'concrete', 'metal', 'ribbed', 'shingle'].map(category => [category, /^roof_/, `${category}_roof`]),
  ['concrete', /walk_squares/i, 'squares'], ['concrete', /^SW_concrete(_worn)?_base$/, 'slabs'], ['concrete', /aggregate/i, 'aggregate'], ['concrete', /^kerb|^SW_concrete_curb_/, 'kerb'],
];

/**
 * The row of a material: by its category and name, or by what its data says: `own` = { kind, why }. A place that leaves the rule says why.
 * Null for a category without a picture (glass, water, paint).
 */
export function surfaceOf(name, category, own) {
  if (own && !(own.why && SURFACES[own.kind])) throw new Error(`${name}: a surface of its own needs a known kind and a reason`);
  return SURFACES[own?.kind ?? NAMES.find(([c, re]) => c === category && re.test(name ?? ''))?.[2] ?? category] ?? null;
}
