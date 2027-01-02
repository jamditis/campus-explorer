// No ground inside a rough interior: in the site build (site.sh), take the other sources' ground out of every published
// tile where it lies inside an interior volume's rooms, so the ground of the main and north models and of the
// scripted areas never shows through a floor. viewer/rooms.json gives each volume its outline `ring` (viewer frame x,
// z), its wall `edge` (outline to the lining), its level 1 floor `levels[0].y` and its top `ceiling`. The rooms are the
// outline moved `edge` inward, from FLOOR_DROP under level 1 up to the ceiling; a ground triangle in there goes, cut
// exactly at the lining and at both levels (volume.mjs). Ground is what edge.py takes for ground
// (blender/scripted/ground_patterns.json); buildings, their parts and the interiors' own objects (told by their materials) stay. Runs on the
// committed tiles' copies in _site, so every export (the hourly sessions', the door sessions', the scripted build's)
// gets it without a tile change.
//   node rooms_cut.mjs viewer/rooms.json blender/scripted/ground_patterns.json MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { getBounds } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { groundTest, region, cutVolume, inset } from './volume.mjs';
import { toModel, boxMeets, rewrite } from './glbcut.mjs';
import { having } from './outline.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

// metres under level 1 from which the rooms reach down: ground that close under the slab could show through it
const FLOOR_DROP = 0.1;
const [roomsFile, groundFile, dir] = process.argv.slice(2);
if (!roomsFile || !groundFile || !dir) { console.error('usage: node rooms_cut.mjs ROOMS.json GROUND_PATTERNS.json MODELS_DIR'); process.exit(2); }
const byName = groundTest(JSON.parse(readFileSync(groundFile, 'utf8')));
const isGround = (mesh, prim) => byName(mesh.getName(), prim.getMaterial()?.getName());
const vols = (JSON.parse(readFileSync(roomsFile, 'utf8')).volumes ?? []).map(v => {
  const ring = inset(v.ring.map(([x, z]) => [x, -z]), v.edge ?? 0); // model frame: y north = -z
  return { id: v.id, reg: region(ring), above: v.levels[0].y - FLOOR_DROP, below: v.ceiling ?? v.y1 };
});
if (!vols.length) { console.log('rooms cut: no interior volumes'); process.exit(0); }

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const total = Object.fromEntries(vols.map(v => [v.id, { removed: 0, cut: 0 }]));

const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), inRooms = (_, [x0, y0, x1, y1]) => vols.some(v => boxMeets([x0, y0], [x1, y1], v.reg.bx));
for (const f of having(dir, files, inRooms)) {
  const doc = await io.read(`${dir}/${f}`);
  let changed = false;
  const what = new Map(); // 'volume mesh material' -> triangles removed or cut
  const note = (v, label, k) => what.set(`${v.id} ${label}`, (what.get(`${v.id} ${label}`) ?? 0) + k);
  for (const node of doc.getRoot().listNodes()) {
    let mesh = node.getMesh();
    if (!mesh) continue;
    const w = node.getWorldMatrix();
    const { min, max } = getBounds(node), lo = [min[0], -max[2]], hi = [max[0], -min[2]];
    const near = vols.filter(v => boxMeets(lo, hi, v.reg.bx) && max[1] > v.above && min[1] < v.below);
    if (!near.length) continue;
    if (node.getExtension('EXT_mesh_gpu_instancing') || !mesh.listPrimitives().some(p => isGround(mesh, p))) continue;
    // a mesh that two nodes share is cut for this node's place only: it gets a copy of its own first
    if (mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) {
      const own = doc.createMesh(mesh.getName());
      for (const p of mesh.listPrimitives()) own.addPrimitive(p.clone());
      node.setMesh(own); mesh = own;
    }
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices() || !isGround(mesh, prim)) continue;
      const pos = prim.getAttribute('POSITION'), n = pos.getCount(), p = [0, 0, 0];
      const X = new Array(n), Y = new Array(n), Z = new Array(n);
      for (let i = 0; i < n; i++) { pos.getElement(i, p); [X[i], Y[i], Z[i]] = toModel(w, p); }
      const pts = { X, Y, Z }, added = [];
      let tris = Array.from(prim.getIndices().getArray()), any = false;
      for (const v of near) {
        const r = cutVolume(pts, added, tris, v.reg, v.above, v.below);
        if (!r.removed && !r.cut) continue;
        total[v.id].removed += r.removed; total[v.id].cut += r.cut;
        note(v, `${mesh.getName()} ${prim.getMaterial()?.getName() ?? ''}`, r.removed + r.cut);
        tris = r.keep; any = true;
      }
      if (!any) continue;
      changed = true;
      if (!tris.length) { mesh.removePrimitive(prim); prim.dispose(); continue; }
      rewrite(prim, n, added, tris);
    }
    if (!mesh.listPrimitives().length) node.setMesh(null);
  }
  if (!changed) continue;
  for (const m of doc.getRoot().listMeshes()) if (!m.listPrimitives().length) m.dispose();
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  // same encoding as `gltf-transform optimize --compress meshopt` wrote
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
  for (const [k, n] of what) console.log(`rooms cut ${f} ${k}: ${n}`);
}
for (const [id, t] of Object.entries(total)) console.log(`rooms cut ${id}: removed ${t.removed} ground triangles, cut ${t.cut} at the lining or a level`);
