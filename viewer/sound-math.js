// Pure. The ambient sound: which loops are heard and how loud, by season, sun, height and place; the single calls; what
// walls do to the sound outside. viewer/sound.js, sound-life.js and sound-walk.js play it;
// docs/VIEWER.md "Ambient sound" explains the mix.
import { STREET } from './route-math.js';
import { zonedParts } from './sun.js';
import { LEVELS, bedGain, fromAfar, together } from './sound-levels.js';

/** The recordings in viewer/sound/ that run on outdoors. Which of them are heard follows the season, the sun and the place. */
export const OUTDOORS = ['birds', 'spring', 'cicadas', 'insects', 'crickets', 'peepers', 'winter', 'leaves', 'dry', 'traffic', 'wind', 'brook', 'fountain'];
/** The quiet of a building that nobody is in: the air of a large room, and a vent. */
export const INDOORS = ['room', 'vent'];
export const LAYERS = [...OUTDOORS, ...INDOORS];
/** The two ponds west of Lot 45 (blender/scripted/ponds), in viewer x, z. */
export const PONDS = [[-345, -1315], [-442, -1227]];
/** One line [x1, z1, x2, z2, ...] per open run, as the segments that `roadDistance` takes. */
const segments = runs => Float32Array.from(runs.flatMap(r => r.flatMap((v, i) => i % 2 || i + 3 >= r.length ? [] : [v, r[i + 1], r[i + 2], r[i + 3]])));
/**
 * The water that can be heard running, by place (app.away; the campus has only its still ponds: OpenStreetMap maps no
 * fountain there). Bloomfield: Toney's Brook where it is open (tools/town/bloomfield/water.json), and the iron fountain of
 * the square at Bloomfield Avenue (streetpark.py), a segment of no length.
 */
export const WATERS = {
  bloomfield: {
    brook: segments([
      [-556, 6633, -538, 6671, -492, 6703, -459, 6725, -432, 6748, -406, 6783], [-395, 6802, -369, 6835, -355, 6868, -342, 6903, -342, 6927],
      [-343, 6941, -345, 6981, -336, 7036], [-329, 7069, -327, 7115, -313, 7169, -302, 7210, -294, 7243],
      [-315, 7253, -328, 7298, -329, 7338, -332, 7376, -332, 7399], [-326, 7422, -312, 7455, -311, 7490, -311, 7531, -300, 7569, -293, 7598],
    ]),
    fountain: Float32Array.of(-133, 7145, -133, 7145),
  },
};

export function smoothstep(a, b, x) {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

/** The streets among the walking paths `graph` (route-math.js parsePaths; null: none) as a flat [x1, z1, x2, z2, ...] list. */
export function streetSegments(graph) {
  const { x, z, edges } = graph ?? { edges: [] };
  return Float32Array.from(edges.filter(e => e.flags & STREET).flatMap(({ a, b }) => [x[a], z[a], x[b], z[b]]));
}

/** Horizontal distance in metres from (x, z) to the nearest segment; Infinity with no segments. */
export const roadDistance = (x, z, segs) => nearest(x, z, segs).d;

/** The nearest point of the segments to (x, z): { d, x, z }; d is Infinity with no segments. */
export function nearest(x, z, segs) {
  let best = Infinity, px = x, pz = z;
  for (let i = 0; i < segs.length; i += 4) {
    const ax = segs[i], az = segs[i + 1], dx = segs[i + 2] - ax, dz = segs[i + 3] - az;
    const len2 = dx * dx + dz * dz;
    const t = len2 > 0 ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / len2)) : 0;
    const ex = ax + t * dx - x, ez = az + t * dz - z, d2 = ex * ex + ez * ez;
    if (d2 < best) { best = d2; px = x + ex; pz = z + ez; }
  }
  return { d: Math.sqrt(best), x: px, z: pz };
}

