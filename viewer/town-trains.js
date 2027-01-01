// The trains through Bloomfield (viewer/bloomfield.js): each day's plan, in the form trains-math.js trainsOn reads. Pure.
// The listed minutes are NJ Transit's (bloomfield-trains.json), a train leaves each station at its minute; how it runs
// between them, how long it stands and which track it uses (tools/town/bloomfield/rails.py) are worked out and UNVERIFIED.
import { DWELL, travel, trainsOn } from './trains-math.js';
import { lateBy } from './service.js';

const WAYS = { west: ['outBloomfield', ['bloomfield', 'glenridge']], east: ['inBloomfield', ['glenridge', 'bloomfield']] };

const APART = 230, HOLD = 15; // metres between the middles of two trains on one track, a train's length and a little; a train waits so many seconds at a time

/** The stations of Bloomfield's line, in the form of trains.js STATIONS. */
export const TOWN_STATIONS = {
  bloomfield: { name: 'Bloomfield', position: [-252, 58, 7355], target: [-216.6, 43, 7475] },
  glenridge: { name: 'Glen Ridge', position: [-528, 67, 6716], target: [-589.3, 53, 6629.5] },
};

/** The trains of a day: `timetable` of bloomfield-trains.json, `routes` as parseTracks makes them, `news` as planDay takes it. */
export function planTown(timetable, { routes }, news = {}) {
  const plan = [], runs = [];
  for (const [dir, [name, order]] of Object.entries(WAYS)) timetable.trains[dir].forEach(([train, glenridge], i) => {
    if (news[train]?.cancelled) return;
    const at = { bloomfield: timetable[dir][i], glenridge }, late = lateBy(news[train], dir);
    runs.push(hold => townRun(train, dir, routes[name], order.filter(k => at[k] !== null).map(k => [k, at[k] * 60 + late + hold])));
  });
  // a train behind a late one waits before the map's edge until the track is free
  for (const run of runs.sort((a, b) => a(0).t0 - b(0).t0)) {
    let hold = 0, r = run(0);
    while (plan.some(p => p.route === r.route && meet(p, r))) r = run(hold += HOLD);
    plan.push(r);
  }
  return plan.sort((a, b) => a.t0 - b.t0);
}

/** Whether two trains of one track come closer than APART. */
function meet(a, b) {
  for (let t = Math.max(a.t0, b.t0); t < Math.min(a.t1, b.t1); t += 3) { const [p, q] = trainsOn([a, b], t); if (p && q && Math.abs(p.s - q.s) < APART) return true; }
  return false;
}

/** One train: from the map's edge to the stations `calls` [[name, second it leaves]] and on to the other edge. */
function townRun(train, dir, route, calls) {
  const run = { train, time: calls[0][1], dir, route: route.name, length: route.length, through: false, turns: null, from: null, yard: null, stops: [], legs: [] };
  let s = 0, left = null; // where the train is, and when it left there
  for (const [name, due] of calls) {
    const { at, side } = route.stops[name], leg = travel(route.limits, s, at, left === null ? { from: Infinity } : {});
    const comes = left === null ? due - DWELL : left + leg.time, leaves = Math.max(due, comes + DWELL);
    run.legs.push({ t0: comes - leg.time, t1: comes, leg });
    run.stops.push({ name, s: at, side, from: comes, to: leaves, opens: true, shuts: true });
    s = at; left = leaves;
  }
  const leg = travel(route.limits, s, route.length, { to: Infinity });
  run.legs.push({ t0: left, t1: left + leg.time, leg });
  return Object.assign(run, { t0: run.legs[0].t0, t1: left + leg.time });
}
