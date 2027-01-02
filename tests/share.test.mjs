// The ground steps on several cores (tools/web-export/share.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { dealt } from '../tools/web-export/share.mjs';

test('each file has one share, and the shares are about as large as each other', () => {
  const sizes = Array.from({ length: 200 }, (_, i) => 1000 + (i * 7919) % 5000), to = dealt(sizes, 4), sums = [0, 0, 0, 0];
  to.forEach((k, i) => { assert.ok(k >= 0 && k < 4); sums[k] += sizes[i]; });
  assert.ok(Math.max(...sums) - Math.min(...sums) <= Math.max(...sizes)); assert.deepEqual(dealt(sizes, 4), to);
  assert.deepEqual(dealt([5, 5, 5], 1), [0, 0, 0]); assert.equal(new Set(dealt([3, 1, 2], 5)).size, 3, 'more shares than files');
});
