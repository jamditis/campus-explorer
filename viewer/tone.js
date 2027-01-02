// Material albedo fixes that do not depend on three.js (unit-tested from node --test).
// The exporter keeps a Mix/Multiply colour factor and drops any image not fed straight
// into Base Color. `color` is a three.js Color (or a stand-in with r,g,b and multiplyScalar).

const lum = c => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;

// Authored Base Color from scripts/ip/ip_amphi_build.py (session ip, last explicit
// albedos before the iq variation/dirt patch). The export collapses those textured
// shaders to white or to a pale mix factor; restore the authored colour when the
// shipped value is clearly brighter and no base-color map is present.
const AUTHORED = {
  'hn_amphi_seat_stone_blocks': [0.215, 0.176, 0.141],
  'hn_amphi_riser_coursed_stone': [0.15, 0.1, 0.068],
  'hn_amphi_base_fieldstone': [0.22, 0.15, 0.1],
  'io_amphi_aisle_stone': [0.275, 0.228, 0.184],
  'ip_amphi_aisle_nosing_worn': [0.34, 0.295, 0.245],
  'io_amphi_stage_concrete': [0.25, 0.218, 0.178],
};

const TURF = [0.03, 0.12, 0.04]; // COLOUR["turf"] in blender/scripted/ground.py (UNVERIFIED tone)
// The one clay of the campus's roofs, linear: hue and lightness of the sunlit roofs in the photographs (MEASURED).
export const CLAY_ROOF_TONE = [0.385, 0.112, 0.083];

// Tones the photographs show and the tiles do not carry, linear. Each comes from sunlit surfaces in drone photographs
// against the same surfaces in the model, every photograph first set right by its own white walls
// (docs/VIEWER.md, "Daylight against the photographs"). The first ones are also COLOUR in blender/scripted/ground.py, so
// a tile exported from now on carries them.
export const MEASURED = {
  'SW_concrete_base': [0.425, 0.378, 0.32], // walks and squares: a warm sand grey
  'SW_concrete_worn_base': [0.28, 0.25, 0.2],
  'SW_concrete_curb_concrete': [0.387, 0.343, 0.296],
  'SW_pavers_red_base': [0.6, 0.24, 0.1], // brick laid flat: the plaza of the Alumni Green
  'SW_pavers_base': [0.33, 0.27, 0.235],
  'SW_mulch_base': [0.062, 0.054, 0.0415], // dyed black, and greyer where the sun had it: the beds of November 2026 and of a spring, each against the walk beside it
  'WS87_median_mulch_dark_JOEphoto': [0.062, 0.054, 0.0415],
  'QB_Calcia_brick_no_shader_windows_UNVERIFIED': [0.264, 0.128, 0.08],
  'WS154_Freeman_cream_brick_endwall_plane_UNVERIFIED': [0.66, 0.55, 0.42],
  'SPR_brick_buff': [0.515, 0.33, 0.205],
  'SPR_brick_brown': [0.316, 0.181, 0.126],
  // Sprague Library's two flat roofs: the west one is the white one (photographs of 2020 to 2024)
  'SPR_roof_membrane_white': [0.2, 0.195, 0.2],
  'SPR_roof_membrane_grey': [0.73, 0.73, 0.701],
};

/** What the viewer makes of an asphalt's colour. Colours sampled from the ortho come out far too pale (up to linear
 * 0.58, like fresh concrete): each surface keeps its relative tone, between the tones the photographs show, `low` (the
 * old roads) and `high` (the roads of the scripted build; the photographs' grey lots are lighter, 0.19). Then `warm` in surfaces.js: channel gains, and the
 * share of its hue it loses. */
export const ASPHALT = { gain: 0.42, low: 0.11, high: 0.155, warm: [1.01, 1, 0.97], desat: 0.9 };
/** `warm` of each kind in surfaces.js that has one: [r, g, b, share of hue lost]. It stands here, with what else the detail levels of the site
 * build take from the viewer's surfaces, so that no other number of a surface has them made again (tools/web-export/tool_files.mjs). */
