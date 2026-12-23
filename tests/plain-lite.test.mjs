import { test } from 'node:test';
import assert from 'node:assert/strict';
import { keepFaces, keepLamps, pick } from '../tools/web-export/plainlite.mjs';

// four vertices: a wall that goes (even number), one that stays (odd), a mast, a row that stays
const life = Uint8Array.from([128, 90, 60, 40, 64, 90, 60, 41, 255, 0, 0, 78, 240, 60, 100, 7]);

test('phones keep what is marked and every mast, in the order it is drawn in', () => {
  const index = Uint32Array.from([3, 3, 3, 0, 0, 0, 2, 2, 2, 1, 1, 1]);
  assert.deepEqual([...keepFaces(index, life)], [3, 3, 3, 2, 2, 2, 1, 1, 1]);
  assert.equal(keepFaces(index, life).constructor, Uint32Array);
});

test('and the lamps marked, with their places', () => {
  const lamp = Uint8Array.from([1, 1, 1, 90, 2, 2, 2, 91, 3, 3, 3, 201]);
  assert.deepEqual(keepLamps(lamp), [1, 2]);
  assert.deepEqual([...pick(Uint16Array.from([0, 0, 0, 5, 6, 7, 8, 9, 10]), 3, [1, 2])], [5, 6, 7, 8, 9, 10]);
});
