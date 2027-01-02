// The numbers behind New York on the horizon and the plain before it (models/main/skyline.glb and plain.glb, built by
// tools/skyline/): which windows are lit at what hour, the pictures of windows and of rows of trees and houses the shader
// reads, how haze thins over the towers' height, how wide a mast is drawn and where glass mirrors the sun. Pure: no
// three, no DOM. viewer/skyline-glsl.js mirrors what the shader does with them.

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/** The names of the materials the viewer gives the two files' walls and lamps. */
export const TOWERS = 'BD_skyline_towers', LAMPS = 'BD_skyline_lamps';

/**
 * What the files' codes stand for (tools/skyline/glb.py): the byte that names a wall's use, a row's, a mast's; metres in
 * the floor byte; steps a metre in a mast's half width, and steps in how much wider a crossbar is; metres in the byte of a
 * row's height, of its length and of the height of the ground under a wall.
 */
export const CODE = { home: 64, office: 128, hotel: 192, row: 240, mast: 255, floor: 8, half: 50, bar: 10, tall: 64, long: 512, ground: 128 };

/** The ground sinks with the earth's curve less refraction, in the model as in the file (tools/skyline/build.py DROP): m per m². */
export const DROP = 6.83e-8;

// ---- the end of the ground ----
/**
 * The model's far ground (models/main/context.glb, BD_farfield_3DEP_ortho and BD_farfield_west_3DEP) ends so many metres west, east, south and
 * north of the campus; the city goes on. From the campus the foot of a tower behind that end stands on the horizon, from
 * high up it would hang in the air: `aloft` is the gap under it in radians, seen from `high` metres over the campus.
 * It fades as the gap opens (`gap`: from, to). tools/skyline/build.py leaves out what hangs in the air from the campus.
 */
export const GROUND = { west: 10000, east: 23336, south: 17910, north: 10000, gap: [0.0018, 0.0045] };
export function aloft(x, y, high) {
  const d = Math.hypot(x, y), end = (v, a, b) => (v > 0 ? b : a) / Math.max(Math.abs(v), 1);
  const k = Math.min(1, end(x, GROUND.west, GROUND.east), end(y, GROUND.south, GROUND.north)); // the ground's share of the way
  return (1 - k) * (high / (k * d) - DROP * d);
}
/** How much of a tower at `x`, `y` is drawn for an eye `high` metres up. */
export const grounded = (x, y, high) => 1 - smooth(...GROUND.gap, aloft(x, y, high));

// ---- haze ----
// Haze lies low: the lower half of the air between here and Manhattan holds most of it, so a tower's foot melts into
// the ridge and its top stands clear. The far haze's share that gets through (haze-math.js, set for the land) is raised to
// a power that falls with the height over the ground. UNVERIFIED numbers, set by One World Trade Center's contrast in a
// photograph from the campus (2022-02-11), in the daylight of docs/VIEWER.md, "Daylight against the photographs".
export const AIR = { foot: 1.7, top: 1.2, rise: 200 };
export const airPower = h => AIR.foot + (AIR.top - AIR.foot) * smooth(0, AIR.rise, h);
/**
 * How much of a tower is drawn at all where the haze and the weather let a share `through` of its red light through. In
 * rain and snow nothing is left of it, and it goes into the sky behind it: the haze takes the colour of the horizon,
 * which after dark is not the sky's a degree higher, and a tower in that colour would stand there as a dark shape.
 */
export const MELT = 0.05;
export const melt = through => smooth(0, MELT, through);

