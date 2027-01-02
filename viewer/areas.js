// The parts of the page that come after the campus, one row each: which file holds a part, and how it starts. A new part gets its row here and
// nothing in app.js. Each one loads and starts by itself: a file that fails is asked for again (fetching.js `bring`), and a part that cannot start leaves the others.
import { bring, fetchJson } from './fetching.js';

const trainsLate = app => { if (!app.trains) app.trainsLost = true; }; // nothing waits for them; they can still come

/**
 * `name`: where the part is found on the app. `code(fails)`: its file, by another address after a failure. `start(module, app, params)`: makes it.
 * `after`: the part that has to be there first. `late(app)`: it did not come, or not yet. `there(app)`: it has come.
 */
export const AREAS = [
  // places that answer a walker
  { name: 'finds', code: n => (n ? import(`${import.meta.resolve('./finds.js')}?${n}`) : import('./finds.js')), start: (m, app) => m.createFinds(app) },
  // what answers a curious visitor, one in each place; its code comes near the spot
  { name: 'surprises', after: 'finds', code: n => (n ? import(`${import.meta.resolve('./surprises.js')}?${n}`) : import('./surprises.js')), start: (m, app) => m.createSurprises(app) },
  // the small rooms of both campuses and what lies in them; a trip asks for them sooner (app.bringSmallRooms)
  { name: 'smallRooms', code: async n => [await (n ? import(`${import.meta.resolve('./smallrooms.js')}?${n}`) : import('./smallrooms.js')), await fetchJson('./viewer/smallrooms.json')], start: ([m, list], app) => m.createSmallRooms(app, list) },
  // cards that lie about in both campuses and those that were picked up, and the warm patch on the small map near one
  { name: 'cards', code: n => (n ? import(`${import.meta.resolve('./cards.js')}?${n}`) : import('./cards.js')), start: (m, app) => m.createCards(app) },
  { name: 'cardPatch', after: 'cards', code: n => (n ? import(`${import.meta.resolve('./card-patch.js')}?${n}`) : import('./card-patch.js')), start: (m, app) => m.createCardPatch(app) },
  // the campus's parked cars, signal masts and bicycle racks, drawn with a town's street kit (props.js)
  { name: 'street', code: () => fetchJson('./viewer/campus-props.json'), start: (list, app) => app.props.campus(list) },
  // NJ Transit trains by the real timetable; Bloomfield can be on the screen before them
  { name: 'trains', code: n => (n ? import(`${import.meta.resolve('./trains.js')}?${n}`) : import('./trains.js')), start: (m, app, params) => m.createTrains(app, params, () => trainsLate(app)), late: trainsLate, there: app => { app.trainsLost = false; app.emit('trains:there'); } },
  // the hidden ride: boarding needs a train standing at the campus station
  { name: 'ride', after: 'trains', code: n => (n ? import(`${import.meta.resolve('./ride.js')}?${n}`) : import('./ride.js')), start: (m, app) => m.createRide(app) },
];

/** `begin(name)`: that part now, once, and the one it comes after; resolves to whether it is there. `all()`: each part, in the order of the list, when `app.hold` lets it. */
export function createAreas(app, params, list = AREAS) {
  const begun = new Map();
  async function come({ name, after, code, start, late = () => {}, there = () => {} }) {
    try {
      if (after && !await begin(after)) return false;
      const made = await start(await bring(code, { failed: () => late(app) }), app, params);
      app[name] = made; there(app); app.invalidate(); return true;
    } catch (e) { late(app); console.warn(`${name} did not start`, e); return false; }
  }
  function begin(name) { if (!begun.has(name)) begun.set(name, come(list.find(a => a.name === name))); return begun.get(name); }
  return { begin, all() { for (const { name } of list) app.hold.run(() => begin(name)); } };
}
