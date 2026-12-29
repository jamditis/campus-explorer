// Pure. The hidden train ride: its stops, and when a visitor can board. No three, no DOM.

/** Metres from a standing car at which the boarding prompt shows. */
export const BOARD_M = 14;
/**
 * The stops the ride goes from and home to, by their names in trains-math.js, and where each sets the visitor down: a
 * spot on the platform beside every train that stops, looking along it. At the campus station between the two tracks,
 * north of the stairs, toward the station's bridge; at Montclair Heights on the side of the trains from New York,
 * toward the campus. `y` is the platform's floor in the model (tests/ride-view.test.mjs reads it from the tiles).
 */
export const STOPS = {
  msu: { name: 'Montclair State University', x: -23.7, y: 108.63, z: -1106.2, face: { x: -32.4, z: -1057 } },
  heights: { name: 'Montclair Heights', x: -444.4, y: 115.1, z: 298.2, face: { x: -440, z: 260 } },
};
/**
 * The train standing at one of the stops whose cars hold a walker at (x, z), or null.
 * `carsOf(train)` returns [{ x, z }, ...] for that train's cars.
 */
export function boardingTrain(trains, x, z, carsOf, reach = BOARD_M) {
  let best = null, bestD = reach;
  for (const t of trains || []) {
    const d = STOPS[t.at] ? carDistance(carsOf(t), x, z) : Infinity;
    if (d < bestD) { bestD = d; best = t; }
  }
  return best;
}

/** The train that stands at the stop which the wide view looks at (its middle within 60 m, its eye within 260 m), or null. */
export function watchedTrain(trains, target, eye) {
  const seen = p => Math.hypot(target.x - p.x, target.z - p.z) < 60 && Math.hypot(eye.x - p.x, eye.z - p.z) < 260;
  return (trains || []).find(t => STOPS[t.at] && seen(STOPS[t.at])) ?? null;
}

/** Where a train stands at the stops, on every track there: [{ at, cars: [{ x, z }, ...] }], for a platform with no train at it. */
export const berths = (routes, carsOf) => Object.values(routes).flatMap(({ name, stops }) => Object.keys(STOPS).map(at => ({ at, cars: carsOf({ route: name, s: stops[at].at }) })));

/** Metres from (x, z) to the nearest of `cars`. */
export const carDistance = (cars, x, z) => Math.min(...cars.map(c => Math.hypot(x - c.x, z - c.z)));

const PULL = 0.5, TOP = 14; // m/s² and m/s of the train that leaves Newark
/** The way and the speed of a train `t` seconds after it leaves: { s, v }. */
export function pulled(t) {
  const up = TOP / PULL, k = Math.max(0, t);
  return k < up ? { s: PULL * k * k / 2, v: PULL * k } : { s: TOP * (k - up / 2), v: TOP };
}
const RUN = { train: '1', stops: [] }; // one for all: trains.js remembers by its run what it last drew of a train
/** The train at Newark Broad Street whose middle stands `stand` metres along its track (the form of trains-math.js trainsOn): standing with its doors open, or `second` seconds after it left. */
export function newarkTrain(stand, second = null) {
  const { s, v } = pulled(second ?? 0), train = 'newark';
  return { run: RUN, train, dir: 'west', route: 'newark', s: stand + s, speed: v, at: second === null ? 'newark' : null, doors: second === null ? { side: 'left', open: 1 } : null, fade: 1 };
}
