// Pure. The ambient sound: which loops are heard and how loud, by season, sun, height and place; the single calls; what
// walls do to the sound outside. viewer/sound.js, sound-life.js and sound-walk.js play it;
// docs/VIEWER.md "Ambient sound" explains the mix.
import { zonedParts } from './sun.js';
import { LEVELS, bedGain, fromAfar, together } from './sound-levels.js';

/** The recordings in viewer/sound/ that run on outdoors. Which of them are heard follows the season, the sun and the place. */
export const OUTDOORS = ['birds', 'spring', 'cicadas', 'insects', 'crickets', 'peepers', 'winter', 'leaves', 'dry', 'traffic', 'wind'];
/** The quiet of a building that nobody is in: the air of a large room, and a vent. */
export const INDOORS = ['room', 'vent'];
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

const full = Object.fromEntries(Object.entries(LEVELS).map(([name, db]) => [name, bedGain(db)])); // the gain of each where it is fully there

/**
 * Gain of each outdoor layer: how loud it is where it is fully there (sound-levels.js), times how much of it there is now.
 * The seasons are those of northern New Jersey; their days are UNVERIFIED.
 * - by day: birds from April to July (fullest round sunrise), fewer until October; white-throated sparrows and robins
 *   at a pond in spring; cicadas on high-summer days; a still winter with a few far birds;
 * - after dark: a summer field of insects from June to October, crickets with them from late July; spring peepers from
 *   mid-March to mid-May, loud at the ponds and faint elsewhere; none of them in winter;
 * - day and night sounds overlap at dusk and dawn, and all of them fade as the camera rises: full at 40 m over the
 *   ground, gone at 400 m;
 * - leaves rustle while the trees have them, dry ones in late autumn;
 * - traffic: a faint hum everywhere that rises within about 100 m of a street (the camera's height counted in),
 *   8 dB softer at night;
 * - wind: under everything, louder high up.
 * @param {{ elevation: number, height: number, road: number, day?: number, pond?: number }} at sun elevation in degrees,
 *   camera height over the ground, distance to the nearest street and to the nearer pond in metres, day of the year
 */
export function layerGains({ elevation, height, road, day = 172, pond = Infinity }) {
  const h = Math.max(0, height || 0);
  const light = smoothstep(-6, 4, elevation), dark = 1 - smoothstep(-10, 0, elevation);
  const ground = 1 - smoothstep(40, 400, h);
  const street = Math.hypot(isFinite(road) ? road : 1e5, h);
  const chorus = 0.6 + 0.4 * (1 - smoothstep(6, 30, elevation)); // birds sing most round sunrise and sunset
  const pool = Math.min(1, 70 / Math.max(70, isFinite(pond) ? pond : 1e6)) ** 1.5;
  return {
    birds: full.birds * light * ground * chorus * (0.3 * season(day, 60, 90, 285, 320) + 0.7 * season(day, 85, 115, 190, 220)),
    spring: full.spring * light * ground * season(day, 72, 90, 122, 138),
    cicadas: full.cicadas * smoothstep(8, 25, elevation) * ground * season(day, 185, 200, 245, 268),
    insects: full.insects * dark * ground * season(day, 150, 180, 272, 300),
    crickets: full.crickets * dark * ground * season(day, 203, 218, 265, 288),
    peepers: full.peepers * dark * ground * season(day, 70, 84, 128, 145) * (0.05 + 0.95 * pool),
    winter: full.winter * light * ground * season(day, 310, 340, 425, 445),
    leaves: full.leaves * ground * season(day, 112, 135, 295, 322),
    dry: full.dry * ground * season(day, 288, 305, 335, 356),
    traffic: bedGain(together(LEVELS.hum, fromAfar(LEVELS.traffic, Math.max(10, street))) - 8 * (1 - light)),
    wind: bedGain(LEVELS.wind + 16 * smoothstep(30, 500, h)),
  };
}

/**
 * Gain of the layers inside: only the air of the building. The buildings of the model are empty, so nobody is heard in
 * them. A large room has more air, a small one more of the vent. UNVERIFIED levels.
 * @param {{ indoors: boolean, area?: number }} at floor area of the room in square metres
 */
export function indoorGains({ indoors, area = 0 }) {
  if (!indoors) return { room: 0, vent: 0 };
  const large = smoothstep(20, 200, area);
  return { room: bedGain(LEVELS.room - 6 * (1 - large)), vent: bedGain(LEVELS.vent - 6 * large) };
}

