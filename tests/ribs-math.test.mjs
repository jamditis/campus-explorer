import { test } from 'node:test';
import assert from 'node:assert/strict';
import { RIB, ribPixels } from '../viewer/ribs-math.js';

const px = RIB.px, pix = ribPixels();
const at = (x, y) => pix[(y * px + x) * 4];

test('ribbed tile keeps the mid-grey mean look.js expects', () => {
  let s = 0;
  for (let i = 0; i < pix.length; i += 4) s += pix[i];
  const mean = s / (pix.length / 4);
  assert.ok(mean > 150 && mean < 170, `mean ${mean}`);
});

test('grooves are darker and lower than the rib face, and run vertically', () => {
  const ppm = px / RIB.size, mid = Math.floor(RIB.groove * ppm / 2), face = Math.floor(RIB.pitch * ppm / 2);
  assert.ok(at(mid, 0) < at(face, 0) - 30, 'groove darker');
  assert.ok(pix[(0 * px + mid) * 4 + 3] < pix[(0 * px + face) * 4 + 3], 'groove lower');
  for (const y of [1, 77, px - 1]) assert.equal(at(mid, y), at(mid, 0), 'constant along v');
});

test('two ribs per tile, seamless across the edge', () => {
  let grooves = 0, prev = at(px - 1, 0) < 140;
  for (let x = 0; x < px; x++) { const d = at(x, 0) < 140; if (d && !prev) grooves++; prev = d; }
  assert.equal(grooves, Math.round(RIB.size / RIB.pitch));
});
