// The site build's step that lights the lying ground, on two small tiles side by side.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';

test('the face under a long seam is lit as the ground, also far from its ends and with the other side in another tile', { skip }, async () => {
  const { Document, NodeIO } = createRequire(new URL('package.json', tool))('@gltf-transform/core');
  const { ALL_EXTENSIONS } = createRequire(new URL('package.json', tool))('@gltf-transform/extensions');
  const { MeshoptDecoder } = createRequire(new URL('package.json', tool))('meshoptimizer');
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  const dir = mkdtempSync(join(tmpdir(), 'normals-'));
  /** A tile of asphalt: points and normals in the model frame (x east, y north, z up), corner indices. */
  const tile = async (name, points, normals, ix) => {
    const doc = new Document(), up = list => new Float32Array(list.flatMap(([x, y, z]) => [x, z, -y])), buffer = doc.createBuffer();
    const acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
    const prim = doc.createPrimitive().setMaterial(doc.createMaterial('SW_asphalt').setExtras({ cat: 'asphalt' })).setIndices(acc('SCALAR', new Uint16Array(ix)))
      .setAttribute('POSITION', acc('VEC3', up(points))).setAttribute('NORMAL', acc('VEC3', up(normals)));
    doc.createScene().addChild(doc.createNode('ground').setMesh(doc.createMesh(`SW_ground_streets_${name}_asphalt`).addPrimitive(prim)));
    await io.write(join(dir, `${name}.glb`), doc);
  };
  // south: one 24 m long piece with the face that hangs from its north edge; north: small pieces from x = 4 to 20 only
  const U = [0, 0, 1], out = [0, 1, 0];
  await tile('south', [[0, 0, 0], [24, 0, 0], [24, 3, 0], [0, 3, 0], [24, 3, 0], [0, 3, 0], [0, 3, -0.6], [24, 3, -0.6]], [U, U, U, U, out, out, out, out], [0, 1, 2, 0, 2, 3, 4, 7, 6, 4, 6, 5]);
  const fine = [], ix = [];
  for (let x = 4; x < 20; x++) { const o = fine.length; fine.push([x, 3, 0], [x + 1, 3, 0], [x + 1, 4, 0], [x, 4, 0]); ix.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  await tile('north', fine, fine.map(() => U), ix);
  const r = spawnSync(process.execPath, [new URL('ground_normals.mjs', tool).pathname, dir], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const prim = (await io.read(join(dir, 'south.glb'))).getRoot().listMeshes()[0].listPrimitives()[0], N = prim.getAttribute('NORMAL');
  rmSync(dir, { recursive: true });
  const up = [...prim.getIndices().getArray()].map(i => N.getElement(i, [])[1] > 0.97), T = true, F = false;
  // the lying piece and the half of the face along the edge; the other half starts at the end, where no ground lies across
  assert.deepEqual(up, [T, T, T, T, T, T, F, F, F, T, T, T], r.stdout);
});

test('a wall under a coping keeps its own light, though paving lies over both its sides', { skip }, async () => {
  const { Document, NodeIO } = createRequire(new URL('package.json', tool))('@gltf-transform/core');
  const { ALL_EXTENSIONS } = createRequire(new URL('package.json', tool))('@gltf-transform/extensions');
  const { MeshoptDecoder } = createRequire(new URL('package.json', tool))('meshoptimizer');
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  const dir = mkdtempSync(join(tmpdir(), 'normals-'));
  const doc = new Document(), buffer = doc.createBuffer(), up = list => new Float32Array(list.flatMap(([x, y, z]) => [x, z, -y]));
  const acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  // the north face of a brick wall, 1 m high, and the concrete coping that overhangs it by 5 cm on both sides
  const U = [0, 0, 1], north = [0, 1, 0];
  const points = [[0, 0.3, 0], [4, 0.3, 0], [4, 0.3, 1], [0, 0.3, 1], [0, -0.05, 1.1], [4, -0.05, 1.1], [4, 0.35, 1.1], [0, 0.35, 1.1]];
  const prim = doc.createPrimitive().setMaterial(doc.createMaterial('SW_brick_tan').setExtras({ cat: 'brick' })).setIndices(acc('SCALAR', new Uint16Array([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7])))
    .setAttribute('POSITION', acc('VEC3', up(points))).setAttribute('NORMAL', acc('VEC3', up([north, north, north, north, U, U, U, U])));
  doc.createScene().addChild(doc.createNode('wall').setMesh(doc.createMesh('SW_Hall_front').addPrimitive(prim)));
  await io.write(join(dir, 'hall.glb'), doc);
  const r = spawnSync(process.execPath, [new URL('ground_normals.mjs', tool).pathname, dir], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = (await io.read(join(dir, 'hall.glb'))).getRoot().listMeshes()[0].listPrimitives()[0], N = out.getAttribute('NORMAL');
  rmSync(dir, { recursive: true });
  assert.ok([...out.getIndices().getArray()].slice(0, 6).every(i => N.getElement(i, [])[1] < 0.1), r.stdout);
});
