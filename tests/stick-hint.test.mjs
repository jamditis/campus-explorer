// When the hint of the move stick comes for a visitor who has not walked yet.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { FIRST_S, AGAIN_S, hintDue } from '../viewer/stick-hint-math.js';
import { IDLE_SECONDS } from '../viewer/cinema-math.js';

test('it comes soon after the walker stands, and then only for one who has been still for a while', () => {
  assert.deepEqual([hintDue(FIRST_S - 0.1, 0), hintDue(FIRST_S, 0), hintDue(FIRST_S, 1), hintDue(AGAIN_S, 1), hintDue(AGAIN_S, 5)], [false, true, false, true, true]);
});
test('the second time comes before the film would', () => { assert.ok(AGAIN_S < IDLE_SECONDS); });
