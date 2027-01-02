// Wires and rails against the grid that their points are stored on (tools/web-export/lines.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';

const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';
const kit = async () => {
  const need = createRequire(new URL('package.json', tool)), { Document } = need('@gltf-transform/core'), { quantize } = need('@gltf-transform/functions');
  await need('meshoptimizer').MeshoptEncoder.ready;
  return { Document, quantize, ...await import(new URL('lines.mjs', tool)) };
};

/** A square wire of 14 mm along x, `long` metres in spans of 4 m, hanging a little. */
function wire(doc, long, { name = 'Contact wire 0', material = 'copper_wire', x = 0 } = {}) {
  const points = [], normals = [], index = [], half = 0.007, spans = Math.round(long / 4), sides = [[0, 1, 0], [0, 0, 1], [0, -1, 0], [0, 0, -1]];
  for (let s = 0; s < spans; s++) for (const [, ny, nz] of sides) {
    const first = points.length / 3;
    for (const [end, t] of [[0, -1], [1, -1], [1, 1], [0, 1]]) { points.push(x + (s + end) * 4, 6 + 0.1 * Math.sin(s + end) + half * (ny - t * nz), half * (nz + t * ny)); normals.push(0, ny, nz); }
    index.push(first, first + 1, first + 2, first, first + 2, first + 3);
  }
  const make = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(doc.getRoot().listBuffers()[0] ?? doc.createBuffer());
  const prim = doc.createPrimitive().setMaterial(doc.createMaterial(material)).setIndices(make('SCALAR', Uint16Array.from(index)))
    .setAttribute('POSITION', make('VEC3', Float32Array.from(points))).setAttribute('NORMAL', make('VEC3', Float32Array.from(normals)));
  const scene = doc.getRoot().listScenes()[0] ?? doc.createScene(); scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
  return doc;
}

test('the step is that of the numbers in use: 14 bits kept in 16 make steps of 4', { skip }, async () => {
  const { smallestStep } = await kit();
  assert.equal(smallestStep([0, 4, 12, -8, 4]), 4); assert.equal(smallestStep([7, 7]), 0);
});

test('a wire has its own thickness, and what is thick or short is no line', { skip }, async () => {
  const { thicknesses } = await kit(), long = wire(new (await kit()).Document(), 40).getRoot().listMeshes()[0].listPrimitives()[0];
  const [thick] = thicknesses([...long.getAttribute('POSITION').getArray()], long.getIndices().getArray());
  assert.ok(Math.abs(thick - 0.056 / Math.PI) < 1e-4, `${thick}`);
  assert.deepEqual(thicknesses([0, 0, 0, 1, 0, 0, 0, 0.01, 0], [0, 1, 2]), [], 'a metre long');
  assert.deepEqual(thicknesses([0, 0, 0, 10, 0, 0, 0, 10, 0], [0, 1, 2]), [], 'a wide face');
});

test('a long wire on the usual grid is found, a short one is not, and the exact one goes back in its place', { skip }, async () => {
  const { Document, quantize, coarse, put } = await kit(), doc = wire(new Document(), 1200);
  await doc.transform(quantize({ quantizePosition: 14 }));
  const [found, ...more] = coarse(doc);
  assert.equal(more.length, 0); assert.ok(found.step > 0.07 && found.step < 0.08, `${found.step}`);
  const near = wire(new Document(), 40); await near.transform(quantize({ quantizePosition: 14 })); assert.deepEqual(coarse(near), []);
  assert.deepEqual(put(wire(new Document(), 1200), doc), ['copper_wire']);
  assert.deepEqual(coarse(doc), []);
  const node = doc.getRoot().listNodes()[0], p = node.getMesh().listPrimitives()[0], points = p.getAttribute('POSITION');
  assert.equal(p.getIndices().getCount(), 300 * 8 * 3, 'every face of every span');
  assert.deepEqual(node.getWorldMatrix(), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  for (let i = 0, q = []; i < points.getCount(); i++) { points.getElement(i, q); assert.ok(Math.abs(Math.abs(q[2]) - 0.007) < 0.0003, `${q}`); }
});

test('a source with other parts is refused', { skip }, async () => {
  const { Document, quantize, put } = await kit(), doc = wire(new Document(), 1200);
  await doc.transform(quantize({ quantizePosition: 14 }));
  assert.throws(() => put(wire(new Document(), 1100), doc), /does not have the same parts/);
  assert.throws(() => put(wire(new Document(), 1200, { material: 'other_wire' }), doc), /does not have the same parts/);
});
