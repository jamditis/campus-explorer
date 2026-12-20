import test from 'node:test';
import assert from 'node:assert/strict';
import { createHold } from '../viewer/hold.js';

test('a closed hold keeps work in order until it opens; an open one runs it at once', () => {
  const done = [], hold = createHold(true);
  hold.run(() => done.push(1)); hold.run(() => { done.push(2); hold.run(() => done.push(3)); });
  assert.deepEqual(done, []);
  hold.open(); assert.deepEqual(done, [1, 2, 3]); // work asked for while it opens runs too
  hold.open(); assert.deepEqual(done, [1, 2, 3]); // once
  hold.close(); hold.run(() => done.push(4)); assert.deepEqual(done, [1, 2, 3]);
  hold.open(); assert.deepEqual(done, [1, 2, 3, 4]);
});
