import test from 'node:test';
import assert from 'node:assert/strict';
import { arrivalFaults, carFaults, tripFaults } from '../tools/viewer-test/visit-rule.mjs';

const view = (more = {}) => ({ place: 'town', mode: 'walk', film: false, car: false, seen: true, eye: [50, 2.6, 3], up: 1.6, train: false, ...more });
const scene = view({ mode: 'orbit', film: true, up: 20, train: true }), end = { place: 'town', mode: 'walk', feet: 0, free: true, stop: 'station', travelling: false, x: 50, z: 3 };
const trip = (last = {}, more = {}) => tripFaults({ samples: [scene], end: { ...end, ...last }, to: 'town', ...more }).join('\n');
const first = (s = {}, last = {}, goal = null) => arrivalFaults({ samples: [view({ seen: false, up: 90 }), view(s)], end: { ...end, stop: null, ...last }, to: 'town', goal }).join('\n');

test('train doors over a view are a fault wherever they are, and so is the inside of a car over a covered one', () => {
  assert.match(carFaults([view({ car: true })], false).join(), /train doors are on the view in town, on foot, at 50 3/); assert.match(carFaults([view({ car: true, mode: 'orbit' })], false).join(), /train doors/);
  assert.match(carFaults([view({ car: true, seen: false })], true).join(), /inside of a car/);
  assert.deepEqual(carFaults([view({ car: true, seen: false })], false), []); assert.deepEqual(carFaults([view(), scene], true), []);
  assert.match(trip({}, { samples: [scene, view({ car: true })] }), /train doors/); assert.match(first({ car: true }), /train doors/);
});
test('a trip to a town shows its train in a scene and ends on foot on a platform', () => {
  assert.equal(trip(), ''); assert.equal(trip({ free: false }), '');
  assert.match(trip({}, { samples: [{ ...scene, train: false }] }), /no scene/); assert.match(trip({}, { samples: [view()] }), /no scene/);
  assert.match(trip({ place: 'elsewhere' }), /not in town/); assert.match(trip({ travelling: true }), /still on the way/); assert.match(trip({ mode: 'orbit' }), /not on foot/);
  assert.match(trip({ feet: 12 }), /feet are 12\.0 m/); assert.match(trip({ feet: null }), /over no ground/); assert.match(trip({ stop: null }), /not end on a platform/);
});
test('a trip to a place ends there, on the ground when it is on foot', () => {
  const goal = { x: 60, z: 3 }, samples = [];
  assert.equal(trip({ stop: null, mode: 'orbit' }, { goal, samples }), ''); assert.match(trip({ x: 500 }, { goal, samples }), /440 m from the place/);
  assert.match(trip({ feet: 9 }, { goal, samples }), /feet are 9\.0 m/); assert.match(trip({ free: false }, { goal, samples }), /in a wall/);
});
test('a first visit begins at the height of a person, outdoors, near the place that was asked for', () => {
  assert.equal(first(), ''); assert.match(first({ mode: 'orbit', up: 90 }), /the eye 90\.0 m over the ground/); assert.match(first({ up: null }), /over no ground/);
  assert.match(first({}, { mode: 'orbit' }), /not on foot/); assert.match(first({}, { free: false }), /in a wall/); assert.match(first({}, { place: 'elsewhere' }), /ends in elsewhere/); assert.match(first({}, {}, { x: 500, z: 3 }), /450 m from/);
});
