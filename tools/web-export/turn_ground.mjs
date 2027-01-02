// The last step of the site build on the ground of the land round the campus: no triangle of it is black (turned.mjs). The LiDAR
// terrain folds, and where it does, and where a fold was thinned, triangles face against their own normals: dark bars in
// the lawn. It runs after every step that thins or cuts the ground (land_levels.mjs is the last): those read the edges of a sheet
// by the way its triangles turn, and one turned round would count as a hole.
//   node turn_ground.mjs MODELS_DIR   (writes the files in place, and their sizes into land/levels.json)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { keepShared, sharedRefs } from './tex.mjs';
import { turned } from './turned.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node turn_ground.mjs MODELS_DIR'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const GROUND = /^(Context_skirt|Terrain_LiDAR|M3[ab]_north|WS60_terrain|North_terrain|MH_terrain|SW_ground_seam|TS_farfield)/; // as in landlevels.mjs, the strips of ground_seams.mjs, and the land that closes the hole of the skirt

/** `p` turned and, for a point, moved by the node's matrix `w`. */
const moved = (w, p, one) => [0, 1, 2].map(k => w[k] * p[0] + w[4 + k] * p[1] + w[8 + k] * p[2] + one * w[12 + k]);
const unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };

/** The ground of a primitive put right; its corners are put in the order that packs small, which a few turned triangles would spoil. */
function put(prim, w) {
  const pos = prim.getAttribute('POSITION'), nor = prim.getAttribute('NORMAL'), idx = prim.getIndices(); if (prim.getMode() !== 4 || !nor || !idx) return 0;
  const n = pos.getCount(), L = Array.from({ length: n }, (_, i) => unit(nor.getElement(i, [])));
  const now = turned(Array.from({ length: n }, (_, i) => moved(w, pos.getElement(i, []), 1)), L.map(v => unit(moved(w, v, 0))), idx.getArray());
  if (!now.turned && !now.copies.length) return 0;
  const ix = Uint32Array.from(now.tris), [place, total] = MeshoptEncoder.reorderMesh(ix, true, true), from = i => (i < n ? i : now.copies[i - n].from);
  for (const sem of prim.listSemantics()) {
    const old = prim.getAttribute(sem), size = old.getElementSize(), A = old.getArray(), B = new A.constructor(total * size), acc = old.clone();
    for (let i = 0; i < place.length; i++) if (place[i] < total) B.set(A.subarray(from(i) * size, (from(i) + 1) * size), place[i] * size); // a corner that no triangle uses has no place
    acc.setArray(B); prim.setAttribute(sem, acc);
    if (sem === 'NORMAL') now.copies.forEach(({ of }, k) => { if (place[n + k] < total) acc.setElement(place[n + k], unit([0, 1, 2].map(j => of.reduce((s, i) => s + L[i][j], 0)))); });
    if (!old.listParents().some(x => x.propertyType !== 'Root')) old.dispose();
  }
  prim.setIndices(idx.clone().setArray(new (total > 65535 ? Uint32Array : Uint16Array)(ix))); if (!idx.listParents().some(x => x.propertyType !== 'Root')) idx.dispose();
  return now.turned;
}

const list = d => (existsSync(`${dir}/${d}`) ? readdirSync(`${dir}/${d}`).filter(f => f.endsWith('.glb')).map(f => `${d}/${f}`) : []);
const files = ['context.glb', 'n_context.glb', 'skirt.glb', 'lite/context.glb', 'lite/skirt.glb', ...list('land')].filter(f => existsSync(`${dir}/${f}`)).sort();
let all = 0;
for (const f of files) {
  const path = `${dir}/${f}`, doc = await io.read(path); let here = 0;
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || ![node, mesh].some(o => GROUND.test(o.getName())) || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const prim of mesh.listPrimitives()) here += put(prim, node.getWorldMatrix());
  }
  if (!here) continue; all += here;
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
const told = `${dir}/land/levels.json`;
if (existsSync(told)) {
  const l = JSON.parse(readFileSync(told, 'utf8')); for (const { levels } of Object.values(l)) for (const v of levels) v.bytes = statSync(`${dir}/${v.file}`).size;
  writeFileSync(told, JSON.stringify(l));
}
console.log(`ground turned: ${all} triangles that were black, in ${files.length} files`);