// ---- windows ----
// How many of the windows that are lit on a full evening are lit at an hour (local time), by use. UNVERIFIED: a
// plausible weekday, bright offices until the cleaners have gone, homes until people sleep.
const HOURS = {
  office: [[0, 0.42], [2, 0.3], [5, 0.28], [7, 0.7], [8.5, 1], [18.5, 1], [20, 0.86], [22, 0.62], [24, 0.42]],
  home: [[0, 0.5], [2, 0.2], [4.5, 0.14], [6.5, 0.6], [8, 0.62], [16, 0.55], [18, 0.95], [19.5, 1], [22, 0.92], [24, 0.5]],
  hotel: [[0, 0.55], [2, 0.34], [5, 0.3], [7, 0.7], [16, 0.6], [18, 0.95], [21, 1], [23, 0.75], [24, 0.55]],
};
const along = (line, x) => {
  const i = line.findIndex(p => p[0] >= x);
  if (i <= 0) return line[Math.max(i, 0)][1];
  const [a, u] = line[i - 1], [b, v] = line[i];
  return u + (v - u) * (x - a) / (b - a);
};
/** Shares of the full evening's lit windows at `hour` (0 to 24): offices, homes, hotels. */
export const litAt = hour => ['office', 'home', 'hotel'].map(k => along(HOURS[k], ((hour % 24) + 24) % 24));

/**
 * The windows' picture: one texel is one window on one floor, `px` floors by `px` bays, repeating. Red and green are
 * the windows of an office tower with `office` shares of them lit, blue and alpha those of an apartment house with
 * `home` shares. The later picture holds the earlier one's windows too, so windows come on and none goes out as the
 * share grows; the texture's own smaller levels then give the true mean where a pixel spans many windows, with no
 * flicker. An office lights whole floors and long runs of one; a home two or three windows of one flat.
 */
export const WINDOWS = { px: 256, bay: 3.2, office: [0.35, 0.8], home: [0.16, 0.42] };

