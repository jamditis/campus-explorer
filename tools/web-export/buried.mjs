// Buried ground: in the site build (site.sh), after the ground steps, a triangle of soft ground or of the scripted
// ground's own paving goes when paving of the same tile hides all of it: every point of it, and every point MARGIN
// round it, lies at most DEEP under that paving. Nobody sees it or walks on it, and a phone need not load it. The paving
// must be in the same tile, so the two load together; the context and skirt tiles keep all of their ground, so there is
// always ground under the edge of a detail level. The meshes that no node draws any more go in the same pass.
//   node buried.mjs TILE.glb...
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { FLAT, inside, kind, TERRAIN_PAVING, TopIndex, upness } from './pave.mjs';
import { dropUnused, rewrite, toModel } from './glbcut.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const paths = process.argv.slice(2);
if (!paths.length) { console.error('usage: node buried.mjs TILE.glb...'); process.exit(2); }
const MARGIN = 0.3, DEEP = 0.5, OVER = 0.004; // metres
const ROUND = [[0, 0], ...Array.from({ length: 8 }, (_, k) => [MARGIN * Math.cos(k * Math.PI / 4), MARGIN * Math.sin(k * Math.PI / 4)])];

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
for (const path of paths) if (!/^(context|skirt)\.glb$/.test(basename(path))) {
  const doc = await io.read(path), paving = new TopIndex(), under = [];
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const shared = mesh.listParents().filter(x => x.propertyType === 'Node').length > 1;
    for (const prim of mesh.listPrimitives()) if (prim.getMode() === 4 && prim.getIndices()) {
      const what = kind(mesh.getName(), prim.getMaterial()?.getName(), prim.getMaterial()?.getExtras()?.cat ?? '');
      const ground = what === 'soft' || (what === 'paving' && TERRAIN_PAVING.test(mesh.getName()));
      if (!ground && what !== 'paving') continue;
      const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), e = [0, 0, 0], ix = prim.getIndices().getArray();
      const P = Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, e)));
      if (ground) { if (!shared) under.push({ prim, P, ix }); }
      else for (let t = 0; t < ix.length; t += 3) paving.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]);
    }
  }
  const hidden = ([x, y, z]) => ROUND.every(([u, v]) => paving.all(x + u, y + v).some(([h]) => h > z + OVER && h < z + DEEP));
  let gone = 0;
  for (const { prim, P, ix } of under) {
    const keep = [];
    for (let t = 0; t < ix.length; t += 3) {
      const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], m = [0, 1, 2].map(k => (a[k] + b[k] + c[k]) / 3);
      if (upness(a, b, c) < FLAT || !hidden(m) || !hidden(a) || !hidden(b) || !hidden(c) || ![...inside(a, b, c)].every(hidden)) keep.push(ix[t], ix[t + 1], ix[t + 2]);
    }
    // a part that would be left empty keeps one triangle, so every named part is still in the tile
    if (!keep.length) keep.push(ix[0], ix[1], ix[2]);
    if (keep.length === ix.length) continue;
    gone += (ix.length - keep.length) / 3;
    rewrite(prim, P.length, [], keep);
  }
  const unused = dropUnused(doc);
  if (gone || unused) {
    for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
    doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
    console.log(`buried ground: ${basename(path)}: ${gone} triangles, ${unused} meshes that nothing draws`);
  }
}
