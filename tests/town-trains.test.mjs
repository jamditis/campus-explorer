import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { planTown, TOWN_STATIONS } from '../viewer/town-trains.js';
import { berths, boardingTrain, watchedTrain } from '../viewer/ride-math.js';
import { parseTracks, pointAt, trainsOn, consist, carPose, DWELL } from '../viewer/trains-math.js';
import { nextTrain, timetableOf } from '../viewer/service.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url)));
const service = json('bloomfield-trains'), tracks = parseTracks(json('bloomfield')), day = service.timetables[0], plan = planTown(day, tracks);

test('every train of the day runs, and leaves each station at its minute or just after it', () => {
  assert.equal(plan.length, day.east.length + day.west.length);
  for (const r of plan) {
    const i = day.trains[r.dir].findIndex(t => t[0] === r.train), due = { bloomfield: day[r.dir][i], glenridge: day.trains[r.dir][i][1] };
    assert.equal(r.stops.length, 2);
    for (const s of r.stops) { assert.ok(s.to >= due[s.name] * 60 && s.to < due[s.name] * 60 + 90, `${r.train} ${s.name} ${s.to - due[s.name] * 60}`); assert.ok(s.to - s.from >= DWELL); }
  }
});

test('a train comes from the edge, stands with open doors on its right, and goes over the other edge', () => {
  const r = plan.find(p => p.dir === 'west'), at = t => trainsOn([r], t)[0];
  assert.equal(at(r.t0 - 1), undefined); assert.ok(at(r.t0 + 0.1).fade < 0.1); assert.ok(at(r.t0 + 0.1).speed > 10);
  const [first, second] = r.stops, stands = at(first.from + 20);
  assert.equal(stands.at, 'bloomfield'); assert.deepEqual(stands.doors, { side: 'right', open: 1 });
  assert.equal(at(second.from + 20).at, 'glenridge'); assert.ok(at(r.t1 - 0.1).fade < 0.1);
});

test('a train never jumps between two seconds', () => {
  for (const r of plan) for (let t = r.t0; t < r.t1 - 1; t++) assert.ok(Math.abs(trainsOn([r], t + 1)[0].s - trainsOn([r], t)[0].s) < 25);
});

test('no two trains are on the same track within a train of each other, also when some are late', () => {
  const late = [10, 20, 45].map(min => planTown(day, tracks, Object.fromEntries(plan.filter((_, i) => i % 3 === 0).map(r => [r.train, { late: min * 60 }]))));
  for (const runs of [plan, planTown(day, tracks, { 208: { late: 600 } }), ...late]) for (let t = 4 * 3600; t < 26 * 3600; t += 10) {
    const on = trainsOn(runs, t);
    for (const a of on) for (const b of on) if (a !== b && a.route === b.route) assert.ok(Math.abs(a.s - b.s) > 220, `${a.train} ${b.train} ${t}`);
  }
});

test('a late train is late, and a cancelled one does not run', () => {
  const r = plan.find(p => p.dir === 'west'), [late] = planTown(day, tracks, { [r.train]: { late: 300 } }).filter(p => p.train === r.train);
  assert.equal(late.stops[0].to, r.stops[0].to + 300);
  assert.ok(!planTown(day, tracks, { [r.train]: { cancelled: true } }).some(p => p.train === r.train));
});

test('weekends have trains here, unlike at the campus', () => assert.ok(timetableOf(service, '2027-01-09').west.length > 5));

test('the next train at each station', () => {
  const at = { date: '2027-01-12', minute: 600, day: 2 };
  const b = nextTrain(service, at), g = nextTrain(service, at, null, 'glenridge');
  assert.equal(b.train, 1074); assert.equal(b.clock, 602); assert.equal(g.clock > 600, true); assert.notEqual(g.train, 1074); // 9:59: gone
});

test('the visitor who comes by train stands at Bloomfield station, beside the trains of both directions', () => {
  const { x, z } = json('bloomfield').platform, cars = b => consist().cars.map(car => carPose(tracks.routes[b.route], b.s, car, {}));
  const all = berths(tracks.routes, cars); assert.equal(all.length, 4);
  for (const b of all.filter(b => b.at === 'bloomfield')) assert.equal(boardingTrain([b], x, z, b => b.cars), b);
  assert.equal(boardingTrain(all.filter(b => b.at === 'glenridge'), x, z, b => b.cars), null);
});

test('Watch looks at the stations of the line, and a train that stands there is the one it offers', () => {
  const routes = Object.values(tracks.routes);
  assert.deepEqual(new Set(Object.keys(TOWN_STATIONS)), new Set(routes.flatMap(r => Object.keys(r.stops))));
  for (const [at, { position, target }] of Object.entries(TOWN_STATIONS)) {
    for (const r of routes) { const [x, , z] = pointAt(r, r.stops[at].at, []); assert.ok(Math.hypot(x - target[0], z - target[2]) < 5, `${at} ${r.name}`); }
    const xz = ([x, , z]) => ({ x, z }), train = { at }; assert.equal(watchedTrain([train], xz(target), xz(position), TOWN_STATIONS), train);
  }
});