/** A small seeded random number generator (mulberry32). */
function random(seed) {
  return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
/** For each number its place among all of them, 0 to 1: any pattern gets even shares. */
function ranks(v) {
  const by = Uint32Array.from(v.keys()).sort((a, b) => v[a] - v[b]), out = new Float32Array(v.length);
  by.forEach((i, k) => { out[i] = (k + 0.5) / v.length; });
  return out;
}
/** When each window comes on (0 first, 1 last) and how bright it is, in runs `long` = [least, most] bays. */
function comeOn(rnd, px, { zone, floor, run, own, long, dim }) {
  const v = new Float32Array(px * px), light = new Float32Array(px * px);
  for (let y = 0, left = 0, z = 0; y < px; y++) {
    if (left-- <= 0) { left = 5 + Math.floor(rnd() * 14); z = rnd(); } // a tenant's floors
    const f = rnd(), start = Math.floor(rnd() * px);
    for (let x = 0; x < px;) {
      const n = Math.min(px - x, long[0] + Math.floor(rnd() * (long[1] - long[0] + 1))), r = rnd(), b = dim + (1 - dim) * rnd();
      for (let k = 0; k < n; k++, x++) {
        const i = y * px + (x + start) % px;
        v[i] = zone * z + floor * f + run * r + own * rnd();
        light[i] = b * (0.6 + 0.4 * rnd());
      }
    }
  }
  return { on: ranks(v), light };
}
/** RGBA pixels of the windows' picture; `mean`: how bright a lit window is on average (0 to 1), by use. */
export function windowPixels({ px, office, home } = WINDOWS, seed = 11) {
  const rnd = random(seed), out = new Uint8Array(px * px * 4);
  const kinds = [
    comeOn(rnd, px, { zone: 0.3, floor: 0.5, run: 0.3, own: 0.08, long: [4, 28], dim: 0.22 }),
    comeOn(rnd, px, { zone: 0.04, floor: 0.04, run: 0.8, own: 0.25, long: [1, 3], dim: 0.2 }),
  ];
  const mean = kinds.map(k => k.light.reduce((s, b) => s + b, 0) / k.light.length);
  for (let i = 0; i < px * px; i++) {
    for (let c = 0; c < 4; c++) {
      const { on, light } = kinds[c >> 1];
      out[i * 4 + c] = on[i] < (c < 2 ? office : home)[c & 1] ? Math.round(255 * light[i]) : 0;
    }
  }
  return { data: out, mean: { office: mean[0], home: mean[1] } };
}
/** Weights of the two pictures (shares lo and hi) and of every window lit that together light a share `s`. */
export function mixFor(s, [lo, hi]) {
  if (s <= lo) return [s / lo, 0, 0];
  if (s <= hi) { const t = (s - lo) / (hi - lo); return [1 - t, t, 0]; }
  const t = (s - hi) / (1 - hi); return [0, 1 - t, t];
}
/** The part of a cell (one bay, one floor) that is glass, [width, height], for a wall with a share `a` of glass: ribbons, then holes in a wall. */
export function pane(a) {
  if (a <= 0) return [0, 0];
  const w = a > 0.6 ? 0.97 : 0.46 + 0.28 * a / 0.6;
  return [w, Math.min(a / w, 0.99)];
}

/** The part of a cell that shines after dark: the ceiling shows in the upper half of a pane, [width, height]; it lies LIFT over the middle. */
export const LIT_PANE = { wide: 0.88, tall: 0.56, lift: 0.08 };
export const litPane = a => { const [w, h] = pane(a); return [w * LIT_PANE.wide, Math.min(h, LIT_PANE.tall)]; };

// ---- rows of houses and trees ----
/**
 * What a row of the plain shows (tools/skyline/plain.py): a picture of ROWS.long metres of a wood, of houses under
 * trees and of a town's street fronts, side by side, `perMetre` pixels a metre, `high` pixels from the ground to the top
 * of the crowns. A row takes a piece of its kind's part, where its own number says. Which tree and which house stands
 * where is UNVERIFIED; how high the row is and which of the three it is was measured (LiDAR). `tall`: metres a row is
 * high in the picture's own proportions, by kind; `round`: metres of its end crown, from the end in.
 */
export const ROWS = { long: 256, perMetre: 2, high: 64, tall: [16, 14, 10.5], round: 6 };
/**
 * The picture's pixels, RGBA, premultiplied, so its smaller levels hold the true means and a far row neither crawls nor
 * changes its tone: how bright its crowns are, how bright its walls, the windows lit after dark, and how much of the
 * pixel the row covers.
 */
export function rowPixels({ long, perMetre, high } = ROWS, seed = 5) {
  const part = long * perMetre, wide = 3 * part, rnd = random(seed), P = new Float32Array(wide * high * 4);
  const of = (a, b) => a + (b - a) * rnd(), within = v => (v < 0 ? 0 : v > 1 ? 1 : v);
  let first = 0; // the pixel its kind's part starts at: a kind wraps round in its own part
  /** Lay a share `c` of crown, wall and lit window over a pixel. */
  function put(x, y, c, crown, wall, lit) {
    const i = (y * wide + first + (x < 0 ? x + part : x < part ? x : x - part)) * 4, k = 1 - c;
    P[i] = crown * c + P[i] * k; P[i + 1] = wall * c + P[i + 1] * k; P[i + 2] = lit * c + P[i + 2] * k; P[i + 3] = c + P[i + 3] * k;
  }
  /** One clump of leaves: light on top, dark below and toward its rim. */
  function clump(cx, cy, rx, ry, light) {
    const least = Math.min(rx, ry), y1 = Math.min(high, Math.ceil(cy + ry + 1)), x1 = Math.ceil(cx + rx + 1);
    for (let y = Math.max(0, Math.floor(cy - ry - 1)); y < y1; y++) for (let x = Math.floor(cx - rx - 1); x < x1; x++) {
      const u = (x + 0.5 - cx) / rx, v = (y + 0.5 - cy) / ry, dd = u * u + v * v, c = within((1 - Math.sqrt(dd)) * least + 0.5);
      if (c > 0) put(x, y, c, light * (0.78 + 0.3 * v - 0.16 * dd), 0, 0);
    }
  }
  /** A tree at `cx` (pixels), its top at `top` (0 to 1 of the row): a crown of clumps over a trunk `trunk` pixels wide. */
  function tree(cx, top, r, light, trunk) {
    const y1 = top * high, tall = y1 * of(0.62, 0.8), mid = y1 - tall / 2;
    for (let y = 0; y < mid; y++) for (let x = Math.floor(cx - trunk / 2); x < cx + trunk / 2; x++) put(x, y, 0.9, 0.3 * light, 0, 0);
    clump(cx, mid, r, tall / 2, light * 0.82);
    for (let n = 0; n < 6; n++) {
      const a = of(-0.4, 3.6), q = of(0.35, 0.68);
      clump(cx + Math.cos(a) * r * q, mid + Math.sin(a) * tall / 2 * q, r * of(0.36, 0.55), tall * of(0.17, 0.27), light * of(0.86, 1.16));
    }
  }
  /** A front from x0, `w` pixels wide: walls to `eave`, a roof to `ridge` (0 to 1), `floors` rows of windows. */
  function front(x0, w, eave, ridge, light, floors, flat) {
    const e = eave * high, r = ridge * high, gable = !flat && rnd() < 0.45, bays = Math.max(2, Math.round(w / 6)), storey = e / floors;
    const lamps = Array.from({ length: bays * floors }, () => (rnd() < 0.3 ? of(0.35, 1) : 0));
    for (let py = 0; py < Math.min(high, Math.ceil(r + 1)); py++) for (let px = Math.floor(x0); px < Math.ceil(x0 + w); px++) {
      const x = px + 0.5, y = py + 0.5, u = (x - x0) / w;
      if (y > e) { // the roof: a gable end toward us, or a slope with its ridge along the street
        const t = (y - e) / Math.max(r - e, 1), half = gable ? 0.5 * (1 - t) : 0.5 - 0.12 * t;
        put(px, py, within((half - Math.abs(u - 0.5)) * w + 0.5) * within(r - y + 0.5), 0, gable ? light * 0.92 : 0.3, 0);
        continue;
      }
      const i = clamp(Math.floor(u * bays), 0, bays - 1), j = Math.min(floors - 1, Math.floor(y / storey)), p = u * bays - i, q = y / storey - j;
      const pane = p > 0.28 && p < 0.72 && q > 0.3 && q < 0.78;
      put(px, py, within(Math.min(x - x0, x0 + w - x) + 0.5), 0, pane ? light * 0.34 : light * (0.9 + 0.1 * y / e), pane ? lamps[j * bays + i] : 0);
    }
  }
  // a wood: three rows of crowns, the nearer ones lower and lighter, over the dark between their trunks
  for (let y = 0; y < high * 0.4; y++) for (let x = 0; x < part; x++) put(x, y, 1, 0.26, 0, 0);
  for (const [lo, hi, step, light] of [[0.86, 0.99, 13, 0.72], [0.7, 0.92, 12, 0.88], [0.42, 0.7, 11, 1]]) {
    for (let x = of(0, step); x < part; x += step * of(0.7, 1.3)) tree(x, of(lo, hi), of(7.5, 12.5), light * of(0.86, 1.12), 0);
  }
  // houses under trees: the trees of the back gardens, the houses, the trees along the street before them
  first = part;
  for (let y = 0; y < high * 0.2; y++) for (let x = 0; x < part; x++) put(x, y, 0.9, 0.34, 0, 0); // hedges and yards
  for (let x = 0; x < part; x += of(11, 27)) tree(x, of(0.66, 0.99), of(8, 12.5), of(0.66, 0.9), 3);
  for (let x = of(0, 12); x < part - 8;) { const w = of(17, 25); front(x, w, of(0.36, 0.42), of(0.52, 0.62), of(0.72, 1), 2, false); x += w + of(7, 15); }
  for (let x = of(0, 20); x < part; x += of(9, 34)) tree(x, of(0.42, 0.9), of(6.5, 11.5), of(0.84, 1.08), 2);
  // a town: fronts wall to wall, of two, three and four floors, a tree here and there
  first = 2 * part;
  for (let x = 0; x < part;) {
    const w = of(12, 32), top = of(0.62, 0.98);
    front(x, w, top - 0.03, top, of(0.5, 1), top < 0.72 ? 2 : top < 0.88 ? 3 : 4, true); x += w + (rnd() < 0.22 ? of(4, 12) : 0.5);
  }
  for (let x = of(0, 40); x < part; x += of(24, 90)) tree(x, of(0.42, 0.8), of(6, 9.5), of(0.8, 1.05), 2);
  const data = new Uint8Array(P.length);
  for (let i = 0; i < P.length; i++) data[i] = 255 * within(P[i]) + 0.5;
  return { data, wide, high };
}
/** Metres of the picture a row takes that is `long` metres long and `tall` high: a high row has wider crowns too. */
export const rowPiece = (kind, long, tall) => long * ROWS.tall[kind] / Math.max(tall, 1);
/** How high a row is `d` metres of the picture from its nearer end, 0 to 1: its last crown is round. A town's ends with a wall. */
export const rowTop = (d, kind = 0) => { const q = kind === 2 ? 1 : clamp(d / ROWS.round, 0, 1); return Math.sqrt(q * (2 - q)); };
/**
 * A row is a flat sheet: it goes before the camera comes to it (metres), and as one looks down on it (the sine of the
 * angle down), where it would lie on the ground like a card: there the crowns painted on the ground show instead.
 */
export const SHEET = { near: [220, 420], steep: [0.17, 0.36] };
export const rowShown = (d, down = 0) => smooth(...SHEET.near, d) * (1 - smooth(...SHEET.steep, down));
/**
 * How far out a thing on the plain is (metres from the campus), 0 to 1: near, a wall is lit, hazed and shows its floors as
 * the campus's own walls do; far out as the skyline does.
 */
export const OUT = [5000, 14000];
export const farOut = d => smooth(...OUT, d);

// ---- masts ----
/** Half the width of a strip in metres, from its two bytes: `side` 128 is none, `more` makes a crossbar wider. */
export const stripHalf = (side, more = 0) => (side - 128) / CODE.half * (1 + more / CODE.bar);

/** A mast `half` metres to each side, where a pixel is `px` metres: never thinner than `least` of a pixel, and as much paler. */
export function mastWidth(half, px, least = 0.42) {
  const wide = Math.max(half, least * px);
  return { half: wide, alpha: half / wide };
}

// ---- what hides the lamps ----
/**
 * How far from the campus, in metres, a wall of the plain still hides the lamps behind it. The faces are drawn without
 * depth, so the street lights beyond the apartment towers 2 km away shone through them. Farther out the depth buffer
 * cannot tell a lamp in the street from the wall behind it, and the build leaves out the lamps that stand close behind
 * a building (tools/skyline/lights.py hidden).
 */
export const COVER = 4000;
/**
 * The corners of the solid faces that hide lamps: of buildings, not of rows (light comes through trees) or masts.
 * `away(i)`: metres of corner i from the campus, `use(i)`: its _LIFE byte.
 */
export function covers(index, away, use, reach = COVER) {
  const out = [];
  for (let t = 0; t + 2 < index.length; t += 3) {
    const c = [index[t], index[t + 1], index[t + 2]];
    if (use(c[0]) < CODE.row && c.every(i => away(i) < reach)) out.push(...c);
  }
  return out;
}

// ---- the sun on the walls and in the glass ----
/**
 * How much more of the sun a tower's wall shows than the same wall near the camera. In the photographs of the golden
 * hour the faces in the sun are as bright as the sky behind them or brighter, and the haze takes half of it.
 */
export const SUNLIT = 1.8;
/** Panes are never flat or in line: a mirrored sun shows over this many radians of a face's normal. */
export const MIRROR = 0.045;
/** How far the normal `n` of a face is from the one that mirrors the sun at `sun` to `eye` (unit vectors), squared. */
function offMirror(n, sun, eye) {
  const h = [0, 1, 2].map(i => sun[i] + eye[i]), l = Math.hypot(...h) || 1;
  return n.reduce((s, v, i) => s + (v - h[i] / l) ** 2, 0);
}
/** How much of the sun a glass face with unit normal `n` mirrors toward `eye` (unit vector), sun at `sun` (unit vector), 0 to 1. */
export const mirrored = (n, sun, eye) => Math.exp(-offMirror(n, sun, eye) / (MIRROR * MIRROR));
/**
 * The bright sky round a low sun, mirrored the same way, against the sun itself: it turns the glass of the west faces
 * gold through the golden hour. `wide` in radians of a face's normal, `up` the sine of the sun's height where it goes.
 */
export const AUREOLE = { share: 0.15, wide: 0.35, up: [0.1, 0.4] };
export const aureole = (n, sun, eye) => AUREOLE.share * (1 - smooth(...AUREOLE.up, sun[1])) * Math.exp(-offMirror(n, sun, eye) / AUREOLE.wide ** 2);
/** How much of the sun is over the horizon: its lower edge touches at 0.27 degrees, refraction lifts it by half a degree. */
export const sunUp = el => smooth(-0.85, 0.1, el);

// ---- lamps ----
/** How much brighter the lit windows are drawn in a wide view, where a tower is a pixel or two; `zoom` 1 / tan(half the lens's angle). */
export const gather = zoom => 1 + 1.4 * (1 - clamp(zoom / 6, 0, 1));
/** How large a lamp is drawn at `d` metres: 1 at 12 km. */
export const lampSize = d => clamp(Math.sqrt(12000 / Math.max(d, 1)), 0.75, 1.3) * clamp(Math.sqrt(LAMP.near / Math.max(d, 1)), 1, 2);
/**
 * How strong a lamp is drawn at `d` metres through a lens of `zoom`. A dot is never smaller than a pixel or two, so in
 * a wide view many of them share one. A single lamp on the plain stays a dot (`one`: the lens from which it has its
 * full strength); the crowd at the towers' feet, past `crowd` metres, fades with the lens, or it would lie under the
 * city as one white line. In the night photograph of 2019-11-13 (zoom 41) that band is a third as bright as the towers.
 */
export const LAMP = { one: 6, least: 0.35, all: 28, none: 0.08, power: 1.5, crowd: [8000, 15000], close: [600, 3000], near: 1200 };
export const lampGain = (d, zoom) => {
  const one = clamp(zoom / LAMP.one, LAMP.least, 1), many = clamp(zoom / LAMP.all, LAMP.none, 1) ** LAMP.power;
  return 1 + (one - 1) * smooth(...LAMP.close, d) + (many - one) * smooth(...LAMP.crowd, d);
};
/**
 * How many of the lamps on the plain show past the crowns before them, seen from above by the sine of an angle `down`.
 * From the ridge the plain lies edge on and most lamps burn behind leaves (`low`), more of them shine through bare
 * crowns (`bare`); from the air one looks down into the streets. The bright ones stay (pastCrowns: `k` how bright, 0 to
 * 1), the faint ones go first. UNVERIFIED shares, set by eye beside the night photograph of 2019-11-13.
 */
export const LEAVES = { low: 0.35, bare: 0.3, down: [0.02, 0.2] };
export const pastCrowns = (k, down, bare = 0) => {
  const low = LEAVES.low + LEAVES.bare * bare;
  return k ** (1 / (low + (1 - low) * smooth(...LEAVES.down, down)));
};
/** How strong a red light is drawn, `tall` its own strength (the higher the tower the stronger, tools/skyline/lights.py): in a wide view only the highest show. */
export const redGain = (tall, zoom) => {
  const one = clamp(zoom / LAMP.one, LAMP.least, 1);
  return one * tall ** (1 + 2.6 / one - 2.6);
};
/** A red light on a tower: one slow pulse in 2.5 s, never out; `phase` 0 to 1. */
export const pulse = (t, phase = 0) => 0.35 + 0.65 * Math.cos((t / 2.5 + phase) * Math.PI) ** 2;