/** The highways round each place (OpenStreetMap motorway and trunk ways, a point about every 220 m), too far to walk to. */
export const HIGHWAYS = {
  campus: segments([ // US 46 and NJ 3
    [1071, -1089, 1293, -1154, 1498, -1266, 1698, -1386, 1718, -1398], [370, -1395, 161, -1465, -33, -1590, -64, -1614], [748, -1113, 970, -1076],
    [-382, -1784, -549, -1960, -653, -2098], [-148, -1669, -300, -1741], [447, -1336, 609, -1227],
    [1139, -772, 1263, -582, 1349, -364, 1391, -125, 1418, 105, 1475, 290], [1521, 386, 1598, 509],
  ]),
  bloomfield: segments([ // the Garden State Parkway
    [300, 7728, 416, 7533, 464, 7310, 507, 7091, 610, 6862, 699, 6760], [-135, 8123, 16, 7954, 165, 7838], [-293, 8467, -215, 8256, -192, 8213],
    [1028, 6258, 915, 6469, 775, 6652], [1107, 6178, 1207, 5966, 1239, 5891], [1386, 5544, 1287, 5748, 1259, 5803],
  ]),
};

/**
 * dB(A) of the highway of `segs` at (x, z) and `height` over the ground: more at night, when the air carries it
 * (UNVERIFIED 3 dB), and up to 5 dB more downwind or less upwind. `wind`: { speed (m/s), way: [x, z] it blows to }.
 */
