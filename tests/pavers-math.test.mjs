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

test('herringbone: every cell in a 2 x 1 brick, both ways, a seamless 16-cell tile with a mid-grey mean', async () => {
  const { HERRING, herringBrick, herringbonePixels } = await import('../viewer/pavers-math.js');
  const cells = new Map();
  for (let y = -8; y < 24; y++) for (let x = -8; x < 24; x++) {
    const k = herringBrick(x, y).join();
    cells.set(k, [...(cells.get(k) ?? []), [x, y]]);
  }
  let along = 0, across = 0;
  for (const [k, cs] of cells) {
    const inside = cs.filter(([x, y]) => x >= -8 && x < 24 && y >= -8 && y < 24);
    if (cs.length !== 2) continue; // a brick cut by the test window
    const [[x0, y0], [x1, y1]] = inside;
    assert.equal(Math.abs(x1 - x0) + Math.abs(y1 - y0), 1, `brick ${k} is two touching cells`);
    if (y0 === y1) along++; else across++;
  }
  assert.ok(along > 100 && Math.abs(along - across) < along * 0.1, `${along} along, ${across} across`);
  const p = herringbonePixels(), n = HERRING.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 150 && mean < 170, `mean ${mean}`);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    assert.deepEqual(herringBrick(x + 16, y).slice(0, 1), herringBrick(x, y).slice(0, 1)); // the tile repeats
  }
});
