// Pure. The hidden train ride: when a walker can board, how near a standing train is, and the ride's camera
// along a track. No three, no DOM.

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
/** Seconds the ride animation lasts when the visitor does not skip. */
export const RIDE_S = 9;

/**
 * The train standing at one of the stops whose cars hold a walker at (x, z), or null.
 * `carsOf(train)` returns [{ x, z }, ...] for that train's cars.
 */
export function boardingTrain(trains, x, z, carsOf, reach = BOARD_M) {
  let best = null, bestD = reach;
  for (const t of trains || []) {
    if (!STOPS[t.at]) continue;
    for (const c of carsOf(t)) {
      const d = Math.hypot(x - c.x, z - c.z);
      if (d < bestD) { bestD = d; best = t; }
    }
  }
  return best;
}

/** Where a train stands at the stops, on every track there: [{ at, cars: [{ x, z }, ...] }], for a platform with no train at it. */
export const berths = (routes, carsOf) => Object.values(routes).flatMap(({ name, stops }) => Object.keys(STOPS).map(at => ({ at, cars: carsOf({ route: name, s: stops[at].at }) })));

/** Whether a walker at (x, z) is close enough to board the return train at `spot`. */
export function nearReturn(x, z, spot, reach = BOARD_M) {
  return !!spot && Math.hypot(x - spot.x, z - spot.z) <= reach;
}

/**
 * A camera pose `u` of the way (0 to 1) along a ride. `at(s)` gives { x, y, z, yaw } on the track.
 * The camera sits beside the train, a little above the rails, looking along the direction of travel.
 */
export function ridePose(u, s0, s1, at) {
  const t = Math.min(1, Math.max(0, u)), s = s0 + (s1 - s0) * t;
  const p = at(s), ahead = at(s + Math.sign(s1 - s0 || 1) * 18);
  const side = 4.2, up = 3.4;
  const yaw = p.yaw ?? Math.atan2(ahead.x - p.x, ahead.z - p.z);
  return {
    x: p.x + Math.cos(yaw) * side,
    y: p.y + up,
    z: p.z - Math.sin(yaw) * side,
    tx: ahead.x, ty: ahead.y + 2.2, tz: ahead.z,
  };
}

/** Ease 0 to 1 with a slow start and end. */
export const easeRide = t => {
  const u = Math.min(1, Math.max(0, t));
  return u * u * (3 - 2 * u);
};
