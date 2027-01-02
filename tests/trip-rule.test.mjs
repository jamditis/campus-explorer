import test from 'node:test';
import assert from 'node:assert/strict';
import { nearestTrack, tripFaults } from '../tools/viewer-test/trip-rule.mjs';

const routes = { line: { points: [0, 0, 0, 100, 0, 0, 200, 0, 0] } }, places = { town: [50, 1, 3] }; // the track runs along x, the platform lies beside it
const row = (phase, more = {}) => ({ phase, place: 'town', doors: null, eye: [50, 2.6, 3], look: [0, 1], ...more });
const trip = (doors = {}, phases = ['leaves', 'rides', 'brakes', 'stands', 'opens']) => tripFaults({ log: [...phases.map(p => row(p, p === 'opens' ? { doors: {}, ...doors } : {})), row(null)], to: 'town', places, routes });

test('a trip whose doors open at the platform has no fault', () => { assert.deepEqual(trip(), []); });
test('doors beside the platform, over it, far from a track or on it are faults', () => {
  assert.match(trip({ eye: [60, 2.6, 3] }).join(), /10\.0 m beside/);
  assert.match(trip({ eye: [50, 9, 3] }).join(), /8\.0 m over/);
  assert.match(trip({ eye: [50, 2.6, 30] }).join(), /30\.0 m from a track/);
  assert.match(trip({ eye: [50, 2.6, 0.5] }).join(), /0\.5 m from a track/);
});
test('a look along the track or to it is a fault', () => {
  assert.match(trip({ look: [1, 0] }).join(), /not square/);
  assert.match(trip({ look: [0, -1] }).join(), /goes to the track/);
});
test('a trip without its doors, in another order or to another town is a fault', () => {
  assert.match(trip({}, ['leaves', 'rides', 'brakes', 'stands']).join(), /not leaves, rides, brakes, stands, opens/);
  assert.match(trip({}, ['rides', 'leaves', 'brakes', 'stands', 'opens']).join(), /the trip went rides/);
  assert.match(trip({ doors: null }).join(), /no place of them/);
  assert.match(trip({ place: 'elsewhere' }).join(), /not in town/);
});
test('the nearest track point lies on a segment, not beyond its end', () => { assert.equal(nearestTrack(routes, 203, 4).d, 5); });
