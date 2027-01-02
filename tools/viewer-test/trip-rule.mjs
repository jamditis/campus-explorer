// What is right in the log of a trip between the towns (`app.tripLog`), as numbers; trip.mjs reads the log from the page. Pure: no browser.
const ORDER = ['leaves', 'rides', 'brakes', 'stands', 'opens'];
export const LIMITS = { aside: 1.5, height: 2.2, near: 1.2, far: 8, along: 0.1 }; // metres, and the cosine between the look and the track

/** The point of the tracks nearest to (x, z): { d, dir, off }, with the distance, the track's direction and the way from the track to (x, z), each one metre long. */
export function nearestTrack(routes, x, z) {
  let best = null;
  for (const { points: p } of Object.values(routes)) for (let i = 0; i + 5 < p.length; i += 3) {
    const dx = p[i + 3] - p[i], dz = p[i + 5] - p[i + 2], l = Math.hypot(dx, dz); if (!l) continue;
    const t = Math.min(1, Math.max(0, ((x - p[i]) * dx + (z - p[i + 2]) * dz) / (l * l))), ox = x - p[i] - t * dx, oz = z - p[i + 2] - t * dz, d = Math.hypot(ox, oz);
    if (!best || d < best.d) best = { d, dir: [dx / l, dz / l], off: d ? [ox / d, oz / d] : [0, 0] };
  }
  return best;
}

/** The faults of one trip to `to`, as sentences. `log`: its rows; `places`: { town: [x, y, z] }, where the doors of a train open there; `hops`: the visitor chose a place in the town. */
export function tripFaults({ log, to, places, routes, hops = false }) {
  const faults = [], phases = log.map(r => r.phase).filter((p, i, all) => p && p !== all[i - 1]), want = hops ? [...ORDER, 'hops'] : ORDER;
  if (phases.join() !== want.join()) faults.push(`the trip went ${phases.join(', ') || 'through no phase'}, not ${want.join(', ')}`);
  const opens = log.filter(r => r.phase === 'opens'); if (opens.some(r => !r.doors)) faults.push('the doors open and the log has no place of them');
  if (opens.some(r => r.place !== to)) faults.push(`the doors open in ${opens.map(r => r.place).join(', ')}, not in ${to}`);
  for (const { phase, place, eye: [x, y, z], look } of log.filter(r => r.doors)) {
    const at = `${phase} in ${place}, doors at ${x.toFixed(1)} ${y.toFixed(1)} ${z.toFixed(1)}`, door = places[place];
    if (!door) { faults.push(`${at}: no platform is known there`); continue; }
    const aside = Math.hypot(x - door[0], z - door[2]), up = Math.abs(y - door[1]), track = nearestTrack(routes, x, z);
    if (!(aside <= LIMITS.aside)) faults.push(`${at}: ${aside.toFixed(1)} m beside the platform's place`);
    if (!(up <= LIMITS.height)) faults.push(`${at}: ${up.toFixed(1)} m over or under the platform's place`);
    if (!track || !(track.d >= LIMITS.near && track.d <= LIMITS.far)) { faults.push(`${at}: ${track ? `${track.d.toFixed(1)} m from a track` : 'no track'}`); continue; }
    const l = Math.hypot(...look), dot = ([a, b]) => (look[0] * a + look[1] * b) / l;
    if (!(Math.abs(dot(track.dir)) < LIMITS.along)) faults.push(`${at}: the look is not square to the track (${dot(track.dir).toFixed(2)})`);
    if (!(dot(track.off) > 0)) faults.push(`${at}: the look goes to the track, not away from it`);
  }
  return faults;
}
