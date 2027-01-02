import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';

const tool = new URL('../tools/web-export/', import.meta.url), skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';
test('a measured part of a square and its guesses become one mesh that says UNVERIFIED; another material, a door and too many points stay apart, and so do twins far from each other', { skip }, async () => {
  const { joinTwins } = await import('../tools/web-export/twins.mjs'), core = new URL('node_modules/@gltf-transform/core/', tool), { exports: e } = JSON.parse(readFileSync(new URL('package.json', core)));
  const { Document } = await import(new URL(e.default?.default ?? e.default ?? e['.'].default, core)); // the same copy as the tool has
  const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene(), brick = doc.createMaterial('wall_brick'), wood = doc.createMaterial('trim_wood');
  const part = (name, mat, x, points = 3, extras = {}, times = 1) => {
    const at = new Float32Array(points * 3); at.set([x, 0, 0, x + 1, 0, 0, x, 1, 0]);
    scene.addChild(doc.createNode(name).setExtras(extras).setMesh(doc.createMesh(name).addPrimitive(doc.createPrimitive().setMaterial(mat).setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(Array.from({ length: 3 * times }, (_, i) => i % 3))).setBuffer(buf))
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(at).setBuffer(buf)))));
  };
  part('BF_wall_brick_0_0', brick, 0); part('BF_wall_brick_UNVERIFIED_0_0', brick, 5);
  part('BF_trim_wood_0_0', wood, 0); part('BF_wall_wood_UNVERIFIED_0_0', wood, 5); // two things of one material
  part('DOOR_a', wood, 0, 3, { hinge: 1 }); part('DOOR_a_UNVERIFIED', wood, 0);
  part('BF_lawn_0_0', brick, 0, 40000); part('BF_lawn_UNVERIFIED_0_0', brick, 5, 40000);
  part('BF_roof_slate_0_0', brick, 0, 3, {}, 600); part('BF_roof_slate_UNVERIFIED_0_0', brick, 40); // in full from 40 m further off, 600 triangles of them
  part('BF_gate_0_0', brick, 0, 3, {}, 600); part('BF_gate_UNVERIFIED_0_0', brick, 0.5, 3, {}, 600); // at one place
  assert.equal(joinTwins(doc), 2);
  const nodes = doc.getRoot().listNodes(), wall = nodes.find(n => n.getName() === 'BF_wall_brick_UNVERIFIED_0_0').getMesh().listPrimitives();
  assert.equal(nodes.length, 10); assert.ok(nodes.some(n => n.getName() === 'BF_roof_slate_0_0')); assert.ok(!nodes.some(n => n.getName() === 'BF_gate_0_0')); assert.ok(!nodes.some(n => n.getName() === 'BF_wall_brick_0_0')); assert.equal(wall.length, 1);
  const p = wall[0], xs = [...p.getIndices().getArray()].map(i => p.getAttribute('POSITION').getElement(i, [])[0]); assert.deepEqual(xs, [0, 1, 0, 5, 6, 5]);
  assert.equal(joinTwins(doc), 0, 'nothing is left to join');
});
