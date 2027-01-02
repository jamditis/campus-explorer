// In the site build (site.sh), the coarse far ground goes under the finer patches of laser-scan terrain that the campus tiles lay over it: it stood up to
// 1.5 m over two of them, as dark shards in the grass. It is lowered and not cut, for a phone that has let the tile go shows the far ground there.
//   node skirt_under.mjs MODELS_DIR     (rewrites skirt.glb; after raise_ground.mjs, before pave_ground.mjs)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { existsSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { toModel } from './glbcut.mjs';
import { TopIndex } from './pave.mjs';
import { isPatch, sinkUnder } from './skirtunder.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2]; if (!dir) { console.error('usage: node skirt_under.mjs MODELS_DIR'); process.exit(2); }
const path = join(dir, 'skirt.glb'); if (!existsSync(path)) process.exit(0);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
function* ground(doc, want) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing') || !want(`${node.getName()} ${mesh.getName()}`)) continue;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const pos = prim.getAttribute('POSITION'), w = node.getWorldMatrix(), p = [0, 0, 0];
      yield { prim, pos, w, P: Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), ix: prim.getIndices().getArray() };
    }
  }
}
const top = new TopIndex(0.3), spots = [];
for (const f of readdirSync(dir).filter(f => /t_-?\d+_-?\d+\.glb$/.test(f)).sort()) for (const { P, ix } of ground(await io.read(join(dir, f)), isPatch)) {
  for (let t = 0; t < ix.length; t += 3) { const q = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]; top.add(...q); spots.push([0, 1, 2].map(k => (q[0][k] + q[1][k] + q[2][k]) / 3)); }
  spots.push(...P);
}
// where two patches lie on one another, the higher one is the ground
const seen = spots.filter(([x, y, z]) => { const t = top.top(x, y); return t !== null && z > t - 0.02; });
const doc = await io.read(path), parts = [...ground(doc, () => true)], P = parts.flatMap(q => q.P), tris = []; let from = 0;
for (const q of parts) { for (const i of q.ix) tris.push(from + i); q.from = from; from += q.P.length; }
const before = P.map(p => p[2]), { moved, most, left, worst } = sinkUnder(P, tris, seen, (x, y) => top.top(x, y));
if (moved) {
  for (const { pos, w, from: at } of parts) for (let i = 0, v = [0, 0, 0]; i < pos.getCount(); i++) {
    const down = before[at + i] - P[at + i][2]; if (down < 1e-4) continue;
    pos.getElement(i, v); v[1] -= down / w[5]; pos.setElement(i, v); // nothing of the far ground is turned
  }
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
console.log(`far ground under patches: ${moved} corners down, ${most.toFixed(2)} m at the most; ${left} places of a patch still covered, by ${worst.toFixed(2)} m at the most`);
