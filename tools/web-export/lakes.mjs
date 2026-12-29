// The town's lakes (lakes.json) in the site build (site.sh), before the step that makes the skirt light and those that stand the town on it:
//  - the skirt (the 4 km of LiDAR ground, about 10 m between its points here) is cut exactly at each lake's outline and gets a bank there: from
//    under the water up to the land, and the dam where the lake has one, which the skirt's points miss (lake.mjs). Under the water lies a plain bed;
//  - `lakes.glb` holds the water's surface, in the material that the viewer draws as moving water (SW_water_*, viewer/water.js), and the gatehouse
//    in the reservoir. Both profiles take this file whole. ground_far.mjs then takes out the town's houses and trees that would stand in the water.
//   node lakes.mjs MODELS_DIR [LAKES.json]
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { getBounds, meshopt } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { bank, gatehouse, surface } from './lake.mjs';
import { cutVolume, region } from './volume.mjs';
import { boxMeets, rewrite, toModel } from './glbcut.mjs';
import { TONE } from '../../viewer/water-math.js';

const [dir, file = new URL('./lakes.json', import.meta.url)] = process.argv.slice(2);
if (!dir) { console.error('usage: node lakes.mjs MODELS_DIR [LAKES.json]'); process.exit(64); }
const SKIRT = `${dir}/skirt.glb`, OUT = `${dir}/lakes.glb`, BED = 2.5; // metres from the surface down to the bed
const { lakes, gatehouse: house } = JSON.parse(readFileSync(file, 'utf8'));
if (!existsSync(SKIRT)) { console.log('lakes: no skirt'); process.exit(0); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const view = ([x, y, z]) => [x, z, -y];

const doc = await io.read(SKIRT), root = doc.getRoot(), named = l => `Context_skirt_shore_${l.name}`;
if (root.listNodes().some(n => lakes.some(l => n.getName() === named(l)))) { console.log('lakes: done already'); process.exit(0); }
const regs = lakes.map(l => region(l.ring)), rims = lakes.map(() => []), stuff = lakes.map(() => null);
const M = 5; // metres round a lake's box in which the land is read
let removed = 0, cut = 0;
for (const node of root.listNodes()) {
  const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
  const { min, max } = getBounds(node), w = node.getWorldMatrix();
  regs.forEach((reg, l) => {
    const near = [reg.bx[0] - M, reg.bx[1] - M, reg.bx[2] + M, reg.bx[3] + M]; if (!boxMeets([min[0], -max[2]], [max[0], -min[2]], near)) return;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const pos = prim.getAttribute('POSITION'), n = pos.getCount(), pts = { X: [], Y: [], Z: [] }, e = [0, 0, 0], added = [];
      for (let i = 0; i < n; i++) { const p = toModel(w, pos.getElement(i, e)); pts.X.push(p[0]); pts.Y.push(p[1]); pts.Z.push(p[2]); }
      const all = [...prim.getIndices().getArray()], by = [];
      for (let t = 0; t < all.length; t += 3) { const T = all.slice(t, t + 3), [x, y] = [T.map(i => pts.X[i]), T.map(i => pts.Y[i])]; if (boxMeets([Math.min(...x), Math.min(...y)], [Math.max(...x), Math.max(...y)], near)) { by.push(...T); rims[l].push(T.map(i => [pts.X[i], pts.Y[i], pts.Z[i]])); } }
      if (!by.length) continue;
      const got = cutVolume(pts, added, all, reg); if (!got.removed && !got.cut) continue;
      removed += got.removed; cut += got.cut; if (/skirt_ortho/i.test(prim.getMaterial()?.getName() ?? '')) stuff[l] = prim.getMaterial();
      rewrite(prim, n, added, got.keep);
    }
  });
}
for (const mesh of root.listMeshes()) for (const prim of mesh.listPrimitives()) if (!prim.getIndices()?.getCount()) { prim.dispose(); if (!mesh.listPrimitives().length) { for (const n of root.listNodes()) if (n.getMesh() === mesh) n.dispose(); mesh.dispose(); } }

