import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SHINGLE, SIDING, shinglePixels, sidingPixels } from '../viewer/cladding-math.js';

const mean = pix => { let s = 0; for (let i = 0; i < pix.length; i += 4) s += pix[i]; return s / (pix.length / 4); };

test('siding and shingles keep the mid-grey mean look.js expects', () => {
  for (const pix of [sidingPixels(), shinglePixels()]) assert.ok(mean(pix) > 150 && mean(pix) < 170, `mean ${mean(pix)}`);
});

test('boards lie level: whole boards to the tile, each with its shade under the next, and thickest at its foot', () => {
  const pix = sidingPixels(), { px, size, board } = SIDING, row = y => mean(pix.subarray(y * px * 4, (y + 1) * px * 4));
  let shades = 0; for (let y = 0; y < px; y++) if (row(y) < 135 && row((y + px - 1) % px) >= 135) shades++;
  assert.equal(shades, Math.round(size / board));
  assert.ok(pix[3] > pix[Math.floor(px * board / size * 0.8) * px * 4 + 3], 'the foot stands out');
});

test('shingles have no seam where the picture repeats', () => {
  const pix = shinglePixels(), { px } = SHINGLE, jump = (x, z) => { let s = 0; for (let y = 0; y < px; y++) s += Math.abs(pix[(y * px + x) * 4] - pix[(y * px + z) * 4]); return s / px; };
  assert.ok(jump(px - 1, 0) < jump(100, 101) * 1.4);
});
