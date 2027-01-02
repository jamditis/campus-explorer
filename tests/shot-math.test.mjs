import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BASE_FOV, ENDS, travel, zoomOf, fallAhead, lensFor, splineOf, shotPose, flyingAt, frameSkip, frameTime, paceDue } from '../viewer/shot-math.js';
import { RAIN, CURTAIN, SNOW, FLURRY, dropAt, shiftOf, random } from '../viewer/weather-math.js';

const near = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) <= e, `${a} vs ${b}`);

test('travel runs from 0 to 1, never back, and starts and ends at the speeds asked for', () => {
  for (const [v0, v1] of [ENDS, [0, 0.3], [0.6, 0], [0.4, 0.3], [1, 1], [0, 0]]) {
    assert.equal(travel(0, v0, v1), 0); near(travel(1, v0, v1), 1, 1e-12);
    let last = 0;
    for (let i = 1; i <= 500; i++) { const k = travel(i / 500, v0, v1); assert.ok(k >= last - 1e-12, `back at ${i / 500}`); last = k; }
    const d = 1e-6; near(travel(d, v0, v1) / d, v0, 1e-3); near((1 - travel(1 - d, v0, v1)) / d, v1, 1e-3);
  }
  assert.equal(travel(-3), 0); assert.equal(travel(7), 1); // a late frame holds the last pose
});

test('zoomOf: 1 at the 50 degree lens and wider, the ratio of the tangents for a longer one', () => {
  assert.equal(BASE_FOV, 50);
  assert.equal(zoomOf(50), 1); assert.equal(zoomOf(68), 1); // the walker's wide lens changes nothing
  near(zoomOf(12), 4.44, 0.01); near(zoomOf(9), 5.92, 0.01);
});

test('lensFor keeps the lens on a 16:9 or wider screen and widens it on a narrow one, never past 72 degrees', () => {
  near(lensFor(40, 16 / 9), 40, 1e-9); near(lensFor(40, 2.4), 40, 1e-9);
  assert.ok(lensFor(36, 4 / 3) > 36 && lensFor(36, 4 / 3) < 43);
  assert.equal(lensFor(46, 0.46), 72); // a phone upright
  assert.ok(lensFor(12, 0.46) < 23, 'a long lens stays long on a phone');
});

const shot = { seconds: 10, fov: 30, pos: [[0, 2, 0], [10, 2, 0], [20, 4, 0]], look: [[0, 2, -50], [20, 2, -50]] };
test('shotPose: the first and the last key at the ends, one pose for reduced motion, a near plane of its own', () => {
  assert.deepEqual(shotPose(shot, 0), { position: [0, 2, 0], target: [0, 2, -50], fov: 30, near: 0.3 });
  const end = shotPose(shot, 10); end.position.forEach((v, k) => near(v, shot.pos[2][k], 1e-9));
  assert.deepEqual(shotPose(shot, 99), shotPose(shot, 10), 'a late frame stays on the last pose');
  assert.deepEqual(shotPose(shot, 0, true), shotPose(shot, 9, true), 'reduced motion holds one pose');
  assert.deepEqual(shotPose(shot, 0, true), shotPose(shot, 5));
  assert.deepEqual(shotPose({ ...shot, still: 0 }, 0, true), shotPose(shot, 0));
  assert.equal(shotPose({ ...shot, near: 10 }, 3).near, 10);
});

test('a dolly zoom keeps the thing looked at as large, whatever the distance', () => {
  const s = { seconds: 10, hold: 20, pos: [[100, 0, 0], [300, 0, 0]], look: [[0, 0, 0]] };
  for (const t of [0, 3, 7, 10]) {
    const p = shotPose(s, t), d = Math.hypot(...p.position);
    near(d * Math.tan(p.fov / 2 * Math.PI / 180), 20, 1e-9); // half the frame's height in metres at the look point
  }
  assert.ok(shotPose(s, 10).fov < shotPose(s, 0).fov);
});

test('splineOf builds one spline for the same keys', () => {
  assert.equal(splineOf(shot.pos), splineOf(shot.pos));
  assert.notEqual(splineOf(shot.pos), splineOf([...shot.pos]));
});

test('frameSkip: about 60 pictures a second on a fast screen, all of them on a slow one, never fewer than one in four', () => {
  const at = hz => frameSkip(1000 / hz);
  assert.deepEqual([30, 60, 75, 90, 120, 144, 165, 240].map(at), [1, 1, 1, 1, 2, 2, 2, 4]);
  assert.equal(frameSkip(0.5), 4); assert.equal(frameSkip(0), 4);
});

