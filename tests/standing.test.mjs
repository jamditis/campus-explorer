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

test('the floor of an open arcade counts under its roof and ceiling', () => {
  assert.deepEqual(standing(at([136.1, 'SW_Kasser_theater_arcades_front_roof_1'], [135.4, 'SW_Kasser_theater_arcades_front_ceiling'], [131.8, 'SW_Kasser_entry_access_floor_2'], [131.5, 'lawn'])), [136.1, 131.8]);
});

test('the gap between two decks has only their barriers over it', () => {
  assert.deepEqual(standing(at([86.05, 'SW_barriers_interchange_3_7_UNVERIFIED'], [85.8, 'SW_barriers_interchange_3_7_UNVERIFIED'], [78.9, 'SW_road_paint'])), [86.05, 78.9]);
});
