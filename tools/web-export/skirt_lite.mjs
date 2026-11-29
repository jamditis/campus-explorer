// The lite profile's far ground: the 4 km 3DEP skirt (skirt.glb) as one light mesh, so phones stand the far
// houses, street trees and house proxies on the same ground the full profile shows (they are placed at 3DEP
// height by landcover.py and the main model).
//   node skirt_lite.mjs IN.glb OUT.glb
// Every primitive is joined into one mesh (the viewer drapes the land cover over the whole skirt with one material),
// its vertices welded at 2 cm, then simplified twice: first within BORDER_M (0.1 m) with its edges free, which thins
// the 0.34 m ring along the campus edge and the 2 km edge without moving them by more than the 0.25 m the campus
// ground overlaps; then within ERR_M (0.3 m) with its edges locked. The far houses are sunk 0.3 m into the 3DEP
// ground (landcover.py), so that error does not lift one off the ground. Positions and normals are quantized and
// the file is meshopt compressed.
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
import { meshopt } from '@gltf-transform/functions';
import { mkdirSync, statSync } from 'node:fs';
import { dirname } from 'node:path';

const BORDER_M = +(process.env.BORDER_M || 0.1), ERR_M = +(process.env.ERR_M || 0.5), WELD = 50; // 1 / 2 cm
const [IN, OUT] = process.argv.slice(2);
if (!IN || !OUT) { console.error('usage: node skirt_lite.mjs IN.glb OUT.glb'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const src = await io.read(IN);
const P = [], I = [], at = new Map(), el = [];
let material = null, was = 0;
for (const node of src.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
  const W = node.getWorldMatrix();
  for (const prim of mesh.listPrimitives()) {
    const pos = prim.getAttribute('POSITION'), idx = prim.getIndices();
    if (!pos || !idx || prim.getMode() !== 4) continue;
    material ??= prim.getMaterial();
    const map = new Uint32Array(pos.getCount());
    for (let i = 0; i < pos.getCount(); i++) {
      pos.getElement(i, el);
      const v = [0, 1, 2].map(k => W[k] * el[0] + W[4 + k] * el[1] + W[8 + k] * el[2] + W[12 + k]);
      const key = v.map(x => Math.round(x * WELD)).join(',');
      let j = at.get(key);
      if (j === undefined) { j = P.length / 3; P.push(...v); at.set(key, j); }
      map[i] = j;
    }
    const a = idx.getArray();
    was += a.length / 3;
    for (let t = 0; t < a.length; t += 3) {
      const x = map[a[t]], y = map[a[t + 1]], z = map[a[t + 2]];
      if (x !== y && y !== z && x !== z) I.push(x, y, z);
    }
  }
}
if (!I.length) { console.error(`skirt_lite: no triangles in ${IN}`); process.exit(1); }
const pos = new Float32Array(P);
const [J0] = MeshoptSimplifier.simplify(new Uint32Array(I), pos, 3, 0, BORDER_M, ['ErrorAbsolute']);
const [J] = MeshoptSimplifier.simplify(J0, pos, 3, 0, ERR_M, ['ErrorAbsolute', 'LockBorder']);

// keep only the vertices the simplified mesh uses; normals weighted by triangle area
const remap = new Int32Array(pos.length / 3).fill(-1), outP = [];
const index = new Uint32Array(J.length);
for (let i = 0; i < J.length; i++) {
  let r = remap[J[i]];
  if (r < 0) { r = remap[J[i]] = outP.length / 3; outP.push(pos[J[i] * 3], pos[J[i] * 3 + 1], pos[J[i] * 3 + 2]); }
  index[i] = r;
}
const n = outP.length / 3, nrm = new Float32Array(n * 3);
for (let t = 0; t < index.length; t += 3) {
  const [a, b, c] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
  const ux = outP[b] - outP[a], uy = outP[b + 1] - outP[a + 1], uz = outP[b + 2] - outP[a + 2];
  const vx = outP[c] - outP[a], vy = outP[c + 1] - outP[a + 1], vz = outP[c + 2] - outP[a + 2];
  const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  for (const k of [a, b, c]) { nrm[k] += nx; nrm[k + 1] += ny; nrm[k + 2] += nz; }
}
for (let i = 0; i < n * 3; i += 3) {
  const l = Math.hypot(nrm[i], nrm[i + 1], nrm[i + 2]) || 1;
  if (nrm[i + 1] < 0) { nrm[i] = -nrm[i]; nrm[i + 1] = -nrm[i + 1]; nrm[i + 2] = -nrm[i + 2]; } // ground faces up
  nrm[i] /= l; nrm[i + 1] /= l; nrm[i + 2] /= l;
}

const doc = new Document(), buf = doc.createBuffer();
const prim = doc.createPrimitive()
  .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(outP)).setBuffer(buf))
  .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(nrm).setBuffer(buf))
  .setIndices(doc.createAccessor().setType('SCALAR').setArray(n > 65535 ? index : new Uint16Array(index)).setBuffer(buf));
const mat = doc.createMaterial('Context_skirt_lite').setRoughnessFactor(material?.getRoughnessFactor() ?? 1).setMetallicFactor(0)
  .setBaseColorFactor(material?.getBaseColorFactor() ?? [0.45, 0.5, 0.35, 1]);
prim.setMaterial(mat);
const scene = doc.createScene('skirt_lite').addChild(doc.createNode('Context_skirt_lite').setMesh(doc.createMesh('Context_skirt_lite').addPrimitive(prim)));
doc.getRoot().setDefaultScene(scene);
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
mkdirSync(dirname(OUT), { recursive: true });
await io.write(OUT, doc);
console.log(`skirt_lite: ${was} -> ${J.length / 3} triangles, ${n} vertices, ${statSync(IN).size} -> ${statSync(OUT).size} bytes`);
