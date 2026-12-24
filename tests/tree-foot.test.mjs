// A packed tree mesh has its origin at a corner of its box, up to 9 m from the trunk: a volume takes a copied tree by
// the place of its trunk.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';

const tool = new URL('../tools/web-export/', import.meta.url);
const installed = existsSync(new URL('node_modules/@gltf-transform/core', tool));
const FLAT = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

/** An instanced node with copies at `places` (viewer axes); the trunk stands `off` from the mesh's origin. */
function copies(places, off, material, turn = [0, 0, 0, 1]) {
  const { Document } = createRequire(new URL('package.json', tool))('@gltf-transform/core');
  const { EXTMeshGPUInstancing } = createRequire(new URL('package.json', tool))('@gltf-transform/extensions');
  const doc = new Document(), P = [], leaf = [];
  // the trunk's three sides, 5 m high, then a twig that hangs 1 m under the trunk's foot
  const side = [[-0.2, 0], [0.2, 0], [0, 0.2]].map(([a, b]) => [off[0] + a, off[1] + b]);
  side.forEach(([a, b], i) => {
    const [c, d] = side[(i + 1) % 3];
    P.push(a, 0, b, c, 0, d, c, 5, d, a, 0, b, c, 5, d, a, 5, b);
  });
  P.push(off[0] + 3, -1, off[1], off[0] + 3.1, -1, off[1], off[0] + 3, -0.5, off[1]);
  leaf.push(off[0] - 4, -0.5, off[1], off[0] - 3, 6, off[1], off[0] - 3, 6, off[1] + 1); // a leaf that hangs low
  const prim = (name, a) => doc.createPrimitive().setMaterial(doc.createMaterial(name))
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(a)));
  const mesh = doc.createMesh('Tree').addPrimitive(prim(material, P)).addPrimitive(prim('Leaf_Oak', leaf));
  const ext = doc.createExtension(EXTMeshGPUInstancing), acc = (type, a) => doc.createAccessor().setType(type).setArray(new Float32Array(a));
  const inst = ext.createInstancedMesh().setAttribute('TRANSLATION', acc('VEC3', places.flat()))
    .setAttribute('ROTATION', acc('VEC4', places.flatMap(() => turn))).setAttribute('SCALE', acc('VEC3', places.flatMap(() => [2, 2, 2])));
  return doc.createNode('trees').setMesh(mesh).setExtension('EXT_mesh_gpu_instancing', inst);
}
const left = node => node.getExtension('EXT_mesh_gpu_instancing')?.getAttribute('TRANSLATION').getCount() ?? 0;

test('a copied tree goes by the place of its trunk, not by the origin of its mesh', { skip: !installed }, async () => {
  const { dropInstances } = await import('../tools/web-export/glbcut.mjs');
  const near = (x, y) => p => Math.hypot(p[0] - x, p[1] - y) < 1; // model axes: y is minus viewer z
  // origins at x 0 and 20, trunks 8 m east and 6 m south of them (4 and 3 in the mesh, at double size)
  const two = () => copies([[0, 100, 0], [20, 100, 0]], [4, 3], 'Bark_Oak');
  let node = two();
  assert.equal(dropInstances(node, FLAT, near(20, 0)), 0); // the origin lies there, the tree does not
  assert.equal(dropInstances(node, FLAT, near(28, -6)), 1);
  assert.equal(left(node), 1);
  // turned a quarter about the upright: east becomes north
  node = copies([[0, 100, 0]], [4, 0], 'Bark_Oak', [0, Math.SQRT1_2, 0, Math.SQRT1_2]);
  assert.equal(dropInstances(node, FLAT, near(0, 8)), 1);
  assert.equal(left(node), 0);
});

test('a copied thing without bark goes by its origin', { skip: !installed }, async () => {
  const { dropInstances } = await import('../tools/web-export/glbcut.mjs');
  assert.equal(dropInstances(copies([[0, 0, 0]], [4, 3], 'Leaf_Shrub'), FLAT, p => Math.hypot(p[0], p[1]) < 1), 1);
});