test('frameTime: neither one early callback nor half of them late change it', () => {
  const gaps = Array.from({ length: 40 }, (_, i) => 16.6 + (i % 5) * 0.05); gaps[7] = 1; gaps[8] = 32;
  near(frameTime(gaps), 16.7, 0.11); assert.equal(frameSkip(frameTime(gaps)), 1);
  assert.equal(gaps[7], 1, 'the list is not sorted in place');
  near(frameTime(gaps.map((g, i) => (i % 2 ? g * 2 : g))), 16.7, 0.11); // a device that misses every second refresh
});

test('rain and snow in a long lens: their box stands ahead of the eye, so many times more fall in the frame', () => {
  assert.equal(fallAhead(50, 22), 0); assert.equal(fallAhead(68, 76), 0); // ordinary views do not change
  assert.ok(fallAhead(1, 22) < 11, 'the eye stays in the box');
  // the eye looks north at 16:9 with its near plane at 3 m, through a 24 degree lens (film-shots.js `line`)
  const eye = [100, 140, -50], tan = d => Math.tan(d / 2 * Math.PI / 180);
  const seen = (spec, ahead, half = tan(24)) => {
    const centre = [eye[0], eye[1], eye[2] - ahead], shift = shiftOf([3, -40, 2], centre, spec.box), r = random(5); let n = 0;
    for (let i = 0; i < spec.n; i++) {
      const [x, y, z] = dropAt([r(), r(), r()], shift, centre, spec.box), d = eye[2] - z; r();
      if (d > 3 && Math.abs(y - eye[1]) < half * d && Math.abs(x - eye[0]) < half * 16 / 9 * d) n++;
    }
    return n;
  };
  for (const spec of [RAIN, CURTAIN, SNOW, FLURRY]) {
    const usual = seen(spec, 0, tan(50)), before = seen(spec, 0), now = seen(spec, fallAhead(24, spec.box[0]));
    assert.ok(before < usual / 3 && now > usual * 0.7, `${usual} in the usual lens, ${before} before, ${now} now`);
  }
});

test('a drop keeps its place in the world while the lens turns the box', () => {
  const at = centre => dropAt([0.3, 0.6, 0.9], shiftOf([5, -9, 1], centre, RAIN.box), centre, RAIN.box);
  const a = at([0, 100, 0]), b = at([0, 100, -4]);
  a.forEach((v, k) => near((((v - b[k]) / RAIN.box[k]) % 1 + 1.5) % 1 - 0.5, 0, 1e-9)); // the same place, or one box over
});

test('paceDue: the trains show an even share of the loop\'s pictures, on every screen', () => {
  // [screen, the loop's step (viewer/pace.js), pictures a second of a train at the limits of 60 and 30]
  for (const [hz, step, full, lite] of [[60, 1, 60, 30], [120, 2, 60, 30], [144, 2, 72, 24], [90, 1, 45, 30]]) {
    for (const [fps, want] of [[60, full], [30, lite]]) {
      const ms = 1000 / hz * step; let last = 0, n = 0;
      for (let i = 1; i <= 7200 / hz / step * hz / 60 * 60; i++) if (paceDue(i * ms - last, fps)) { last = i * ms; n++; }
      near(n * 1000 / last, want, 0.6);
    }
  }
});

test('a shot with a flier: it flies evenly and leans into its curve, and the camera comes round from one side to another and keeps its distance', () => {
  const s = { seconds: 10, fov: 40, fly: [[0, 50, 0], [0, 50, -50], [50, 50, -100]], chase: { from: [90, 4, 1], to: [45, 8, 2], by: 0.5 } }, flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]);
  const at = t => flyingAt(s, t), step = [1, 4, 8].map(t => flat(at(t).position, at(t + 0.5).position)); assert.ok(Math.max(...step) / Math.min(...step) < 1.02, `${step}`);
  near(at(0).heading, 0, 0.15); assert.ok(at(5).turning < 0 && at(5).lean < 0, 'to the right'); // the walker's headings grow to the left
  for (const [t, back, up] of [[0, 4, 1], [5, 8, 2], [10, 8, 2]]) { const p = shotPose(s, t), f = at(t).position; near(flat(p.position, f), back, 1e-6); near(p.position[1] - f[1], up, 1e-6); }
  const p = shotPose(s, 0); assert.ok(p.target[0] > p.position[0]); near(p.target[2], p.position[2], 1e-6); // it looks east
  assert.deepEqual(shotPose({ ...s, still: 0.5 }, 0, true), shotPose(s, 5));
});
