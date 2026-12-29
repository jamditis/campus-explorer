// The site build's step that puts the tiles' positions on a grid: on a small tile as gltf-transform writes it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';

test('a tile gets smaller, every point stays within 0.25 mm, its box fits, and the rest is untouched', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core');
  const { ALL_EXTENSIONS, EXTMeshoptCompression } = need('@gltf-transform/extensions'), { MeshoptDecoder, MeshoptEncoder } = need('meshoptimizer');
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const dir = mkdtempSync(join(tmpdir(), 'grid-')), file = join(dir, 't_0_0.glb'), doc = new Document(), buffer = doc.createBuffer();
  const n = 1200, acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  const points = Float32Array.from({ length: n * 3 }, (_, i) => Math.sin(i * 7.13) * 160 + i / 97), up = Float32Array.from({ length: n * 3 }, (_, i) => +(i % 3 === 1));
  const prim = doc.createPrimitive().setIndices(acc('SCALAR', Uint16Array.from({ length: n }, (_, i) => i)))
    .setAttribute('POSITION', acc('VEC3', points)).setAttribute('NORMAL', acc('VEC3', up));
  doc.createScene().addChild(doc.createNode('ground').setMesh(doc.createMesh('ground').addPrimitive(prim)));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(file, doc);
  const run = () => spawnSync(process.execPath, [new URL('pos_grid.mjs', tool).pathname, file], { encoding: 'utf8' }), before = readFileSync(file);
  const r = run(), after = readFileSync(file);
  assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /^pos_grid: 1 views/);
  assert.ok(after.length < before.length * 0.9, `${before.length} -> ${after.length}`);
  const got = (await io.read(file)).getRoot().listMeshes()[0].listPrimitives()[0], p = got.getAttribute('POSITION');
  p.getArray().forEach((v, i) => assert.ok(Math.abs(v - points[i]) <= 2 ** -12));
  assert.deepEqual(got.getAttribute('NORMAL').getArray(), up);
  const box = JSON.parse(after.subarray(20, 20 + after.readUInt32LE(12))).accessors.find(a => a.min?.length === 3 && a.type === 'VEC3' && a.max[0] > 2);
  assert.deepEqual([box.min, box.max], [p.getMin([]), p.getMax([])]);
  run(); assert.deepEqual(readFileSync(file), after, 'a second run leaves the file as it is');
  rmSync(dir, { recursive: true });
});

test('a mesh that its node, a parent or its instances make larger gets a finer grid: no point moves more than 0.25 mm on the campus', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core');
  const { ALL_EXTENSIONS, EXTMeshoptCompression, EXTMeshGPUInstancing } = need('@gltf-transform/extensions'), { MeshoptDecoder, MeshoptEncoder } = need('meshoptimizer');
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const dir = mkdtempSync(join(tmpdir(), 'grid-')), file = join(dir, 'skirt.glb'), doc = new Document(), buffer = doc.createBuffer(), scene = doc.createScene(), n = 1200;
  const acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer), points = k => Float32Array.from({ length: n * 3 }, (_, i) => Math.sin(i * k));
  const node = (name, k) => doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(doc.createPrimitive().setIndices(acc('SCALAR', Uint16Array.from({ length: n }, (_, i) => i))).setAttribute('POSITION', acc('VEC3', points(k)))));
  scene.addChild(doc.createNode('land').setScale([12, 12, 12]).addChild(node('far ground', 7.13).setScale([165, 165, 30])));
  const row = doc.createExtension(EXTMeshGPUInstancing).createInstancedMesh().setAttribute('TRANSLATION', acc('VEC3', Float32Array.of(0, 0, 0, 9, 0, 0))).setAttribute('SCALE', acc('VEC3', Float32Array.of(1, 1, 1, 7, 7.8, 7)));
  scene.addChild(node('row of trees', 3.77).setExtension('EXT_mesh_gpu_instancing', row));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE }); await io.write(file, doc);
  const r = spawnSync(process.execPath, [new URL('pos_grid.mjs', tool).pathname, file], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr);
  const got = (await io.read(file)).getRoot().listMeshes();
  for (const [name, k, scale] of [['far ground', 7.13, 1980], ['row of trees', 3.77, 7.8]]) {
    const was = points(k), now = got.find(m => m.getName() === name).listPrimitives()[0].getAttribute('POSITION').getArray(), most = was.reduce((m, v, i) => Math.max(m, Math.abs(v - now[i]) * scale), 0);
    assert.ok(most <= 2 ** -12 + scale * 2 ** -24, `${name}: ${(most * 1000).toFixed(2)} mm`);
  }
  rmSync(dir, { recursive: true });
});
