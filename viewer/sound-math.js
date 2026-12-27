// Pure. The ambient sound: which loops are heard and how loud, by season, sun, height and place; the single calls; what
// walls do to the sound outside; the echo of a room; footsteps. viewer/sound.js, sound-life.js and sound-walk.js play it;
// docs/VIEWER.md "Ambient sound" explains the mix.

/** The loops in viewer/sound/ that play outdoors. Which of them are heard follows the season, the sun and the place. */
export const OUTDOORS = ['birds', 'spring', 'cicadas', 'insects', 'crickets', 'peepers', 'winter', 'leaves', 'dry', 'traffic', 'wind'];
/** The loops heard inside a building. */
export const INDOORS = ['hall', 'lobby'];
export const LAYERS = [...OUTDOORS, ...INDOORS];
/** The two ponds west of Lot 45 (blender/scripted/ponds), in viewer x, z. */
export const PONDS = [[-345, -1315], [-442, -1227]];

export function smoothstep(a, b, x) {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

/**
 * The street segments of viewer/paths.json (edges with the `street` flag) as a flat [x1, z1, x2, z2, ...] list.
 * @param {{ nodes: number[], edges: number[][], flags: { street: number } }} paths
 */
export function streetSegments(paths) {
  const { nodes, edges } = paths, bit = paths.flags?.street ?? 4, out = [];
  for (const [a, b, flags] of edges) {
    if (flags & bit) out.push(nodes[a * 2], nodes[a * 2 + 1], nodes[b * 2], nodes[b * 2 + 1]);
  }
  return Float32Array.from(out);
}

/** Horizontal distance in metres from (x, z) to the nearest segment; Infinity with no segments. */
export function roadDistance(x, z, segs) {
  let best = Infinity;
  for (let i = 0; i < segs.length; i += 4) {
    const ax = segs[i], az = segs[i + 1], dx = segs[i + 2] - ax, dz = segs[i + 3] - az;
    const len2 = dx * dx + dz * dz;
    const t = len2 > 0 ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / len2)) : 0;
    const ex = ax + t * dx - x, ez = az + t * dz - z, d2 = ex * ex + ez * ez;
    if (d2 < best) best = d2;
  }
  return Math.sqrt(best);
}

/**
 * How much of a season it is on `day` of the year (0 to 1): it comes in from day `a` to `b` and goes from `c` to `d`.
 * A season over New Year has its end days past 365.
 */
export function season(day, a, b, c, d) {
  const at = x => smoothstep(a, b, x) * (1 - smoothstep(c, d, x));
  return Math.max(at(day), at(day + 365));
}

/** Metres from (x, z) to the nearer pond's middle. */
export const pondDistance = (x, z) => Math.min(...PONDS.map(([px, pz]) => Math.hypot(x - px, z - pz)));

/**
 * Gain of each outdoor layer (0 to 1, before the master gain). The seasons are those of northern New Jersey; days and
 * levels are UNVERIFIED.
 * - by day: birds from April to July (fullest round sunrise), fewer until October; white-throated sparrows and robins
 *   at a pond in spring; cicadas on high-summer days; a still winter with a few far birds;
 * - after dark: a summer field of insects from June to October, crickets with them from late July; spring peepers from
 *   mid-March to mid-May, loud at the ponds and faint elsewhere; none of them in winter;
 * - day and night sounds overlap at dusk and dawn, and all of them fade as the camera rises: full at 40 m over the
 *   ground, gone at 400 m;
 * - leaves rustle while the trees have them, dry ones in late autumn;
 * - traffic: a faint hum everywhere that rises within about 100 m of a street (inverse distance, the camera's
 *   height counted in), half as loud at night;
 * - wind: under everything, louder high up.
 * @param {{ elevation: number, height: number, road: number, day?: number, pond?: number }} at sun elevation in degrees,
 *   camera height over the ground, distance to the nearest street and to the nearer pond in metres, day of the year
 */
