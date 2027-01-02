// The trains on the Montclair-Boonton Line (viewer/trains.js): where each one is at a second of the day. Pure: no
// three, no DOM. The times are the day's timetable (service.js, NJ Transit), the tracks and their speed limits
// viewer/tracks.json (OpenStreetMap). The timetable gives whole minutes at three stations; what a train does
// between them and beyond is worked out here and UNVERIFIED: how hard it speeds up and brakes, how long it stands, that
// a train which ends here turns back as the next one that begins here or goes to Great Notch Yard, which side of the
// platform it uses, and how many coaches it has.
import { lateBy } from './service.js';

const ACCEL = 0.6, BRAKE = 0.7; // m/s², a loco-hauled suburban train's comfortable rates
export const DWELL = 45; // seconds a through train stands
const DOOR_WAIT = 1.5, DOOR_MOVE = 2.5, DOOR_SHUT = 4; // seconds: after the stop, to slide, shut before leaving
const TURN_MIN = 5 * 60, TURN_MAX = 35 * 60; // a train turns back when the next departure is this long after it arrives
const HAND_OVER = 90; // ...and becomes that departure this long before it leaves
const CLEAR = 150; // seconds a platform face stays free between two trains
const GAP = 60; // ...and at least, when trains are late
// a westbound train's way to either side of the platform is the same until its middle is here, metres along its route
export const FORK = 2780;
const YARD_STAND = 240, YARD_EARLY = 300; // seconds at the platform before going to the yard, and after coming from it
const YARD_END = 150; // the middle of a train stands this far from the end of the yard track
const FADE_M = 60, FADE_S = 6; // a train appears and goes over this length at the line's ends, this time in the yard
const NODE_M = 5; // step of the speed curve
const DOORS_OPEN = DOOR_WAIT + DOOR_MOVE;
const CATCH_UP = 0.5; // a train with new times goes at half or one and a half times its speed until it keeps them
const LEAD_MAX = 600; // seconds: with more than this to make up it is put where it is

/** viewer/tracks.json as routes { points, d (metres along at each point), length, limits, stops, away }. `away` is +1 when the route leads away from New York. */
export function parseTracks(json) {
  const routes = {};
  for (const [name, r] of Object.entries(json?.routes ?? {})) {
    const p = Float64Array.from(r.points), d = new Float64Array(p.length / 3);
    for (let i = 1; i < d.length; i++) d[i] = d[i - 1] + Math.hypot(p[i * 3] - p[i * 3 - 3], p[i * 3 + 2] - p[i * 3 - 1]);
    routes[name] = { name, points: p, d, length: d[d.length - 1], limits: r.limits, stops: r.stops, rails: r.rails, away: name.startsWith('in') ? -1 : 1 };
  }
  return { routes };
}

/**
 * The stretches of track the model has no rails for, each once however many routes share it: polylines [[x, y, z], ...]
 * with a point about every `step` metres, y the top of the rails.
 */
export function bareTrack({ routes }, step = 12) {
  const laid = [], out = [];
  for (const r of Object.values(routes)) for (const [from, to] of [[0, r.rails[0]], [r.rails[1], r.length]]) {
    const n = Math.round((to - from) / step), before = laid.length;
    let line = [];
    const end = () => { if (line.length > 1) out.push(line); line = []; };
    for (let i = 0; i <= n && n > 0; i++) {
      const p = pointAt(r, from + (to - from) * i / n, []);
      line.push(p);
      if (laid.slice(0, before).some(q => Math.hypot(q[0] - p[0], q[2] - p[2]) < step / 2 + 1 && beside(q, p, r, from + (to - from) * i / n) < 1.5)) end();
      else laid.push(p);
    }
    end();
  }
  return out;
}
/** How far `q` lies to the side of route `r` at `s`, whose point there is `p`. */
function beside(q, p, r, s) {
  const a = pointAt(r, s - 1, []), b = pointAt(r, s + 1, []), l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
  return Math.abs((q[0] - p[0]) * (b[2] - a[2]) - (q[2] - p[2]) * (b[0] - a[0])) / l;
}

/** The point `s` metres along a route, into `out` as [x, y, z]; before its start and past its end on along the end piece. */
export function pointAt(route, s, out = []) {
  const { d, points: p } = route;
  let lo = 0, hi = d.length - 2;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (d[m] <= s) lo = m; else hi = m - 1; }
  const t = (s - d[lo]) / (d[lo + 1] - d[lo]), i = lo * 3;
  for (let k = 0; k < 3; k++) out[k] = p[i + k] + t * (p[i + 3 + k] - p[i + k]);
  return out;
}

