// What stands on the view while it is on: the order of importance, and how many at once.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { OUT, ROOM, standing } from '../viewer/out-math.js';

test('the directions stand first, and the position under them', () => {
  assert.deepEqual(standing('top', new Set(['compass', 'follow', 'way'])), ['way', 'follow']);
});
test('one that waits comes when there is room again', () => {
  assert.deepEqual(standing('top', new Set(['compass', 'follow'])), ['follow', 'compass']);
});
test('each place has its own', () => {
  assert.deepEqual([standing('bottom', new Set(['tour', 'way'])), standing('top', new Set())], [['tour'], []]);
});
test('no two in one place are as important as each other, and each place has room', () => {
  const at = Object.values(OUT).map(r => `${r.place} ${r.order}`); assert.equal(new Set(at).size, at.length);
  for (const r of Object.values(OUT)) assert.ok(ROOM[r.place] > 0);
});