export function layerGains({ elevation, height, road, day = 172, pond = Infinity }) {
  const h = Math.max(0, height || 0);
  const light = smoothstep(-6, 4, elevation), dark = 1 - smoothstep(-10, 0, elevation);
  const ground = 1 - smoothstep(40, 400, h);
  const near = Math.min(1, 25 / Math.max(25, Math.hypot(isFinite(road) ? road : 1e6, h)));
  const chorus = 0.6 + 0.4 * (1 - smoothstep(6, 30, elevation)); // birds sing most round sunrise and sunset
  const pool = Math.min(1, 70 / Math.max(70, isFinite(pond) ? pond : 1e6)) ** 1.5;
  return {
    birds: 0.55 * light * ground * chorus * (0.3 * season(day, 60, 90, 285, 320) + 0.7 * season(day, 85, 115, 190, 220)),
    spring: 0.34 * light * ground * season(day, 72, 90, 122, 138),
    cicadas: 0.3 * smoothstep(8, 25, elevation) * ground * season(day, 185, 200, 245, 268),
    insects: 0.42 * dark * ground * season(day, 150, 180, 272, 300),
    crickets: 0.2 * dark * ground * season(day, 203, 218, 265, 288),
    peepers: 0.5 * dark * ground * season(day, 70, 84, 128, 145) * (0.05 + 0.95 * pool),
    winter: 0.26 * light * ground * season(day, 310, 340, 425, 445),
    leaves: 0.15 * ground * season(day, 112, 135, 295, 322),
    dry: 0.13 * ground * season(day, 288, 305, 335, 356),
    traffic: (0.05 + 0.45 * near) * (0.5 + 0.5 * light),
    wind: 0.16 + 0.3 * smoothstep(30, 500, h),
  };
}

/**
 * Gain of the layers inside, and of the air of a room (`tone`, made in the browser). People are heard in the hours
 * when the buildings are open: far off in every room, close by in a lobby. UNVERIFIED levels.
 * @param {{ indoors: boolean, area?: number, hour?: number, weekday?: number }} at floor area of the room in square
 *   metres, hour of the day, day of the week (0: Sunday)
 */
export function indoorGains({ indoors, area = 0, hour = 12, weekday = 1 }) {
  if (!indoors) return { hall: 0, lobby: 0, tone: 0 };
  const busy = smoothstep(7, 9.5, hour) * (1 - smoothstep(20, 22.5, hour)) * (weekday === 0 || weekday === 6 ? 0.35 : 1);
  return { hall: 0.05 + 0.3 * busy, lobby: 0.34 * busy * smoothstep(60, 220, area), tone: 0.05 };
}

/**
 * What the walls round the walker do to the sound outside (0: open air, 1: a closed room). `door` is how far a door
 * nearby is open (0 to 1), `walls` the share of the directions round the walker that end at a wall under a roof.
 */
export function muffled({ indoors, roof = false, walls = 0, door = 0 }) {
  if (indoors) return 1 - 0.55 * door;
  return roof ? 0.55 * smoothstep(0.4, 1, walls) : 0;
}
/** The gain and the low-pass frequency (Hz) of the sound outside for `muffled`. */
export const throughWalls = m => ({ gain: 1 - 0.72 * m, hertz: 20000 * (420 / 20000) ** m });

/** Size of the room round the walker from the distances to its walls (metres; none hit: null) and its height. */
export function roomSize(walls, height) {
  const r = walls.map(d => Math.min(25, d ?? 25)), area = Math.PI * (r.reduce((a, d) => a + d * d, 0) / (r.length || 1));
  return { area, volume: area * height, closed: walls.filter(d => d != null && d < 25).length / (walls.length || 1) };
}

/**
 * The echo of a place: seconds until it is gone (60 dB) and its share beside the direct sound. A larger room rings
 * longer, carpet and cushions take it away, the open air gives a little back from the buildings.
 */
export function echoOf({ indoors, roof = false, volume = 0, soft = false }) {
  if (!indoors && !roof) return { name: 'open', seconds: 1.5, wet: 0.05 };
  const [name, seconds] = volume < 110 ? ['small', 0.35] : volume < 900 ? ['room', 0.7] : ['hall', 1.5];
  return { name: soft ? `${name}, soft` : name, seconds: soft ? seconds * 0.45 : seconds, wet: soft ? 0.08 : 0.22 };
}

