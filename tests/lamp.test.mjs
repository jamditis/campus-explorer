import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nearestLamps, onePerPost } from '../viewer/lamp-math.js';

const row = xs => xs.flatMap(x => [x, 4, 0]);

test('nearestLamps: the n nearest, nearest first', () => {
  const got = nearestLamps(row([30, -5, 12, 2, -40]), 0, 4, 0, 3);
  assert.deepEqual(got.map(l => l.i), [3, 1, 2]);
});

test('nearestLamps: a lamp fades out as it nears the next one left out, and toward the reach', () => {
  const [a, b] = nearestLamps(row([2, 20, 24]), 0, 4, 0, 2);
  assert.equal(a.w, 1);
  assert.equal(b.w, 0.5); // 4 m short of the third lamp, fade 8 m
  const [far] = nearestLamps(row([56]), 0, 4, 0, 4);
  assert.equal(far.w, 0.5); // 4 m inside the 60 m reach
  assert.deepEqual(nearestLamps(row([61, -70]), 0, 4, 0, 4), []);
});

test('nearestLamps: fewer lamps than lights', () => {
  assert.deepEqual(nearestLamps(row([3]), 0, 4, 0, 4), [{ i: 0, w: 1 }]);
  assert.deepEqual(nearestLamps([], 0, 0, 0, 4), []);
});

test('onePerPost: the parts of one post become one point at the highest', () => {
  // post and glass of one lamp, and a second lamp 15 m away
  assert.deepEqual(onePerPost([0, 3.6, 0, 0.1, 4.1, 0, 15, 3.6, 0]), [0, 4.1, 0, 15, 3.6, 0]);
  assert.deepEqual(onePerPost([]), []);
});
