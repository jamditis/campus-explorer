// Loose ground: in the site build (site.sh), what the old terrain left hanging in the air goes (loose.mjs): threads,
// free-standing sheets and the old edge's apron over newer ground. Runs on the committed tiles' copies in _site, before ground_edges.mjs, which hangs a face
// down from every open edge and made a wall of grass up to 10 m high of each thread. So do the scraps of the first model's ground
// between newer areas; ground_seams.mjs closes the slit that one leaves.
//   node loose_ground.mjs MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { kind, TopIndex } from './pave.mjs';
import { APRON, FIRST, loose, OLD, overhangs, scraps, TILES } from './loose.mjs';
import { boxMeets, rewrite, toModel } from './glbcut.mjs';
import { having } from './outline.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node loose_ground.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => TILES.test(f)).sort();
const FAR = /skirt|farfield/i; // the land outside the campus
function* grounds(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || FAR.test(mesh.getName()) || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const prim of mesh.listPrimitives()) {
      const m = prim.getMaterial();
      if (prim.getMode() !== 4 || !prim.getIndices() || !kind(mesh.getName(), m?.getName() ?? '', m?.getExtras()?.cat ?? '')) continue;
      const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), p = [0, 0, 0];
      yield { name: mesh.getName(), node, prim, P: Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), ix: prim.getIndices().getArray() };
    }
  }
}

// 1. where the old terrain lies, then the ground of every tile there
const box = [Infinity, Infinity, -Infinity, -Infinity], old = new Set();
for (const f of having(dir, files, (_, at, name) => OLD.test(name) || APRON.test(name))) for (const { name, P } of grounds(await io.read(`${dir}/${f}`))) if (OLD.test(name) || APRON.test(name)) {
  old.add(f);
  for (const [x, y] of P) { box[0] = Math.min(box[0], x); box[1] = Math.min(box[1], y); box[2] = Math.max(box[2], x); box[3] = Math.max(box[3], y); }
}
const top = new TopIndex(0.5);
for (const f of having(dir, files, (_, [x0, y0, x1, y1]) => boxMeets([x0, y0], [x1, y1], box))) for (const { name, P, ix } of grounds(await io.read(`${dir}/${f}`))) for (let t = 0; t < ix.length; t += 3) {
  const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
  if (boxMeets([Math.min(a[0], b[0], c[0]), Math.min(a[1], b[1], c[1])], [Math.max(a[0], b[0], c[0]), Math.max(a[1], b[1], c[1])], box)) top.add(a, b, c, name);
}
// 2. the scraps of the first model's ground, over all its tiles
const own = [], tris = []; // the triangles, and for each [file, which of its grounds, where]
for (const f of files.filter(f => FIRST.test(f))) { let g = 0; for (const { P, ix } of grounds(await io.read(`${dir}/${f}`))) { for (let t = 0; t < ix.length; t += 3) { tris.push([P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]); own.push([f, g, t]); } g++; } }
const scrap = new Set(); scraps(tris).forEach((is, i) => { if (is) { scrap.add(own[i].join()); old.add(own[i][0]); } });

// 3. the loose triangles go
const at = (x, y) => top.all(x, y);
const gone = { thread: 0, sheet: 0, apron: 0, scrap: 0 };
for (const f of old) {
  const doc = await io.read(`${dir}/${f}`);
  let changed = false;
  for (const [g, { name, node, prim, P, ix }] of [...grounds(doc)].entries()) {
    const apron = APRON.test(name), isOld = OLD.test(name);
    if (!apron && !isOld && !FIRST.test(f)) continue;
    const mesh = node.getMesh(), keep = [];
    if (mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) throw new Error(`${f} ${name}: two nodes share this ground mesh`);
    for (let t = 0; t < ix.length; t += 3) {
      const T = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], why = scrap.has([f, g, t].join()) ? 'scrap' : apron ? overhangs(...T, at) && 'apron' : isOld && loose(...T, at);
      if (why) gone[why]++; else keep.push(ix[t], ix[t + 1], ix[t + 2]);
    }
    if (keep.length === ix.length) continue;
    changed = true;
    if (keep.length) rewrite(prim, P.length, [], keep);
    else { mesh.removePrimitive(prim); prim.dispose(); if (!mesh.listPrimitives().length) node.setMesh(null); }
  }
  if (!changed) continue;
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  const path = `${dir}/${f}`;
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
console.log(`loose ground: ${gone.thread} threads, ${gone.sheet} sheets and ${gone.apron} apron triangles of the old terrain in the air, and ${gone.scrap} triangles of scraps between newer areas taken out`);
