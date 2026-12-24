// Things worth finding on a walk (viewer/finds.js). Pure: no imports, no DOM.
// A find is a real place with a sourced line of text and, for some, a small moment of its own (a sound or a
// sight). It is met in walk mode within `r` metres and stays met until the walker is LEAVE times as far away, or at
// most LEAVE_MAX metres past its radius.

/** A walker this many times a find's radius away has left it. */
export const LEAVE = 1.4;
/** ...but no more than this many metres past its radius: a wide find's plaque does not follow the walker 30 m on. */
export const LEAVE_MAX = 12;
/** The moments finds.js knows how to make. */
export const MOMENTS = ['bell', 'hawk', 'piano', 'footsteps', 'field-night', 'rink', 'train'];

const isUrl = s => typeof s === 'string' && /^https:\/\/[^\s]+$/.test(s);
const isText = s => typeof s === 'string' && s.trim().length > 0;

/**
 * The finds of finds.json that can be shown: an id, a place on the ground, a title, a line of text and at least
 * one https source. A find with a moment finds.js does not know keeps its text and loses the moment.
 */
export function parseFinds(json) {
  const out = [], ids = new Set();
  for (const f of Array.isArray(json?.finds) ? json.finds : []) {
    if (!f || !isText(f.id) || ids.has(f.id) || !isText(f.title) || !isText(f.text)) continue;
    if (![f.x, f.z, f.r].every(Number.isFinite) || f.r <= 0) continue;
    const sources = Array.isArray(f.sources) ? f.sources.filter(isUrl) : [];
    if (!sources.length) continue;
    ids.add(f.id);
    out.push({
      id: f.id, title: f.title.trim(), text: f.text.trim(), x: f.x, z: f.z, r: f.r, sources,
      hint: isText(f.hint) ? f.hint.trim() : null,
      moment: MOMENTS.includes(f.moment) ? f.moment : null,
      timetable: ['east', 'west'].every(k => Array.isArray(f.timetable?.[k]) && f.timetable[k].every(Number.isFinite))
        ? { east: f.timetable.east, west: f.timetable.west } : null,
    });
  }
  return out;
}

/** A find whose radius holds the walker takes over from the current one when it is this much nearer, in radii. */
export const SWITCH = 0.15;

/**
 * The find the walker at (x, z) is at. Among the finds whose radius holds the walker, the nearest in radii (distance
 * over radius, so a small find inside a wide one is met at its spot). The current find stays while within LEAVE times
 * its radius (at most LEAVE_MAX past it), unless such a find is SWITCH radii nearer than it: at Chapin Hall's door,
 * inside Chapin's radius and still near Cole Hall's, the walker meets Chapin. Null when nothing holds the walker.
 */
export function findAt(finds, x, z, current = null) {
  let best = null, bestK = Infinity;
  for (const f of finds) {
    const k = Math.hypot(x - f.x, z - f.z) / f.r;
    if (k <= 1 && k < bestK) { best = f; bestK = k; }
  }
  if (!current || best === current) return best ?? null;
  const d = Math.hypot(x - current.x, z - current.z), k = d / current.r;
  if (d > Math.min(current.r * LEAVE, current.r + LEAVE_MAX)) return best;
  return best && bestK < k - SWITCH ? best : current;
}

/** Distance from (x, z) to the nearest find, metres (Infinity with none): how often to look again. */
export function nearestDistance(finds, x, z) {
  let d = Infinity;
  for (const f of finds) d = Math.min(d, Math.hypot(x - f.x, z - f.z) - f.r);
  return Math.max(0, d);
}

/** The found ids from their saved form (a JSON array of strings); anything else is none. */
export function readFound(text) {
  try {
    const a = JSON.parse(text);
    return new Set(Array.isArray(a) ? a.filter(s => typeof s === 'string') : []);
  } catch { return new Set(); }
}

/** The saved form of the found ids: only ids that are still finds, in the data's order. */
export function writeFound(finds, found) {
  return JSON.stringify(finds.filter(f => found.has(f.id)).map(f => f.id));
}

/** Whether a find's plaque shows: notes at places on (the visitor's switch) and not closed during this visit. */
export function plaqueShows(id, { notes = true, closed = new Set() } = {}) {
  return notes && !closed.has(id);
}

