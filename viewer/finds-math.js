// Things worth finding on a walk (viewer/finds.js). Pure: no imports, no DOM.
// A find is a real place with a sourced line of text and, for some, a small moment of its own (a sound or a
// sight). It is met in walk mode within `r` metres and stays met until the walker is LEAVE times as far away.

/** A walker this many times a find's radius away has left it. */
export const LEAVE = 1.4;
/** The moments finds.js knows how to make. */
export const MOMENTS = ['bell', 'hawk', 'piano', 'footsteps', 'field-night', 'rink'];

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
    });
  }
  return out;
}

/**
 * The find the walker at (x, z) is at: `current` while within LEAVE times its radius, else the nearest one whose
 * radius holds the walker, else null.
 */
export function findAt(finds, x, z, current = null) {
  if (current && Math.hypot(x - current.x, z - current.z) <= current.r * LEAVE) return current;
  let best = null, bestD = Infinity;
  for (const f of finds) {
    const d = Math.hypot(x - f.x, z - f.z);
    if (d <= f.r && d < bestD) { best = f; bestD = d; }
  }
  return best;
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
