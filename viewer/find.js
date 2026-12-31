// What the search finds in both places: named places and rooms, and from viewer/search.json (tools/places/build_search.py)
// addresses, streets, corners and shops. Pure: no DOM, no requests. What someone types stays in the page.
import { edits, normalize, searchPlaces } from './places.js';

const TYPES = { ave: 'avenue', av: 'avenue', aven: 'avenue', st: 'street', str: 'street', rd: 'road', dr: 'drive', pl: 'place', ct: 'court', ter: 'terrace', terr: 'terrace', ln: 'lane', hwy: 'highway', blvd: 'boulevard', pkwy: 'parkway', plz: 'plaza', mt: 'mountain', mtn: 'mountain', n: 'north', s: 'south', e: 'east', w: 'west' };
const KIND_WORDS = new Set(['avenue', 'street', 'road', 'drive', 'place', 'court', 'terrace', 'lane', 'highway', 'boulevard', 'parkway', 'plaza', 'way']);
const UNIT = /[\s,]+(?:apt|apartment|unit|suite|ste|floor|fl|#)\.?\s*#?\s*[\w-]+(?=\s*(?:,|$))/i; // a flat has its house's address
const BESIDE = /\s+(?:and|at|&|corner of)\s+|\s*[&/@]\s*/i;
const NEAREST = 3;

/** search.json ready to be searched: `maps` are the ids of the places in the file's order (null: the campus). */
export function parseIndex({ towns, streets, corners, places }, maps = [null, 'bloomfield']) {
  const roads = streets.map(s => ({ name: s.name, words: normalize(s.name).split(' '), map: maps[s.map], line: s.line, numbers: s.numbers }));
  return {
    roads, towns: towns.map(name => ({ name, words: normalize(name).split(' ') })),
    corners: corners.map(([a, b, x, z]) => ({ a, b, place: { name: `${roads[a].name} and ${roads[b].name}`, kind: 'corner', map: roads[a].map, x, z, r: 8, foot: { x, z } } })),
    shops: places.map(({ map, foot, also, at, ...p }) => ({ ...p, kind: 'shop', map: maps[map], foot: { x: foot[0], z: foot[1] }, at, tags: { alt_name: also } })),
  };
}

/** How far the typed words are from a street's name: 0 the whole name, higher worse, null another street. The last word may be begun only. */
export function streetMiss(asked, words) {
  let miss = 0, at = 0, said = false;
  for (const [i, q] of asked.entries()) {
    const last = i === asked.length - 1; let found = -1, cost = 0;
    for (let k = at; k < words.length && found < 0; k++) {
      const w = words[k];
      if (q === w || TYPES[q] === w || (q === 'st' && w === 'saint') || (q === 'saint' && w === 'st')) { found = k; cost = 0; }
      else if (last && w.startsWith(q)) { found = k; cost = 0.3; }
      else if (q.length > 3 && !KIND_WORDS.has(w) && edits(q, w) <= (q.length > 7 ? 2 : 1)) { found = k; cost = 1; }
      else if (i && q.length > 3 && KIND_WORDS.has(w) && !KIND_WORDS.has(q) && edits(q, w) <= 1) { found = k; cost = 0.6; }
    }
    if (found < 0) return null;
    miss += cost + (found - at) * 0.8; at = found + 1; said ||= !KIND_WORDS.has(words[found]); // a word left out before it ("Mountain Avenue" for "Upper Mountain Avenue")
  }
  return said ? miss + (words.length - at) * 0.25 : null; // "avenue" alone is no street
}

/** Typed words without the state, the ZIP code and the town at the end: { words, town } with the town's index or -1. */
function townOff(words, towns) {
  let w = [...words];
  if (/^07\d{3}$/.test(w.at(-1)) && w.length > 1) w.pop();
  if (w.length > 1 && w.at(-1) === 'nj') w.pop(); else if (w.length > 2 && w.at(-1) === 'jersey' && w.at(-2) === 'new') w = w.slice(0, -2);
  for (const [i, t] of towns.entries()) {
    const n = t.words.length, end = w.slice(-n).join(' '), name = t.words.join(' ');
    if (w.length > n && (end === name || (end.length > 3 && (name.startsWith(end) || edits(end, name) <= 2)))) return { words: w.slice(0, -n), town: i };
  }
  return { words: w, town: -1 };
}

/** The streets that the words can mean, the nearest first: { road, miss, town }. A name that ends as a town does ("Bloomfield Avenue") is tried whole first. */
function streetsFor(index, words) {
  const tries = [{ words, town: -1 }, townOff(words, index.towns)], out = new Map();
  for (const { words: w, town } of tries) if (w.length) for (const road of index.roads) {
    const miss = streetMiss(w, road.words);
    if (miss !== null && !(out.get(road)?.miss <= miss)) out.set(road, { road, miss, town });
  }
  return [...out.values()].sort((a, b) => a.miss - b.miss);
}

const digits = n => parseInt(n, 10);
function address(index, road, [number, town, x, z, fx, fz]) {
  return { name: `${number} ${road.name}`, kind: 'address', where: index.towns[town].name, map: road.map, x, z, r: 8, foot: { x: fx, z: fz } };
}
function streetPlace(road) {
  const run = [...road.line].sort((a, b) => b.length - a.length)[0]; if (!run) return null;
  let at = run.length / 2 - run.length / 2 % 2, x = run[at], z = run[at + 1];
  if (run.length === 4) { x = (run[0] + run[2]) / 2; z = (run[1] + run[3]) / 2; at = 2; }
  return { name: road.name, kind: 'street', map: road.map, x, z, r: 8, foot: { x, z } };
}

/** The streets as places, for names close to what someone typed (places.js nearPlaces). */
export const streetPlaces = index => (index?.roads ?? []).map(streetPlace).filter(Boolean);

/** Addresses for "55 park ave": { hits, near }: `near`, that number is not there and these are the nearest on that street. */
function addresses(index, number, words, here) {
  const roads = streetsFor(index, words); if (!roads.length) return { hits: [], near: null };
  const same = (r, n) => String(r[0]).toLowerCase() === n, hits = [];
  for (const { road, miss, town } of roads) for (const row of road.numbers) {
    if (same(row, number) || (/^\d+$/.test(number) && typeof row[0] === 'string' && digits(row[0]) === +number)) hits.push({ place: address(index, road, row), score: 11 - miss - (town >= 0 && row[1] !== town ? 1.5 : 0) + (road.map === here ? 0.1 : 0) });
  }
  if (hits.length) return { hits, near: null };
  const best = roads.filter(r => r.road.numbers.length && r.miss <= roads[0].miss + 0.5), n = digits(number);
  const road = (best.find(r => r.road.map === here) ?? best[0])?.road; if (!road) return { hits: [], near: null };
  const off = r => Math.abs(digits(r[0]) - n) + (digits(r[0]) % 2 === n % 2 ? 0 : 0.5); // the same side of the street first
  return { hits: [...road.numbers].sort((a, b) => off(a) - off(b)).slice(0, NEAREST).map(row => ({ place: address(index, road, row), score: 0 })), near: { number, street: road.name } };
}

function cornersFor(index, one, two, here) {
  const a = new Map(streetsFor(index, one).map(s => [s.road, s.miss])), b = new Map(streetsFor(index, two).map(s => [s.road, s.miss])), out = [];
  for (const c of index.corners) {
    const p = index.all[c.a], q = index.all[c.b], miss = Math.min((a.get(p) ?? 99) + (b.get(q) ?? 99), (a.get(q) ?? 99) + (b.get(p) ?? 99));
    if (miss < 20) out.push({ place: c.place, score: 11 - miss + (c.place.map === here ? 0.1 : 0) });
  }
  return out;
}

/**
 * What a search in both places finds, the best first: { hits: [{ place, score }], near }. `named`: the places and rooms by
 * name, `index`: parseIndex, or null while it is not there; `here`: the map that is shown; `mapOf` and `fits`: which map a place is in, and whether it is wanted. `near`: { number,
 * street } when that house number is not there and the hits are the nearest ones, which nobody asked for.
 */
export function findAny(index, named, query, { here = null, limit = 8, mapOf = p => p.map ?? null, fits = () => true } = {}) {
  const text = String(query ?? '').replace(UNIT, ''), own = p => (mapOf(p) === here ? 0.1 : 0);
  const hits = searchPlaces([...named, ...(index?.shops ?? []).filter(fits)], query, 40).map(h => ({ place: h.place, score: h.score + own(h.place) })); let near = null;
  if (index) {
    index = { ...index, roads: index.roads.filter(fits), corners: index.corners.filter(c => fits(c.place)), all: index.roads };
    const words = normalize(text).split(' ').filter(Boolean), number = words[0]?.match(/^\d+[a-f]?$/)?.[0], sides = text.split(BESIDE).map(s => normalize(s).split(' ').filter(Boolean)).filter(s => s.length);
    if (sides.length === 2 && !number) hits.push(...cornersFor(index, ...sides, here));
    if (number && words.length > 1) { const a = addresses(index, number, words.slice(1), here); if (!a.near) hits.push(...a.hits); else if (!hits.length) { hits.push(...a.hits); near = a.near; } }
    else if (!number && words.length) for (const { road, miss } of streetsFor(index, words)) { const place = streetPlace(road); if (place) hits.push({ place, score: (miss ? 9.9 : 10.5) - miss + own(place) }); }
  }
  if (!near) hits.sort((a, b) => b.score - a.score || a.place.name.length - b.place.name.length || (a.place.name < b.place.name ? -1 : 1));
  return { hits: hits.slice(0, limit), near };
}
