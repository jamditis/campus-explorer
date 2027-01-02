// View state <-> URL hash. Pure: no imports, no DOM.
// Coordinates are three.js viewer metres: x east, y up, -z grid north.

const VERSION = 1;
const MODES = ['orbit', 'fly', 'walk'];
const PLACES = ['bloomfield']; // away.js ids; a link that names none is to the campus
const WEATHER = ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog']; // weather-math.js NAMES
const COORD_LIMIT = 20000;
const COORD_PATTERN = /^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$/;
const TIME_PATTERN = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/;
const NAME_LIMIT = 120; // letters of a destination's name

function formatNumber(n) {
  const text = (Math.round(n * 10) / 10).toFixed(1);
  // Rounding can leave "-0.0", which would make the hash differ for the same view.
  return text === '-0.0' ? '0.0' : text;
}

function isVector(v) {
  return Array.isArray(v) && v.length === 3 && v.every((n) => typeof n === 'number' && Number.isFinite(n));
}

function formatVector(v) {
  return v.map(formatNumber).join(',');
}

function parseVector(text) {
  const parts = text.split(',');
  if (parts.length !== 3) return undefined;
  const out = [];
  for (const part of parts) {
    const trimmed = part.trim();
    // Number('') is 0 and Number('0x10') is 16; only plain decimals are accepted.
    if (!COORD_PATTERN.test(trimmed)) return undefined;
    const n = Number(trimmed);
    if (!Number.isFinite(n) || Math.abs(n) > COORD_LIMIT) return undefined;
    out.push(Math.round(n * 10) / 10 + 0);
  }
  return out;
}

/** The way of a link: { name, at: [x, z], from?: [x, y, z], stepFree }, or undefined without a destination and its spot. */
function parseWay(get) {
  const name = get('to'), spot = get('at');
  if (!name || name.length > NAME_LIMIT || spot === null) return undefined;
  const at = parseVector(`${spot},0`)?.slice(0, 2); // the same limits as a position
  if (!at || spot.split(',').length !== 2) return undefined;
  const from = get('f') === null ? undefined : parseVector(get('f'));
  return { name, at, ...(from && { from }), stepFree: get('sf') === '1' };
}

function daysInMonth(year, month) {
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  return [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1];
}

function parseTime(text) {
  const match = TIME_PATTERN.exec(text);
  if (!match) return undefined;
  const [year, month, day, hour, minute] = match.slice(1).map(Number);
  if (year < 1 || month < 1 || month > 12) return undefined;
  if (day < 1 || day > daysInMonth(year, month)) return undefined;
  if (hour > 23 || minute > 59) return undefined;
  return text;
}

function isTime(value) {
  return typeof value === 'string' && parseTime(value) !== undefined;
}

/**
 * Encode a view as a URL hash body (no leading '#').
 * position and target are three.js viewer metres (x east, y up, -z grid north), rounded to 0.1 m.
 * time is local wall-clock 'YYYY-MM-DDTHH:MM' or null. Invalid or missing fields are left out.
 * @param {{place?: string|null, mode?: string, position?: number[], target?: number[], time?: string|null, labels?: boolean, weather?: string|null, summer?: boolean, way?: {name: string, at: number[], from?: number[]|null, stepFree?: boolean}|null}} view
 *   place: the other place the view is in (`p`); left out on the campus
 *   summer: the trees stand in summer green, not by the date (left out when they follow it)
 *   way: where the visitor wants to go, by the destination's name and spot [x, z]; `from`: where the walk there began
 * @returns {string}
 */
export function encodeView(view) {
  const v = view && typeof view === 'object' ? view : {};
  const parts = [`v=${VERSION}`];
  if (PLACES.includes(v.place)) parts.push(`p=${v.place}`);
  if (MODES.includes(v.mode)) parts.push(`m=${v.mode}`);
  if (isVector(v.position)) parts.push(`c=${formatVector(v.position)}`);
  if (isVector(v.target)) parts.push(`t=${formatVector(v.target)}`);
  if (isTime(v.time)) parts.push(`d=${v.time}`);
  if (typeof v.labels === 'boolean') parts.push(`l=${v.labels ? 1 : 0}`);
  if (WEATHER.includes(v.weather)) parts.push(`w=${v.weather}`);
  if (v.summer === true) parts.push('s=1');
  const way = v.way;
  if (way && typeof way.name === 'string' && way.name && way.name.length <= NAME_LIMIT && Array.isArray(way.at) && isVector([...way.at, 0])) {
    parts.push(`to=${encodeURIComponent(way.name)}`, `at=${way.at.map(formatNumber).join(',')}`);
    if (isVector(way.from)) parts.push(`f=${formatVector(way.from)}`);
    if (way.stepFree) parts.push('sf=1');
  }
  return parts.join('&');
}

/**
 * Decode a URL hash (with or without '#') into a view. Never throws.
 * Unusable fields come back undefined so the caller keeps its default. An absent 'd' means
 * time null, and an absent 'l' leaves the labels as the visitor has them.
 * Coordinates are three.js viewer metres, each within +-20000.
 * @param {string} hash
 * @returns {{place?: string, mode?: string, position?: number[], target?: number[], time?: string|null, labels?: boolean, summer?: boolean, way?: {name: string, at: number[], from?: number[], stepFree: boolean}} | null}
 *   null when no field was usable.
 */
export function decodeView(hash) {
  if (typeof hash !== 'string') return null;
  let params;
  try {
    params = new URLSearchParams(hash.replace(/^#/, ''));
  } catch {
    return null;
  }
  // A later 'v' may add fields; we still read the ones this version knows.
  const get = (key) => {
    const value = params.get(key);
    return value === null ? null : value.trim();
  };
  let usable = 0;
  const view = {
    mode: undefined,
    position: undefined,
    target: undefined,
    time: null,
  };

  const place = get('p');
  if (PLACES.includes(place)) { view.place = place; usable++; }
  const mode = get('m');
  if (mode !== null && MODES.includes(mode)) { view.mode = mode; usable++; }
  const c = get('c');
  if (c !== null) {
    view.position = parseVector(c);
    if (view.position) usable++;
  }
  const t = get('t');
  if (t !== null) {
    view.target = parseVector(t);
    if (view.target) usable++;
  }
  const d = get('d');
  if (d !== null) {
    view.time = parseTime(d);
    if (view.time) usable++;
  }
  const l = get('l');
  if (l === '1' || l === '0') { view.labels = l === '1'; usable++; }
  const s = get('s');
  if (s === '1' || s === '0') { view.summer = s === '1'; usable++; } // absent: the trees stay as this visitor has them
  const w = get('w');
  if (WEATHER.includes(w)) { view.weather = w; usable++; } // absent: lightIn says what it means
  const way = parseWay(get);
  if (way) { view.way = way; usable++; }

  return usable > 0 ? view : null;
}

/**
 * The time and the weather a link holds. `time`: the one someone chose, null while the campus follows the clock; `now`:
 * it follows the actual weather. A link to the campus as it is now holds neither, so it opens as it is then. A chosen
 * time takes the weather it was seen in with it.
 */
export const lightFor = (time, weather, now) => ({ time, weather: now && !time ? null : weather });
/** The time and the weather a link opens with, null: as it is now. One with a time but no weather is from before there was any: its sky is clear. */
export const lightIn = view => ({ time: view?.time ?? null, weather: view?.weather ?? (view?.time ? 'clear' : null) });