const limitAt = (limits, s) => { let v = limits[0][1]; for (const [from, l] of limits) if (from <= s) v = l; return v; };

/**
 * The fastest run from s0 to s1 metres along a route within its speed limits and ACCEL and BRAKE, coming in at speed
 * `from` and ending at speed `to` (m/s): { s, v, t } at every node and the time it takes.
 */
export function travel(limits, s0, s1, { from = 0, to = 0 } = {}) {
  const n = Math.max(1, Math.ceil((s1 - s0) / NODE_M)), h = (s1 - s0) / n, s = [], v = [], t = [0];
  for (let i = 0; i <= n; i++) {
    s.push(s0 + i * h);
    v.push(Math.min(limitAt(limits, Math.max(s0, s[i] - h / 2)), limitAt(limits, Math.min(s1, s[i] + h / 2))));
  }
  v[0] = Math.min(v[0], from); v[n] = Math.min(v[n], to);
  for (let i = 1; i <= n; i++) v[i] = Math.min(v[i], Math.sqrt(v[i - 1] ** 2 + 2 * ACCEL * h));
  for (let i = n - 1; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * BRAKE * h));
  for (let i = 1; i <= n; i++) t.push(t[i - 1] + 2 * h / (v[i - 1] + v[i]));
  return { s, v, t, time: t[n] };
}

/** Metres along the route `time` seconds into a run of `travel`. */
export function distanceAt(leg, time) {
  const { s, v, t } = leg;
  if (time <= 0) return s[0];
  if (time >= leg.time) return s[s.length - 1];
  let lo = 0, hi = t.length - 2;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (t[m] <= time) lo = m; else hi = m - 1; }
  const dt = t[lo + 1] - t[lo], k = time - t[lo];
  return s[lo] + v[lo] * k + (v[lo + 1] - v[lo]) / dt * k * k / 2;
}

/**
 * A service day's trains as runs in seconds after midnight, first to last. A run: { train, dir, route, through, turns,
 * t0, t1, legs: [{ t0, t1, leg }], stops: [{ name, s, side, from, to, opens, shuts }], yard: 'to' | 'from' | null }.
 * Westbound trains arrive at their listed minute and eastbound trains leave at theirs, each as late as `news` says:
 * { train: { late (seconds), cancelled } }, live from NJ Transit (service.js readLive). `time` is that second.
 * `had`, { plan, t, lead }: the plan until now, at which second, and what `carryOn` said then. What a train did by then
 * stays so in the new plan: where it came from, that it left, and its side of the platform.
 */
export function planDay(timetable, { routes }, news = {}, had = null) {
  const did = had ? doneBy(had) : new Map();
  const rows = dir => timetable.trains[dir].flatMap(([train, heights, falls, arrives], i) => {
    if (news[train]?.cancelled) return [];
    const late = lateBy(news[train], dir), at = m => m * 60 + late;
    return [{ train, time: at(timetable[dir][i]), heights: heights === null ? null : at(heights), through: falls !== null, arrives: arrives ? at(arrives) : null }];
  }).sort((a, b) => a.time - b.time);
  const west = rows('west'), east = rows('east'), busy = { Main: [], Yard: [] };
  const free = (face, from, to) => busy[face].every(([a, b]) => to + CLEAR <= a || b + CLEAR <= from);
  const take = (face, from, to) => { busy[face].push([from, to]); return face; };
  for (const r of west) if (r.through) { r.leaves = r.time + DWELL; r.face = take('Main', r.time, r.leaves); }
  for (const r of east) if (r.through) { r.comes = Math.min(r.arrives ?? r.time, r.time - DWELL); r.face = take('Main', r.comes, r.time); }
  // a train that begins here is the last one to end here long enough before it, so no train waits over another's arrival
  const back = new Set(), turn = (w, e) => {
    back.add(w).add(e); w.next = e;
    e.face = w.face = take(did.get(w.train)?.face ?? (!free('Yard', w.time, e.time) && free('Main', w.time, e.time) ? 'Main' : 'Yard'), w.time, e.time);
    w.turns = e.train; w.leaves = e.comes = e.time - HAND_OVER; e.from = w.train;
  };
  for (const e of east) {
    const w = west.find(r => did.get(r.train)?.turns === e.train || r.train === did.get(e.train)?.from);
    if (w && e.time - w.time >= TURN_MIN) turn(w, e);
  }
  for (const e of east) {
    if (e.through || back.has(e) || did.get(e.train)?.alone) continue;
    const w = west.findLast(r => !r.through && !back.has(r) && !did.get(r.train)?.alone && e.time - r.time >= TURN_MIN && e.time - r.time <= TURN_MAX && (free('Yard', r.time, e.time) || free('Main', r.time, e.time)));
    if (w) turn(w, e);
  }
  // the others come from Great Notch Yard or go there, by the yard's side of the platform
  for (const r of west) if (!r.leaves) { r.leaves = Math.max(r.time + YARD_STAND, did.get(r.train)?.leaves ?? 0); r.face = did.get(r.train)?.face ?? 'Yard'; r.yard = r.face === 'Yard' ? 'to' : undefined; }
  for (const r of east) if (r.comes === undefined) { r.comes = r.time - YARD_EARLY; r.face = did.get(r.train)?.face ?? 'Yard'; r.yard = r.face === 'Yard' ? 'from' : undefined; }
  share(west, east, did);
  return [...west.map(r => westRun(r, routes[`out${r.face}`])), ...east.map(r => eastRun(r, routes[`in${r.face}`]))].sort((a, b) => a.t0 - b.t0);
}