export const WARM = { asphalt: [...ASPHALT.warm, ASPHALT.desat], concrete: [1.05, 1.0, 0.92, 0.55], pavers: [1.04, 1.0, 0.94, 0.55], brick: [1.22, 1.18, 1.14, 0] };
/** Whether a material of the category `base` is a roof that holds its snow, for nobody treads or salts there; only from metal it slides. */
export const snowyRoof = (name, base) => /roof|membrane/i.test(name ?? '') && base !== 'metal' && !/metal/i.test(name);
/** The factor on an asphalt's colour (linear r, g, b) that brings its light between those tones. */
export function asphaltGain(color) {
  const l = lum(color);
  return l > 0 ? Math.min(ASPHALT.high, Math.max(ASPHALT.low, l * ASPHALT.gain)) / l : 1;
}
/** The lightest asphalt of a paint sheet; what is lighter is paint (the shader of look.js counts it as such between 0.22 and 0.32). */
export const SHEET = { asphalt: 0.19, paint: [0.22, 0.32] };
/** The factor on a colour of light `l` in a paint sheet: its asphalt keeps under `high` like every other, its paint stays as it is. */
export function sheetGain(l) {
  const t = Math.min(1, Math.max(0, (l - SHEET.paint[0]) / (SHEET.paint[1] - SHEET.paint[0]))), paint = t * t * (3 - 2 * t);
  const k = l > 0 ? Math.min(1, ASPHALT.high / Math.min(l, SHEET.asphalt)) : 1;
  return k + (1 - k) * paint;
}
/** A linear [r, g, b] asphalt as it is drawn: the tone every road has whose picture is the plain asphalt texture (its mean is 1). */
export function asphaltTone([r, g, b]) {
  const k = asphaltGain({ r, g, b }), l = k * lum({ r, g, b });
  return [r, g, b].map((v, i) => (k * v + (l - k * v) * ASPHALT.desat) * ASPHALT.warm[i]);
}
/** The road surface of the scripted build: COLOUR["asphalt"] in blender/scripted/ground.py. */
export const ROAD_ASPHALT = [0.5, 0.5, 0.49];

function setColor(color, rgb) {
  if (typeof color.setRGB === 'function') color.setRGB(rgb[0], rgb[1], rgb[2]);
  else { color.r = rgb[0]; color.g = rgb[1]; color.b = rgb[2]; }
}

/** One clay for every red roof: washed-out planes, neutral grey tile courses, and each source's own red. */
export function fixClayRoofTone(name, color) {
  const pale = color.r > 0.4 && color.g > 0.25 && color.r - color.b > 0.15;
  const red = color.r > 0.3 && color.r < 0.5 && color.r > 2.4 * color.g;
  const greyCourse = /barrel_tile|tile_course|eave_tile|^SW_rooftile_cap_/i.test(name)
    && color.r > 0.18 && color.r < 0.4
    && Math.max(color.r, color.g, color.b) - Math.min(color.r, color.g, color.b) < 0.035;
  if (pale || red || greyCourse) setColor(color, CLAY_ROOF_TONE);
}

export function fixTone(name, color, hasMap) {
  if (hasMap || !color) return color;
  const seen = MEASURED[name];
  if (seen) { setColor(color, seen); return color; }
  if (/granite/i.test(name) && /curb/i.test(name)) {
    const l = lum(color);
    if (l > 0.5) color.multiplyScalar(0.44); // Granite002A mean ~0.44 linear
    return color;
  }
  // synthetic turf whose shader the export collapsed to a neutral grey (fs_turf, Pittser Field): use the
  // scripted builds' turf tone (blender/scripted/ground.py), not a grey or a lawn green
  if (/turf/i.test(name) && !/lawn|grass|paint|line|stripe|marking/i.test(name)) {
    const hi = Math.max(color.r, color.g, color.b), lo = Math.min(color.r, color.g, color.b);
    if (hi - lo < 0.1 * hi) setColor(color, TURF);
    return color;
  }
  const authored = AUTHORED[name];
  if (authored) {
    const l = lum(color);
    const al = authored[0] * 0.2126 + authored[1] * 0.7152 + authored[2] * 0.0722;
    if (l > al * 1.6) setColor(color, authored);
  }
  return color;
}

// Stair stainless and aluminium nosings are exported with the right roughness
// (and often metalness), but look.js zeroes metalness and overwrites roughness
// once the category is not metal. Call after texturize so those values stick.
// Limit the restore to the stair parts that were mis-filed; other aluminium
// and stainless finishes keep their authored metalness. Authored: rail metal 1 /
// rough 0.22, nosing metal 0.8 / rough 0.38 (scripts/od/od_build.py).
export function finishMetal(name, mat) {
  if (!mat) return mat;
  if (/stair/i.test(name) && /stainless/i.test(name)) {
    mat.metalness = 1;
    if (mat.roughness > 0.22) mat.roughness = 0.22;
  } else if (/nosing/i.test(name) && /alumin/i.test(name)) {
    if (mat.metalness < 0.8) mat.metalness = 0.8;
    if (mat.roughness > 0.38) mat.roughness = 0.38;
  }
  return mat;
}

/** Whether an asphalt material shows the main model's paint layers (models/main/paint.json). The scripted ground
 * (SW_...) carries the markings of its own plan: a layer drawn on it too shows a second set of stripes beside them. */
export const takesPaintLayers = name => !/^SW_/.test(name ?? '');
/** Whether an asphalt carries its own paint, on a sheet (blender/scripted/paint.py) or on its points (tools/town):
 * it is drawn in the tones it was made with, and coloured paint keeps its colour. */
export const hasOwnPaint = name => /_painted_/.test(name ?? '');
