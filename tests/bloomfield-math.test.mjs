import test from 'node:test';
import assert from 'node:assert/strict';
import { awayFrom, beginWith } from '../viewer/bloomfield-math.js';

const at = (x, z) => ({ file: `${x}_${z}`, at: [x, z] });

test('the distance to a square is to its nearest edge, and nothing for one who stands in it', () => {
  assert.equal(awayFrom(at(0, 0), 30, -70), 0);
  assert.equal(awayFrom(at(0, 0), 180, 0), 100);
});
test('the squares round the visitor come first, and all come once, the nearest first', () => {
  const squares = [at(800, 0), at(0, 0), at(160, 0), at(480, 0)], { first, rest } = beginWith(squares, { x: 0, z: 0 });
  assert.deepEqual(first.map(s => s.at[0]), [0, 160]);
  assert.deepEqual(rest.map(s => s.at[0]), [480, 800]);
});
