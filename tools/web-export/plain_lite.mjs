// The plain between the campus and New York for the lite profile (phones): lite/plain.glb with a third of plain.glb.
//   node plain_lite.mjs models/main
// It keeps every mast, the rows and buildings that show most from the campus, whole, and the brightest lamps:
// tools/skyline/plain.py marked them (plainlite.mjs). The faces stay in their order, in which the viewer draws them.
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { compactPrimitive } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { existsSync, mkdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { keepFaces, keepLamps, pick } from './plainlite.mjs';

const S = process.argv[2];
if (!S) { console.error('usage: node plain_lite.mjs MODELS_DIR'); process.exit(64); }
const IN = join(S, 'plain.glb'), OUT = join(S, 'lite', 'plain.glb');
if (!existsSync(IN)) { console.log('plain lite: no plain.glb'); process.exit(0); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const doc = await io.read(IN), told = [];
for (const mesh of doc.getRoot().listMeshes()) {
  for (const prim of mesh.listPrimitives()) {
    const index = prim.getIndices();
    if (index) {
      const kept = keepFaces(index.getArray(), prim.getAttribute('_LIFE').getArray());
      told.push(`${index.getCount() / 3} -> ${kept.length / 3} triangles`);
      index.setArray(kept);
      compactPrimitive(prim);
    } else {
      const keep = keepLamps(prim.getAttribute('_LAMP').getArray());
      told.push(`${prim.getAttribute('_LAMP').getCount()} -> ${keep.length} lamps`);
      for (const name of prim.listSemantics()) { const a = prim.getAttribute(name); a.setArray(pick(a.getArray(), a.getElementSize(), keep)); }
    }
  }
}
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
mkdirSync(join(S, 'lite'), { recursive: true });
await io.write(OUT, doc);
console.log(`plain lite: ${told.join(', ')}, ${(statSync(IN).size / 1e3).toFixed(0)} -> ${(statSync(OUT).size / 1e3).toFixed(0)} kB`);
