// Search and nearest-place lookups over places.json. Pure: no imports, no DOM.
// Place x and z are three.js viewer metres (x east, -z grid north); r is the footprint radius in metres.

// Lower level = better match. An exact alternate name counts as an exact name; other alternate name matches sit
// just below every name level, and the typo-tolerant subsequence match comes last.
const NAME_LEVELS = 5;
const SUBSEQUENCE_LEVEL = NAME_LEVELS * 2;
const MAX_SCORE = SUBSEQUENCE_LEVEL + 1;

/**
 * Fold text for matching: lower case, diacritics removed, apostrophes dropped, other
 * punctuation turned into spaces, whitespace collapsed.
 */
export function normalize(text) {
  if (typeof text !== 'string') return '';
  return text
    .normalize('NFKD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()
    // "O'Neil" should match "oneil", so apostrophes join rather than split.
    .replace(/['‘’ʼ`]/g, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}


const LETTERS = 1.6; // letters left out: the word meant is this many times as long at most ("nchls", Nicholas)
/** Whether a word of `text` begins the letters of `needle`, in order and close together. */
function leavesOut(needle, text) {
  return text.split(' ').some((_, k, words) => {
    const hay = words.slice(k).join('').slice(0, Math.floor(needle.length * LETTERS)); let i = 0;
    if (hay[0] === needle[0]) for (const c of hay) if (c === needle[i]) i++;
    return i === needle.length;
  });
}

// Level 0..4 for a folded candidate against a folded query, or -1.
function matchLevel(text, query, queryWords) {
  if (!text) return -1;
  if (text === query) return 0;
  if (text.startsWith(query)) return 1;
  if (text.includes(` ${query}`)) return 2;
  const words = text.split(' ');
  if (queryWords.every((q) => words.some((w) => w.startsWith(q)))) return 3;
  if (text.includes(query)) return 4;
  return -1;
}

/** What people also call a place, by its name in places.json or bloomfield.json; OpenStreetMap's own other names come with its tags. */
const ALSO = {
  'College of Communication and Media': ['School of Communication and Media'],
  'Susan A. Cole Hall': ['College Hall'],
  'Sprague Library': ['Harry A. Sprague Library'],
  'Student Recreation Center': ['Gym', 'Rec Center'],
  'Montclair State University Police': ['University Police'],
  'Bloomfield College Gymnasium': ['Gym'],
};
/** What people call a kind of place, by places.json `kind`. */
const KINDS = { parking: ['parking lot', 'parking deck', 'parking garage'], station: ['train station'] };

function altNames(place) {
  const tags = place.tags && typeof place.tags === 'object' ? place.tags : {};
  const out = [];
  for (const key of ['alt_name', 'short_name']) {
    // OSM separates several values with ';'.
    if (typeof tags[key] === 'string') out.push(...tags[key].split(';'));
  }
  return [...out, ...(ALSO[place.name] ?? []), ...(KINDS[place.kind] ?? [])].map(normalize).filter(Boolean);
}

function bestLevel(candidates, query, queryWords) {
  let best = -1;
  for (const c of candidates) {
    const level = matchLevel(c, query, queryWords);
    if (level >= 0 && (best < 0 || level < best)) best = level;
  }
  return best;
}

function placeLevel(place, query, queryWords) {
  const name = normalize(place.name);
  const alts = altNames(place);
  const nameLevel = matchLevel(name, query, queryWords);
  if (nameLevel === 0) return 0;
  const altLevel = bestLevel(alts, query, queryWords);
  // an exact other name ("CCIS", "UH") counts as an exact name: it beats a name that only starts with the query
  if (altLevel === 0) return 0;
  if (nameLevel >= 0) return nameLevel;
  if (altLevel >= 0) return NAME_LEVELS + altLevel;
  const compact = query.replace(/ /g, '');
  if (compact.length >= 3 && [name, ...alts].some((c) => leavesOut(compact, c))) {
    return SUBSEQUENCE_LEVEL;
  }
  return -1;
}

/**
 * Rank places for a search query. Returns up to `limit` { place, score }, best first;
 * score is higher for better matches (11 exact name down to 1 subsequence). Ties go to the
 * shorter name, then alphabetical. Empty or whitespace query returns [].
 */
export function searchPlaces(places, query, limit = 8) {
  if (!Array.isArray(places)) return [];
  const q = normalize(query);
  if (!q) return [];
  const queryWords = q.split(' ');
  const hits = [];
  for (const place of places) {
    if (!place || typeof place.name !== 'string') continue;
    const level = placeLevel(place, q, queryWords);
    if (level >= 0) hits.push({ place, score: MAX_SCORE - level });
  }
  hits.sort((a, b) => b.score - a.score
    || a.place.name.length - b.place.name.length
    || (a.place.name < b.place.name ? -1 : a.place.name > b.place.name ? 1 : 0));
  const n = Number.isFinite(limit) ? Math.max(0, Math.floor(limit)) : hits.length;
  return hits.slice(0, n);
}

const SMALL = new Set(['of', 'the', 'and', 'for', 'at', 'in', 'a', 'to']);
const wordsOf = text => normalize(text).split(' ').filter(w => w && !SMALL.has(w));

/** Letters to change, add, drop or swap to make `a` into `b`. */
export function edits(a, b) {
  let two = [], one = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(one[j] + 1, row[j - 1] + 1, one[j - 1] + (a[i - 1] !== b[j - 1]));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], two[j - 2] + 1);
    }
    [two, one] = [one, row];
  }
  return one[b.length];
}

