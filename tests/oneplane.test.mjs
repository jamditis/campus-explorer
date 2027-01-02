// Faces in one plane (tools/web-export/oneplane_geom.mjs, settle.mjs): found where they flicker, and put apart when a town is packed.
import test from 'node:test';
import assert from 'node:assert/strict';
import { overlaps } from '../tools/web-export/oneplane_geom.mjs';
import { settle } from '../tools/web-export/settle.mjs';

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

/** A document of level pieces [material's name, x0, y0, x1, y1, z], as settle.mjs reads it, and the heights of each piece's corners. */
function sheets(...pieces) {
  const nodes = pieces.map(([name, x0, y0, x1, y1, z]) => {
    let pos = Float32Array.from([[x0, y0], [x1, y0], [x1, y1], [x0, y1]].flatMap(([x, y]) => [x, z, -y])); const ix = Uint32Array.from([0, 1, 2, 0, 2, 3]);
    const place = { getArray: () => pos, setArray: a => { pos = a; } }, prim = { getAttribute: k => k === 'POSITION' ? place : null, getIndices: () => ({ getArray: () => ix }), getMaterial: () => ({ getName: () => name }) };
    return { getMesh: () => ({ listPrimitives: () => [prim] }), getExtension: () => null, getWorldMatrix: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], heights: () => [1, 4, 7, 10].map(k => +pos[k].toFixed(4)) };
  });
  return { doc: { getRoot: () => ({ listNodes: () => nodes }) }, heights: () => nodes.map(q => q.heights()) };
}

test('the ground stays whole when a slab lies in its plane: the slab goes back, and what lies on the ground comes forward', () => {
  const at = sheets(['walk_squares', 0, 0, 2, 2, 1], ['city_lawn', 2, 0, 4, 2, 1], ['station_terrace', 1, -9, 9, 9, 0.999], ['tactile_plate', 0.5, 0.5, 0.9, 0.9, 1]);
  settle(at.doc);
  const [walk, lawn, slab, plate] = at.heights();
  for (const z of [...walk, ...lawn]) assert.equal(z, 1);
  for (const z of slab) assert.ok(z <= 0.9921, `${z}`);
  for (const z of plate) assert.ok(z >= 1.0079, `${z}`);
});

test('a narrow face at a small angle to the one behind it is put apart, before the packed grid makes the two one plane', () => {
  // two upright strips that cross at 1.4 degrees, as the ends of two walls do at a corner
  const strip = (x0, y0, x1, y1) => [x0, y0, 0, x1, y1, 0, x1, y1, 1, x0, y0, 0, x1, y1, 1, x0, y0, 1];
  const t = 1.4 * Math.PI / 180, faces = [strip(1, 1, 1.2, 1), strip(1, 0.9995, 1 + 0.2 * Math.cos(t), 0.9995 + 0.2 * Math.sin(t))];
  const docs = faces.map((f, k) => {
    let pos = Float32Array.from([0, 1, 2, 5].flatMap(i => [f[i * 3], f[i * 3 + 2], -f[i * 3 + 1]])); const ix = Uint32Array.from([0, 1, 2, 0, 2, 3]);
    const prim = { getAttribute: a => a === 'POSITION' ? { getArray: () => pos, setArray: v => { pos = v; } } : null, getIndices: () => ({ getArray: () => ix }), getMaterial: () => ({ getName: () => `wall_${k}` }) };
    const node = { getMesh: () => ({ listPrimitives: () => [prim] }), getExtension: () => null, getWorldMatrix: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1] };
    return { getRoot: () => ({ listNodes: () => [node] }) };
  });
  assert.ok(settle(docs).moved > 0);
});