/**
 * One train at a time at each side of the platform, also when some are late. One that finds its side taken comes from
 * the yard later or leaves for it sooner, takes the other side (its run is then to or from the line's end, not the
 * yard), or waits until its side is free, a westbound one at Montclair Heights if it stops there.
 */
function share(west, east, did) {
  const stands = [...west.map(w => ({ w, e: w.next })), ...east.filter(e => !e.from).map(e => ({ e }))].map(({ w, e }) => {
    const it = w ?? e, done = did.get(it.train);
    return { w, e, it, rank: done?.here ? 0 : it.through ? 1 : 2, side: done?.face, get from() { return w ? w.time : e.comes; }, get to() { return e ? e.time : w.leaves; } };
  }).sort((a, b) => a.rank - b.rank || a.from - b.from);
  const set = [], taken = (s, face, from = s.from, to = s.to) => set.find(o => o.it.face === face && from < o.to + GAP && o.from < to + GAP);
  const untilFree = (s, face) => { let wait = 0; for (let o; (o = taken(s, face, s.from + wait, s.to + wait));) wait = o.to + GAP - s.from; return wait; };
  const put = (s, face) => { for (const r of [s.w, s.e]) if (r) { r.face = face; if (face === 'Main') r.yard = undefined; } };
  for (const s of stands) {
    const { w, e, it } = s, other = it.face === 'Yard' ? 'Main' : 'Yard';
    let by = s.rank && taken(s, it.face);
    if (by && e && !w && it.yard && by.to + GAP + DWELL <= e.time && !taken(s, 'Yard', by.to + GAP)) { e.comes = by.to + GAP; by = null; }
    if (by && w && !e && it.yard && !taken(s, 'Yard', s.from, s.from + DWELL)) { w.leaves = s.from + DWELL; by = null; }
    if (by) {
      const waits = [it.face, ...it.through || s.side ? [] : [other]].map(face => ({ face, wait: untilFree(s, face) })), { face, wait } = waits.reduce((a, b) => b.wait < a.wait ? b : a);
      put(s, face);
      if (w) { w.time += wait; w.leaves += wait; } else { e.comes += wait; e.time = Math.max(e.time, e.comes + DWELL); }
      if (w && e) { e.time = Math.max(e.time, w.time + HAND_OVER + DWELL); w.leaves = e.comes = e.time - HAND_OVER; }
    }
    set.push(s);
  }
}

/**
 * What the trains of a plan did by its second `t`: train to { from and turns (the train it was before it turned back,
 * and is after), alone (it came here or left with no turn), leaves (one that stands here: for the yard, not before this
 * second), here (it came to the platform), face (its side, once its track is the one to that side) }.
 */
