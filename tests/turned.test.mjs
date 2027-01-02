import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { turned } from '../tools/web-export/turned.mjs';

const P = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]], up = [0, 0, 1], down = [0, 0, -1], near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 0.02);

test('a triangle that faces against its normals is stored the other way round; the underside of a fold is left', () => {
  assert.deepEqual(turned(P, P.map(() => up), [0, 2, 1, 0, 2, 3]), { tris: [0, 1, 2, 0, 2, 3], turned: 1, copies: [] });
  assert.equal(turned(P, P.map(() => down), [0, 2, 1]).turned, 0);
});

test('a corner that still looks away gets the light of the others, as a copy that the triangles share', () => {
  const r = turned(P, [down, up, up, up], [0, 1, 2, 0, 2, 3]);
  assert.equal(r.turned, 0); assert.deepEqual(r.copies, [{ from: 0, of: [1, 2] }, { from: 0, of: [2, 3] }]); assert.deepEqual(r.tris, [4, 1, 2, 5, 2, 3]);
  const two = turned(P, [up, up, down, up], [0, 2, 1]); assert.equal(two.turned, 1, 'two of three say so'); assert.deepEqual(two.copies, [{ from: 2, of: [0, 1] }]);
});

test('a triangle under a pixel gets no corner of its own', () => {
  assert.deepEqual(turned(P.map(p => p.map(v => v / 1000)), [down, up, up, up], [0, 1, 2]).copies, []);
});

const tool = new URL('../tools/web-export/', import.meta.url), skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';
test('the step puts the ground of a file right, and the list of levels gets the new size', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core'), { ALL_EXTENSIONS } = need('@gltf-transform/extensions'), { MeshoptDecoder } = need('meshoptimizer');
  await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), dir = mkdtempSync(join(tmpdir(), 'turned-'));
  try {
    mkdirSync(join(dir, 'land')); const doc = new Document(), b = doc.createBuffer(), acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(b), scene = doc.createScene();
    for (const name of ['Terrain_LiDAR_a', 'Roof']) scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(doc.createPrimitive().setIndices(acc('SCALAR', new Uint16Array([0, 1, 2, 0, 2, 3])))
      .setAttribute('POSITION', acc('VEC3', new Float32Array([0, 0, 0, 4, 0, 0, 4, 0, 4, 0, 0, 4]))).setAttribute('NORMAL', acc('VEC3', new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]))))));
    await io.write(join(dir, 'land', 'a_3cm.glb'), doc); writeFileSync(join(dir, 'land', 'levels.json'), JSON.stringify({ 'a.glb': { cells: [], levels: [{ file: 'land/a_3cm.glb', bytes: 1 }] } }));
    const r = spawnSync(process.execPath, [new URL('turn_ground.mjs', tool).pathname, dir], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /: 2 triangles/);
    const out = await io.read(join(dir, 'land', 'a_3cm.glb')), faces = out.getRoot().listMeshes().map(m => { const p = m.listPrimitives()[0], [x, y, z] = [...p.getIndices().getArray()].slice(0, 3).map(i => p.getAttribute('POSITION').getElement(i, [])); return (y[2] - x[2]) * (z[0] - x[0]) - (y[0] - x[0]) * (z[2] - x[2]) > 0; });
    assert.deepEqual(faces, [true, false], 'the terrain looks up now, and the roof is none of it'); assert.equal(JSON.parse(readFileSync(join(dir, 'land', 'levels.json'), 'utf8'))['a.glb'].levels[0].bytes, statSync(join(dir, 'land', 'a_3cm.glb')).size);
  } finally { rmSync(dir, { recursive: true }); }
});
