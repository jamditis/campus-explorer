import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BRICK, PAVER, paverPixels } from '../viewer/pavers-math.js';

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

test('brick tile: mid-grey mean, 12 x 36 running bond, lighter joints', () => {
  const p = paverPixels(BRICK), n = BRICK.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 155 && mean < 165, `mean ${mean}`);
  const joint = (x, y) => p[(y * n + x) * 4 + 3] < 100; // alpha is height: joints are low
  const courses = [], heads = [];
  for (let y = 0; y < n; y++) if (joint(10, y) && !joint(10, (y + n - 1) % n)) courses.push(y);
  for (let x = 0; x < n; x++) if (joint(x, 8) && !joint((x + n - 1) % n, 8)) heads.push(x);
  assert.equal(courses.length, 36);
  assert.equal(heads.length, 12);
  assert.ok(!joint(heads[0], 24), 'the next course is half a brick along');
  assert.ok(joint((heads[0] + 24) % n, 24));
  assert.ok(Math.abs(BRICK.size / 36 - 0.0677) < 0.0005); // three courses to 8 inches
});
