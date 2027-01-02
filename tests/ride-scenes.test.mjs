// The cutscenes of the ride (viewer/ride-scenes.js) against the ordinary weekday's trains: a real train of the plan is
// alone in each, it leaves, and the camera keeps clear of it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ALONG, HOME, SCENES, sceneRun, sceneAt, scenePose } from '../viewer/ride-scenes.js';
import * as THREE from '../vendor/three.module.js';
import { lensFor } from '../viewer/shot-math.js';
import { planTown } from '../viewer/town-trains.js';
import { STOPS } from '../viewer/ride-math.js';
import { trainParts } from '../viewer/train-model.js';
import { parseTracks, planDay, trainsOn, consist, carPose, pointAt } from '../viewer/trains-math.js';

const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url)));
const tracks = parseTracks(read('tracks'));
const plan = planDay(read('service').timetables[0], tracks), { cars } = consist();
const each = f => { for (const from of Object.keys(SCENES)) f(SCENES[from], from); };
/** The one train of `shot`, `t` seconds into it, where its cars are, and the camera. */
function look(shot, t) {
  const on = trainsOn(plan, sceneAt(plan, shot) + t); assert.equal(on.length, 1, `${on.length} trains on the line`);
  const [train] = on, route = tracks.routes[train.route], at = along => pointAt(route, train.s + along, []);
  return { train, cars: cars.map(c => carPose(route, train.s, c, {})), cam: scenePose(shot, t, at) };
}
const away = ({ x, z }, [cx, , cz]) => Math.hypot(x - cx, z - cz);

test('each stop has a train that leaves on the track that its scene names', () => {
  assert.deepEqual(Object.keys(SCENES), Object.keys(STOPS));
  each((shots, name) => {
    for (const s of shots) {
      const run = sceneRun(plan, s); assert.deepEqual([run.route, run.dir], [s.route, 'east'], name); assert.ok(run.stops.some(p => p.name === name), name);
      for (let t = 0; t <= s.seconds; t += 0.5) look(s, t); // alone from the first picture to the last
    }
    const long = shots.reduce((n, s) => n + s.seconds, 0); assert.ok(long <= 20, `${name} lasts ${long} s`); assert.ok(shots[0].seconds <= 7, `${name}: a place that is ready waits ${shots[0].seconds} s`);
  });
});

/** Whether any part of a car is in a picture `aspect` wide for one high, seen with `cam` (the wider of the two lenses of lensFor). */
function inPicture(cam, c, length, aspect) {
  const to = v => v.map(x => x / Math.hypot(...v)), fwd = to(cam.target.map((v, i) => v - cam.position[i])), wide = Math.atan(Math.tan(lensFor(cam.fov, aspect) * Math.PI / 360) * aspect);
  for (let m = -length / 2; m <= length / 2; m += 1) {
    const x = c.x + Math.sin(c.yaw) * m - cam.position[0], z = c.z + Math.cos(c.yaw) * m - cam.position[2];
    if (x * fwd[0] + z * fwd[2] > 0 && Math.acos((x * fwd[0] + z * fwd[2]) / Math.hypot(x, z) / Math.hypot(fwd[0], fwd[2])) < wide) return true;
  }
  return false;
}

test('the first shot begins with the train rolling past, and ends when it has left the picture', () => {
  each((shots, name) => {
    for (const [aspect, shot] of [[16 / 9, shots[0]], [390 / 844, { ...shots[0], ...shots[0].tall }]]) {
      const seen = t => { const f = look(shot, t); return { ...f, in: f.cars.some((c, i) => inPicture(f.cam, c, cars[i].length, aspect)) }; }, first = seen(0), end = seen(shot.seconds);
      assert.ok(first.in && first.train.speed > 5, `${name}: ${first.train.speed} m/s at first`); assert.equal(end.in, false, `${name}: the train is still there at ${aspect.toFixed(2)}`);
      assert.ok(seen(shot.seconds - 2.5).in, `${name}: the picture is empty for long`);
    }
  });
});

test('the last shot of a station has the train going off into the distance', () => {
  each((shots, name) => {
    const last = shots.at(-1), start = look(last, 0), end = look(last, last.seconds), far = f => Math.max(...f.cars.map(c => away(c, f.cam.position)));
    assert.ok(last.t >= shots[0].t + shots[0].seconds, `${name}: it goes back in time`); assert.ok(end.train.speed > 8, `${name}: ${end.train.speed} m/s`);
    assert.ok(far(end) > far(start) + 40, `${name}: it goes off into the distance`);
  });
});

