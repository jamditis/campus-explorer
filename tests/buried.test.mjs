// The site build's last pass over a tile's ground also takes out the meshes that no node draws.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';

const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';

test('a mesh without a node goes with its corners, and what a drawn mesh shares with it stays', { skip }, async () => {
  const { Document } = createRequire(new URL('package.json', tool))('@gltf-transform/core');
  const { dropUnused } = await import('../tools/web-export/glbcut.mjs');
  const doc = new Document(), acc = n => doc.createAccessor(n).setType('VEC3').setArray(new Float32Array(9));
  const both = acc('both'), prim = (pos, more) => doc.createPrimitive().setAttribute('POSITION', acc(pos)).setAttribute('NORMAL', more);
  const shared = prim('shared', both);
  const old = doc.createMesh('old').addPrimitive(prim('old', both)).addPrimitive(shared), now = doc.createMesh('now').addPrimitive(prim('now', both)).addPrimitive(shared);
  doc.createScene().addChild(doc.createNode('stands').setMesh(now)).addChild(doc.createNode('taken out').setMesh(old));
  assert.equal(dropUnused(doc), 0);
  doc.getRoot().listNodes()[1].setMesh(null);
  assert.equal(dropUnused(doc), 1);
  assert.deepEqual(doc.getRoot().listMeshes().map(m => m.getName()), ['now']);
  assert.deepEqual(doc.getRoot().listAccessors().map(a => a.getName()).sort(), ['both', 'now', 'shared']);
  assert.equal(now.listPrimitives().length, 2);
});
