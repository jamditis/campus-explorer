// The one search behind the search box and the directions' picker: both places by name, and viewer/search.json (addresses,
// streets, corners, shops), loaded with the first search. It runs in the page: nothing typed leaves it or is kept.
import { findAny, parseIndex, streetPlaces } from './find.js';
import { nearPlaces } from './places.js';
import { searchPool } from './rooms-math.js';
import { ofRelease } from './fetching.js';

const TOWN = 'bloomfield';

export function createFinder(app) {
  let index = null, town = [], loading = null, campus = [];
  app.on('places', () => { if (!app.away) campus = app.places; });
  const get = f => fetch(ofRelease(`./viewer/${f}.json`)).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
  /** The files, once. One that did not come is asked for again at the next search; until then the names of the place shown are found. */
  const load = () => loading ??= Promise.all([get('search'), get('bloomfield')])
    .then(([all, there]) => { index = parseIndex(all, [null, TOWN]); town = there.places; })
    .catch(e => { console.warn(e); loading = null; });

  /**
   * What `query` means: { results: [{ place, map }], note }. `map`: the place it is in, null the campus. `only`: look in that
   * one alone. A `note` says in one line that nothing is there; the results with it are the nearest guesses.
   */
  function find(query, { limit = 8, more = [], only } = {}) {
    const asked = query.trim(), here = app.away ?? null; if (!asked) return { results: [], note: '' };
    const maps = new Map(), put = (list, map) => { for (const p of list) maps.set(p, map); return list; };
    const rooms = app.roomPlaces ?? [], of = (places, map) => put(searchPool(places, rooms.filter(r => r.map === map), asked), map);
    const named = [...put(more, here), ...of(campus, null), ...of(here ? app.places : town, TOWN)];
    const mapOf = p => maps.has(p) ? maps.get(p) : p.map, fits = p => only === undefined || mapOf(p) === only;
    const say = hits => hits.map(({ place }) => ({ place, map: mapOf(place) }));
    const { hits, near } = findAny(index, named.filter(fits), asked, { here, limit, mapOf, fits });
    if (near) return { results: say(hits), note: `Number ${near.number} is not on the map. The nearest on ${near.street}:` };
    if (hits.length) return { results: say(hits), note: '' };
    const close = nearPlaces([...named, ...(index?.shops ?? []), ...streetPlaces(index)].filter(fits), asked, 3);
    const where = only === undefined && index ? 'Not on the map of the campus or of Bloomfield' : `Not on the map of ${here ? 'Bloomfield' : 'the campus'}`;
    return { results: say(close), note: `${where}: “${asked}”.${close.length ? ' Close to it:' : ''}` };
  }
  return { load, find };
}
