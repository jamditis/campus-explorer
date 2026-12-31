// Faces in one plane (tools/web-export/oneplane_geom.mjs, settle.mjs): found where they flicker, and put apart when a town is packed.
import test from 'node:test';
import assert from 'node:assert/strict';
import { overlaps } from '../tools/web-export/oneplane_geom.mjs';

/** Two triangles of a level square of `s` metres round (x, y) at `z`, looking up, or down with `s` below nothing. */
const level = (x, y, z, s) => { const a = Math.abs(s) / 2, p = [[x - a, y - a, z], [x + a, y - a, z], [x + a, y + a, z], [x - a, y + a, z]], o = s > 0 ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]; return o.flatMap(i => p[i]); };
const area = (...faces) => overlaps(Float64Array.from(faces.flatMap(f => f[0])), faces.flatMap(f => [f[1], f[1]])).reduce((s, o) => s + o.area, 0);

test('two faces of different looks in one plane are found with the area they share, across the cells of the search', () => {
  assert.ok(Math.abs(area([level(4, 4, 1, 3), 0], [level(5, 4, 1.002, 3), 1]) - 6) < 1e-9);
  assert.ok(Math.abs(area([level(0, 0, 1, 20), 0], [level(1, 1, 1, 10), 1]) - 100) < 1e-6);
});

test('two faces on either side of the border of a cell are found, once', () => {
  assert.ok(Math.abs(area([level(2, 2, 3.999, 2), 0], [level(2, 2, 4.001, 2), 1]) - 4) < 1e-9);
  assert.ok(Math.abs(area([level(2, 2, -0.001, 2), 0], [level(2, 2, 0.001, 2), 1]) - 4) < 1e-9);
});

test('one look, faces apart, faces that look away from each other and faces side by side do not count', () => {
  assert.equal(area([level(4, 4, 1, 3), 0], [level(4, 4, 1, 3), 0]), 0);
  assert.equal(area([level(4, 4, 1, 3), 0], [level(4, 4, 1.02, 3), 1]), 0);
  assert.equal(area([level(4, 4, 1, 3), 0], [level(4, 4, 1, -3), 1]), 0);
  assert.equal(area([level(4, 4, 1, 3), 0], [level(7, 4, 1, 3), 1]), 0);
});

test('what a third face hides does not count', () => {
  assert.equal(area([level(6, 6, 1, 2), 0], [level(6, 6, 1, 2), 1], [level(6, 6, 1.3, 3.9), 2]), 0);
});