/** The saved "Show notes at places" switch: on unless saved off. */
export function readNotes(text) {
  return text !== 'off';
}

/** The hint for what is still out there: the nearest find not yet found that has a hint, or null. */
export function nextHint(finds, found, x, z) {
  let best = null, bestD = Infinity;
  for (const f of finds) {
    if (found.has(f.id) || !f.hint) continue;
    const d = Math.hypot(x - f.x, z - f.z);
    if (d < bestD) { best = f; bestD = d; }
  }
  return best?.hint ?? null;
}

/**
 * The partials of one bell strike, our own: a minor-third church bell's hum, prime, tierce, quint and nominal
 * with their usual ratios to the prime, each with a gain and a decay time in seconds.
 */
export function bellPartials(prime) {
  return [
    { f: prime * 0.5, gain: 0.5, decay: 6 },   // hum
    { f: prime, gain: 0.7, decay: 4 },         // prime
    { f: prime * 1.2, gain: 0.45, decay: 3 },  // tierce (minor third)
    { f: prime * 1.5, gain: 0.25, decay: 2.2 },// quint
    { f: prime * 2, gain: 0.35, decay: 1.6 },  // nominal
    { f: prime * 2.5, gain: 0.12, decay: 0.9 },
    { f: prime * 3.01, gain: 0.08, decay: 0.6 },
  ];
}

/**
 * A hawk's circle over a find: the position after `t` seconds on a circle of `radius` metres, `height` metres up,
 * one turn in `period` seconds from the angle `phase` (radians from +x toward +z), with a slow rise and fall so the soaring reads as a thermal. Banked into the turn.
 */
export function hawkPose(t, { radius = 50, height = 50, period = 26, phase = 0 } = {}) {
  const a = phase + (t / period) * Math.PI * 2;
  return {
    x: Math.cos(a) * radius, z: Math.sin(a) * radius, y: height + Math.sin(a * 0.37) * 6,
    yaw: Math.PI - a, bank: 0.35, // yaw turns the shape's nose (-z) along the circle
  };
}

/** How far the lights are on for a sun at `elevation` degrees: 0 above 4°, 1 below -2°, eased between (dusk). */
export function duskLevel(elevation) {
  const t = Math.min(1, Math.max(0, (4 - elevation) / 6));
  return t * t * (3 - 2 * t);
}

/** Frequency of a MIDI note, A4 = 69 = 440 Hz. */
export function midiHz(n) {
  return 440 * 2 ** ((n - 69) / 12);
}

/** Metres of one walking step: footsteps sound once per step walked. */
export function stepLength() {
  return 0.75;
}

const SCALES = [[0, 2, 4, 5, 7, 9, 11, 12], [0, 2, 3, 5, 7, 8, 11, 12]]; // major, harmonic minor
const ROOTS = [60, 62, 57, 64, 55, 59]; // C4, D4, A3, E4, G3, B3

/**
 * The notes of practice run `i`: [midi, seconds, velocity] triples. Runs go round a small cycle: a scale up and down
 * in one key, the same with a stumble and a restart, then a broken chord, each in the next key of ROOTS.
 */
export function practiceNotes(i) {
  const root = ROOTS[Math.floor(i / 3) % ROOTS.length], scale = SCALES[Math.floor(i / 3) % 2];
  const kind = i % 3;
  const up = scale.map(d => root + d), run = [...up, ...up.slice(0, -1).reverse()];
  if (kind === 0) return run.map((m, k) => [m, 0.26, 0.55 + 0.1 * Math.sin(k)]);
  if (kind === 1) {
    // a slip on the fifth note, a breath, and the run again from the top, a little slower
    const slip = [...up.slice(0, 4), up[4] + 1].map(m => [m, 0.26, 0.55]);
    return [...slip, [up[4] + 1, 0.5, 0], ...run.map(m => [m, 0.3, 0.5])];
  }
  const chord = [0, 2, 4, 7].map(k => up[k]);
  return [...chord, ...chord.slice(0, -1).reverse(), ...chord].map(m => [m, 0.22, 0.5]);
}

