// What is right on a visit, from what the page shows: where somebody stands when a train's doors open, what a trip between the towns shows and where it
// ends. visit.mjs reads the samples. Pure: no browser.
export const LIMITS = { eye: [1.2, 2.2], track: [1.2, 8], along: 0.1, feet: 0.5, place: 60 }; // metres; `along`: the cosine between the look and the track

/** The point of the tracks nearest to (x, z): { d, dir, off }, with the distance, the track's direction and the way from the track to (x, z), each one metre long. */
export function nearestTrack(routes, x, z) {
  let best = null;
  for (const { points: p } of routes) for (let i = 0; i + 5 < p.length; i += 3) {
    const dx = p[i + 3] - p[i], dz = p[i + 5] - p[i + 2], l = Math.hypot(dx, dz); if (!l) continue;
    const t = Math.min(1, Math.max(0, ((x - p[i]) * dx + (z - p[i + 2]) * dz) / (l * l))), ox = x - p[i] - t * dx, oz = z - p[i + 2] - t * dz, d = Math.hypot(ox, oz);
    if (!best || d < best.d) best = { d, dir: [dx / l, dz / l], off: d ? [ox / d, oz / d] : [0, 0] };
  }
  return best;
}

const within = (n, [least, most]) => n !== null && n >= least && n <= most, m = n => (n === null ? 'over no ground' : `${n.toFixed(1)} m over the ground`);
/**
 * Doors of a train that lie over the view: who looks out of them stands on a platform, at the height of a person, and looks square away from the track, as
 * the car lies along it. `s`: a sample; `routes`: the tracks of its town.
 */
export function doorFaults(s, routes) {
  const [x, y, z] = s.eye, at = `the train's doors are on the view in ${s.place} (${[x, y, z].map(n => n.toFixed(0)).join(' ')})`, faults = [], track = nearestTrack(routes, x, z);
  if (!s.stop) faults.push(`${at}: no platform is there`);
  if (!within(s.up, LIMITS.eye)) faults.push(`${at}: the eye is ${m(s.up)}`);
  if (!track || !within(track.d, LIMITS.track)) { faults.push(`${at}: ${track ? `the nearest track is ${track.d.toFixed(0)} m away` : 'there is no track'}`); return faults; }
  const l = Math.hypot(...s.look), dot = ([a, b]) => (s.look[0] * a + s.look[1] * b) / l;
  if (!(Math.abs(dot(track.dir)) < LIMITS.along)) faults.push(`${at}: the look is not square to the track`);
  else if (!(dot(track.off) > 0)) faults.push(`${at}: the look goes to the track, not out of the train`);
  return faults;
}
/** The faults of all doors in `samples`; `routes`: { town: its tracks }. A train over a covered view has no doors on a place. */
export const allDoors = (samples, routes) => [...new Set(samples.filter(s => s.doors && s.seen).flatMap(s => doorFaults(s, routes[s.place] ?? [])))];

/** Somebody on foot stands on the ground. `end`: { place, mode, feet, stop, travelling, x, z }. */
export const footFaults = end => (end.mode !== 'walk' ? [`the visitor is not on foot (${end.mode})`] : end.feet === null || Math.abs(end.feet) >= LIMITS.feet ? [`the visitor's feet are ${m(end.feet)}`] : []);

/**
 * The faults of one trip, as sentences. `samples`: what the page showed, in order, each { place, mode, film, doors, seen, eye, look, up, stop, train }
 * (visit.mjs `watch`); `to`: the town; `goal`: { x, z } of a place that was asked for, null for the town itself, whose trip ends on foot on a platform.
 * A trip to a town shows a scene with its train; one to a place goes there at once.
 */
export function tripFaults({ samples, routes, end, to, goal = null }) {
  const faults = allDoors(samples, routes);
  if (end.place !== to || end.travelling) faults.push(`the trip ends in ${end.place}${end.travelling ? ', still on the way' : ''}, not in ${to}`);
  if (goal) {
    const d = Math.hypot(end.x - goal.x, end.z - goal.z); if (!(d < LIMITS.place)) faults.push(`the trip ends ${d.toFixed(0)} m from the place that was asked for`);
    if (end.mode === 'walk') faults.push(...footFaults(end));
  } else {
    if (!samples.some(s => s.film && s.seen && !s.doors && s.mode !== 'walk' && s.train)) faults.push('no scene of the trip shows its train');
    faults.push(...footFaults(end)); if (!end.stop) faults.push(`the trip does not end on a platform (${end.x.toFixed(0)} ${end.z.toFixed(0)})`);
  }
  return faults;
}
