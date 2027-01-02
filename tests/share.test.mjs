// The ground steps on several cores (tools/web-export/share.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { dealt } from '../tools/web-export/share.mjs';

test('each file has one share, the shares are about as large as each other, and each is one part of the campus', () => {
  const files = Array.from({ length: 200 }, (_, i) => ({ name: `sw_x_t_${i % 7 - 3}_${i % 20 - 9}.glb`, size: 1000 + (i * 7919) % 5000 })), to = dealt(files, 4), sums = [0, 0, 0, 0], rows = [new Set(), new Set(), new Set(), new Set()];
  to.forEach((k, i) => { assert.ok(k >= 0 && k < 4); sums[k] += files[i].size; rows[k].add(i % 20); });
  assert.ok(Math.max(...sums) - Math.min(...sums) <= 2 * 6000); assert.deepEqual(dealt(files, 4), to); assert.ok(rows.every(r => r.size <= 7), 'a quarter of the rows, and one that two share');
  const few = ['a.glb', 'b_t_0_0.glb', 'c_t_0_1.glb'].map(name => ({ name, size: 5 })); assert.deepEqual(dealt(few, 1), [0, 0, 0]); assert.ok(dealt(few, 5).every(k => k >= 0 && k < 5), 'more shares than files');
});
