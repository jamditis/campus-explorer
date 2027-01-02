import { test } from 'node:test';
import assert from 'node:assert/strict';
import { TERRAZZO, terrazzoPixels } from '../viewer/terrazzo-math.js';

const p = terrazzoPixels(), n = TERRAZZO.px, at = (x, y) => p[(((y + n) % n) * n + ((x + n) % n)) * 4];

test('terrazzo: a mid-grey mean, level, with dark and light chips', () => {
  let sum = 0, dark = 0, light = 0;
  for (let i = 0; i < p.length; i += 4) { sum += p[i]; dark += p[i] < 120; light += p[i] > 190; assert.equal(p[i + 3], 200); }
  const all = n * n, mean = sum / all;
  assert.ok(mean > 150 && mean < 168, `the mean is ${mean}`);
  assert.ok(dark / all > 0.02 && dark / all < 0.15, `dark ${dark / all}`);
  assert.ok(light / all > 0.01 && light / all < 0.15, `light ${light / all}`);
});

test('terrazzo: no part of the floor is lighter than another, so that no repeat shows', () => {
  const means = [];
  for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) { let s = 0; for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) s += at(64 * i + x, 64 * j + y); means.push(s / 4096); }
  assert.ok(Math.max(...means) - Math.min(...means) < 6, `${Math.min(...means)} to ${Math.max(...means)}`);
});

test('terrazzo: the tile has no seam', () => {
  const step = x => { let s = 0; for (let y = 0; y < n; y++) s += Math.abs(at(x, y) - at(x - 1, y)); return s / n; };
  const inside = (step(100) + step(200) + step(300)) / 3;
  assert.ok(step(0) < 1.3 * inside, `${step(0)} beside ${inside}`);
});
