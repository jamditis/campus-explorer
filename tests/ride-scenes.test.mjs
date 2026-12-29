// The cutscenes of the ride (viewer/ride-scenes.js) against the ordinary weekday's trains: a real train of the plan is
// alone in each (in Newark the one train of ride-math.js), it leaves, and the camera keeps clear of it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SCENES, sceneRun, sceneAt, scenePose } from '../viewer/ride-scenes.js';
import { STOPS, newarkTrain } from '../viewer/ride-math.js';
import { parseTracks, planDay, trainsOn, consist, carPose, pointAt } from '../viewer/trains-math.js';

const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url)));
const newark = read('newark'), tracks = parseTracks(read('tracks'));
tracks.routes.newark = parseTracks({ routes: { newark: { points: newark.track.flat() } } }).routes.newark;
const plan = planDay(read('service').timetables[0], tracks), { cars } = consist();
const each = f => { for (const from of Object.keys(SCENES)) f(SCENES[from], from); };
/** The one train of `shot`, `t` seconds into it, where its cars are, and the camera. */
function look(shot, t) {
  const on = shot.stop === 'newark' ? [newarkTrain(newark.stand, shot.t + t)] : trainsOn(plan, sceneAt(plan, shot) + t); assert.equal(on.length, 1, `${on.length} trains on the line`);
  const [train] = on, route = tracks.routes[train.route], at = along => pointAt(route, train.s + along, []);
  return { train, cars: cars.map(c => carPose(route, train.s, c, {})), cam: scenePose(shot, t, at) };
}
const away = ({ x, z }, [cx, , cz]) => Math.hypot(x - cx, z - cz);

test('each stop, and Newark, has a train that leaves on the track that its scene names', () => {
  assert.deepEqual(Object.keys(SCENES), [...Object.keys(STOPS), 'newark']);
  each((shots, name) => {
    for (const s of shots) {
      if (name !== 'newark') { const run = sceneRun(plan, s); assert.deepEqual([run.route, run.dir], [s.route, 'east'], name); assert.ok(run.stops.some(p => p.name === name), name); }
      for (let t = 0; t <= s.seconds; t += 0.5) look(s, t); // alone from the first picture to the last
    }
    const long = shots.reduce((n, s) => n + s.seconds, 0); assert.ok(long <= 15, `${name} lasts ${long} s`);
  });
});

test('the train stands at first and is away at the end', () => {
  each((shots, name) => {
    const first = look(shots[0], 0), start = look(shots.at(-1), 0), end = look(shots.at(-1), shots.at(-1).seconds), far = f => Math.max(...f.cars.map(c => away(c, f.cam.position)));
    assert.equal(first.train.speed, 0, name); assert.ok(end.train.speed > 8, `${name}: ${end.train.speed} m/s`);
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
