// The glTF half of tools/farview/build_west.py, which calls it (Python has no meshopt decoder):
//   node far_west.mjs rim context.glb            the corners of the old far ground on its west and north sides, as JSON [[x, y, z], …]
//   node far_west.mjs put context.glb < {"points": …, "faces": …, "normals": …}   writes the new ground into the file, in place of an earlier one
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readFileSync, writeFileSync } from 'node:fs';

const OLD = 'BD_farfield_3DEP_ortho', NEW = 'BD_farfield_west_3DEP';
const [what, file] = process.argv.slice(2);
if (!['rim', 'put'].includes(what) || !file) { console.error('usage: node far_west.mjs rim|put context.glb'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(file), root = doc.getRoot(), old = root.listNodes().find(n => n.getName() === OLD);

if (what === 'rim') {
  const W = old.getWorldMatrix(), all = [], el = [];
  for (const prim of old.getMesh().listPrimitives()) {
    const pos = prim.getAttribute('POSITION');
    for (let i = 0; i < pos.getCount(); i++) { pos.getElement(i, el); all.push([0, 1, 2].map(k => W[k] * el[0] + W[4 + k] * el[1] + W[8 + k] * el[2] + W[12 + k])); }
  }
  const west = all.reduce((a, p) => Math.min(a, p[0]), Infinity), north = all.reduce((a, p) => Math.min(a, p[2]), Infinity);
  const rim = new Map(all.filter(p => p[0] < west + 0.01 || p[2] < north + 0.01).map(p => [p.map(v => v.toFixed(3)).join(), p]));
  writeFileSync(1, JSON.stringify([...rim.values()]));
} else {
  const { points, faces, normals } = JSON.parse(readFileSync(0, 'utf8')), buffer = root.listBuffers()[0];
  for (const n of root.listNodes()) if (n.getName() === NEW) { const m = n.getMesh(); for (const p of m.listPrimitives()) { for (const a of [p.getIndices(), ...p.listAttributes()]) a.dispose(); p.dispose(); } m.dispose(); n.dispose(); }
  // whole floats: its rim has the old ground's own corners, and steps of 0.3 m would open a crack between the two
  const pos = doc.createAccessor().setType('VEC3').setArray(new Float32Array(points.flat())).setBuffer(buffer);
  const nrm = doc.createAccessor().setType('VEC3').setNormalized(true).setArray(new Int8Array(normals.flat().map(v => Math.round(v * 127)))).setBuffer(buffer);
  const idx = doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(faces.flat())).setBuffer(buffer);
  const prim = doc.createPrimitive().setAttribute('POSITION', pos).setAttribute('NORMAL', nrm).setIndices(idx).setMaterial(old.getMesh().listPrimitives()[0].getMaterial());
  const node = doc.createNode(NEW).setMesh(doc.createMesh(NEW).addPrimitive(prim));
  root.listScenes()[0].addChild(node);
  root.listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER }); // as the file was packed: every other mesh keeps its bytes
  const out = await io.writeBinary(doc); writeFileSync(file, out);
  console.log(`far ground west and north: ${points.length} corners, ${faces.length} triangles, context.glb ${out.length} bytes`);
}
