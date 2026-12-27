// The hidden train ride's maths (viewer/ride-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { boardingTrain, berths, nearReturn, ridePose, easeRide, BOARD_M, STOPS } from '../viewer/ride-math.js';

test('boardingTrain: only a train standing at one of the stops, and only when the walker is near a car', () => {
  const cars = t => t.cars;
  const standing = { at: 'msu', cars: [{ x: 0, z: 0 }, { x: 0, z: 20 }] };
  const moving = { at: null, cars: [{ x: 0, z: 0 }] };
  const heights = { at: 'heights', cars: [{ x: 100, z: 0 }] }, falls = { at: 'falls', cars: [{ x: 0, z: 0 }] };
  assert.equal(boardingTrain([moving, falls], 0, 0, cars), null);
  assert.equal(boardingTrain([standing, heights], 100, 5, cars), heights);
  assert.deepEqual(Object.keys(STOPS), ['msu', 'heights'], 'the names trains-math.js gives them');
  assert.equal(boardingTrain([standing], 0, 0, cars), standing);
  assert.equal(boardingTrain([standing], 40, 40, cars), null);
  assert.equal(boardingTrain([standing], 3, 20, cars), standing);
});

test('berths: where a train would stand at both stops, on every track, so the platform is known with no train there', () => {
  const routes = Object.fromEntries(['inMain', 'outYard'].map((name, i) => [name, { name, stops: { msu: { at: 100 + i }, heights: { at: 200 + i }, falls: { at: 300 } } }]));
  const all = berths(routes, ({ route, s }) => [{ x: s, z: route === 'inMain' ? 0 : 10 }]);
  assert.deepEqual(all.map(b => [b.at, b.cars[0]]), [['msu', { x: 100, z: 0 }], ['heights', { x: 200, z: 0 }], ['msu', { x: 101, z: 10 }], ['heights', { x: 201, z: 10 }]]);
  const at = (x, z) => boardingTrain(all, x, z, b => b.cars)?.at ?? null;
  assert.deepEqual([at(105, 4), at(196, 4), at(150, 4)], ['msu', 'heights', null]);
});

test('nearReturn: the Broad Street boarding spot', () => {
  const spot = { x: 5, z: -125 };
  assert.equal(nearReturn(5, -125, spot), true);
  assert.equal(nearReturn(5, -125 - BOARD_M, spot), true);
  assert.equal(nearReturn(5, -125 - BOARD_M - 0.1, spot), false);
  assert.equal(nearReturn(0, 0, null), false);
});

test('ridePose: starts beside the train and looks ahead along the ride', () => {
  const at = s => ({ x: 0, y: 10, z: s, yaw: 0 });
  const a = ridePose(0, 100, 40, at), b = ridePose(1, 100, 40, at);
  assert.equal(a.z, 100);
  assert.equal(b.z, 40);
  assert.ok(a.y > 10);
  assert.ok(b.tz < b.z); // looking on toward the end of the ride (s decreases)
});

test('easeRide: stays in 0 to 1 and is still at the ends', () => {
  assert.equal(easeRide(0), 0);
  assert.equal(easeRide(1), 1);
  assert.ok(easeRide(0.5) > 0.4 && easeRide(0.5) < 0.6);
  assert.equal(easeRide(-1), 0);
  assert.equal(easeRide(2), 1);
});
