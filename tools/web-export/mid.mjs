// Middle version of a campus tile for the lite profile (phones): the same objects as the full tile, lighter, so a
// phone on a slow connection can stand in a square before its full tile would arrive. usage: node mid.mjs in.glb out.glb
// Unlike the far version (lod.mjs), nothing is dropped and the error is small enough to keep doorways, arches and
// steps at eye level (ERR_M, 3 cm by default): only meshes of MIN_TRIS triangles or more are simplified; ground keeps its
// border, so it still meets its neighbours. Instance batches of MIN_INST or more (the shrub leaf cards:
// 4.5 MB of the start square's 11 MB) keep one instance in KEEP (4 on the lite profile), each grown by GROW
// (1.8 for 1 in 4 on lite; desktop 1 in 2 at 1.35 only if the picture at 3 m looks the same), chosen by a hash of
// its index so nothing flickers between versions.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, prune, dedup, meshopt, compactPrimitive, dequantize } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { basename } from 'node:path';
import { meshoptFloatPositions } from './meshopt-float.mjs';
import { keepShared, sharedRefs } from './tex.mjs';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const [inp, out] = process.argv.slice(2);
if (!inp || !out) { console.error('usage: node mid.mjs in.glb out.glb'); process.exit(64); }
const scripted = basename(inp).startsWith('sw_');
const ERR_M = +(process.env.ERR_M || 0.03), MIN_TRIS = +(process.env.MIN_TRIS || 4000);
const KEEP = +(process.env.KEEP || 4), MIN_INST = +(process.env.MIN_INST || 1000);
// ONLY: a regex of mesh names; when set, only those meshes are simplified (the site build's heavy few)
const ONLY = process.env.ONLY ? new RegExp(process.env.ONLY, 'i') : null;
const GROUND = /ground|terrain|lawn|grass|asphalt|paving|_lot|walk|plaza|road|path|skirt/i;
await Promise.all([MeshoptSimplifier.ready, MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(inp);
const root = doc.getRoot();
const uris = root.listTextures().map(t => t.getURI());

// thin the large instance batches: one in KEEP, the kept ones grown so the cover stays about the same
let thinned = 0, kept = 0;
const grow = +(process.env.GROW || 1.8); // 1 in 4 at 1.8 keeps a hedge full (about 0.8 of its cover)
// which instances stay: by a hash of the index, not every KEEP-th, so no row of cards is lost whole; the same index
// stays in every version (the full tile, this one), so nothing changes place between them
const hash = i => { let h = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); return (h ^ (h >>> 16)) >>> 0; };
const kept_ = n => { const out = []; for (let i = 0; i < n; i++) if (hash(i) % KEEP === 0) out.push(i); return out; };
for (const node of root.listNodes()) {
  const inst = node.getExtension('EXT_mesh_gpu_instancing'); if (!inst) continue;
  const attrs = inst.listSemantics().map(k => [k, inst.getAttribute(k)]);
  const n = attrs[0]?.[1].getCount() ?? 0; if (n < MIN_INST) continue;
  for (const [k, a] of attrs) {
    const src = a.getArray(), size = a.getElementSize(), keep = kept_(n);
    const dst = new src.constructor(keep.length * size);
    keep.forEach((i, j) => { for (let c = 0; c < size; c++) dst[j * size + c] = src[i * size + c] * (k === 'SCALE' ? grow : 1); });
    a.setArray(dst);
  }
  thinned += n; kept += kept_(n).length;
}

await doc.transform(dedup(), dequantize(), weld());
let before = 0, after = 0;
const meshScale = new Map();
for (const node of root.listNodes()) {
  const m = node.getMesh(); if (!m || node.getExtension('EXT_mesh_gpu_instancing')) continue;
  const w = node.getWorldMatrix();
  const s = Math.cbrt(Math.abs(w[0] * (w[5] * w[10] - w[6] * w[9]) - w[4] * (w[1] * w[10] - w[2] * w[9]) + w[8] * (w[1] * w[6] - w[2] * w[5]))) || 1;
  meshScale.set(m, Math.max(meshScale.get(m) || 0, s));
}
for (const mesh of root.listMeshes()) {
  if (!meshScale.has(mesh)) continue; // instanced meshes (cards, trees) stay as they are
  if (ONLY && !ONLY.test(mesh.getName())) continue;
  for (const prim of mesh.listPrimitives()) {
    const idx = prim.getIndices(), pos = prim.getAttribute('POSITION');
    if (!idx || !pos || prim.getMode() !== 4 || idx.getCount() / 3 < MIN_TRIS) continue;
    const P = new Float32Array(pos.getArray()), I = new Uint32Array(idx.getArray());
    // ground meets its neighbours (other tiles, other materials) along its border, so its border stays; a part (a
    // girder, a railing) is free, its open edges included
    const ground = GROUND.test(mesh.getName()) || GROUND.test(prim.getMaterial()?.getName() ?? '');
    const [S] = MeshoptSimplifier.simplify(I, P, 3, 3, ERR_M / meshScale.get(mesh), ground ? ['ErrorAbsolute', 'LockBorder'] : ['ErrorAbsolute']);
    before += I.length / 3; after += S.length / 3;
    if (S.length >= 3 && S.length < I.length) { idx.setArray(S); compactPrimitive(prim); }
  }
}
await doc.transform(prune());
if (scripted) await meshoptFloatPositions(doc);
else await doc.transform(meshopt({ encoder: MeshoptEncoder }));
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, keepShared(await io.writeBinary(doc), sharedRefs(uris, inp, out)));
console.log('mid', basename(inp), `instances ${thinned} -> ${kept}, simplified triangles ${before} -> ${after}`);