// ---- nothing outdoors stands still: every layer swells and falls on its own, and what the wind moves does so together ----
/** Slow, even noise from -1 to 1: a new value each second of `t`, smooth between them, the same for the same `seed`. */
export function waver(t, seed) {
  const at = n => { const x = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return 2 * (x - Math.floor(x)) - 1; };
  const n = Math.floor(t), k = smoothstep(0, 1, t - n);
  return at(n) * (1 - k) + at(n + 1) * k;
}
/** Of each layer: decibels up and down, seconds from one swell to the next, and which noise. UNVERIFIED. */
const BREATH = {
  wind: [6, 9, 1], leaves: [7, 9, 1], dry: [7, 9, 1], birds: [3, 14, 2], spring: [3, 17, 3], winter: [4, 19, 4], cicadas: [6, 21, 5],
  insects: [2.5, 16, 6], crickets: [2.5, 13, 7], peepers: [4, 24, 8], traffic: [5, 12, 9], room: [1, 15, 10], vent: [1, 23, 11],
};
/** The share of the layer `name` at `t` seconds: round 1. */
export function breath(name, t) {
  const [db, seconds, seed] = BREATH[name];
  return 10 ** (db * waver(t / seconds, seed) / 20);
}

/**
 * The passage of a recording of `length` seconds to play next: [from, seconds]. It is 35 to 65 % of the recording and at
 * most 16 s long, and never starts near the place where the last one, `before`, did. `r` and `q` from 0 to 1.
 */
export function passage(length, before, r, q) {
  const seconds = Math.min(16, length * (0.35 + 0.3 * q)), room = length - seconds;
  if (before == null) return [r * room, seconds];
  const apart = 0.2 * room, left = Math.max(0, before - apart), right = Math.max(0, room - before - apart), at = r * (left + right);
  return [at < left ? at : Math.min(room, at - left + before + apart), seconds];
}

/**
 * The rain: soft rain on leaves, single drops near the ear, and the heavy shower that comes only when it falls hard. It
 * swells and falls with `sway` (-1 to 1). Under a roof the drops are farther off; in a room they tap on the windows
 * (`pane`), and the walls dull the rest (sound.js). How loud each is: sound-levels.js.
 * @param {{ level: number, sway?: number, height?: number, trees?: boolean, roof?: boolean, indoors?: boolean }} at the weather's rainS,
 *   camera height over the ground, whether a tree stands over the visitor
 */
