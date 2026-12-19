// Far-distance version of a campus tile: drops instanced nodes (trees, repeated assets: the viewer keeps the full
// tile's instances), interiors and meshes smaller than MIN m, then simplifies what is left without tearing it. usage: node lod.mjs in.glb out.glb
// A piece the simplifying cut down (a mast's antenna, goalposts) is put back whole (pack.mjs keepSkyline).
// Its images are half size per side (pack.mjs farImageSize); normals are 8-bit octahedral, as in the full tile.
// A far version that keeps 80 % or more of both the tile's plain triangles and its draw calls, or nothing at all, is
// not written (and an old one is removed): the viewer then draws the full tile at every distance (pack.mjs farWorthIt).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, prune, dedup, meshopt, getBounds, compactPrimitive, dequantize, compressTexture } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import { basename } from 'node:path';
import { meshoptFloatPositions } from './meshopt-float.mjs';
import { farImageSize, farWorthIt, keepSkyline } from './pack.mjs';
import { keepShared, sharedRefs } from './tex.mjs';
import { writeFileSync, rmSync } from 'node:fs';
const [inp, out] = process.argv.slice(2);
const scripted = basename(inp).startsWith('sw_');
const MIN = +(process.env.MIN || 6), RATIO = +(process.env.RATIO || 0.3), ERR_M = +(process.env.ERR_M || 0.25); // error in metres
await Promise.all([MeshoptSimplifier.ready, MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(inp);
const uris = doc.getRoot().listTextures().map(t => t.getURI()); // shared images (tex/) the tile names
const root = doc.getRoot();
// triangles and draw calls of the plain (not instanced) meshes: what a far version stands in for
function plain() {
  let tris = 0, draws = 0;
  for (const n of root.listNodes()) {
    const m = n.getMesh(); if (!m || n.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const p of m.listPrimitives()) { draws++; if (p.getMode() === 4) tris += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION')?.getCount() ?? 0) / 3; }
  }
  return { tris, draws };
}
const full = plain();
// The windows' flat parts stay, as instances: on the lite profile a far version often stands in for a tile that is
// not in memory, and a building without its windows reads as a hole (University Hall, CELS, Memorial, CCOM). From
// there a window reads as its blind and the room behind (a few triangles each); its frame, reveal and sill (50 to 300
// triangles) and the glass go. The viewer hides the full tile's window batches while the far version is drawn
// (viewer/world.js FAR_KEEPS, the same name rule). Other instances (trees, leaf cards, lamp posts, catenary poles) are
// not seen from there and go.
const FAR_KEEPS = /_Win_/, FAR_PART = /_(blind|wall|back)(\.\d+)?$/, FAR_TRIS = 4;
const tris = m => m.listPrimitives().reduce((s, p) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0);
const keptInst = new Set();
let dropped = 0;
for (const node of root.listNodes()) {
  const mesh = node.getMesh(); if (!mesh) continue;
  const inst = node.getExtension('EXT_mesh_gpu_instancing');
  if (inst && FAR_KEEPS.test(mesh.getName()) && FAR_PART.test(mesh.getName()) && tris(mesh) <= FAR_TRIS) { keptInst.add(mesh); continue; }
  if (inst) { node.setMesh(null); node.setExtension('EXT_mesh_gpu_instancing', null); for (const a of inst.listAttributes()) a.dispose(); inst.dispose(); dropped++; continue; }
  const b = getBounds(node); const d = Math.hypot(b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]);
  if (d < MIN) { node.setMesh(null); dropped++; }
}
// interiors (floors, ceilings, rooms) only show through gaps from far away, and glazing is see-through:
// drop those primitives, keeping the opaque rest of a mesh (a roof mesh can carry a few glass triangles).
// Decals (export_web.py: a soft procedural mask, see-through at 0.3; #272) go too, by the same BLEND rule: a faint
// stain or soil edge is below a pixel's worth of contrast at far-version distance, as the small parts dropped above.
const INTERIOR = /(^|_)int_|interior|ceiling|carpet|_floor|floor_|_room|lounge|newsroom/i;
for (const n of root.listNodes()) { const m = n.getMesh(); if (m && INTERIOR.test(m.getName())) { n.setMesh(null); dropped++; } }
for (const mesh of root.listMeshes()) for (const p of mesh.listPrimitives()) {
  const mat = p.getMaterial();
  if (mat && (mat.getAlphaMode() === 'BLEND' || INTERIOR.test(mat.getName()))) { mesh.removePrimitive(p); p.dispose(); }
}
for (const n of root.listNodes()) if (n.getMesh() && !n.getMesh().listPrimitives().length) n.setMesh(null);
await doc.transform(prune(), dedup(), dequantize(), weld());
// Ground primitives share edges with other materials and tiles. Keep those borders when reducing the mesh.
// Elsewhere, prune small disconnected details that disappear at a few hundred metres.
let before = 0, after = 0, restored = 0;
const meshScale = new Map(), meshWorld = new Map();
for (const node of root.listNodes()) {
  const m = node.getMesh(); if (!m || keptInst.has(m)) continue;
  if (!meshWorld.has(m)) meshWorld.set(m, node.getWorldMatrix());
  const w = node.getWorldMatrix(); const s = Math.cbrt(Math.abs(w[0] * (w[5] * w[10] - w[6] * w[9]) - w[4] * (w[1] * w[10] - w[2] * w[9]) + w[8] * (w[1] * w[6] - w[2] * w[5]))) || 1;
  meshScale.set(m, Math.max(meshScale.get(m) || 0, s));
}
for (const mesh of root.listMeshes()) for (const prim of keptInst.has(mesh) ? [] : mesh.listPrimitives()) {
  const idx = prim.getIndices(), pos = prim.getAttribute('POSITION'); if (!idx || !pos || prim.getMode() !== 4) continue;
  const P = new Float32Array(pos.getArray()), I = new Uint32Array(idx.getArray());
  const errLocal = ERR_M / (meshScale.get(mesh) || 1);
  const ground = scripted && mesh.getName().startsWith('SW_ground_');
  const [S] = MeshoptSimplifier.simplify(I, P, 3, Math.max(3, Math.floor(I.length * RATIO / 3) * 3), errLocal, ['ErrorAbsolute', ground ? 'LockBorder' : 'Prune']);
  // pieces that simplifying cut down (a mast, goalposts) come back whole, so the skyline stays
  const { indices: J, restored: r } = keepSkyline(P, I, S, meshWorld.get(mesh)); restored += r;
  before += I.length / 3; after += J.length / 3;
  if (J.length < 3) { prim.dispose(); continue; }
  idx.setArray(J); compactPrimitive(prim);
}
for (const mesh of root.listMeshes()) if (!mesh.listPrimitives().length) mesh.dispose();
const far = plain();
if (!farWorthIt(full, far)) {
  rmSync(out, { force: true });
  console.log('lod', inp.split('/').pop(), `not written: ${far.tris} of ${full.tris} triangles, ${far.draws} of ${full.draws} draw calls`);
  process.exit(0);
}
await doc.transform(prune());
if (scripted) await meshoptFloatPositions(doc);
else await doc.transform(meshopt({ encoder: MeshoptEncoder }));
for (const t of root.listTextures()) {
  const size = t.getSize(), want = size && farImageSize(size);
  if (want && (want[0] !== size[0] || want[1] !== size[1])) await compressTexture(t, { encoder: sharp, targetFormat: 'webp', resize: want });
}
console.log('tris', before, '->', after, 'pieces kept whole', restored);
// an image left as it was (64 px or less) still names its shared file, from the far version's folder
writeFileSync(out, keepShared(await io.writeBinary(doc), sharedRefs(uris, inp, out)));
console.log('lod', inp.split('/').pop(), 'dropped nodes', dropped);
