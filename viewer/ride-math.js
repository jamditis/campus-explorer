// Pure. The hidden train ride: its stops, and when a visitor can board. No three, no DOM.

/** Metres from a standing car at which the boarding prompt shows. */
export const BOARD_M = 14;
/**
 * The stops the ride goes from and home to, by their names in trains-math.js, and where each sets the visitor down: a
 * spot on the platform beside every train that stops, looking along it. At the campus station between the two tracks,
 * north of the stairs, toward the station's bridge; at Montclair Heights on the side of the trains from New York, past a lamp post,
 * toward the campus. `y` is the platform's floor in the model (tests/ride-view.test.mjs reads it from the tiles).
 */
export const STOPS = {
  msu: { name: 'Montclair State University', x: -23.7, y: 108.63, z: -1106.2, face: { x: -32.4, z: -1057 } },
  heights: { name: 'Montclair Heights', x: -443.8, y: 115.13, z: 293, face: { x: -440, z: 260 } },
};
/**
 * Which way a visitor at (x, z) looks who steps out of a train there: [dx, dz], one metre long, square to the nearest track of
 * `routes` (trains-math.js parseTracks) and away from it. Null where no track is within `reach` metres.
 */
export function outOfTrain(routes, x, z, reach = 8) {
  let best = null, least = reach;
  for (const { points: p } of Object.values(routes)) for (let i = 0; i + 5 < p.length; i += 3) {
    const dx = p[i + 3] - p[i], dz = p[i + 5] - p[i + 2], l = Math.hypot(dx, dz); if (!l) continue;
    const t = Math.min(1, Math.max(0, ((x - p[i]) * dx + (z - p[i + 2]) * dz) / (l * l))), d = Math.hypot(x - p[i] - t * dx, z - p[i + 2] - t * dz);
    if (d < least) { const side = Math.sign((x - p[i]) * -dz + (z - p[i + 2]) * dx) || 1; least = d; best = [side * -dz / l, side * dx / l]; }
  }
  return best;
}
/**
 * The train standing at a stop whose cars hold a walker at (x, z), or null.
 * `carsOf(train)` returns [{ x, z }, ...] for that train's cars.
 */
export function boardingTrain(trains, x, z, carsOf, reach = BOARD_M) {
  let best = null, bestD = reach;
  for (const t of trains || []) {
    const d = t.at ? carDistance(carsOf(t), x, z) : Infinity;
    if (d < bestD) { bestD = d; best = t; }
  }
  return best;
}

/** The one of `stations` (trains.js STATIONS) that the wide view looks at (its middle within 60 m, its eye within 260 m): its key, or null. */
export function watchedStop(target, eye, stations) {
  const seen = ([x, , z]) => Math.hypot(target.x - x, target.z - z) < 60 && Math.hypot(eye.x - x, eye.z - z) < 260;
  return Object.keys(stations).find(k => seen(stations[k].target)) ?? null;
}
/** The train that stands at the station which the wide view looks at, or null. */
export function watchedTrain(trains, target, eye, stations) {
  const stop = watchedStop(target, eye, stations); return (stop && trains?.find(t => t.at === stop)) || null;
}

/** Where a train stands at the stops, on every track there: [{ at, cars: [{ x, z }, ...] }], for a platform with no train at it. */
export const berths = (routes, carsOf) => Object.values(routes).flatMap(({ name, stops }) => Object.entries(stops).map(([at, stop]) => ({ at, cars: carsOf({ route: name, s: stop.at }) })));

/** Metres from (x, z) to the nearest of `cars`. */
const carDistance = (cars, x, z) => Math.min(...cars.map(c => Math.hypot(x - c.x, z - c.z)));