/** The land's height at (x, y) in the triangles `list`, or null. */
const landOf = list => (x, y) => {
  let best = null;
  for (const [a, b, c] of list) {
    const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(d) < 1e-9) continue;
    const p = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d, q = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d; if (p < -1e-6 || q < -1e-6 || p + q > 1 + 1e-6) continue;
    const z = p * a[2] + q * b[2] + (1 - p - q) * c[2]; if (best === null || z > best) best = z;
  }
  return best;
};
/** A primitive of `to` with the corners P and triangles `tris` (model frame), its normals smooth. */
function smoothPrim(to, material, { P, tris }) {
  const buffer = to.getRoot().listBuffers()[0] ?? to.createBuffer(), V = P.map(view), N = V.map(() => [0, 0, 0]);
  for (let t = 0; t < tris.length; t += 3) { const [a, b, c] = [0, 1, 2].map(k => V[tris[t + k]]), u = b.map((v, k) => v - a[k]), v = c.map((q, k) => q - a[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; for (const i of tris.slice(t, t + 3)) n.forEach((q, k) => { N[i][k] += q; }); }
  const vec = l => to.createAccessor().setType('VEC3').setArray(Float32Array.from(l.flat())).setBuffer(buffer);
  return to.createPrimitive().setMaterial(material).setAttribute('POSITION', vec(V)).setAttribute('NORMAL', vec(N.map(n => { const l = Math.hypot(...n) || 1; return n.map(q => q / l); })))
    .setIndices(to.createAccessor().setType('SCALAR').setArray(V.length > 65535 ? Uint32Array.from(tris) : Uint16Array.from(tris)).setBuffer(buffer));
}
const put = (to, name, prims) => { const mesh = to.createMesh(name); for (const p of prims) mesh.addPrimitive(p); (to.getRoot().listScenes()[0] ?? to.createScene()).addChild(to.createNode(name).setMesh(mesh)); };
lakes.forEach((l, i) => {
  if (!stuff[i]) throw new Error(`lakes: the skirt has no ground at ${l.name}`);
  put(doc, named(l), [smoothPrim(doc, stuff[i], bank(l, landOf(rims[i])))]); put(doc, `Context_skirt_bed_${l.name}`, [smoothPrim(doc, stuff[i], surface(l.ring, l.level - BED))]);
});
for (const a of root.listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(SKIRT, doc); // its positions are quantized already and stay as they are

// ---- the water and the gatehouse ----
const own = new Document(); own.createBuffer(); own.createScene();
// colours (linear): the roof from the aerial, brought to the light of the viewer by eye; the walls' and the door's are UNVERIFIED
const stuffOf = { concrete: ['SW_concrete_gatehouse', 'concrete', [0.42, 0.40, 0.36]], wall: ['SW_stone_gatehouse_UNVERIFIED', 'stone', [0.44, 0.40, 0.33]], trim: ['SW_painted_trim_gatehouse_UNVERIFIED', 'plaster', [0.62, 0.61, 0.57]], door: ['SW_metal_door_gatehouse_UNVERIFIED', 'metal', [0.07, 0.10, 0.09]], glass: ['SW_glass_gatehouse_UNVERIFIED', 'glass', [0.05, 0.07, 0.08]], roof: ['SW_metal_roof_gatehouse', 'metal', [0.30, 0.43, 0.44]] };
const material = ([name, cat, tone]) => own.createMaterial(name).setBaseColorFactor([...tone, 1]).setRoughnessFactor(cat === 'glass' ? 0.1 : 0.8).setMetallicFactor(0).setExtras(cat === 'glass' ? { cat, glass: true } : { cat });
const water = material(['SW_water_lake', 'water', TONE]);
for (const l of lakes) put(own, `SW_water_lake_${l.name}`, [smoothPrim(own, water, surface(l.ring, l.level))]);
put(own, `SW_building_${house.name}`, Object.entries(gatehouse(house)).map(([m, faces]) => { const P = [], tris = []; for (const f of faces) { const o = P.length; P.push(...f); for (let k = 1; k + 1 < f.length; k++) tris.push(o, o + k, o + k + 1); } return smoothPrim(own, material(stuffOf[m]), { P, tris }); }));
await own.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
own.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(OUT, own);
console.log(`lakes: ${lakes.length} lakes, ${removed} triangles of the skirt gone and ${cut} cut at their shores, lakes.glb ${(statSync(OUT).size / 1024).toFixed(1)} kB, skirt ${(statSync(SKIRT).size / 1048576).toFixed(2)} MB`);
