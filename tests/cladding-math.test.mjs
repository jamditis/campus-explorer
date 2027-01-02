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

test('the tabs of a course go on over the side of the picture as they stand inside it', () => {
  const { px, size, tab, course } = SHINGLE, pix = shinglePixels(), high = px / Math.round(size / course), wide = px * tab / size;
  for (let row = 0; row < px / high; row++) {
    const rows = Array.from({ length: Math.floor(high / 2) }, (_, k) => Math.floor((row + 0.2) * high) + k), at = Array.from({ length: px }, (_, x) => mean(rows.map(y => pix[(y * px + x) * 4]))), dark = mean(at) - 5;
    const near = Array.from({ length: Math.floor(wide * 0.6) }, (_, k) => k + 1), slots = at.flatMap((v, x) => (v < dark && near.every(k => v <= at[(x + k) % px] && v < at[(x + px - k) % px]) ? [x] : [])), gaps = slots.map((x, k) => ((slots[k + 1] ?? slots[0] + px) - x));
    assert.ok(slots.length > 1); for (const gap of gaps) assert.ok(Math.abs(gap - wide) <= 3, `course ${row}: ${gap} pixels, not ${wide}`);
  }
});
test('shingles lie in courses, whole ones to the tile, and every second one half a tab aside', () => {
  const pix = shinglePixels(), { px, size, course, tab } = SHINGLE, rows = Math.round(size / course), high = px / rows, row = y => mean(pix.subarray(y * px * 4, (y + 1) * px * 4));
  assert.equal(px % rows, 0); assert.equal(rows % 2, 0); assert.equal(Number.isInteger(size / tab) || Math.abs(size / tab - Math.round(size / tab)) < 1e-9, true);
  for (let k = 0; k < rows; k++) assert.ok(row((k + 1) * high - 1) < row(k * high + high / 2) - 20, `course ${k} has shade under the next`);
  const slot = k => { let best = 0, least = Infinity; for (let x = 0; x < px * tab / size; x++) { let s = 0; for (let y = 0; y < high - 4; y++) for (let t = x; t < px; t += px * tab / size) s += pix[((k * high + y) * px + Math.round(t)) * 4]; if (s < least) { least = s; best = x; } } return best; };
  assert.ok(Math.abs(Math.abs(slot(0) - slot(1)) - px * tab / size / 2) <= 1, `slots at ${slot(0)} and ${slot(1)}`);
});
