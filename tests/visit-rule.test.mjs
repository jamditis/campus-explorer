import test from 'node:test';
import assert from 'node:assert/strict';
import { allDoors, nearestTrack, tripFaults } from '../tools/viewer-test/visit-rule.mjs';

const routes = { town: [{ points: [0, 0, 0, 100, 0, 0, 200, 0, 0] }] }; // the track runs along x, and the platform lies beside it
const doors = (more = {}) => ({ place: 'town', mode: 'walk', film: true, doors: true, seen: true, eye: [50, 2.6, 3], look: [0, 1], up: 1.6, stop: 'station', train: false, ...more });
const scene = { ...doors(), doors: false, mode: 'orbit', eye: [0, 20, 30], up: 20, stop: null, train: true };
const end = { place: 'town', mode: 'walk', feet: 0, stop: 'station', travelling: false, x: 50, z: 3 };
const trip = (last = {}, { samples = [scene], ...rest } = {}) => tripFaults({ samples, routes, end: { ...end, ...last }, to: 'town', ...rest }).join('\n');

test('doors on a platform are no fault, and neither is a train over a covered view', () => {
  assert.deepEqual(allDoors([doors()], routes), []); assert.deepEqual(allDoors([doors({ seen: false, stop: null, up: 40 })], routes), []);
});
test('doors where no platform is, in the air, far from a track or on it are faults', () => {
  const faults = more => allDoors([doors(more)], routes).join('\n');
  assert.match(faults({ stop: null }), /no platform is there/);
  assert.match(faults({ mode: 'orbit', up: 40 }), /the eye is 40\.0 m over the ground/);
  assert.match(faults({ up: null }), /over no ground/);
  assert.match(faults({ eye: [50, 2.6, 30] }), /30 m away/);
  assert.match(faults({ eye: [50, 2.6, 0.5] }), /nearest track/);
  assert.match(faults({ look: [1, 0] }), /not square/);
  assert.match(faults({ look: [0, -1] }), /goes to the track/);
});
test('a trip to a town shows its train in a scene and ends on foot on a platform', () => {
  assert.equal(trip(), '');
  assert.match(trip({}, { samples: [{ ...scene, train: false }] }), /no scene/); assert.match(trip({}, { samples: [doors()] }), /no scene/);
  assert.match(trip({ place: 'elsewhere' }), /not in town/); assert.match(trip({ mode: 'orbit' }), /not on foot/);
  assert.match(trip({ feet: 12 }), /feet are 12\.0 m/); assert.match(trip({ stop: null }), /not end on a platform/);
});
test('a trip to a place ends there, on the ground when it is on foot', () => {
  const goal = { x: 60, z: 3 }, samples = [];
  assert.equal(trip({ stop: null, mode: 'orbit' }, { goal, samples }), ''); assert.match(trip({ x: 500 }, { goal, samples }), /440 m from the place/);
  assert.match(trip({ feet: 9 }, { goal, samples }), /feet are 9\.0 m/);
});
test('the nearest track point lies on a segment, not beyond its end', () => { assert.equal(nearestTrack(routes.town, 203, 4).d, 5); });