export function highwayLevel({ x, z, height = 2, segs, elevation, wind = null }) {
  const at = nearest(x, z, segs ?? []);
  if (!isFinite(at.d)) return null;
  const down = wind && at.d > 1 ? ((x - at.x) * wind.way[0] + (z - at.z) * wind.way[1]) / at.d * Math.min(1, wind.speed / 6) : 0;
  return fromAfar(LEVELS.highway, Math.hypot(at.d, height)) + 3 * (1 - smoothstep(-6, 4, elevation)) + 5 * down;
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
 * - wind: under everything, louder high up;
 * - running water by its distance: a brook all year, a fountain from April to October (UNVERIFIED);
 * - leaves are loud where trees stand round the visitor, and faint in the open.
 * @param {{ elevation: number, height: number, road: number, day?: number, pond?: number, brook?: number,
 *   fountain?: number, trees?: number }} at sun elevation in degrees, camera height over the ground, distances in metres to
 *   the nearest street, the nearer pond, the brook and the fountain, day of the year, how many trees stand near, and
 *   the dB(A) of the highway (highwayLevel)
 */
export function layerGains({ elevation, height, road, day = 172, pond = Infinity, brook = Infinity, fountain = Infinity, trees = null, highway = null }) {
  const h = Math.max(0, height || 0);
  const light = smoothstep(-6, 4, elevation), dark = 1 - smoothstep(-10, 0, elevation);
  const ground = 1 - smoothstep(40, 400, h);
  const street = Math.hypot(isFinite(road) ? road : 1e5, h);
  const chorus = 0.6 + 0.4 * (1 - smoothstep(6, 30, elevation)); // birds sing most round sunrise and sunset
  const pool = Math.min(1, 70 / Math.max(70, isFinite(pond) ? pond : 1e6)) ** 1.5;
  const rustle = ground * (trees == null ? 1 : 0.2 + 0.8 * smoothstep(0, 5, trees));
  // gone at `far` metres, so that its recording is loaded only near it
  const water = (db, d, far) => d < far ? bedGain(fromAfar(db, Math.max(3, Math.hypot(d, h)))) * (1 - smoothstep(far / 2, far, Math.hypot(d, h))) : 0;
  return {
    birds: full.birds * light * ground * chorus * (0.3 * season(day, 60, 90, 285, 320) + 0.7 * season(day, 85, 115, 190, 220)),
    spring: full.spring * light * ground * season(day, 72, 90, 122, 138),
    cicadas: full.cicadas * smoothstep(8, 25, elevation) * ground * season(day, 185, 200, 245, 268),
    insects: full.insects * dark * ground * season(day, 150, 180, 272, 300),
    crickets: full.crickets * dark * ground * season(day, 203, 218, 265, 288),
    peepers: full.peepers * dark * ground * season(day, 70, 84, 128, 145) * (0.05 + 0.95 * pool),
    winter: full.winter * light * ground * season(day, 310, 340, 425, 445),
    leaves: full.leaves * rustle * season(day, 112, 135, 295, 322),
    dry: full.dry * rustle * season(day, 288, 305, 335, 356),
    traffic: bedGain(together(together(LEVELS.hum, fromAfar(LEVELS.traffic, Math.max(10, street))) - 8 * (1 - light), highway ?? -99)),
    wind: bedGain(LEVELS.wind + 16 * smoothstep(30, 500, h)),
    brook: water(LEVELS.brook, brook, 90),
    fountain: water(LEVELS.fountain, fountain, 80) * season(day, 95, 110, 290, 305),
  };
}

/** Share of the sound that a surface takes, by the words of its material's name; `undefined` (a ray met nothing): all. UNVERIFIED. */
export function absorption(name) {
  if (name === undefined) return 1;
  if (/carpet|loops|felt|books|curtain|fabric|ceiling/i.test(name)) return 0.45;
  return /glass|metal|terrazzo|vinyl|stone|concrete|pavers|brick/i.test(name) ? 0.04 : 0.1;
}

/**
 * Seconds in which a sound dies in the room (Sabine: 0.161 V over what the surfaces take), from its floor area, its
 * height and the names of the materials that rays from the walker met. What stands in a room takes a little too.
 */
export function echoSeconds({ area, height, up, down, walls }) {
  const round = 2 * Math.sqrt(Math.PI * area) * height, side = walls.reduce((a, w) => a + absorption(w), 0) / (walls.length || 1);
  const taken = area * (absorption(up) + absorption(down)) + round * side + 0.08 * (2 * area + round);
  return Math.min(4, 0.161 * area * height / (taken || 1)); // walls at no distance: no room to ring
}

/** What the room does to what sounds in it (sound-room.js): the low-pass, how much echo, and its three delays. */
export function roomEcho(room) {
  const rt = room?.seconds ?? 0, wet = rt > 0.6 ? Math.min(0.5, 0.22 * rt) : 0;
  const first = Math.min(0.1, Math.max(0.02, 2 * Math.sqrt((room?.area ?? 0) / Math.PI) / 343)), delays = [1, 1.31, 1.73].map(k => k * first);
  return {
    hertz: room?.indoors ? 700 * (20000 / 700) ** smoothstep(0.3, 2.5, rt) : 20000,
    wet, delays, back: delays.map(t => (wet ? Math.min(0.85, 10 ** (-3 * t / rt)) : 0)),
  };
}

/**
 * Gain of the layers inside: only the air of the building. The buildings of the model are empty, so nobody is heard in
 * them. A large room has more air, a small one more of the vent; a room that rings is louder, a soft one hushed.
 * UNVERIFIED levels.
 * @param {{ indoors: boolean, area?: number, seconds?: number }} at floor area of the room in square metres, its echo
 */
export function indoorGains({ indoors, area = 0, seconds = 0.8 }) {
  if (!indoors) return { room: 0, vent: 0 };
  const large = smoothstep(20, 200, area), rings = Math.max(-6, Math.min(6, 10 * Math.log10(seconds / 0.8)));
  return { room: bedGain(LEVELS.room - 6 * (1 - large) + rings), vent: bedGain(LEVELS.vent - 6 * large + Math.min(0, rings)) };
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
  insects: [2.5, 16, 6], crickets: [2.5, 13, 7], peepers: [4, 24, 8], traffic: [5, 12, 9], brook: [1.5, 11, 12], fountain: [1.5, 8, 13], room: [1, 15, 10], vent: [1, 23, 11],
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
 * swells and falls with `sway` (-1 to 1). Under a roof the drops are farther off and drum on it; in a room they tap on the
 * windows (`pane` is both), and the walls dull the rest (sound.js). How loud each is: sound-levels.js.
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
    pane: (indoors ? 1 : roof ? 0.85 : 0) * full.pane * Math.min(1.3, fall),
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