function doneBy({ plan, t, lead }) {
  const out = new Map(), on = new Map(trainsOn(plan, t, lead).map(n => [n.train, n.s]));
  for (const r of plan) {
    const now = t + (lead?.get(r.train) ?? 0);
    if (now < r.t0) continue; // not on the line yet
    const { from, to } = r.stops.find(p => p.name === 'msu'), west = r.dir === 'west', here = now >= from, ends = west && !r.through && here;
    out.set(r.train, { from: r.from, turns: r.turns, alone: west ? !r.turns && now >= to : !r.from, leaves: !ends ? 0 : !r.turns ? to : t < to + HAND_OVER ? t + DWELL : 0,
      here, face: west && !here && on.get(r.train) < FORK ? undefined : r.route.endsWith('Main') ? 'Main' : 'Yard' });
  }
  return out;
}

const run = (r, dir, route) => ({ train: r.train, time: r.time, dir, route: route.name, length: route.length, through: r.through, turns: r.turns ?? null, from: r.from ?? null, yard: r.yard ?? null, legs: [], stops: [] });

/** From New York: the end of the line, Montclair Heights, the station, and on to Little Falls or the yard. */
function westRun(r, route) {
  const out = run(r, 'west', route), { limits, stops: { heights, msu } } = route;
  const go = (s0, s1, end, opts) => { const leg = travel(limits, s0, s1, opts); out.legs.unshift({ t0: end - leg.time, t1: end, leg }); return end - leg.time; };
  if (r.heights === null) out.t0 = go(0, msu.at, r.time, { from: Infinity });
  else {
    // stands at Montclair Heights from its listed minute until it is time to run to the station: the published
    // times of a train that ends here leave up to 10 minutes for the last 1.5 km
    const leaves = go(heights.at, msu.at, r.time), comes = Math.min(r.heights - DWELL / 2, leaves - DWELL);
    out.stops.push({ name: 'heights', s: heights.at, side: heights.side, from: comes, to: leaves, opens: true, shuts: true });
    out.t0 = go(0, heights.at, comes, { from: Infinity });
  }
  out.stops.push({ name: 'msu', s: msu.at, side: msu.side, from: r.time, to: r.leaves, opens: true, shuts: !r.turns });
  if (r.turns) { out.t1 = r.leaves; return out; }
  const leg = r.yard ? travel(limits, msu.at, route.length - YARD_END) : travel(limits, msu.at, route.length, { to: Infinity });
  out.legs.push({ t0: r.leaves, t1: r.leaves + leg.time, leg });
  out.t1 = r.leaves + leg.time + (r.yard ? FADE_S : 0);
  return out;
}

/** Toward New York: from Little Falls, the yard or a train that turned back, the station, Montclair Heights, the end of the line. */
function eastRun(r, route) {
  const out = run(r, 'east', route), { limits, stops: { heights, msu } } = route;
  if (r.from) out.t0 = r.comes;
  else {
    const leg = r.yard ? travel(limits, YARD_END, msu.at) : travel(limits, 0, msu.at, { from: Infinity });
    out.legs.push({ t0: r.comes - leg.time, t1: r.comes, leg });
    out.t0 = r.comes - leg.time - (r.yard ? FADE_S : 0);
  }
  out.stops.push({ name: 'msu', s: msu.at, side: msu.side, from: r.comes, to: r.time, opens: !r.from, shuts: true });
  const go = (s0, s1, start, opts) => { const leg = travel(limits, s0, s1, opts); out.legs.push({ t0: start, t1: start + leg.time, leg }); return start + leg.time; };
  if (r.heights === null) out.t1 = go(msu.at, route.length, r.time, { to: Infinity });
  else {
    const comes = go(msu.at, heights.at, r.time), leaves = Math.max(r.heights, comes + DWELL);
    out.stops.push({ name: 'heights', s: heights.at, side: heights.side, from: comes, to: leaves, opens: true, shuts: true });
    out.t1 = go(heights.at, route.length, leaves, { to: Infinity });
  }
  return out;
}

/**
 * The trains on the line at `t` seconds of the service day: { run, train, dir, route, s (the train's middle, metres
 * along its route), speed (m/s), at ('msu', 'heights' or null), doors ({ side, open 0 to 1 } or null), fade (0 to 1) }.
 * `lead` (train to seconds, from `carryOn`): how far a train is still ahead of its plan.
 */