/**
 * Heads of lamp posts from the points of their meshes: points within `band` metres of the highest point of
 * their own column (`radius` metres across) are grouped, and each group's centre is one head. Pure: [x, y, z] arrays.
 */
export function clusterTops(points, { band = 1, radius = 3 } = {}) {
  const sorted = [...points].sort((a, b) => b[1] - a[1]), heads = [];
  for (const p of sorted) {
    const h = heads.find(g => Math.hypot(g.x - p[0], g.z - p[2]) <= radius);
    if (!h) heads.push({ x: p[0], z: p[2], top: p[1], sum: [p[0], p[1], p[2]], n: 1 });
    else if (h.top - p[1] <= band) { h.sum[0] += p[0]; h.sum[1] += p[1]; h.sum[2] += p[2]; h.n++; }
  }
  return heads.map(h => h.sum.map(v => v / h.n));
}

/** A small seeded random generator (mulberry32): the same rock gets the same shape on every visit. */
function seeded(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// The painted rocks. Three photographs show them (north lawn of CCIS in 2018 and 2016, the Student Center in 2016): angular boulders with flat faces and worn
// edges, wider than tall, set into the ground, the paint in patches with bare stone at the foot. The larger ones are about 2.2 m wide beside people, and the
// ones the map calls medium are 1.5 m across on the 2020 aerial. The size of each and its faces are UNVERIFIED (the map says only small, medium, large).
const ROCK_SIZE = { small: 0.95, medium: 1.5, large: 2.2 };
const ROCK_FOOT = 0.35; // the share of a rock's height over the ground that it goes on under it

/** A painted rock from its id and size word: width, height over the ground and depth in metres, a turn, and its faces, [normal, distance] in a frame where it is 2 wide, 2 deep and 1 high. */
export function rockShape(id, size) {
  const r = seeded(id * 7919 + 13), dia = ROCK_SIZE[size] ?? ROCK_SIZE.medium, faces = [];
  const face = (turn, up, far) => faces.push([[Math.cos(up) * Math.cos(turn), Math.sin(up), Math.cos(up) * Math.sin(turn)], far]);
  face(r() * 7, 1.57 - 0.08 - r() * 0.2, 0.92); // the top, a little out of level
  const n = 5 + Math.floor(r() * 2), from = r() * 7;
  for (let i = 0; i < n; i++) face(from + (i + (r() - 0.5) * 0.55) * 2 * Math.PI / n, 0.05 + r() * 0.35, 0.78 + r() * 0.2); // its sides
  for (let i = 0; i < 3; i++) face(from + (i + r() * 0.7) * 2.1, 0.65 + r() * 0.35, 0.86 + r() * 0.14); // broken corners
  for (let i = 0; i < 8; i++) face(from + i * Math.PI / 4, 0, 1.08); // no corner juts out far past its size
  face(0, -1.57, ROCK_FOOT);
  return { id, w: dia * (0.95 + r() * 0.2), h: dia * (0.5 + r() * 0.14), d: dia * (0.72 + r() * 0.2), turn: r() * Math.PI * 2, faces };
}

const WORN = 26; // how sharp the edges between two faces are: more is sharper
/** Where the rock's skin lies in the direction [x, y, z] from the middle of its foot: { at: [x, y, z] in metres, normal }, before its turn. */
export function rockPoint({ w, h, d, faces }, [x, y, z]) {
  let sum = 0; const g = [0, 0, 0];
  for (const [[a, b, c], far] of faces) {
    const s = (a * x + b * y + c * z) / far; if (s <= 0) continue;
    sum += s ** WORN; const k = s ** (WORN - 1) / far; g[0] += k * a; g[1] += k * b; g[2] += k * c;
  }
  const k = sum ** (-1 / WORN), n = [g[0] / (w / 2), g[1] / h, g[2] / (d / 2)], len = Math.hypot(...n);
  return { at: [x * k * w / 2, y * k * h, z * k * d / 2], normal: n.map(v => v / len) };
}

/** How far the skin stands out or in at the direction [x, y, z], as a share: broken stone, no smooth plane. */
export function rockRough(id, [x, y, z]) {
  const a = id * 2.11, wave = (f, p) => Math.sin(x * f + y * f * 0.7 + p) * Math.sin(y * f * 1.2 - z * f * 0.6 + p * 1.7) * Math.sin(z * f * 0.95 + x * f * 0.5 + p * 2.3);
  return wave(4.3, a) * 0.07 + wave(9.7, a + 1) * 0.04 + wave(19, a + 2) * 0.022;
}

/** 1 where the point of a rock carries its paint, 0 where it is bare stone (its foot, and some worn patches), with soft edges. `up` is its height over the ground as a share of the rock's. */
export function rockPaint(id, [x, y, z], up) {
  const wave = (f, p) => Math.sin(x * f + p) * Math.sin(y * f * 1.3 + p * 1.7) * Math.sin(z * f * 0.9 + p * 2.3), a = id * 1.37;
  const rough = wave(5.1, a) * 0.6 + wave(11.3, a + 2) * 0.4, soft = (lo, hi, v) => { const t = Math.min(1, Math.max(0, (v - lo) / (hi - lo))); return t * t * (3 - 2 * t); };
  return soft(0.04, 0.16, up + rough * 0.16) * (1 - soft(0.24, 0.34, rough) * 0.85);
}

const RED = '#b8402d', GRANITE = '#18181a', CONCRETE = '#b5b1a8', SOCKET = '#3a1a14';

/**
 * Secret Totem as simple parts, in metres from the middle of its pad on the ground, its front to +z, from the
 * artist's dimensions (120 x 34 x 12.5 in) and the published photos: square feet, a tall lower body with a pipe loop
 * on its left, a chest block with a half-round bite out of its left side and a loop on its right, a bent ribbed neck,
 * and an electrical outlet for a head. The plinth and pad sizes are read from photos (UNVERIFIED).
 */
export function totemParts() {
  const parts = [], box = (size, at, colour = RED) => parts.push({ kind: 'box', size, at, colour });
  box([1.5, 0.1, 1.5], [0, 0, 0], CONCRETE);
  box([0.62, 0.5, 0.46], [0, 0.3, 0], GRANITE);
  const feet = 0.55, lower = feet + 0.22, chest = lower + 1.1, neck = chest + 0.98, head = neck + 0.3;
  box([0.13, 0.22, 0.3], [-0.085, feet + 0.11, 0]); box([0.13, 0.22, 0.3], [0.085, feet + 0.11, 0]);
  box([0.3, 1.1, 0.32], [0, lower + 0.55, 0]);
  parts.push({ kind: 'loop', radius: 0.17, tube: 0.045, side: -1, at: [-0.15, lower + 0.8, 0], colour: RED });
  parts.push({ kind: 'bite', size: [0.42, 0.98, 0.32], bite: [0.22, 0.34], at: [0.05, chest + 0.49, 0], colour: RED });
  parts.push({ kind: 'loop', radius: 0.16, tube: 0.045, side: 1, at: [0.26, chest + 0.45, 0], colour: RED });
  parts.push({ kind: 'tube', radius: 0.065, length: 0.34, tilt: 0.35, at: [-0.02, neck + 0.15, 0], colour: RED });
  parts.push({ kind: 'ring', radius: 0.08, tube: 0.022, tilt: 0.35, at: [0.03, neck + 0.04, 0], colour: RED });
  parts.push({ kind: 'ring', radius: 0.08, tube: 0.022, tilt: 0.35, at: [-0.07, neck + 0.27, 0], colour: RED });
  box([0.27, 0.4, 0.16], [-0.08, head + 0.2, 0]);
  box([0.1, 0.06, 0.03], [-0.08, head + 0.43, 0]); box([0.1, 0.06, 0.03], [-0.08, head - 0.03, 0]); // mounting tabs
  for (const dy of [0.3, 0.1]) { box([0.025, 0.07, 0.01], [-0.12, head + dy, 0.082], SOCKET); box([0.025, 0.07, 0.01], [-0.04, head + dy, 0.082], SOCKET); }
  box([0.07, 0.04, 0.012], [-0.08, head + 0.2, 0.082], SOCKET); // the reset button
  return parts;
}

/** Weekday (0 Sunday to 6 Saturday), minutes after midnight and the date ('2026-12-19') on the wall clock in Montclair at `date`. */
export function montclairClock(date) {
  const parts = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(date);
  const get = t => parts.find(p => p.type === t)?.value;
  return { day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(get('weekday')), minute: Number(get('hour')) * 60 + Number(get('minute')), date: `${get('year')}-${get('month')}-${get('day')}` };
}

/**
 * Whether a date ('2027-01-01') is one of the days NJ Transit names for its holiday schedule
 * (njtransit.com/holidayservice): New Year's Day, Martin Luther King Jr. Day, Presidents' Day, Good Friday, Memorial
 * Day, Independence Day, Labor Day, Columbus Day, Veterans Day, Thanksgiving, the Friday after it and Christmas Day.
 */
export function railHoliday(date) {
  const [y, m, d] = date.split('-').map(Number), wd = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  const nth = (n, want) => wd === want && d > (n - 1) * 7 && d <= n * 7;
  // Easter Sunday (anonymous Gregorian computus), for Good Friday two days before
  const a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - Math.floor(b / 4) - Math.floor((8 * b + 13) / 25) + 15) % 30;
  const l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7, mm = Math.floor((a + 11 * h + 22 * l) / 451);
  const easter = Date.UTC(y, Math.floor((h + l - 7 * mm + 114) / 31) - 1, ((h + l - 7 * mm + 114) % 31) + 1);
  return (m === 1 && (d === 1 || nth(3, 1))) || (m === 2 && nth(3, 1)) || Date.UTC(y, m - 1, d) === easter - 2 * 86400000
    || (m === 5 && wd === 1 && d > 24) || (m === 7 && d === 4) || (m === 9 && nth(1, 1)) || (m === 10 && nth(2, 1))
    || (m === 11 && (d === 11 || nth(4, 4) || (wd === 5 && d > 22 && d <= 29))) || (m === 12 && d === 25);
}