const LIKE = 0.66; // two words this much the same are one word mistyped (one letter in three)
/**
 * Places whose names come close to a query that searchPlaces finds nothing for: words mistyped, or some of them right.
 * As searchPlaces gives them, `score` the share of the query's words that a name has, a rare word (`Morehead`) for more
 * than one of many names (`Hall`). At least half.
 */
export function nearPlaces(places, query, limit = 3) {
  const asked = wordsOf(query), all = (places ?? []).filter(p => typeof p?.name === 'string').map(place => ({ place, words: wordsOf([place.name, ...altNames(place)].join(' ')) }));
  const like = (q, w) => { const s = 1 - edits(q, w) / Math.max(q.length, w.length); return s >= LIKE ? s : 0; };
  const rows = all.map(({ words }) => asked.map(q => words.reduce((m, w) => Math.max(m, like(q, w)), 0)));
  const worth = asked.map((_, i) => 1 / (1 + Math.log2(1 + rows.filter(r => r[i] > 0).length))), sum = worth.reduce((a, b) => a + b, 0);
  return all.map(({ place }, k) => ({ place, score: rows[k].reduce((s, v, i) => s + v * worth[i], 0) / sum }))
    .filter(h => h.score >= 0.5).sort((a, b) => b.score - a.score || a.place.name.length - b.place.name.length).slice(0, limit);
}

/**
 * The place whose footprint circle is nearest to (x, z) in viewer metres, within
 * maxDistance metres. distance = max(0, hypot(dx, dz) - r). Returns null when none qualify.
 */
export function nearestPlace(places, x, z, maxDistance = Infinity) {
  if (!Array.isArray(places) || !Number.isFinite(x) || !Number.isFinite(z)) return null;
  let best = null;
  for (const place of places) {
    if (!place || !Number.isFinite(place.x) || !Number.isFinite(place.z)) continue;
    const r = Number.isFinite(place.r) && place.r > 0 ? place.r : 0;
    const distance = Math.max(0, Math.hypot(place.x - x, place.z - z) - r);
    if (distance > maxDistance) continue;
    if (!best || distance < best.distance) best = { place, distance };
  }
  return best;
}

/** The places most visitors look for: what the destination picker offers before anything is typed. */
const SOUGHT = ['Student Center', 'Sprague Library', 'University Hall', 'Susan A. Cole Hall', 'Montclair State University', 'Student Recreation Center', 'Alexander Kasser Theater', 'Red Hawk Diner',
  'Bloomfield station', 'College Hall', 'Franklin Street Residence Hall', 'Bloomfield Public Library', 'Talbott Hall', 'Glen Ridge station'];

/**
 * Places to offer a walker at (x, z) with an empty box: the last ones walked to first, then the sought ones, nearest
 * first; not one the walker already stands at (within its radius).
 */
export function suggestPlaces(places, x, z, last = [], limit = 6) {
  const away = p => Math.hypot(p.x - x, p.z - z), out = p => away(p) > (p.r || 10);
  const sought = places.filter(p => SOUGHT.includes(p.name) && !last.includes(p)).sort((a, b) => away(a) - away(b));
  return [...last, ...sought].filter(out).slice(0, limit);
}
