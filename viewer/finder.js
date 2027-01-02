// The one search behind the search box and the directions' picker: both places by name, and viewer/search.json (addresses,
// streets, corners, shops), loaded with the first search. It runs in the page: nothing typed leaves it or is kept.
import { findAny, parseIndex, streetPlaces } from './find.js';
import { nearPlaces } from './places.js';
import { searchPool } from './rooms-math.js';

const TOWN = 'bloomfield';

export function createFinder(app) {
  let index = null, town = [], loading = null, campus = { places: [], rooms: [] };
  app.on('places', () => { if (!app.away) campus = { places: app.places, rooms: app.roomPlaces ?? [] }; });
  const get = f => fetch(`./viewer/${f}.json`).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
  /** The files, once. One that did not come is asked for again at the next search; until then the names of the place shown are found. */
  const load = () => loading ??= Promise.all([get('search'), get('bloomfield')])
    .then(([all, there]) => { index = parseIndex(all, [null, TOWN]); town = there.places; })
    .catch(e => { console.warn(e); loading = null; });

  /**
   * What `query` means: { results: [{ place, map }], note }. `map`: the place it is in, null the campus. `only`: look in that
   * one alone. A `note` says in one line that nothing is there; the results with it are the nearest guesses. `one`: there is a single
   * guess, and Enter takes it.
   */
  function find(query, { limit = 8, more = [], only } = {}) {
    const asked = query.trim(), here = app.away ?? null; if (!asked) return { results: [], note: '' };
    const maps = new Map(), put = (list, map) => { for (const p of list) maps.set(p, map); return list; };
    const named = [...put(more, here), ...put(searchPool(campus.places, campus.rooms, asked), null), ...put(here ? app.places : town, TOWN)];
    const mapOf = p => maps.has(p) ? maps.get(p) : p.map, fits = p => only === undefined || mapOf(p) === only;
    const say = hits => hits.map(({ place }) => ({ place, map: mapOf(place) }));
    const { hits, near } = findAny(index, named.filter(fits), asked, { here, limit, mapOf, fits });
    if (near) return { results: say(hits), note: `Number ${near.number} is not on the map. The nearest on ${near.street}:` };
    const same = h => h.place.name.toLowerCase() === asked.toLowerCase(); // the very name that was typed comes first: "College Hall" is not Susan A. Cole Hall
    if (hits.length) return { results: say([...hits.filter(same), ...hits.filter(h => !same(h))]), note: '' };
    const close = nearPlaces([...named, ...(index?.shops ?? []), ...streetPlaces(index)].filter(fits), asked, 3);
    const where = only === undefined && index ? 'Not on the map of the campus or of Bloomfield' : `Not on the map of ${here ? 'Bloomfield' : 'the campus'}`;
    return { results: say(close), note: `${where}: “${asked}”.${close.length ? ' Close to it:' : ''}`, one: close.length === 1 };
  }
  /** The buildings of both places by name, for a search with nothing typed yet; those that begin with a number last. */
  const all = () => [[campus.places, null], [app.away ? app.places : town, TOWN]].flatMap(([list, map]) => list.filter(p => p.kind === 'building').map(place => ({ place, map })))
    .sort((a, b) => /^\d/.test(a.place.name) - /^\d/.test(b.place.name) || a.place.name.localeCompare(b.place.name));
  return { load, find, all, get ready() { return !!index; } };
}