/** The date `k` days after a date, both as '2026-12-19'. */
function addDays(date, k) {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d + k)).toISOString().slice(0, 10);
}

/** Whether the weekday timetable runs on the service day `k` days from a Montclair clock's { day, date }: not on a weekend, nor (when the clock has a date) on a rail holiday. */
export function weekdayService({ day, date }, k = 0) {
  const service = (((day + k) % 7) + 7) % 7;
  return service !== 0 && service !== 6 && !(date && railHoliday(addDays(date, k)));
}

/**
 * The next train at a station with a weekday timetable ({ east, west }: minutes after midnight of the service day,
 * past 1440 after midnight), from a Montclair clock { day, minute }: its direction, the minutes to wait, its time of
 * day and how many days ahead it is. Weekend days, and major holidays when the clock has a date, have no service.
 * Null with an empty timetable.
 */
export function nextTrain(tt, { day, minute, date }) {
  let best = null;
  for (let k = -1; k <= 4; k++) {
    if (!weekdayService({ day, date }, k)) continue;
    for (const dir of ['east', 'west']) for (const t of tt?.[dir] ?? []) {
      const at = k * 1440 + t, wait = at - minute;
      if (wait >= 0 && (!best || wait < best.wait)) best = { dir, wait, clock: ((at % 1440) + 1440) % 1440, days: Math.floor(at / 1440) };
    }
  }
  return best;
}

/** "7:42 PM" for minutes after midnight. */
export function clockText(minutes) {
  const h = Math.floor(minutes / 60) % 24, m = minutes % 60;
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

/**
 * The plaque's line for the next train, from nextTrain's answer, today's weekday and date. On a weekend day or a
 * major holiday the weekday timetable does not run, so the line is left out unless a train of last night's service is
 * still due.
 */
export function trainLine(next, day, date) {
  if (!next) return '';
  if (!weekdayService({ day, date }) && next.days !== 0) return '';
  const what = next.dir === 'east' ? 'leaves for New York' : 'arrives from New York';
  const when = next.wait < 60 ? `at ${clockText(next.clock)}, ${next.wait ? `in ${next.wait} min` : 'due now'}`
    : next.days <= 0 ? `at ${clockText(next.clock)}`
      : next.days === 1 ? `tomorrow at ${clockText(next.clock)}`
        : `${['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][(day + next.days) % 7]} at ${clockText(next.clock)}`;
  return `Next train: ${what} ${when}. NJ Transit weekday timetable; holidays differ.`;
}
