import { test } from 'node:test';
import assert from 'node:assert/strict';
import { standing } from '../tools/viewer-test/standing.mjs';

const at = (...l) => l.map(([y, name]) => ({ y, name }));

test('open ground: the top surface only, not the ground buried under it', () => {
  assert.deepEqual(standing(at([10, 'walk'], [9.9, 'lawn'], [6, 'skirt'])), [10]);
  assert.deepEqual(standing([]), []);
});

test('under a bridge the road below it counts, its girders do not', () => {
  assert.deepEqual(standing(at([86, 'SW_ground_asphalt'], [85.7, 'SW_bridge_interchange'], [84.4, 'SW_bridge_interchange'], [79, 'SW_ground_asphalt'], [78.9, 'lawn'])), [86, 79]);
});

test('a roof is no bridge: the floor under it is not tried', () => {
  assert.deepEqual(standing(at([20, 'Hall_roof'], [10, 'walk'])), [20]);
});

test('the gap between two decks has only their barriers over it', () => {
  assert.deepEqual(standing(at([86.05, 'SW_barriers_interchange_3_7_UNVERIFIED'], [85.8, 'SW_barriers_interchange_3_7_UNVERIFIED'], [78.9, 'SW_road_paint'])), [86.05, 78.9]);
});