/** Fill `channels` with a room's echo: noise that dies away over `seconds` and gets duller as it does. */
export function fillEcho(channels, rate, seconds, random = Math.random) {
  for (const d of channels) {
    let low = 0, sum = 0;
    for (let i = 0; i < d.length; i++) {
      const t = i / rate / seconds, open = 0.75 * Math.exp(-2.5 * t) + 0.08;
      low += open * (random() * 2 - 1 - low);
      d[i] = low * 10 ** (-3 * t);
      sum += d[i] * d[i];
    }
    const k = 1 / Math.sqrt(sum || 1);
    for (let i = 0; i < d.length; i++) d[i] *= k; // the same loudness whatever its length
  }
}

/**
 * Single calls, each from a place of its own: `days` as in season(), `sun` the elevations between which it is heard,
 * `often` its weight among the calls of the moment, `where` it sits. UNVERIFIED days and weights.
 */
export const CALLS = [
  { name: 'robin', days: [68, 85, 200, 225], sun: [-7, 40], often: 1.2, where: 'tree', gain: 0.8 },
  { name: 'sparrow', days: [275, 295, 485, 498], sun: [-5, 60], often: 0.5, where: 'tree', gain: 0.6 },
  { name: 'jay', days: [-60, -30, 400, 430], sun: [0, 90], often: 0.6, where: 'tree', gain: 0.9 },
  { name: 'crow', days: [-60, -30, 400, 430], sun: [-4, 90], often: 0.6, where: 'far tree', gain: 1 },
  { name: 'flicker', days: [75, 90, 170, 200], sun: [2, 90], often: 0.4, where: 'tree', gain: 0.7 },
  { name: 'killdeer', days: [70, 85, 190, 215], sun: [-4, 90], often: 0.25, where: 'sky', gain: 0.7 },
  { name: 'geese', days: [-60, -30, 400, 430], sun: [-6, 90], often: 0.18, where: 'sky', gain: 1 },
  { name: 'redwing', days: [62, 75, 180, 205], sun: [-3, 90], often: 1.5, where: 'pond', gain: 0.9 },
  { name: 'owl', days: [285, 310, 420, 445], sun: [-90, -9], often: 0.5, where: 'far tree', gain: 1.4 },
];

/** The calls to be heard now, with their weight: none from high up, in heavy rain or snow, or behind walls. */
export function callsNow({ day, elevation, height, pond = Infinity, falling = 0, indoors = false }) {
  if (indoors || height > 150 || falling > 0.6) return [];
  return CALLS.map(c => {
    const [a, b, d, e] = c.days, [lo, hi] = c.sun;
    const place = c.where === 'pond' ? 1 - smoothstep(60, 160, pond) : 1;
    return { ...c, weight: elevation < lo || elevation > hi ? 0 : c.often * season(day, a, b, d, e) * place * (1 - falling) };
  }).filter(c => c.weight > 0.02);
}

/** Which of `calls`, for `r` from 0 to 1; null when there is none. */
export function pickCall(calls, r) {
  let left = r * calls.reduce((a, c) => a + c.weight, 0);
  return calls.find(c => (left -= c.weight) <= 0) ?? null;
}

/** Seconds until the next call: short on a spring morning, long in winter and at night. `r` from 0 to 1. */
export const callGap = (calls, r) => (0.5 + r) * Math.min(45, 16 / Math.max(0.1, calls.reduce((a, c) => a + c.weight, 0)));

/** The kind of ground a foot meets, from the material's category and name (cat.js). `white`: how much snow lies. */
export function surfaceOf({ cat = '', mat = '' } = {}, { white = 0, wet = 0, indoors = false } = {}) {
  if (!indoors && white > 0.45) return 'snow';
  if (/carpet|rug/i.test(mat)) return 'carpet';
  if (/gravel|ballast/i.test(mat) || cat === 'gravel') return 'gravel';
  if (/grass|lawn|terrain|skirt/i.test(cat + mat) || cat === 'mulch') return 'grass';
  if (cat === 'turf' || cat === 'track') return 'carpet';
  if (cat === 'wood') return 'wood';
  if (!indoors && wet > 0.5) return 'wet';
  return indoors ? 'floor' : 'stone';
}

/**
 * The bursts of noise that make one step on a surface: [seconds after the foot, length, level, band-pass Hz, Q].
 * UNVERIFIED values. Steps in snow are a recording (viewer/sound/snow).
 */