test('the camera of a scene is never in the train, looks at it, and moves gently', () => {
  each((shots, name) => {
    for (const s of shots) {
      let last = null;
      for (let t = 0; t <= s.seconds; t += 0.1) {
        const { cars: at, cam } = look(s, t), { position: p, target: q, fov } = cam;
        for (const [i, c] of at.entries()) { // in the car's own frame: beside it, or before or behind it
          const dx = p[0] - c.x, dz = p[2] - c.z, side = Math.abs(dx * Math.cos(c.yaw) - dz * Math.sin(c.yaw)), long = Math.abs(dx * Math.sin(c.yaw) + dz * Math.cos(c.yaw));
          assert.ok(side > 2.2 || long > cars[i].length / 2 + 1.5 || p[1] > c.y + 7, `${name}: ${side.toFixed(1)} m beside car ${i} at ${t.toFixed(1)} s`);
        }
        assert.ok(fov >= 12 && fov <= 60, `${name}: lens ${fov}`);
        if (last) {
          assert.ok(Math.hypot(...p.map((v, i) => v - last.p[i])) <= 0.45, `${name}: the camera runs at ${t.toFixed(1)} s`);
          const d = a => { const l = Math.hypot(...a); return a.map(v => v / l); }, u = d(q.map((v, i) => v - p[i])), w = d(last.q.map((v, i) => v - last.p[i]));
          assert.ok(Math.acos(Math.min(1, u[0] * w[0] + u[1] * w[1] + u[2] * w[2])) * 180 / Math.PI <= 1.6, `${name}: it whips round at ${t.toFixed(1)} s`);
        }
        last = { p, q };
      }
    }
  });
});

test('the shots that go with the train have it in front of them all the way, on the campus and in Bloomfield, and move without a jerk', () => {
  const town = parseTracks(read('bloomfield')), day = planTown(read('bloomfield-trains').timetables[0], town);
  for (const [name, shots, routes, trains] of [['campus', ALONG.campus, tracks.routes, plan], ['town', [...HOME, ...ALONG.town], town.routes, day]]) for (const [i, s] of [...shots, ...shots.filter(s => s.tall).map(s => ({ ...s, ...s.tall }))].entries()) {
    let last = null;
    for (let t = 0; t <= s.seconds; t += 0.1) {
      const on = trainsOn(trains, sceneAt(trains, s) + t), what = `${name} ${i} at ${t.toFixed(1)} s`; assert.equal(on.length, 1, `${what}: ${on.length} trains`);
      const { s: at } = on[0], route = routes[s.route], { position: p, target: q } = scenePose(s, t, m => pointAt(route, at + m, []));
      const near = cars.map(c => carPose(route, at, c, {})).map(c => Math.hypot(p[0] - c.x, p[1] - c.y, p[2] - c.z)); assert.ok(Math.min(...near) > 7 && Math.min(...near) < 90, `${what}: ${Math.min(...near).toFixed(0)} m to the train`);
      const way = q.map((v, k) => v - p[k]), d = Math.hypot(...way), u = way.map(v => v / d);
      if (last) assert.ok(Math.acos(Math.min(1, u[0] * last[0] + u[1] * last[1] + u[2] * last[2])) * 180 / Math.PI < 1.6, `${what}: it whips round`);
      last = u;
    }
  }
});

test('a car stands along the rails at each station of both places, at the platform and in the film', () => {
  const town = read('bloomfield'), townPlan = planTown(read('bloomfield-trains').timetables[0], parseTracks(town));
  const box = trainParts(THREE).parts.coach(); box.computeBoundingBox(); const size = box.boundingBox.getSize(new THREE.Vector3()); assert.ok(size.z > 5 * size.x, 'a car is long in its own z');
  /** The rails as the map has them, without trains-math.js: the nearest straight piece of `points` to (x, z), its heading and how far it is. */
  const rail = (points, x, z) => {
    let best = null;
    for (let i = 0; i + 5 < points.length; i += 3) {
      const ax = points[i], az = points[i + 2], dx = points[i + 3] - ax, dz = points[i + 5] - az, l = Math.hypot(dx, dz), t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (l * l))), off = Math.hypot(x - ax - t * dx, z - az - t * dz);
      if (!best || off < best.off) best = { off, dx: dx / l, dz: dz / l };
    }
    return best;
  };
  let seen = 0;
  const check = (json, route, s, where) => {
    for (const car of cars) {
      const p = carPose(parseTracks(json).routes[route], s, car), along = new THREE.Vector3(0, 0, 1).applyEuler(new THREE.Euler(-p.pitch, p.yaw, 0, 'YXZ')), r = rail(json.routes[route].points, p.x, p.z); // turned as trains.js turns it
      const across = Math.asin(Math.min(1, Math.abs(along.x * r.dz - along.z * r.dx))) * 180 / Math.PI;
      assert.ok(across < 3, `${where}: ${car.kind} stands ${across.toFixed(1)} degrees across the rails`); seen++;
      for (const end of [-1, 1]) { const off = rail(json.routes[route].points, p.x + along.x * end * size.z / 2, p.z + along.z * end * size.z / 2).off; assert.ok(off < 0.6, `${where}: an end of the ${car.kind} is ${off.toFixed(2)} m off the rails`); }
    }
  };
  const campus = read('tracks');
  for (const [json, stations] of [[campus, ['msu', 'heights']], [town, ['bloomfield']]]) for (const stop of stations) {
    const routes = Object.keys(json.routes).filter(r => json.routes[r].stops[stop]); assert.ok(routes.length >= 2, stop);
    for (const r of routes) check(json, r, json.routes[r].stops[stop].at, `${stop}, ${r}`);
  }
  for (const [json, day, shots] of [[campus, plan, [...Object.values(SCENES).flat(), ...ALONG.campus]], [town, townPlan, [...HOME, ...ALONG.town]]]) for (const shot of shots) for (const t of [0, shot.seconds]) {
    const [train] = trainsOn([sceneRun(day, shot)], sceneAt(day, shot) + t); check(json, shot.route, train.s, `the shot of ${shot.stop} at ${shot.t + t} s`);
  }
  assert.ok(seen > 100);
});
