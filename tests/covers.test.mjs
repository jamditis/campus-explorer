// The iron covers lean as the ground they lie in does (tools/web-export/covers.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';

const skip = !existsSync(new URL('../tools/web-export/node_modules/@gltf-transform', import.meta.url)) && 'the export\'s node tools are not installed';
const box = (w, d, z) => [-0.05, 0.012].flatMap(h => [[-w, -d, z + h], [w, -d, z + h], [w, d, z + h], [-w, d, z + h]]);
const near = (got, want) => got.forEach((z, i) => assert.ok(Math.abs(z - want[i]) < 1e-6, `${z} for ${want[i]}`));

test('a level cover on a slope comes to lie 12 mm over it at each corner, and then it stays', { skip }, async () => {
  const { leaning, turned } = await import('../tools/web-export/covers.mjs'), ground = (x, y) => [100 + 0.1 * x - 0.05 * y], pts = box(0.4, 0.3, 100), z = leaning(pts, ground);
  near(z, pts.map(([x, y], i) => ground(x, y)[0] + (i < 4 ? -0.05 : 0.012)));
  near(z.by, [0.1, -0.05]); const l = Math.hypot(0.1, 1, 0.05); near(turned([0, 1, 0], z.by), [-0.1 / l, 1 / l, -0.05 / l]); // the light turns with it
  assert.equal(leaning(pts.map(([x, y], i) => [x, y, z[i]]), ground), null);
});

test('a kerb at one edge does not tip it, and where no ground is known it stays', { skip }, async () => {
  const { leaning } = await import('../tools/web-export/covers.mjs'), pts = box(0.4, 0.3, 100);
  assert.equal(leaning(pts, x => [x > 0.35 ? 100.15 : 100]), null);
  assert.equal(leaning(pts, () => []), null);
  assert.equal(leaning(pts, () => [98]), null, 'a floor two metres below is not its ground');
});

test('two covers of one mesh are two pieces', { skip }, async () => {
  const { piecesOf } = await import('../tools/web-export/covers.mjs');
  assert.equal(piecesOf([[0, 0, 0], [1, 0, 0], [0, 1, 0], [5, 0, 0], [6, 0, 0], [5, 1, 0]], [0, 1, 2, 3, 4, 5]).length, 2);
});