export function rainMix({ level, sway = 0, height = 2, trees = false, roof = false, indoors = false }) {
  const fall = Math.max(0, level) * (1 + 0.75 * sway), heavy = smoothstep(0.95, 1.8, fall), near = 1 - smoothstep(8, 60, height);
  const under = roof ? 0.6 : 1;
  return {
    rain: full.rain * 0.85 * Math.min(1.3, fall) * (1 - 0.35 * heavy) * under,
    drops: full.drops * Math.min(1, fall) * near * (trees ? 1 : 0.4) * (1 - 0.5 * heavy) * (roof ? 0.4 : 1),
    downpour: full.downpour * heavy * under,
    pane: indoors ? full.pane * Math.min(1.3, fall) : 0,
  };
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

/** Size of the room round the walker from the distances to its walls (metres; none hit: null). */
export function roomSize(walls) {
  const r = walls.map(d => Math.min(25, d ?? 25)), area = Math.PI * (r.reduce((a, d) => a + d * d, 0) / (r.length || 1));
  return { area, closed: walls.filter(d => d != null && d < 25).length / (walls.length || 1) };
}

/**
 * Single calls, each from a place of its own: `days` as in season(), `sun` the elevations between which it is heard,
 * `often` its weight among the calls of the moment, `where` it sits, `bout` how often at most it calls again from the same
 * tree. UNVERIFIED days and weights.
 */
export const CALLS = [
  { name: 'robin', days: [68, 85, 200, 225], sun: [-7, 40], often: 1.2, where: 'tree', bout: 4 },
  { name: 'sparrow', days: [275, 295, 485, 498], sun: [-5, 60], often: 0.3, where: 'tree', bout: 3 },
  { name: 'jay', days: [-60, -30, 400, 430], sun: [0, 90], often: 0.35, where: 'tree', bout: 1 },
  { name: 'crow', days: [-60, -30, 400, 430], sun: [-4, 90], often: 0.3, where: 'far tree', bout: 2 },
  { name: 'crows', days: [-60, -30, 400, 430], sun: [-4, 90], often: 0.2, where: 'far tree' },
  { name: 'wren', days: [-60, -30, 400, 430], sun: [-4, 50], often: 0.3, where: 'tree', bout: 4 },
  { name: 'nuthatch', days: [-60, -30, 400, 430], sun: [2, 60], often: 0.3, where: 'tree', bout: 2 },
  { name: 'woodpecker', days: [-60, -30, 400, 430], sun: [2, 90], often: 0.2, where: 'tree' },
  { name: 'flicker', days: [75, 90, 170, 200], sun: [2, 90], often: 0.4, where: 'tree' },
  { name: 'killdeer', days: [70, 85, 190, 215], sun: [-4, 90], often: 0.25, where: 'sky' },
  { name: 'geese', days: [-60, -30, 400, 430], sun: [-6, 90], often: 0.18, where: 'sky' },
  { name: 'redwing', days: [62, 75, 180, 205], sun: [-3, 90], often: 1.5, where: 'pond', bout: 3 },
  { name: 'owl', days: [285, 310, 420, 445], sun: [-90, -9], often: 0.5, where: 'far tree', bout: 2 },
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
export const callGap = (calls, r) => (0.5 + r) * Math.min(45, 28 / Math.max(0.1, calls.reduce((a, c) => a + c.weight, 0)));

/**
 * The part of a decoded recording to use: skips the silent samples an encoder adds at either end (AAC priming,
 * Opus padding), up to `max` samples each side.
 * @param {Float32Array} data one channel
 * @returns {{ start: number, end: number }} sample indices, end exclusive
 */
export function loopBounds(data, max = 4096, floor = 1e-4) {
  let start = 0, end = data.length;
  while (start < max && start < end - 1 && Math.abs(data[start]) < floor) start++;
  while (data.length - end < max && end > start + 1 && Math.abs(data[end - 1]) < floor) end--;
  return { start, end };
}

// ---- the trains ----
/**
 * The bell in the south gable of Susan A. Cole Hall (blender/scripted/coleexterior/front.json `bell`): it strikes the
 * hour, one stroke for each. `every`: seconds between two strokes. That it strikes, and how often, is the maintainer's word;
 * the stroke and its pace are those of the bell tower in the recording (viewer/sound/CREDITS.md): UNVERIFIED for Cole Hall.
 */
export const BELL = { at: [-116.4, 149.8, 108.5], every: 3 };
const HOUR_MS = 3600000, LATE_MS = 5000;
/** Strokes due at `now` (ms) when the last look was at `last`: 1 to 12 just after a full hour in Montclair, else 0. */
export function strokes(last, now) {
  if (Math.floor(last / HOUR_MS) === Math.floor(now / HOUR_MS) || now % HOUR_MS > LATE_MS) return 0;
  return zonedParts(new Date(now)).hour % 12 || 12;
}

export const TRAIN = { m: 900, comes: 200, slows: 180, brakes: 12, pull: 13 }; // heard to here; metres before a stop where each part of coming in begins; dB that the locomotive gains when it pulls. All UNVERIFIED
/** Where a train is in its stop: 'stands', 'brakes', 'slows', 'comes', or 'runs' when no stop is near. `left`: metres to the next one. */
export const trainPhase = (left, stands) => stands ? 'stands' : left < TRAIN.brakes ? 'brakes' : left < TRAIN.slows ? 'slows' : left < TRAIN.comes ? 'comes' : 'runs';
/**
 * Whether a train blows its horn as it comes to the stop `name`: every second one of each direction does (UNVERIFIED; the odd numbers go west, the even ones east). None at Montclair Heights: the
 * level crossings beside it are in the township's quiet zone. None blows for a crossing either: Montclair's are all in that
 * zone, and Bloomfield's line has none.
 */
export const blows = (train, name) => name !== 'heights' && Math.floor(Number(train) / 2) % 2 === 1;
/** dB(A) 10 m from the wheels at `speed` (m/s), 9 dB more for twice the speed, as rolling noise goes; null for a train that stands, which makes no rolling sound. */
export const wheels = speed => speed < 0.3 ? null : LEVELS.train + 30 * Math.log10(Math.min(1, speed / 15));
/** dB(A) 10 m from the locomotive, which pulls with `pull` (0 to 1) of what it can. */
export const engine = pull => LEVELS.engine + TRAIN.pull * pull;
/** The loudest of some sounds ({ db: dB(A) 10 m from it or null, d: metres away }) where the visitor is; null for silence. */
export function loudest(sounds) {
  let best = null, most = -Infinity;
  for (const s of sounds) { const heard = s.db === null || s.d >= TRAIN.m ? -Infinity : fromAfar(s.db, s.d); if (heard > most) { most = heard; best = s; } }
  return best;
}
