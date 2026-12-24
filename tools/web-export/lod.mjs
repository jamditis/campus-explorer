// Far-distance version of a campus tile: drops instanced nodes (trees, repeated assets: the viewer keeps the full
// tile's instances), interiors and meshes smaller than MIN m, then simplifies what is left without tearing it. usage: node lod.mjs in.glb out.glb
// A piece the simplifying cut down (a mast's antenna, goalposts) is put back whole (pack.mjs keepSkyline), and a tall
// lattice of thin bars (a TV tower) keeps its bars as prisms of three sides (pack.mjs latticeBars, barPrisms).
// Its images are half size per side (pack.mjs farImageSize); normals are 8-bit octahedral, as in the full tile.
// A far version that keeps 80 % or more of both the tile's plain triangles and its draw calls, or nothing at all, is
// not written (and an old one is removed): the viewer then draws the full tile at every distance (pack.mjs farWorthIt).
// Nor is one of a tile with a clock (pack.mjs hasClock).
import { NodeIO, MathUtils } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, prune, dedup, meshopt, getBounds, compactPrimitive, dequantize, compressTexture } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import { basename } from 'node:path';
import { meshoptFloatPositions } from './meshopt-float.mjs';
import { barPrisms, farImageSize, farWorthIt, hasClock, isInside, keepSkyline, latticeBars, paneQuads } from './pack.mjs';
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
if (hasClock(root.listNodes().map(n => n.getName()))) {
  rmSync(out, { force: true });
  console.log('lod', inp.split('/').pop(), 'not written: its clocks are drawn whole at every distance');
  process.exit(0);
}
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
// The windows: on the lite profile a far version often stands in for a tile that is not in memory, and a building
// without its windows reads as a hole (University Hall, CELS, Memorial, CCOM). From there a window reads as one dark
// pane, so each instanced window becomes one dark quad, all of a tile's in one mesh: two triangles a window and one
// draw call a tile. The quad is the window's glass, moved PANE_OUT out from its plane: the far version's simplified
// wall has closed over the opening, and a pane left in it would be hidden. The full tile's windows, if it is in
// memory, are drawn as well, behind the panes. Other instances (trees, leaf cards, lamp posts, catenary poles) are not
// seen from there and go with the rest below.
const PANE_OUT = 0.3; // metres
const keptInst = new Set();
{
  const families = new Map(); // a window type -> its back and blind batches
  for (const node of root.listNodes()) {
    const mesh = node.getMesh(), m = mesh?.getName().match(/^(.*_Win_.*)_(glass|back)(\.\d+)?$/);
    if (!m || !node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const f = families.get(m[1]) ?? {}; f[m[2]] = node; families.set(m[1], f);
  }
  const P = [], N = [], I = []; let mat = null, panes = 0;
  const unit = q => { const l = Math.hypot(...q) || 1; return q.map(v => v / l); };
  // each instance's matrix (column-major); a rotation is a unit quaternion: scaled back to length 1, it is right
  // whether or not the stored integers (normalized int16, pack.mjs) came decoded
  const instMats = nd => {
    const e = nd.getExtension('EXT_mesh_gpu_instancing'), T = e.getAttribute('TRANSLATION'), R = e.getAttribute('ROTATION'), S = e.getAttribute('SCALE');
    return Array.from({ length: (T ?? R ?? S).getCount() }, (_, i) => MathUtils.compose(T ? T.getElement(i, []) : [0, 0, 0], R ? unit(R.getElement(i, [])) : [0, 0, 0, 1], S ? S.getElement(i, []) : [1, 1, 1], []));
  };
  const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  const centre = n => { const a = n.getMesh().listPrimitives()[0]?.getAttribute('POSITION'), c = [0, 0, 0]; for (let k = 0; k < (a?.getCount() ?? 0); k++) { const v = a.getElement(k, []); for (let i = 0; i < 3; i++) c[i] += v[i] / a.getCount(); } return c; };
  for (const { glass: node, back } of families.values()) {
    if (!node || !back) continue; // out is from the room's back to the glass
    const prim = node.getMesh().listPrimitives()[0];
    const pos = prim?.getAttribute('POSITION'), idx = prim?.getIndices();
    if (!pos || pos.getCount() !== 4 || !idx || idx.getCount() !== 6) continue; // a quad, or not a pane
    const mats = instMats(node), backs = instMats(back), n = mats.length;
    if (backs.length !== n) continue; // the room behind each pane: the back of the same index
    const bw = back.getWorldMatrix(), bc = centre(back);
    const froms = backs.map(m => { const w = mul(bw, m); return [0, 1, 2].map(i => w[i] * bc[0] + w[4 + i] * bc[1] + w[8 + i] * bc[2] + w[12 + i]); });
    const quad = [0, 1, 2, 3].map(k => pos.getElement(k, [])), order = [0, 1, 2, 3, 4, 5].map(k => idx.getScalar(k));
    const q = paneQuads(node.getWorldMatrix(), mats, quad, order, PANE_OUT, froms), base = P.length / 3;
    P.push(...q.positions); N.push(...q.normals); for (const k of q.indices) I.push(base + k); panes += n;
  }
  if (panes) {
    const mat = doc.createMaterial('far_window_pane').setBaseColorFactor([0.1, 0.11, 0.12, 1]).setRoughnessFactor(0.35).setMetallicFactor(0).setDoubleSided(true);
    const buf = root.listBuffers()[0];
    const prim = doc.createPrimitive().setMaterial(mat)
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)).setBuffer(buf))
      .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)).setBuffer(buf))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(I)).setBuffer(buf));
    const mesh = doc.createMesh('far_windows').addPrimitive(prim); keptInst.add(mesh);
    root.listScenes()[0].addChild(doc.createNode('far_windows').setMesh(mesh));
    console.log('far windows', panes, 'panes', I.length / 3, 'triangles');
  }
}
let dropped = 0;
for (const node of root.listNodes()) {
  const mesh = node.getMesh(); if (!mesh) continue;
  const inst = node.getExtension('EXT_mesh_gpu_instancing');
  if (inst) { node.setMesh(null); node.setExtension('EXT_mesh_gpu_instancing', null); for (const a of inst.listAttributes()) a.dispose(); inst.dispose(); dropped++; continue; }
  const b = getBounds(node); const d = Math.hypot(b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]);
  if (d < MIN) { node.setMesh(null); dropped++; }
}
// interiors (floors, ceilings, rooms) only show through gaps from far away, and glazing is see-through:
// drop those primitives, keeping the opaque rest of a mesh (a roof mesh can carry a few glass triangles).
// Decals (export_web.py: a soft procedural mask, see-through at 0.3; #272) go too, by the same BLEND rule: a faint
// stain or soil edge is below a pixel's worth of contrast at far-version distance, as the small parts dropped above.
for (const n of root.listNodes()) { const m = n.getMesh(); if (m && isInside(m.getName())) { n.setMesh(null); dropped++; } }
for (const mesh of root.listMeshes()) for (const p of keptInst.has(mesh) ? [] : mesh.listPrimitives()) { // not the panes
  const mat = p.getMaterial();
  if (mat && (mat.getAlphaMode() === 'BLEND' || isInside(mat.getName()))) { mesh.removePrimitive(p); p.dispose(); }
}
for (const n of root.listNodes()) if (n.getMesh() && !n.getMesh().listPrimitives().length) n.setMesh(null);
await doc.transform(prune(), dedup(), dequantize(), weld());
// The bars of a tall lattice: too thin for the simplifier, which would leave the tower in crumbs. They leave their
// meshes here and come back below as one mesh, a primitive for each of the tower's materials.
const lattice = [];
{
  const own = new Map(); // a mesh -> its node; one that several nodes use, or a textured one, is no tower's
  for (const node of root.listNodes()) { const m = node.getMesh(); if (m) own.set(m, own.has(m) ? null : node); }
  const prims = [...own].filter(([mesh, node]) => node && !keptInst.has(mesh)).flatMap(([mesh, node]) => mesh.listPrimitives()
    .filter(p => p.getMode() === 4 && p.getIndices() && p.getMaterial() && !p.getMaterial().getBaseColorTexture()).map(p => ({ mesh, p, m: node.getWorldMatrix() })));
  const found = latticeBars(prims.map(({ p, m }) => ({ P: p.getAttribute('POSITION').getArray(), I: p.getIndices().getArray(), m })));
  found.forEach(({ bars, rest }, k) => {
    const { mesh, p } = prims[k], I = p.getIndices(); if (rest.length === I.getCount()) return;
    if (bars.length) lattice.push({ mat: p.getMaterial(), bars });
    if (rest.length) { I.setArray(rest); compactPrimitive(p); } else { mesh.removePrimitive(p); p.dispose(); }
  });
}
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
if (lattice.length) {
  const mesh = doc.createMesh('far_lattice'), buf = root.listBuffers()[0], acc = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buf);
  const byMat = new Map(); for (const { mat, bars } of lattice) byMat.set(mat, (byMat.get(mat) ?? []).concat(bars));
  for (const [mat, bars] of byMat) {
    const { positions, normals, indices } = barPrisms(bars); after += indices.length / 3;
    mesh.addPrimitive(doc.createPrimitive().setMaterial(mat).setIndices(acc('SCALAR', new Uint32Array(indices)))
      .setAttribute('POSITION', acc('VEC3', new Float32Array(positions))).setAttribute('NORMAL', acc('VEC3', new Float32Array(normals))));
  }
  root.listScenes()[0].addChild(doc.createNode('far_lattice').setMesh(mesh));
  console.log('far lattice', lattice.reduce((n, l) => n + l.bars.length, 0), 'bars');
}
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
