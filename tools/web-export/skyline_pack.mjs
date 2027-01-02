// Pack the skyline that tools/skyline/build.py wrote.
//   node skyline_pack.mjs RAW.glb OUT.glb [LAMPS.glb]
// LAMPS.glb (tools/skyline/wide.py): more lamps, which take the place of the mesh of that name. RAW.glb may be a packed file.
// Meshopt's codec for the vertices and the index, with no filter. The triangles are drawn far to near in the order they
// are stored (the viewer's depth buffer cannot tell towers apart 20 km away), so that order stays and is checked again
// in the file it wrote; only the vertices are numbered anew, as the triangles first use them, which halves the index.
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { compactPrimitive } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { statSync } from 'node:fs';

const [IN, OUT, MORE] = process.argv.slice(2);
if (!IN || !OUT) { console.error('usage: node skyline_pack.mjs RAW.glb OUT.glb [LAMPS.glb]'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** The corners of every triangle in stored order, each triangle from its lowest corner on (the codec may turn it). */
function order(doc) {
  const out = [];
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const names = prim.listSemantics().sort(), idx = prim.getIndices(), n = idx ? idx.getCount() : prim.getAttribute('POSITION').getCount();
      const row = i => names.map(s => prim.getAttribute(s).getElement(idx ? idx.getScalar(i) : i, []).join(' ')).join('|');
      if (prim.getMode() !== 4) { for (let i = 0; i < n; i++) out.push(row(i)); continue; }
      for (let t = 0; t < n; t += 3) {
        const c = [row(t), row(t + 1), row(t + 2)], k = c.indexOf([...c].sort()[0]);
        out.push([c[k], c[(k + 1) % 3], c[(k + 2) % 3]].join(' / '));
      }
    }
  }
  return out;
}

/** The nodes of `more` with their points, in place of those of the same name. */
function join(doc, more) {
  const root = doc.getRoot(), buffer = root.listBuffers()[0];
  for (const from of more.getRoot().listNodes()) {
    const [prim] = from.getMesh().listPrimitives(), name = from.getName(), now = doc.createPrimitive().setMode(prim.getMode()).setMaterial(root.listMaterials()[0]);
    for (const old of root.listNodes()) if (old.getName() === name) { for (const p of old.getMesh().listPrimitives()) p.listAttributes().forEach(a => a.dispose()); old.getMesh().dispose(); old.dispose(); }
    for (const s of prim.listSemantics()) { const a = prim.getAttribute(s); now.setAttribute(s, doc.createAccessor().setType(a.getType()).setArray(a.getArray()).setNormalized(a.getNormalized()).setBuffer(buffer)); }
    root.listScenes()[0].addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(now)).setTranslation(from.getTranslation()).setScale(from.getScale()));
  }
}

const doc = await io.read(IN); if (MORE) join(doc, await io.read(MORE));
const want = order(doc);
for (const mesh of doc.getRoot().listMeshes()) for (const prim of mesh.listPrimitives()) if (prim.getIndices()) compactPrimitive(prim);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(OUT, doc);
const got = order(await io.read(OUT));
const wrong = want.length !== got.length || want.some((w, i) => w !== got[i]);
if (wrong) { console.error(`skyline_pack: the triangles of ${OUT} are not in the order of ${IN}`); process.exit(1); }
console.log(`skyline_pack: ${want.length} triangles and points, ${(statSync(IN).size / 1e3).toFixed(0)} -> ${(statSync(OUT).size / 1e3).toFixed(0)} kB`);
