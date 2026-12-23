import test from 'node:test';
import assert from 'node:assert/strict';
import { leafFactor, GREEN } from '../tools/web-export/leaf_tint.mjs';

const near = (a, b, eps = 1e-6) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < eps, `${a} is not ${b}`));

test('a scripted plant keeps the colour its plan gives, whatever the picture on its cards', () => {
  const red = [0.15, 0.03, 0.028], avg = [0.78, 0.77, 0.76];
  near(leafFactor('SW_foliage_clump_red', red, avg).map((f, i) => f * avg[i]), red);
});

test('a tree keeps the brightness of the summer green and takes a third of its own hue', () => {
  const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  const avg = [0.2, 0.3, 0.1], got = leafFactor('Leaf_RedMaple_v2', [0.3, 0.1, 0.05], avg).map((v, i) => v * avg[i]);
  assert.ok(Math.abs(lum(got) - lum(GREEN)) < 1e-6 && got[0] > GREEN[0] && got[1] < GREEN[1], String(got));
  near(leafFactor('Leaf_Any', GREEN, avg).map((v, i) => v * avg[i]), GREEN);
});

test('a factor never passes 1, which glTF does not allow', () => {
  assert.deepEqual(leafFactor('SW_foliage_clump_f3f1ec_twig', [0.9, 0.88, 0.84], [0.5, 0.5, 0.5]), [1, 1, 1]);
});
