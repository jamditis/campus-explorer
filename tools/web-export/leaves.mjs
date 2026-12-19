// The leaf cards of a tile's shrubs (instanced ShrubLeafCard batches: 3.7 of the walk's start square's 6.5 MB, gzip)
// move into a file of their own, models/main/leaves_<tile>.glb. The manifest marks it `late` (manifest.py): it follows
// its square as an overlay does, and the viewer takes it only once no other wanted tile waits (viewer/world.js
// nextTile), so a phone on a slow connection stands in the square before its hedges fill in.
//   node leaves.mjs DIR   (models/main; rewrites the tiles that have leaf batches)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node leaves.mjs DIR'); process.exit(64); }
const LEAF = /ShrubLeafCard/, MIN = 1000; // batches of fewer instances stay with their tile
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const isLeaf = n => LEAF.test(n.getMesh()?.getName() ?? '') && (n.getExtension('EXT_mesh_gpu_instancing')?.listAttributes()[0]?.getCount() ?? 0) >= MIN;

async function write(doc, path) {
  await doc.transform(prune());
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}

let files = 0, moved = 0;
for (const f of readdirSync(dir).filter(f => /^t_-?\d+_-?\d+\.glb$/.test(f)).sort()) {
  const path = `${dir}/${f}`;
  const tile = await io.read(path);
  if (!tile.getRoot().listNodes().some(isLeaf)) continue;
  // the leaves: every other mesh out, each leaf batch at the scene's root with its world matrix
  const leaves = await io.read(path);
  const scene = leaves.getRoot().listScenes()[0];
  const keep = leaves.getRoot().listNodes().filter(isLeaf);
  for (const n of keep) { const m = n.getWorldMatrix(); for (const p of n.listParents()) if (p.propertyType === 'Node') p.removeChild(n); n.setMatrix(m); scene.addChild(n); }
  for (const n of leaves.getRoot().listNodes()) if (!keep.includes(n)) { const e = n.getExtension('EXT_mesh_gpu_instancing'); if (e) { n.setExtension('EXT_mesh_gpu_instancing', null); for (const a of e.listAttributes()) a.dispose(); e.dispose(); } n.dispose(); }
  leaves.getRoot().getAsset().extras = {}; // the tile's scene extras (tree stand-ins, labels) stay with the tile
  for (const s of leaves.getRoot().listScenes()) s.setExtras({});
  await write(leaves, `${dir}/leaves_${f}`);
  // the tile without them
  // the instancing extension holds the transforms: dispose it and them too, or the tile keeps carrying the bytes
  // (share_geo would then move them into geo/ for both files, and the tile would load them first)
  const drop = x => { const e = x.getExtension('EXT_mesh_gpu_instancing'); x.setExtension('EXT_mesh_gpu_instancing', null); for (const a of e?.listAttributes() ?? []) a.dispose(); e?.dispose(); x.dispose(); };
  let n = 0; for (const x of tile.getRoot().listNodes()) if (isLeaf(x)) { drop(x); n++; }
  await write(tile, path);
  files++; moved += n;
  console.log(`leaves ${f}: ${n} batches`);
}
console.log(`leaves: ${moved} batches out of ${files} tiles`);
