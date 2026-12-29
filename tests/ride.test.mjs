// The hidden train ride's maths (viewer/ride-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { boardingTrain, berths, carDistance, newarkTrain, pulled, watchedTrain, STOPS } from '../viewer/ride-math.js';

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

test('the train at Newark stands with its doors open to the platform, and then pulls away without a jump', () => {
  const still = newarkTrain(240); assert.deepEqual([still.s, still.speed, still.at, still.doors], [240, 0, 'newark', { side: 'left', open: 1 }]);
  assert.equal(newarkTrain(240).run, newarkTrain(240, 3).run, 'one run: trains.js remembers what it last drew by it');
  const shut = newarkTrain(240, -1); assert.deepEqual([shut.s, shut.speed, shut.at, shut.doors], [240, 0, null, null], 'a second before it leaves');
  let last = pulled(0); assert.deepEqual(last, { s: 0, v: 0 });
  for (let t = 0.1; t < 60; t += 0.1) { const now = pulled(t); assert.ok(now.v >= last.v && now.v - last.v < 0.06, `speed at ${t} s`); assert.ok(Math.abs(now.s - last.s - (now.v + last.v) * 0.05) < 0.01, `way at ${t} s`); last = now; }
  assert.equal(last.v, 14);
  assert.equal(carDistance([{ x: 0, z: 0 }, { x: 30, z: 4 }], 30, 0), 4);
});

test('watchedTrain: the train that stands at the station the wide view looks at, and at no other', () => {
  const at = name => ({ at: name }), { msu, heights } = STOPS, eye = { x: msu.x - 8, z: msu.z + 140 };
  assert.equal(watchedTrain([at(null), at('heights')], msu, eye), null, 'a train that runs, or stands elsewhere');
  const here = at('msu'); assert.equal(watchedTrain([at('heights'), here], { x: msu.x, z: msu.z + 30 }, eye), here);
  assert.equal(watchedTrain([here], { x: msu.x + 90, z: msu.z }, eye), null, 'the view looks past the station');
  assert.equal(watchedTrain([here], msu, { x: msu.x, z: msu.z + 900 }), null, 'from far away');
  assert.equal(watchedTrain([here], heights, heights), null); assert.equal(watchedTrain(undefined, msu, eye), null);
});
