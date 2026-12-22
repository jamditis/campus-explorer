// The trains' maths: where each train of NJ Transit's weekday timetable is at a second of the day (viewer/trains-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseTracks, pointAt, travel, distanceAt, planDay, trainsOn, serviceSeconds, consist, carPose, nextStart, parseTrainClock, trainRow, CARS, DWELL, bareTrack, stopKey } from '../viewer/trains-math.js';
import * as THREE from '../vendor/three.module.js';
import { buildTrainModel } from '../viewer/train-model.js';
import { montclairClock } from '../viewer/finds-math.js';

const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const tracks = parseTracks(read('tracks.json'));
const timetable = read('finds.json').finds.find(f => f.id === 'station').timetable;
const plan = planDay(timetable, tracks);
const at = (h, m, s = 0) => (h * 60 + m) * 60 + s;
const byNumber = n => plan.filter(r => r.train === n);
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} is not within ${tol} of ${b}`);

test('the timetable has one row of detail for each time the plaque shows', () => {
  for (const dir of ['east', 'west']) assert.equal(timetable.trains[dir].length, timetable[dir].length);
  const numbers = [...timetable.trains.east, ...timetable.trains.west].map(r => r[0]);
  assert.equal(new Set(numbers).size, numbers.length);
  timetable.trains.east.forEach(([, heights, falls], i) => {
    const t = timetable.east[i];
    assert.ok(heights === null || (heights > t && heights - t <= 5)); // on toward New York
    assert.ok(falls === null || (t - falls >= 5 && t - falls <= 8));
  });
  timetable.trains.west.forEach(([, heights, falls], i) => {
    const t = timetable.west[i];
    assert.ok(heights === null || (t > heights && t - heights <= 10));
    assert.ok(falls === null || (falls - t >= 5 && falls - t <= 8));
  });
});

test('pointAt: along the line, and straight on past its ends', () => {
  const { routes: { r } } = parseTracks({ routes: { r: { points: [0, 5, 0, 10, 6, 0, 10, 6, -10], limits: [[0, 10]], stops: {} } } });
  assert.equal(r.length, 20);
  assert.deepEqual(pointAt(r, 5, []), [5, 5.5, 0]);
  assert.deepEqual(pointAt(r, 15, []), [10, 6, -5]);
  assert.deepEqual(pointAt(r, -5, []), [-5, 4.5, 0]);
  assert.deepEqual(pointAt(r, 25, []), [10, 6, -15]);
});

test('travel: from rest to rest within the acceleration, braking and speed limits', () => {
  const leg = travel([[0, 20], [600, 10]], 0, 1000, { from: 0, to: 0 });
  assert.equal(distanceAt(leg, -5), 0); assert.equal(distanceAt(leg, leg.time + 5), 1000);
  let v0 = 0, s0 = 0, top = 0;
  for (let t = 1; t <= leg.time; t++) {
    const s = distanceAt(leg, t), v = s - s0;
    assert.ok(v >= -1e-9, 'never backwards');
    assert.ok(v - v0 <= 0.62 && v0 - v <= 0.72, `gentle at ${t} s: ${v0} to ${v}`);
    if (s0 > 600) assert.ok(v <= 10.05, 'the slower limit holds from its start on');
    top = Math.max(top, v); v0 = v; s0 = s;
  }
  near(top, 20, 0.1, 'reaches the limit');
});

test('travel: a train that comes in at speed does not start from a stand', () => {
  const leg = travel([[0, 20]], 0, 500, { from: 20, to: 0 });
  near(distanceAt(leg, 1), 20, 0.1);
});

test('every listed train runs once: westbound arrives and eastbound leaves at its listed minute', () => {
  timetable.trains.west.forEach(([n], i) => {
    const runs = byNumber(n); assert.equal(runs.length, 1, `train ${n}`);
    const stop = runs[0].stops.find(s => s.name === 'msu');
    near(stop.from, timetable.west[i] * 60, 0.01, `train ${n} arrives`);
  });
  timetable.trains.east.forEach(([n], i) => {
    const runs = byNumber(n); assert.equal(runs.length, 1, `train ${n}`);
    near(runs[0].stops.find(s => s.name === 'msu').to, timetable.east[i] * 60, 0.01, `train ${n} leaves`);
  });
});

test('trains stop at Montclair Heights only when the timetable lists it, near the listed minute', () => {
  for (const [dir, rows] of Object.entries({ east: timetable.trains.east, west: timetable.trains.west })) for (const [n, heights] of rows) {
    const stop = byNumber(n)[0].stops.find(s => s.name === 'heights');
    assert.equal(Boolean(stop), heights !== null, `${dir} ${n}`);
    // the listed minute falls in the stop, give or take a minute (the times are whole minutes)
    if (stop) assert.ok(stop.from - 60 <= heights * 60 && stop.to + 60 >= heights * 60, `${n}: ${stop.from / 60} to ${stop.to / 60}, listed ${heights}`);
    if (stop) assert.ok(stop.to - stop.from >= 20, `${n} stands long enough`);
  }
});

test('through trains use the main track; the others begin and end at the station', () => {
  for (const [n, , falls] of [...timetable.trains.east, ...timetable.trains.west]) {
    const run = byNumber(n)[0];
    assert.equal(run.through, falls !== null);
    if (run.through) assert.match(run.route, /Main$/);
  }
});

test('a train that ends here is somewhere: it turns back as a later one or goes to the yard', () => {
  for (const run of plan.filter(r => r.dir === 'west' && !r.through)) {
    if (run.turns) {
      const back = byNumber(run.turns)[0], a = run.stops.find(s => s.name === 'msu'), b = back.stops.find(s => s.name === 'msu');
      assert.equal(a.to, b.from, `${run.train} stands until it leaves as ${run.turns}`);
      assert.equal(run.route.slice(3), back.route.slice(2), 'from the same side of the platform');
    } else assert.equal(run.route, 'outYard');
  }
});

test('no two trains are ever in the same place, all day', () => {
  const pts = new Map(), a = [];
  for (let t = plan[0].t0; t < Math.max(...plan.map(r => r.t1)); t += 5) {
    const now = trainsOn(plan, t);
    if (now.length < 2) continue;
    pts.clear();
    for (const n of now) {
      const list = []; const half = consist().length / 2;
      for (let d = -half; d <= half; d += 12) list.push([...pointAt(tracks.routes[n.route], n.s + d, a)]);
      pts.set(n, list);
    }
    for (let i = 0; i < now.length; i++) for (let j = i + 1; j < now.length; j++) for (const p of pts.get(now[i])) for (const q of pts.get(now[j])) {
      const d = Math.hypot(p[0] - q[0], p[2] - q[2]);
      assert.ok(d > 3.2, `${now[i].train} (${now[i].route}) and ${now[j].train} (${now[j].route}) are ${d.toFixed(1)} m apart at ${Math.floor(t / 3600)}:${Math.floor(t / 60) % 60}:${t % 60}, x ${p[0].toFixed(0)} z ${p[2].toFixed(0)}`);
    }
  }
});

test('a train moves without jumps, doors open only at a stand and on the platform side', () => {
  for (const run of plan) {
    let last = null;
    for (let t = run.t0; t <= run.t1; t += 0.5) {
      const [n] = trainsOn([run], t); if (!n) continue;
      if (last) assert.ok(n.s - last.s >= -1e-6 && n.s - last.s <= 0.5 * 27, `${run.train} at ${t}`);
      if (n.doors) {
        assert.equal(n.speed, 0);
        assert.equal(n.doors.side, tracks.routes[n.route].stops[n.at].side);
        assert.ok(n.doors.open >= 0 && n.doors.open <= 1);
      }
      last = n;
    }
  }
  const run = byNumber(1003)[0]; // 4:18 PM, on to Little Falls
  const [n] = trainsOn([run], at(16, 18, 20));
  assert.equal(n.at, 'msu'); assert.deepEqual(n.doors, { side: 'left', open: 1 });
  assert.equal(trainsOn([run], at(16, 18) + DWELL + 20)[0].doors, null);
});

test('trains fade at the ends of the line, never near the campus', () => {
  for (const run of plan) for (let t = run.t0; t <= run.t1; t += 3) {
    const [n] = trainsOn([run], t); if (!n || n.fade === 1) continue;
    const [x, , z] = pointAt(tracks.routes[n.route], n.s, []);
    // from the middle of the station platform and from Montclair Heights
    assert.ok(Math.hypot(x + 24, z + 1102) > 500 && Math.hypot(x + 446, z - 296) > 1000, `${run.train} fades at ${x} ${z}`);
  }
});

test('serviceSeconds: the service day of a moment, past midnight too, none on weekends and holidays', () => {
  const clock = s => { const d = new Date(s); return { ...montclairClock(d), second: d.getSeconds() }; };
  assert.deepEqual(serviceSeconds(clock('2026-12-22T17:07:30-05:00')), [at(17, 7, 30), at(41, 7, 30)]); // Tuesday; and Monday's late trains
  assert.deepEqual(serviceSeconds(clock('2026-12-26T00:30:00-05:00')), []); // Saturday after Christmas Day
  assert.deepEqual(serviceSeconds(clock('2026-12-19T00:30:00-05:00')), [at(24, 30)]); // Friday night's trains still run
  assert.deepEqual(serviceSeconds(clock('2026-12-20T12:00:00-05:00')), []); // Sunday
  assert.deepEqual(serviceSeconds(clock('2026-12-21T05:00:00-05:00')), [at(5, 0)]); // Monday: nothing ran on Sunday
});

test('nextStart: how long the line stays empty', () => {
  const first = Math.min(...plan.map(r => r.t0));
  assert.equal(nextStart(plan, first - 100), 100);
  assert.equal(nextStart(plan, first + 1), 0, 'a train is on the line now');
  assert.equal(nextStart(plan, 200000), Infinity);
});

test('the cars: coaches coupled behind a locomotive at the end away from New York', () => {
  const c = consist();
  assert.equal(c.cars.length, CARS + 1);
  assert.equal(c.cars[0].kind, 'loco'); assert.equal(c.cars.at(-1).kind, 'cab');
  for (let i = 1; i < c.cars.length; i++) near(c.cars[i - 1].at - c.cars[i].at, (c.cars[i - 1].length + c.cars[i].length) / 2, 1e-9);
  near(c.cars[0].at + c.cars[0].length / 2, c.length / 2, 1e-9, 'centred');
  assert.ok(c.length < 240, 'fits the platform');
});

test('carPose: both bogies on the rails, the locomotive end the same way round in both directions', () => {
  const [loco] = consist().cars;
  const out = tracks.routes.outMain, back = tracks.routes.inMain;
  const p = carPose(out, out.stops.msu.at, loco), q = carPose(back, back.stops.msu.at, loco);
  near(p.x, q.x, 0.5); near(p.z, q.z, 1); near(p.yaw, q.yaw, 0.02);
  assert.ok(p.z < -1102 - 70, 'the locomotive stands at the north end');
  for (const route of [out, back]) for (let s = 200; s < route.length - 200; s += 37) {
    const { x, y, z, yaw, pitch } = carPose(route, s, loco);
    for (const e of [-1, 1]) { // the car's nose runs along (sin yaw, cos yaw)
      const d = e * loco.bogies / 2, bx = x + Math.sin(yaw) * Math.cos(pitch) * d, bz = z + Math.cos(yaw) * Math.cos(pitch) * d, by = y + Math.sin(pitch) * d;
      let best = Infinity;
      for (let k = -20; k <= 20; k += 0.25) { const w = pointAt(route, s + loco.at * route.away + k, []); best = Math.min(best, Math.hypot(w[0] - bx, w[1] - by, w[2] - bz)); }
      assert.ok(best < 0.2, `bogie ${best} m off at ${s}`);
    }
  }
});

test('trains clear the platform edge and pass under the road bridge', () => {
  // the platform's edges at its two ends and middle (the platform mesh, model x at y 1000, 1100, 1200), viewer frame
  const edges = { Yard: [[-42.31, -1000], [-26.22, -1100], [-10.13, -1200]], Main: [[-35.51, -1000], [-19.42, -1100], [-4.06, -1200]] };
  for (const [name, r] of Object.entries(tracks.routes)) for (const [x, z] of edges[name.slice(-4)]) {
    let best = Infinity;
    for (let s = r.stops.msu.at - 130; s < r.stops.msu.at + 130; s += 0.25) { const p = pointAt(r, s, []); best = Math.min(best, Math.hypot(p[0] - x, p[2] - z)); }
    assert.ok(best > 1.55 && best < 2.2, `${name}: the edge is ${best} m from the track centre; a car with its door leaves is 1.53 m to the side`);
  }
  for (const r of Object.values(tracks.routes)) {
    let y = null, best = Infinity;
    for (let s = 0; s < r.length; s += 1) { const p = pointAt(r, s, []), d = Math.hypot(p[0] + 245, p[2] + 457); if (d < best) { best = d; y = p[1]; } }
    assert.ok(122.6 - y > 6.3, `${122.6 - y} m of room under the deck for a raised pantograph`);
  }
});

test('parseTrainClock: a wall time in Montclair, or the next train', () => {
  assert.deepEqual(parseTrainClock('2026-12-22T17:07'), { day: 2, minute: 1027, second: 0, date: '2026-12-22' });
  assert.deepEqual(parseTrainClock('2026-12-22T17:07:45').second, 45);
  for (const bad of [null, '', 'soon', '2026-13-01T10:00', '2026-02-30T10:00', '2026-12-22T24:00']) assert.equal(parseTrainClock(bad), null);
});

test('trainRow: one short line for the panel', () => {
  const tt = { east: [400], west: [1040] };
  assert.equal(trainRow(tt, { day: 2, minute: 390, date: '2026-12-22' }), 'Next train: to New York, 6:40 AM, in 10 min');
  assert.equal(trainRow(tt, { day: 2, minute: 1040, date: '2026-12-22' }), 'Next train: from New York, due now');
  assert.equal(trainRow(tt, { day: 2, minute: 500, date: '2026-12-22' }), 'Next train: from New York, 5:20 PM');
  assert.equal(trainRow(tt, { day: 2, minute: 1300, date: '2026-12-22' }), 'Next train: to New York, tomorrow 6:40 AM');
  assert.equal(trainRow(tt, { day: 6, minute: 600, date: '2026-12-19' }), 'No regular trains today. Next: Monday 6:40 AM');
  assert.equal(trainRow(tt, { day: 5, minute: 600, date: '2026-12-25' }), 'No regular trains today. Next: Monday 6:40 AM');
  assert.equal(trainRow({ east: [], west: [] }, { day: 1, minute: 0 }), '');
});

test('stopKey: a train that jumped to its next stop while the page slept gets new collision boxes', () => {
  const here = (s, n) => trainsOn(plan, s).find(t => t.train === n);
  let heights, msu, moving;
  for (let s = 16 * 3600; s < 16.4 * 3600; s++) { const t = here(s, 1003); if (!t) continue; if (t.at === 'heights') heights ??= t; else if (t.at === 'msu') msu ??= t; else moving ??= t; }
  assert.equal(heights.run, msu.run);
  assert.notEqual(stopKey(heights), stopKey(msu));
  assert.equal(stopKey(moving), null);
  assert.equal(stopKey(msu), stopKey({ ...msu }));
});

test('bareTrack: plain track where the model has no rails, each stretch once', () => {
  const tracks = parseTracks(read('tracks.json')), lines = bareTrack(tracks);
  assert.ok(lines.length >= 3, `${lines.length} stretches`);
  const total = lines.reduce((m, l) => m + l.slice(1).reduce((n, p, i) => n + Math.hypot(p[0] - l[i][0], p[2] - l[i][2]), 0), 0);
  assert.ok(total > 3000 && total < 9000, `${total.toFixed(0)} m`);
  for (const r of Object.values(tracks.routes)) assert.ok(r.rails[0] < r.stops.heights.at && r.rails[1] > r.stops.msu.at || r.away < 0, `${r.name}: both stations have rails`);
  // no two stretches on the same track: points of one never lie on another, but where one takes over
  lines.forEach((a, i) => lines.slice(i + 1).forEach(b => {
    const on = b.slice(1, -1).filter(p => a.some(q => Math.hypot(p[0] - q[0], p[2] - q[2]) < 1)).length;
    assert.ok(on <= 1, `${on} points shared`);
  }));
});

test('the train model: every part inside the loading gauge, walls and ballast facing outward', () => {
  const model = buildTrainModel(THREE), box = g => { g.computeBoundingBox(); return g.boundingBox; };
  for (const kind of ['loco', 'coach', 'cab', 'leaf']) {
    const g = model[kind], b = box(g), p = g.attributes.position, n = g.attributes.normal;
    assert.ok(b.max.x <= 1.535 && b.min.x >= -1.535, `${kind}: ${b.min.x} to ${b.max.x} m wide`);
    assert.ok(b.min.y >= 0.25 && b.max.y <= 4.45, `${kind}: ${b.min.y} to ${b.max.y} m high`);
    for (let i = 0; i < p.count; i++) {
      assert.ok([p.getX(i), p.getY(i), p.getZ(i), n.getX(i), n.getY(i), n.getZ(i)].every(Number.isFinite), `${kind}: vertex ${i}`);
      if (kind !== 'leaf' && Math.abs(p.getX(i)) > 1.46 && Math.abs(n.getX(i)) > 0.7) assert.ok(n.getX(i) * p.getX(i) > 0, `${kind}: a wall faces inward at vertex ${i}`);
    }
  }
  const bed = model.track([[[0, 0, 0], [0, 0, 10], [2, 0, 20]]]), n = bed.attributes.normal;
  for (let i = 0; i < n.count; i++) assert.ok(n.getY(i) > -1e-3, 'the ballast and the rail tops face up');
});
