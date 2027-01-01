// The trains' maths: where each train of a day's timetable (NJ Transit) is at a second of the day (viewer/trains-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseTracks, pointAt, travel, distanceAt, planDay, trainsOn, carryOn, settle, consist, carPose, nextStart, parseTrainClock, CARS, DWELL, bareTrack, stopKey, FORK } from '../viewer/trains-math.js';
import * as THREE from '../vendor/three.module.js';
import { buildTrainModel, BODY, LAMPS, LEAVES } from '../viewer/train-model.js';
import { paintTrain, PLAN, REGION, SHEET, NUMBERS, NUMBER_STEP, uvAt } from '../viewer/train-paint.js';

const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const tracks = parseTracks(read('tracks.json'));
const service = read('service.json'), [timetable] = service.timetables;
const plan = planDay(timetable, tracks);
const at = (h, m, s = 0) => (h * 60 + m) * 60 + s;
const byNumber = n => plan.filter(r => r.train === n);
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} is not within ${tol} of ${b}`);

test('every timetable has one row of detail for each time', () => {
  for (const { trains, ...times } of service.timetables) {
    for (const dir of ['east', 'west']) assert.equal(trains[dir].length, times[dir].length);
    const numbers = [...trains.east, ...trains.west].map(r => r[0]);
    assert.equal(new Set(numbers).size, numbers.length);
    trains.east.forEach(([, heights, falls], i) => {
      const t = times.east[i];
      assert.ok(heights === null || (heights > t && heights - t <= 5)); // on toward New York
      assert.ok(falls === null || (t - falls >= 5 && t - falls <= 8));
    });
    trains.west.forEach(([, heights, falls], i) => {
      const t = times.west[i];
      assert.ok(heights === null || (t > heights && t - heights <= 10));
      assert.ok(falls === null || (falls - t >= 5 && falls - t <= 8));
    });
  }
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

test('a late train is late everywhere on the line, a cancelled one is not there, and the others keep their time', () => {
  const late = planDay(timetable, tracks, { 1003: { late: 300 }, 6253: { cancelled: true, late: 0 }, 6200: { late: -120 } });
  const find = (p, n) => p.find(r => r.train === n), was = find(plan, 1003), is = find(late, 1003);
  assert.equal(is.time - was.time, 300);
  is.stops.forEach((s, i) => near(s.from - was.stops[i].from, 300, 0.01, s.name));
  assert.equal(find(late, 6253), undefined); assert.equal(late.length, plan.length - 1);
  assert.equal(find(late, 6200).time, find(plan, 6200).time, 'a departure waits for its minute');
  assert.deepEqual(find(late, 1001).stops, find(plan, 1001).stops);
  for (let i = 1; i < late.length; i++) assert.ok(late[i].t0 >= late[i - 1].t0, 'first to last');
});

test('news of a delay moves no train on the track: it runs slower and waits at its stops until it keeps its new time', () => {
  const later = planDay(timetable, tracks, { 1003: { late: 90 } }), t = byNumber(1003)[0].t0 + 60;
  const on = (p, at, lead) => trainsOn(p, at, lead).find(n => n.train === 1003), s = (...a) => on(...a)?.s;
  const lead = carryOn(plan, later, t);
  assert.deepEqual([...lead].map(([n, by]) => [n, +by.toFixed(6)]), [[1003, 90]]);
  near(s(later, t, lead), s(plan, t), 0.01, 'in the same place');
  let last = on(later, t, lead), n = 0;
  for (; lead.size; n++) {
    const now = t + n + 1; settle(later, now, lead, 1); const here = on(later, now, lead);
    assert.ok(here.s >= last.s - 1e-9, 'never backwards');
    if (last.at && !here.at) assert.ok(now >= here.run.stops.find(p => p.name === last.at).to - 1, 'it leaves a stop at its new time, not before');
    last = here;
  }
  assert.ok(n > 90 && n <= 180, `${n} s: at half speed for twice the delay, or less with a stop to wait at`);
  // good news: the train makes it up, and does not jump ahead
  const back = carryOn(later, plan, t + 300);
  near(s(plan, t + 300, back), s(later, t + 300), 0.01);
  assert.deepEqual([...carryOn(plan, planDay(timetable, tracks, { 1003: { late: 3600 } }), t)], [], 'an hour late: it is put where it is');
  assert.deepEqual([...carryOn(plan, planDay(timetable, tracks, { 1003: { late: 0, cancelled: true } }), t)], []);
});

test('a train that turns back stays at the platform through every news, until it leaves as the next one', () => {
  // the case of the review of #717: at 17:03 train 6253 stands here, to leave as 6252, and is reported 3 minutes late
  const w = byNumber(6253)[0], late = planDay(timetable, tracks, { 6253: { late: 180 } });
  assert.ok(w.turns === 6252 && w.stops.at(-1).from < at(17, 3) && w.t1 === at(17, 5, 30));
  const lead = carryOn(plan, late, at(17, 3)), here = clock => trainsOn(late, clock, lead).filter(n => n.at === 'msu' && n.route.endsWith(w.route.slice(-4))).map(n => n.train);
  assert.deepEqual(here(at(17, 3)), [6253]);
  let halts = 0;
  for (const w of plan.filter(r => r.turns)) {
    const e = byNumber(w.turns)[0], comes = w.stops.at(-1).from;
    for (const t of [comes - 40, comes + 1, comes + 100, w.t1 - 1, w.t1 + 30]) for (const [a, b] of [[60, 0], [180, 0], [0, 60], [0, 400], [180, 180]]) {
      const news = planDay(timetable, tracks, { [w.train]: { late: a }, [e.train]: { late: b } });
      const next = news.find(r => r.train === w.train), leaves = news.find(r => r.train === e.train).time;
      if (next.turns !== e.train) continue; // too late to turn back: another train leaves in its place
      for (const [p, q] of [[plan, news], [news, plan]]) {
        const out = q === news ? leaves : e.time, lead = carryOn(p, q, t), pair = clock => trainsOn(q, clock, lead).filter(n => n.train === w.train || n.train === e.train);
        let last = trainsOn(p, t).find(n => n.train === w.train || n.train === e.train); if (!last) continue;
        halts++;
        for (let clock = t; clock <= out + 3; clock++) {
          if (clock > t) settle(q, clock, lead, 1);
          const now = pair(clock), what = `${w.train} ${a} s, ${e.train} ${b} s late, news ${t - comes} s after it came, ${clock - t} s later`;
          assert.equal(now.length, 1, `${what}: one train`);
          if (last.at === 'msu') assert.ok(now[0].at === 'msu' || clock >= out, `${what}: it stands`);
          if (last.at === 'msu' && clock < out - 5) assert.ok(now[0].doors.open >= last.doors.open - 1e-6, `${what}: its doors stay open`);
          last = now[0];
        }
      }
    }
  }
  assert.ok(halts > 100, `${halts} cases`);
});

test('news of one train moves no other: none goes away, jumps or changes its side of the platform', () => {
  // the reviews of #717: at 6:24:59 train 204 stands here, from the yard, and is reported 10 minutes late. 6209 is on its way in and must stay
  const at204 = at(6, 24, 59), news = planDay(timetable, tracks, { 204: { late: 600 } }, { plan, t: at204 }), lead = carryOn(plan, news, at204);
  const seen = (p, t, lead) => trainsOn(p, t, lead).map(n => [n.train, n.at, ...pointAt(tracks.routes[n.route], n.s, []).map(v => Math.round(v))]).sort((a, b) => a[0] - b[0]);
  assert.deepEqual(seen(plan, at204).map(n => n[0]), [204, 6209]); assert.deepEqual(seen(news, at204, lead), seen(plan, at204));
  // the same for the others on the line, whatever train the news is of
  let cases = 0; const a = [], b = [];
  for (const r of plan.filter(r => !r.through)) for (const news of [{ late: 300 }, { late: 600 }, { late: 0, cancelled: true }]) for (let t = r.time - 2000; t < r.time + 600; t += 401) {
    const before = trainsOn(plan, t).filter(n => n.train !== r.train); if (!before.length) continue;
    const next = planDay(timetable, tracks, { [r.train]: news }, { plan, t }), after = trainsOn(next, t, carryOn(plan, next, t));
    for (const n of before) {
      const [x, , z] = pointAt(tracks.routes[n.route], n.s, a); cases++;
      assert.ok(after.some(m => { const p = pointAt(tracks.routes[m.route], m.s, b); return Math.hypot(p[0] - x, p[2] - z) < 1.5; }),
        `${n.train} (${n.route}, ${n.at ?? Math.round(n.s)}) when ${r.train} is ${news.cancelled ? 'cancelled' : `${news.late} s late`} at ${Math.floor(t / 3600)}:${Math.floor(t / 60) % 60}:${t % 60}`);
    }
  }
  assert.ok(cases > 100, `${cases} cases`);
});

test('the next news leaves a train on the side that the news before gave it', () => {
  // the review of #720: with 204 a quarter of an hour late, 6206 comes to the other side, and a second more put it back on the yard's side
  const seen = n => [n.at ?? 'runs', ...pointAt(tracks.routes[n.route], n.s, []).map(v => Math.round(v))];
  let moved = 0;
  for (const [late, train, from, to] of [[204, 6206, at(6, 26), at(6, 50)], [212, 6214, at(7, 54), at(8, 6)]]) for (let t = from; t < to; t += 60) {
    const one = planDay(timetable, tracks, { [late]: { late: 900 } }, { plan, t: from - 600 }), n = trainsOn(one, t).find(n => n.train === train); if (!n) continue;
    for (const more of [901, 960]) {
      const two = planDay(timetable, tracks, { [late]: { late: more } }, { plan: one, t }), m = trainsOn(two, t, carryOn(one, two, t)).find(n => n.train === train);
      moved += n.route === 'inMain'; assert.equal(m?.route, n.route, `${train} at ${Math.floor(t / 3600)}:${Math.floor(t / 60) % 60}, ${more} s`); assert.deepEqual(seen(m), seen(n));
    }
  }
  assert.ok(moved > 10, `${moved} cases on the other side`);
});

test('one train at a time at each side of the platform, whichever is late, and by the schedule as ever', () => {
  const stands = p => p.map(r => ({ r, face: r.route.slice(-4), ...r.stops.find(s => s.name === 'msu') }));
  const meets = (p, t) => {
    const all = stands(p).filter(s => s.to > t);
    for (const a of all) for (const b of all) if (a.from <= b.from && a !== b && a.face === b.face && a.r.turns !== b.r.train && b.from < a.to) return `${a.r.train} and ${b.r.train}, ${a.face}`;
  };
  assert.equal(meets(plan, 0), undefined);
  for (const r of plan) for (const late of [60, 180, 300, 600]) { // known an hour before, as NJ Transit's news of a late train mostly is
    const t = r.time - 3600; assert.equal(meets(planDay(timetable, tracks, { [r.train]: { late } }, { plan, t }), t), undefined, `${r.train} is ${late} s late`);
  }
  // both ways to the platform are one until FORK, where a train may still take either
  const a = [], b = [], half = consist().length / 2;
  for (let s = (FORK + half) % 20; s <= FORK + half; s += 20) { pointAt(tracks.routes.outMain, s, a); pointAt(tracks.routes.outYard, s, b); near(Math.hypot(a[0] - b[0], a[2] - b[2]), 0, 0.3, `${s} m`); }
});

test('a train that waits for a late departure stays, and so does one whose departure is cancelled, long enough to be seen to leave', () => {
  const w = byNumber(6251)[0], t = at(15, 58); assert.equal(w.turns, 6246); // it came at 15:44 and leaves at 16:17
  const late = planDay(timetable, tracks, { 6246: { late: 300 } }, { plan, t }); // more than the longest wait of a plan without news
  assert.equal(late.find(r => r.train === 6251).turns, 6246);
  const off = planDay(timetable, tracks, { 6246: { late: 0, cancelled: true } }, { plan, t }), goes = off.find(r => r.train === 6251);
  assert.equal(goes.yard, 'to'); assert.equal(goes.stops.at(-1).to, t + DWELL);
  assert.equal(planDay(timetable, tracks, { 6246: { late: 0, cancelled: true } }, { plan: off, t: t + 30 }).find(r => r.train === 6251).stops.at(-1).to, t + DWELL, 'the next news does not hold it');
});

test('a delay of exactly 10 minutes is made up like a shorter one, at any fraction of a second', () => {
  // train 267 at 18:16:27, of the second review of #717: rounding made it slightly more than 600 s, and the train jumped
  for (let f = 0; f < 1; f += 0.037) {
    const t = at(18, 16, 27) + f, news = planDay(timetable, tracks, { 267: { late: 600 } }, { plan, t }), lead = carryOn(plan, news, t);
    near(trainsOn(news, t, lead).find(n => n.train === 267)?.s, trainsOn(plan, t).find(n => n.train === 267).s, 0.01);
  }
});

test('a train that has just left goes on when its departure is said to be late, and is there once', () => {
  const t = at(6, 40, 25), news = planDay(timetable, tracks, { 6206: { late: 300 } }, { plan, t }), lead = carryOn(plan, news, t); // from 6209, left at 6:40
  const here = clock => trainsOn(news, clock, lead).filter(n => n.train === 6206 || n.train === 6209);
  let last = trainsOn(plan, t).find(n => n.train === 6206).s;
  for (let clock = t; clock < t + 500; clock++) {
    if (clock > t) settle(news, clock, lead, 1);
    const now = here(clock); assert.deepEqual(now.map(n => n.train), [6206], `${clock - t} s later`);
    assert.ok(now[0].s >= last - 0.01, 'never backwards'); last = now[0].s;
  }
});

test('no two trains of any timetable share a platform face at one time', () => {
  for (const [k, tt] of service.timetables.entries()) {
    const stands = planDay(tt, tracks).flatMap(r => r.stops.filter(s => s.name === 'msu').map(s => ({ ...s, train: r.train, turns: r.turns, face: r.route.slice(-4) }))).sort((a, b) => a.from - b.from);
    for (let i = 1; i < stands.length; i++) for (const a of stands.slice(0, i)) if (a.face === stands[i].face && a.turns !== stands[i].train) assert.ok(a.to <= stands[i].from, `timetable ${k}: ${a.train} and ${stands[i].train}`);
  }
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
    assert.ok(b.min.y >= (kind === 'loco' ? -1e-6 : 0.25) && b.max.y <= 4.45, `${kind}: ${b.min.y} to ${b.max.y} m high`); // the locomotive's wheels, on the rails, are in its own shape
    for (let i = 0; i < p.count; i++) {
      assert.ok([p.getX(i), p.getY(i), p.getZ(i), n.getX(i), n.getY(i), n.getZ(i)].every(Number.isFinite), `${kind}: vertex ${i}`);
      if (kind !== 'leaf' && Math.abs(p.getX(i)) > 1.46 && Math.abs(n.getX(i)) > 0.7) assert.ok(n.getX(i) * p.getX(i) > 0, `${kind}: a wall faces inward at vertex ${i}`);
    }
  }
  const bed = model.track([[[0, 0, 0], [0, 0, 10], [2, 0, 20]]]), n = bed.attributes.normal;
  for (let i = 0; i < n.count; i++) assert.ok(n.getY(i) > -1e-3, 'the ballast and the rail tops face up');
});

// ---- the look of the real trains: a MultiLevel coach, its cab car, an ALP-45DP (viewer/train-paint.js) ----
const MODEL = buildTrainModel(THREE);
/** The triangles of a part: corners { p, uv, fin } and the unit normal. */
function triangles(g) {
  const { position: p, uv, fin, normal: n } = g.attributes, out = [];
  for (let i = 0; i < p.count; i += 3) out.push({
    p: [0, 1, 2].map(k => [p.getX(i + k), p.getY(i + k), p.getZ(i + k)]), uv: [0, 1, 2].map(k => [uv.getX(i + k), uv.getY(i + k)]),
    fin: [fin.getX(i), fin.getY(i), fin.getZ(i), fin.getW(i)], n: [n.getX(i), n.getY(i), n.getZ(i)],
  });
  return out;
}
/** Whether a triangle shows a region of the drawn sheet. */
const shows = (t, name) => { const [a, b] = [uvAt(name, 0, 0), uvAt(name, 1, 1)]; return t.uv.every(([u, v]) => u >= a[0] - 1e-6 && u <= b[0] + 1e-6 && v >= a[1] - 1e-6 && v <= b[1] + 1e-6); };
const span = (list, axis) => { const v = list.flatMap(t => t.p.map(q => q[axis])); return [Math.min(...v), Math.max(...v)]; };
/** A 2D context that records its calls: where the painter draws, without a canvas. */
function recorder() {
  const calls = [], state = {};
  return { calls, g: new Proxy(state, { get: (o, k) => (k in o ? o[k] : (...a) => { calls.push([k, ...a, o.fillStyle]); return k === 'measureText' ? { width: 100 } : { addColorStop() {} }; }), set: (o, k, v) => { o[k] = v; return true; } }) };
}

test('the train model: the makers\' main dimensions', () => {
  const size = (kind, axis) => { const g = MODEL[kind]; g.computeBoundingBox(); return g.boundingBox.max[axis] - g.boundingBox.min[axis]; };
  near(size('coach', 'x'), 3.05, 0.03, 'coach width'); near(size('coach', 'y') + PLAN.coach.sill[0] - 0.09, 4.42, 0.15, 'coach height'); // over the rails
  near(size('coach', 'z'), 25.91, 0.12, 'coach length');
  near(size('loco', 'x'), 2.95, 0.12, 'locomotive width, with its hand rails'); near(MODEL.loco.boundingBox.max.y, 4.4, 0.05, 'locomotive height'); near(size('loco', 'z'), 21.8, 0.1, 'locomotive length');
  const [loco] = consist().cars; near(loco.bogies, 13.25, 0.01, 'bogie centres');
});

test('the train model: few triangles, one material, and every corner has its place on the drawn sheet', () => {
  for (const [kind, most] of Object.entries({ loco: 6000, coach: 4000, cab: 4000, bogie: 1000, leaf: 20, pantograph: 100 })) {
    const g = MODEL[kind], n = g.attributes.position.count;
    assert.ok(n / 3 <= most, `${kind}: ${n / 3} triangles`);
    assert.equal(g.groups.length, 0, `${kind}: one material`);
    assert.equal(g.attributes.uv.count, n);
    for (const v of g.attributes.uv.array) assert.ok(v >= 0 && v <= 1, `${kind}: ${v} is off the sheet`);
  }
});

test('the coach: eight separate windows on each deck and side, and a broad stripe, blue at the viewer\'s left on both sides', () => {
  const list = triangles(MODEL.coach), { upper, lower, window, pitch, stripe, bays } = PLAN.coach;
  assert.ok(pitch - window > 0.3, 'metal between two windows');
  for (const side of [1, -1]) for (const deck of [upper, lower]) {
    const row = list.filter(t => shows(t, 'bay') && t.n[0] * side > 0.9 && t.p.every(q => q[1] >= deck[0] - 1e-6 && q[1] <= deck[1] + 1e-6));
    assert.equal(row.length, bays * 2, 'two triangles a window');
    assert.ok(row.every(t => t.fin[0] > 0 && t.fin[1] === 1), 'glass that glows after dark');
  }
  for (const side of [1, -1]) {
    const band = list.filter(t => shows(t, 'stripe') && t.n[0] * side > 0.9), [y0, y1] = span(band, 1);
    near(y1 - y0, stripe[1] - stripe[0], 1e-6); assert.ok(y0 > lower[1] && y1 < upper[0], 'between the decks');
    const ends = band.flatMap(t => t.p.map((q, i) => [t.uv[i][0], q[2] * side])).sort((a, b) => a[0] - b[0]);
    assert.ok(ends[0][1] > 0 && ends.at(-1)[1] < 0, 'the blue end is at the left');
  }
});

test('the coach: the side reaches lower between the bogies, and the doors stand where it rises, at the platform\'s height', () => {
  const list = triangles(MODEL.coach).filter(t => Math.abs(t.n[0]) > 0.99 && Math.abs(t.p[0][0]) > 1.49), low = (z0, z1) => Math.min(...list.flatMap(t => t.p).filter(q => q[2] > z0 && q[2] < z1).map(q => q[1]));
  assert.ok(low(-7, 7) < 0.6); assert.ok(low(7.65, 13) > 1);
  assert.equal(LEAVES.length, 2, 'one leaf near each end');
  near(PLAN.coach.door.y0, 1.295, 0.01, 'the floor: 4 ft 3 in');
  for (const l of LEAVES) {
    assert.equal(Math.sign(l.z), l.way, 'opens toward the car\'s end');
    assert.ok(BODY.doorSlide > PLAN.coach.door.half * 2 - 0.08, 'an open leaf is out of the doorway');
    const hole = list.filter(t => t.p.every(q => Math.abs(q[2] - l.z) < PLAN.coach.door.half + 1e-6 && q[1] > PLAN.coach.door.y0 - 1e-6 && q[1] < PLAN.coach.door.y1 + 1e-6));
    assert.equal(hole.length, 0, 'no wall over the doorway');
  }
});

test('no two faces of a car lie in one plane over each other', () => {
  // flat faces that look the same way at the same depth must not overlap: that flickers far away
  for (const kind of ['coach', 'cab', 'loco']) for (const axis of [0, 1, 2]) {
    const planes = new Map(), [h, v] = [[1, 2], [0, 2], [0, 1]][axis];
    for (const t of triangles(MODEL[kind])) {
      if (Math.abs(t.n[axis]) < 0.999) continue;
      const key = `${Math.sign(t.n[axis])} ${t.p[0][axis].toFixed(3)}`; if (!planes.has(key)) planes.set(key, []); planes.get(key).push(t.p.map(q => [q[h], q[v]]));
    }
    const inside = (q, t) => { const s = [0, 1, 2].map(i => { const a = t[i], b = t[(i + 1) % 3]; return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]); }); return s.every(x => x > 1e-5) || s.every(x => x < -1e-5); };
    const middle = t => [(t[0][0] + t[1][0] + t[2][0]) / 3, (t[0][1] + t[1][1] + t[2][1]) / 3];
    for (const [key, list] of planes) for (const a of list) for (const b of list) if (a !== b) assert.ok(!inside(middle(a), b), `${kind}: two faces at ${'xyz'[axis]} ${key}, near ${middle(a).map(x => x.toFixed(2))}`);
  }
});

test('letters, numbers, flag and lamps are where the photographs show them', () => {
  const [coach, cab, loco] = ['coach', 'cab', 'loco'].map(k => triangles(MODEL[k])), of = (list, name) => list.filter(t => shows(t, name));
  assert.equal(of(coach, 'letters').length, 4, 'NJ TRANSIT once on each side'); assert.ok(of(cab, 'letters').length >= 4);
  assert.ok(span(of(cab, 'letters'), 2)[1] < -10, 'beside the cab'); assert.ok(of(cab, 'flag').length > 0); assert.equal(of(coach, 'flag').length, 0);
  assert.ok(of(loco, 'lettersWhite').length >= 4 && of(loco, 'patch').length >= 4, 'on both fronts');
  for (const [kind, list, name] of [['coach', coach, 'coachNumber'], ['cab', cab, 'cabNumber'], ['loco', loco, 'locoNumber']]) {
    const plates = list.filter(t => t.fin[3] === 1);
    assert.ok(plates.length >= 4, `${kind}: numbered`); assert.ok(plates.every(t => shows(t, name)));
    for (const t of plates) for (const [u] of t.uv) assert.ok(u + 7 * NUMBER_STEP <= uvAt(name, 1, 0)[0] + 1e-6, 'the eighth number is still in its row');
    assert.equal(NUMBERS[kind].length, 8); assert.equal(new Set(NUMBERS[kind]).size, 8);
  }
  assert.ok(NUMBERS.loco.every(n => +n >= 4500 && +n <= 4534), 'ALP-45DP numbers'); assert.ok(NUMBERS.loco.includes('4518') && NUMBERS.cab.includes('7020'));
  for (const { head, tail } of Object.values(LAMPS)) { assert.equal(head.length, 4); assert.equal(tail.length, 2); for (const [x, y] of [...head, ...tail]) assert.ok(Math.abs(x) < 1.3 && y > 1.1 && y < 4.1); }
  // a front that leans back, with the lamps on it
  const front = of(loco, 'locoFront').filter(t => t.n[2] > 0), z = y => { const q = front.flatMap(t => t.p).filter(p => Math.abs(p[1] - y) < 1e-3).map(p => p[2]); return q[0]; };
  assert.ok(z(PLAN.loco.front.y[0]) - z(PLAN.loco.front.y[1]) > 0.7);
});

test('the drawn sheet: regions apart, all inside, and every one painted', () => {
  const list = Object.entries(REGION), pad = 3;
  for (const [name, [x, y, w, h]] of list) {
    assert.ok(x >= pad && y >= pad && x + w <= SHEET.w - pad && y + h <= SHEET.h - pad, name);
    for (const [other, [a, b, c, d]] of list) if (other !== name) assert.ok(x + w + pad <= a || a + c + pad <= x || y + h + pad <= b || b + d + pad <= y, `${name} is too near ${other}`);
  }
  const { g, calls } = recorder(); paintTrain(g);
  assert.ok(calls.some(c => c[0] === 'clearRect'), 'glass is cut out of the paint');
  assert.ok(['4518', '7522', '7020', 'TRANSIT'].every(t => calls.some(c => c[0] === 'fillText' && c[1] === t)));
  assert.equal(calls.filter(c => c[0] === 'drawImage').length, 0, 'no picture file');
});

test('the bodies are closed: from anywhere outside, the first face met looks at the viewer', () => {
  // a hole would show the inside of a far wall, which is not drawn: one could look through the car
  for (const [kind, inner] of [['coach', [1.2, 1.2, 3.9, 12.5]], ['cab', [1.2, 1.2, 3.9, 12.5]], ['loco', [1.2, 1.2, 3, 8.8]]]) {
    const list = triangles(MODEL[kind]).map(t => t.p.map(q => new THREE.Vector3(...q))), ray = new THREE.Ray(), hit = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3();
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 400; i++) {
      const [x, y0, y1, z] = inner, to = new THREE.Vector3((rnd() * 2 - 1) * x, y0 + rnd() * (y1 - y0), (rnd() * 2 - 1) * z);
      ray.origin.set((rnd() * 2 - 1) * 30, -2 + rnd() * 25, (rnd() * 2 - 1) * 40); if (Math.abs(ray.origin.x) < 2.5 && Math.abs(ray.origin.z) < 14) continue;
      ray.direction.copy(to).sub(ray.origin).normalize();
      let best = Infinity, faces = 0;
      for (const [p, q, r] of list) if (ray.intersectTriangle(p, q, r, false, hit)) {
        const d = hit.distanceTo(ray.origin); if (d >= best) continue;
        best = d; faces = a.subVectors(q, p).cross(b.subVectors(r, p)).dot(ray.direction);
      }
      assert.ok(best < Infinity && faces < 0, `${kind}: a hole seen from ${ray.origin.toArray().map(v => v.toFixed(1))} toward ${to.toArray().map(v => v.toFixed(2))}, at ${hit.toArray().map(v => v.toFixed(2))} (${best.toFixed(1)} m)`);
    }
  }
});
