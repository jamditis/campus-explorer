// What sign_fit.mjs and flat_words.mjs read of a tile and how they write it.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { writeFileSync } from 'node:fs';
import { isWord, kindOf } from './boards.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
export const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
/** Whether a document has words on signs. */
export const hasWords = doc => doc.getRoot().listMaterials().some(m => isWord(m.getName()));

/** The triangles of a document in the viewer's metres, and its lists of points, to write them back: { tris: [{ mat, t, prim, i }, ...], lists: [{ prim, w, P }, ...] }. */
export function triangles(doc) {
  const tris = [], lists = [];
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const w = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4) continue;
      const pos = prim.getAttribute('POSITION'), ix = prim.getIndices()?.getArray(), v = [0, 0, 0], mat = kindOf(prim.getMaterial()?.getName() ?? '', node.getName());
      const P = Array.from({ length: pos.getCount() }, (_, i) => { pos.getElement(i, v); return [0, 1, 2].map(k => w[k] * v[0] + w[4 + k] * v[1] + w[8 + k] * v[2] + w[12 + k]); });
      if (isWord(mat)) lists.push({ prim, w, P });
      for (let i = 0, m = ix?.length ?? P.length; i < m; i += 3) tris.push({ mat, prim, i, t: [P[ix ? ix[i] : i], P[ix ? ix[i + 1] : i + 1], P[ix ? ix[i + 2] : i + 2]] });
    }
  }
  return { tris, lists };
}

/** Writes a document over its file, with the pictures that it shares left out again. */
export async function save(doc, path) {
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