export function trainsOn(plan, clock, lead = null) {
  const out = [];
  for (const r of plan) {
    const t = clock + (lead?.get(r.train) ?? 0);
    if (t < r.t0 || t >= r.t1 || (r.turns && clock + (lead?.get(r.turns) ?? 0) >= r.t1)) continue; // from t1 on it is the train that it turns into
    const stop = r.stops.find(p => t >= p.from && t < p.to);
    const l = stop ? null : r.legs.find(g => t >= g.t0 && t < g.t1);
    // in the yard: before the first leg or after the last one
    const s = stop ? stop.s : l ? distanceAt(l.leg, t - l.t0) : t < r.legs[0].t0 ? r.legs[0].leg.s[0] : r.legs.at(-1).leg.s.at(-1);
    const speed = l ? Math.max(0, (distanceAt(l.leg, t - l.t0 + 0.05) - distanceAt(l.leg, t - l.t0 - 0.05)) / 0.1) : 0;
    let fade = Math.min(1, s / FADE_M, (r.length - s) / FADE_M);
    if (r.yard === 'from') fade = Math.min(1, (t - r.t0) / FADE_S);
    if (r.yard === 'to') fade = Math.min(fade, (r.t1 - t) / FADE_S);
    out.push({ run: r, train: r.train, dir: r.dir, route: r.route, s, speed, at: stop?.name ?? null, doors: stop ? doorsAt(stop, t) : null, fade: Math.max(0, fade) });
  }
  return out;
}

/**
 * A train to show at `stop` when none of the timetable is there: { run, from }, the run of `plan` that is soonest gone again
 * of those that ride in, open their doors and go on, and the second `before` its arrival (`before` 0: it stands there).
 */
export function visitOf(plan, stop, before) {
  let best = null;
  for (const run of plan) {
    const p = run.yard || run.turns || run.from ? null : run.stops.find(p => p.name === stop && p.opens && p.shuts); if (!p) continue;
    const left = run.t1 - p.from; if (!best || left < best.left) best = { run, from: p.from - before, left };
  }
  return best && { run: best.run, from: best.from };
}

/** Whether a train of `plan` stands at `stop` at second `t`, and for 10 s more, or comes there within `soon` seconds. */
export const standsAt = (plan, stop, t, soon = 0) => plan.some(r => r.stops.some(p => p.name === stop && p.from <= t + soon && p.to > t + 10));

/**
 * News that a train is later or earlier than its plan said must not make it jump on the track: how far each train on
 * the line at `t` is then ahead of its new plan, as `lead` for trainsOn. `settle` takes it back to nothing.
 */
export function carryOn(before, after, t, lead = new Map()) {
  const out = new Map(), find = train => after.find(r => r.train === train);
  for (const n of trainsOn(before, t, lead)) {
    let next = find(n.train);
    // a train that turns back is one train with two numbers: the new plan says which one it has now, unless it has left
    if (next?.from && t < next.t0 && n.at === 'msu') next = find(next.from); else if (next?.turns && t >= next.t1) next = find(next.turns);
    if (!next) continue;
    const was = t + (lead.get(n.train) ?? 0), by = (n.at ? standsOn(n, next, was, t) : runsOn(n, next, was)) - t;
    if (by && Math.abs(by) < LEAD_MAX + 1) out.set(next.train, by);
  }
  return out;
}

/** The second of its new plan at which a train that runs is where it is: as much later as the plan is, or found on its new legs when these differ. */
function runsOn({ run, s }, next, was) {
  const at = was + next.time - run.time, same = trainsOn([next], at)[0];
  if (same && !same.at && Math.abs(same.s - s) < 0.01) return at;
  const l = next.legs.find(g => s >= g.leg.s[0] && s <= g.leg.s.at(-1)); if (!l) return at;
  let lo = 0, hi = l.t1 - l.t0;
  for (let i = 0; i < 30; i++) { const mid = (lo + hi) / 2; if (distanceAt(l.leg, mid) < s) lo = mid; else hi = mid; }
  return l.t0 + lo;
}

/** The second of its new plan, `t` if it can be, at which a train that stands goes on standing, with its doors as they are. */
function standsOn({ run, at }, next, was, t) {
  const here = p => p.name === at, p = run.stops.find(here), q = next.stops.find(here);
  const since = q.opens ? (p.opens ? Math.min(was - p.from, DOORS_OPEN) : DOORS_OPEN) : 0, left = q.shuts ? (p.shuts ? Math.min(p.to - was, DOOR_SHUT) : DOOR_SHUT) : 0;
  return Math.min(Math.max(t, q.from + since), q.to - left);
}

