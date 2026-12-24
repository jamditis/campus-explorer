import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// trees_out.mjs (site.sh): the tree meshes, which the viewer takes out on arrival, leave the published tiles; a list of the trees takes their place
const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';

test('trees_out: the viewer finds the same trees before and after, a trunk stays as a solid, and shrubs and benches stay whole', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshGPUInstancing } = need('@gltf-transform/extensions');
  const { readTrees } = await import(new URL('trees_out.mjs', tool));
  const dir = mkdtempSync(join(tmpdir(), 'trees_out-')); mkdirSync(join(dir, 'lod'));
  const tile = ({ far }) => {
    const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene().setExtras({ label: 'kept' }), inst = doc.createExtension(EXTMeshGPUInstancing);
    const mats = {}, mat = n => mats[n] ??= doc.createMaterial(n), acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);
    const prim = (P, I, m) => doc.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(P))).setAttribute('NORMAL', acc('VEC3', new Float32Array(P.length))).setIndices(acc('SCALAR', new Uint32Array(I))).setMaterial(mat(m));
    const box = ([x0, y0, z0], [x1, y1, z1]) => [[x0, y0, z0, x1, y0, z0, x1, y1, z0, x0, y1, z0, x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1], [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 2, 3, 7, 2, 7, 6, 1, 2, 6, 1, 6, 5, 3, 0, 4, 3, 4, 7]];
    const cloud = (lo, hi) => { const P = []; for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) P.push(x, y, z); return [P, P.map((_, i) => i).slice(0, P.length / 3)]; };
    const node = (name, prims, copies) => {
      const m = doc.createMesh(name); for (const p of prims) m.addPrimitive(p); const n = doc.createNode(name).setMesh(m); scene.addChild(n);
      if (copies) n.setExtension('EXT_mesh_gpu_instancing', inst.createInstancedMesh().setAttribute('TRANSLATION', acc('VEC3', new Float32Array(copies.flat()))));
    };
    if (!far) {
      node('Tree_PinOak_x', [prim(...box([-0.3, 0, -0.3], [0.3, 5, 0.3]), 'Bark_PinOak'), prim(...box([-4, 4, -3], [4, 14, 3]), 'Leaf_PinOak_v2')], [[10, 100, 20], [30, 101, 25.5]]);
      node('ShrubLeafCard_1', [prim(...box([0, 0, 0], [1, 1, 1]), 'Leaf_Shrub_Yew')], [[1, 100, 1], [2, 100, 2], [3, 100, 3]]);
      node('Bench', [prim(...box([0, 0, 0], [2, 1, 1]), 'Steel')], [[5, 100, 5], [8, 100, 5]]);
    }
    node('northMaple', [prim(...box([49.8, 100, 59.8], [50.2, 106, 60.2]), 'Bark_RedMaple'), prim(...cloud([46, 104, 56], [54, 112, 64]), 'Leaf_RedMaple')]);
    node('Wall', [prim(...box([70, 100, 70], [80, 104, 71]), 'Brick')]);
    return doc;
  };
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), f = 't_0_0.glb', full = join(dir, f), lod = join(dir, 'lod', f);
  writeFileSync(full, await io.writeBinary(tile({}))); writeFileSync(lod, await io.writeBinary(tile({ far: true })));
  const before = await readTrees(full), size = statSync(full).size; assert.equal(before.length, 3);
  const say = execFileSync(process.execPath, [fileURLToPath(new URL('trees_out.mjs', tool)), full], { encoding: 'utf8' }); assert.match(say, /trees out: t_0_0\.glb: 3 trees/);
  const brief = list => list.map(t => [t.kind, t.key, ...t.base.map(v => v.toFixed(2)), t.h.toFixed(2), t.wide.toFixed(2), t.yaw.toFixed(3), !!t.from?.guess]);
  for (const file of [full, lod]) assert.deepEqual(brief(await readTrees(file)), brief(before), file);
  assert.ok(statSync(full).size < size / 2);
  const names = async file => { const r = (await io.read(file)).getRoot(); return { extras: r.listScenes()[0].getExtras(), parts: r.listNodes().filter(n => n.getMesh()).map(n => `${n.getName()}: ${n.getMesh().listPrimitives().map(p => `${p.getMaterial().getName()} ${p.listSemantics()}`)}`).sort() }; };
  const a = await names(full), b = await names(lod);
  assert.deepEqual(a.parts, ['Bench: Steel POSITION,NORMAL', 'ShrubLeafCard_1: Leaf_Shrub_Yew POSITION,NORMAL', 'Wall: Brick POSITION,NORMAL', 'northMaple: Bark_tree POSITION'], 'the walker still meets the plain tree\'s trunk');
  assert.deepEqual(b.parts, ['Wall: Brick POSITION,NORMAL'], 'nobody walks in a far version'); assert.equal(a.extras.label, 'kept');
  const was = readFileSync(full); execFileSync(process.execPath, [fileURLToPath(new URL('trees_out.mjs', tool)), full]); assert.deepEqual(readFileSync(full), was, 'a second run changes nothing');
  rmSync(dir, { recursive: true });
});