export const STEPS = {
  stone: [[0, 0.018, 0.5, 1900, 0.9], [0, 0.05, 0.55, 150, 0.9], [0.085, 0.03, 0.16, 2600, 0.7]],
  floor: [[0, 0.012, 0.6, 2500, 1.1], [0, 0.045, 0.5, 190, 1], [0.08, 0.022, 0.18, 3200, 0.8]],
  wet: [[0, 0.02, 0.45, 1700, 0.8], [0, 0.05, 0.5, 150, 0.9], [0.015, 0.12, 0.22, 4800, 0.6], [0.09, 0.07, 0.12, 5600, 0.7]],
  wood: [[0, 0.02, 0.4, 900, 1.2], [0, 0.08, 0.7, 120, 1.6], [0.09, 0.03, 0.14, 1500, 0.8]],
  carpet: [[0, 0.06, 0.4, 130, 0.8], [0.01, 0.07, 0.06, 900, 0.5]],
  grass: [[0, 0.09, 0.16, 2400, 0.4], [0.05, 0.12, 0.12, 4200, 0.4], [0, 0.06, 0.3, 110, 0.8]],
  gravel: [[0, 0.05, 0.4, 2800, 0.5], [0.04, 0.07, 0.35, 3900, 0.5], [0.1, 0.05, 0.2, 2300, 0.5], [0, 0.05, 0.3, 130, 0.8]],
};

/** Where steps begin in a recording of someone walking: sample indices of its swells, at least `gap` seconds apart. */
export function onsets(data, rate, gap = 0.35) {
  const n = Math.max(1, Math.round(rate * 0.02)), level = [];
  for (let i = 0; i + n <= data.length; i += n) { let s = 0; for (let k = i; k < i + n; k++) s += data[k] * data[k]; level.push(Math.sqrt(s / n)); }
  const loud = [...level].sort((a, b) => a - b)[Math.floor(level.length * 0.8)] ?? 0, out = [];
  let last = -Infinity;
  for (let i = 1; i < level.length; i++) {
    if (level[i] > loud && level[i - 1] <= loud && (i - last) * n >= gap * rate) { out.push(Math.max(0, (i - 1) * n)); last = i; }
  }
  return out;
}

/**
 * The part of a decoded loop to repeat: skips the silent samples an encoder adds at either end (AAC priming,
 * Opus padding), up to `max` samples each side, so the loop has no gap.
 * @param {Float32Array} data one channel
 * @returns {{ start: number, end: number }} sample indices, end exclusive
 */
export function loopBounds(data, max = 4096, floor = 1e-4) {
  let start = 0, end = data.length;
  while (start < max && start < end - 1 && Math.abs(data[start]) < floor) start++;
  while (data.length - end < max && end > start + 1 && Math.abs(data[end - 1]) < floor) end--;
  return { start, end };
}

/**
 * Join the loop's end to its start: ramps the last `n` samples so the last one meets the first, which removes the
 * click a lossy codec leaves at the edges of a file. Changes `data` in place.
 * @param {Float32Array} data one channel
 * @param {{ start: number, end: number }} bounds from loopBounds
 */
export function joinSeam(data, { start, end }, n = 256) {
  n = Math.min(n, end - start);
  const delta = data[start] - data[end - 1];
  for (let k = 0; k < n; k++) data[end - n + k] += delta * (k + 1) / n;
}

// ---- the trains ----
export const TRAIN = { m: 900, ref: 22, rolloff: 1.15 }; // heard to here; how its sound falls off with distance (a panner's inverse law)
/**
 * The train that is heard rolling, of `trains` ({ speed in m/s, d: metres away }): the loudest one, and how loud it is at
 * its own place (0 to 1). A train that stands makes no rolling sound, so it does not hide one that comes. Null for silence.
 */
export function loudestTrain(trains) {
  let best = null, most = 0;
  for (const t of trains) {
    if (t.d >= TRAIN.m) continue;
    const level = Math.min(1, t.speed / 15), heard = level * TRAIN.ref / (TRAIN.ref + TRAIN.rolloff * Math.max(0, t.d - TRAIN.ref));
    if (heard > most) { most = heard; best = { train: t, level }; }
  }
  return best;
}
