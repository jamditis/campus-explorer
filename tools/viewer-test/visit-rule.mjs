// What is right on a visit, from what the page shows: no inside of a car and no train doors, a person's height over the ground at the start, and the end
// of a trip between the towns. visit.mjs reads the samples. Pure: no browser.
export const LIMITS = { eye: [1.2, 2.2], feet: 0.5, place: 60 }; // metres

const m = n => (n === null ? 'over no ground' : `${n.toFixed(1)} m over the ground`), at = ([x, , z]) => `${x.toFixed(0)} ${z.toFixed(0)}`;
/**
 * The inside of a car, or its doors, on the screen. The train that a worker draws (`car`: its canvas is up) shows them whenever the view of the place is seen
 * with it, and can show them over a covered view too when its script has them (`inside`).
 */
export function carFaults(samples, inside) {
  const seen = samples.find(s => s.car && s.seen), covered = inside && samples.find(s => s.car && !s.seen);
  return [...seen ? [`train doors are on the view in ${seen.place}, ${seen.mode === 'walk' ? 'on foot' : seen.mode}, at ${at(seen.eye)}`] : [], ...covered ? [`a train with the inside of a car runs over the covered view in ${covered.place}`] : []];
}
/** Somebody on foot stands on the ground, outdoors and not in a wall. `end`: { place, mode, feet, free, stop, travelling, x, z }; `free`: whether a person has room there. */
export const footFaults = end => (end.mode !== 'walk' ? [`the visitor is not on foot (${end.mode})`]
  : [...end.feet === null || Math.abs(end.feet) >= LIMITS.feet ? [`the visitor's feet are ${m(end.feet)}`] : [], ...end.free ? [] : ['the visitor stands in a wall or under a roof']]);
const atGoal = (end, goal) => { const d = Math.hypot(end.x - goal.x, end.z - goal.z); return d < LIMITS.place ? [] : [`it ends ${d.toFixed(0)} m from the place that was asked for`]; };
const atTown = (end, to) => (end.place === to && !end.travelling ? [] : [`it ends in ${end.place}${end.travelling ? ', still on the way' : ''}, not in ${to}`]);

/** The faults of a first visit to the town `to`, or to the place `goal` in it. The first view that is seen is that of a person who stands. */
export function arrivalFaults({ samples, inside = false, end, to, goal = null }) {
  const first = samples.find(s => s.seen), high = first && !(first.up !== null && first.up >= LIMITS.eye[0] && first.up <= LIMITS.eye[1]);
  return [...carFaults(samples, inside), ...high ? [`the first view has the eye ${m(first.up)}`] : [], ...atTown(end, to), ...footFaults(end), ...goal ? atGoal(end, goal) : []];
}
/**
 * The faults of one trip, as sentences. `samples`: what the page showed, in order, each { place, mode, film, car, seen, eye, up, train } (visit.mjs `watch`);
 * `to`: the town; `goal`: { x, z } of a place that was asked for, null for the town itself: then a scene shows its train, and the trip ends on foot on a platform.
 */
export function tripFaults({ samples, inside = false, end, to, goal = null }) {
  const faults = [...carFaults(samples, inside), ...atTown(end, to)];
  if (goal) return [...faults, ...atGoal(end, goal), ...end.mode === 'walk' ? footFaults(end) : []];
  if (!samples.some(s => s.film && s.seen && !s.car && s.mode !== 'walk' && s.train)) faults.push('no scene of the trip shows its train');
  return [...faults, ...footFaults({ ...end, free: true }), ...end.stop ? [] : [`the trip does not end on a platform (${end.x.toFixed(0)} ${end.z.toFixed(0)})`]]; // a platform can have a roof
}
