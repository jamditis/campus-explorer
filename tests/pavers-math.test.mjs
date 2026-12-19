import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PAVER, paverPixels } from '../viewer/pavers-math.js';

test('paver tile: mid-grey mean, darker joints, block tones within the spread', () => {
  const p = paverPixels(), n = PAVER.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 150 && mean < 170, `mean ${mean}`); // look.js scales every texture by 2.7 (sRGB 160 ~ linear 0.37)
  const at = (x, y) => p[(y * n + x) * 4];
  assert.ok(at(1, 1) < 125 && p[3] < 100, 'a joint is darker and low'); // the tile starts on a joint corner
  const blocks = [];
  for (let row = 0; row < 16; row++) blocks.push(at(48, row * 32 + 16)); // centre of a block, one per row
  for (const b of blocks) assert.ok(b >= 164 * 0.92 && b <= 164 * 1.08, `block ${b}`); // spread plus grain
  assert.ok(new Set(blocks).size > 4, 'blocks vary in tone');
});