/**
 * `lead` at `clock`, `dt` seconds after it was last settled: a train ahead of its plan runs slower and waits where it
 * stops, one behind it runs faster, until it keeps its time.
 */
export function settle(plan, clock, lead, dt) {
  if (!lead.size) return lead;
  const stand = new Set(trainsOn(plan, clock - dt, lead).filter(n => n.at).map(n => n.train));
  for (const [train, by] of lead) {
    const left = Math.abs(by) - dt * (by > 0 && stand.has(train) ? 1 : CATCH_UP);
    if (left > 0) lead.set(train, Math.sign(by) * left); else lead.delete(train);
  }
  return lead;
}

/** The doors of a standing train: they slide open once it stands and shut before it leaves, on the platform's side. */
function doorsAt(stop, t) {
  const opening = stop.opens ? (t - stop.from - DOOR_WAIT) / DOOR_MOVE : 1, shutting = stop.shuts ? (stop.to - DOOR_SHUT + DOOR_MOVE - t) / DOOR_MOVE : 1;
  return { side: stop.side, open: Math.min(1, Math.max(0, Math.min(opening, shutting))) };
}

/** Which train stands at which stop, as one string; null while it moves. The same run stands at several stops, one after the other. */
export const stopKey = t => t.at ? `${t.train} ${t.route} ${t.at}` : null;

/** Seconds until a train is on the line: 0 while one is, Infinity when none comes in this service day. */
export function nextStart(plan, t) {
  for (const r of plan) { if (r.t0 > t) return r.t0 - t; if (r.t1 > t) return 0; }
  return Infinity;
}

// ---- the train ----
export const CARS = 6; // coaches, UNVERIFIED: NJ Transit runs different lengths
// lengths over the couplers and between the bogies, metres: a MultiLevel coach is 85 ft (Wikipedia) with its bogies
// 59 ft 6 in apart (UNVERIFIED); the ALP-45DP is 21.8 m with its bogies 13.25 m apart (Wikipedia)
const COACH = { length: 25.91, bogies: 18.14 }, LOCO = { length: 21.87, bogies: 13.25 };

/** The cars from the end away from New York: { kind: 'loco' | 'coach' | 'cab', at (middle, metres from the train's middle toward that end), length, bogies }. The locomotive stands at that end (UNVERIFIED), a cab car at the other. */
export function consist() {
  const cars = [{ kind: 'loco', ...LOCO }];
  for (let i = 0; i < CARS; i++) cars.push({ kind: i === CARS - 1 ? 'cab' : 'coach', ...COACH });
  const length = cars.reduce((n, c) => n + c.length, 0);
  let end = length / 2;
  for (const c of cars) { c.at = end - c.length / 2; end -= c.length; }
  return { cars, length };
}

const _a = [], _b = [];
/**
 * Where a car of a train stands whose middle is `s` metres along a route: the point between its two bogies on the
 * rails, and the turn (yaw from +z toward +x) and pitch of its end away from New York.
 */
export function carPose(route, s, car, out = {}) {
  pointAt(route, s + route.away * (car.at + car.bogies / 2), _a);
  pointAt(route, s + route.away * (car.at - car.bogies / 2), _b);
  const dx = _a[0] - _b[0], dy = _a[1] - _b[1], dz = _a[2] - _b[2];
  out.x = (_a[0] + _b[0]) / 2; out.y = (_a[1] + _b[1]) / 2; out.z = (_a[2] + _b[2]) / 2;
  out.yaw = Math.atan2(dx, dz); out.pitch = Math.atan2(dy, Math.hypot(dx, dz));
  return out;
}

// ---- the clock and the menu's line ----
/** `?trainclock=2026-12-22T17:07` (or with :45 seconds) as a Montclair clock, for tests and pictures; null when it is not a time. */
export function parseTrainClock(text) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(text ?? '');
  if (!m) return null;
  const [y, mo, d, h, mi, s = 0] = m.slice(1).map(v => Number(v ?? 0)), date = new Date(Date.UTC(y, mo - 1, d));
  if (date.getUTCMonth() !== mo - 1 || date.getUTCDate() !== d || h > 23 || mi > 59 || s > 59) return null;
  return { day: date.getUTCDay(), minute: h * 60 + mi, second: s, date: text.slice(0, 10) };
}
