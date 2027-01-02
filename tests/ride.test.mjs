// The hidden train ride's maths (viewer/ride-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { boardingTrain, berths, watchedTrain, STOPS } from '../viewer/ride-math.js';

test('boardingTrain: only a train standing at a stop, and only when the walker is near a car', () => {
  const cars = t => t.cars;
  const standing = { at: 'msu', cars: [{ x: 0, z: 0 }, { x: 0, z: 20 }] };
  const moving = { at: null, cars: [{ x: 0, z: 0 }] };
  const heights = { at: 'heights', cars: [{ x: 100, z: 0 }] };
  assert.equal(boardingTrain([moving], 0, 0, cars), null);
  assert.equal(boardingTrain([standing, heights], 100, 5, cars), heights);
  assert.deepEqual(Object.keys(STOPS), ['msu', 'heights'], 'the names trains-math.js gives them');
  assert.equal(boardingTrain([standing], 0, 0, cars), standing);
  assert.equal(boardingTrain([standing], 40, 40, cars), null);
  assert.equal(boardingTrain([standing], 3, 20, cars), standing);
});

test('berths: where a train would stand at every stop of the tracks, so the platform is known with no train there', () => {
  const routes = Object.fromEntries(['inMain', 'outYard'].map((name, i) => [name, { name, stops: { msu: { at: 100 + i }, heights: { at: 200 + i } } }]));
  const all = berths(routes, ({ route, s }) => [{ x: s, z: route === 'inMain' ? 0 : 10 }]);
  assert.deepEqual(all.map(b => [b.at, b.cars[0]]), [['msu', { x: 100, z: 0 }], ['heights', { x: 200, z: 0 }], ['msu', { x: 101, z: 10 }], ['heights', { x: 201, z: 10 }]]);
  const at = (x, z) => boardingTrain(all, x, z, b => b.cars)?.at ?? null;
  assert.deepEqual([at(105, 4), at(196, 4), at(150, 4)], ['msu', 'heights', null]);
});

test('watchedTrain: the train that stands at the station the wide view looks at, and at no other', () => {
  const at = name => ({ at: name }), { msu, heights } = STOPS, eye = { x: msu.x - 8, z: msu.z + 140 };
  const stations = Object.fromEntries(Object.entries(STOPS).map(([k, { x, y, z }]) => [k, { target: [x, y, z] }])), watched = (...a) => watchedTrain(...a, stations);
  assert.equal(watched([at(null), at('heights')], msu, eye), null, 'a train that runs, or stands elsewhere');
  const here = at('msu'); assert.equal(watched([at('heights'), here], { x: msu.x, z: msu.z + 30 }, eye), here);
  assert.equal(watched([here], { x: msu.x + 90, z: msu.z }, eye), null, 'the view looks past the station');
  assert.equal(watched([here], msu, { x: msu.x, z: msu.z + 900 }), null, 'from far away');
  assert.equal(watched([here], heights, heights), null); assert.equal(watched(undefined, msu, eye), null);
});
