// The town's ground for a phone's opening view: lite/town.glb, a light stand-in for the tiles round the campus that
// have no square of their own (context.glb and the like), which are too large to arrive before the opening picture fades.
//   node town_lite.mjs DIR       (DIR: models/main of the site build)
// Ground, roads and towers only: meshes under MIN_M across, instanced ones and what DROP names are left out. Every
// mesh is welded at 2 cm, its normals set aside, simplified within ERR_M (FAR_M for the ground past the town, over
// WIDE_M across, PATH_M for the campus paths), and given smooth normals again. The skyline keeps its shape. One node per tile, named after it, so
// the viewer drops each part when the tile it stands for is in.
// The campus's own ground is cut round every path and building, which no simplifier thins much. It becomes one height
// grid of CELL_M cells instead: the mean height in each cell, gaps up to FILL cells filled from their neighbours, SINK_M
// lower so that it stays under the paths of the squares.
import { Document, NodeIO, getBounds } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
import { meshopt } from '@gltf-transform/functions';
import { existsSync, statSync } from 'node:fs';
import { heightGrid, finish } from './town_mesh.mjs';

const DIR = process.argv[2], OUT = `${DIR}/lite/town.glb`;
if (!DIR) { console.error('usage: node town_lite.mjs DIR'); process.exit(64); }
const TILES = ['context', 'n_context', 'sw_context'], MIN_M = 60, WIDE_M = 5000, ERR_M = 2, FAR_M = 8, PATH_M = 0.3, WELD = 50;
const DROP = /^(Rail |Contact wire|Roof_|el_vent|Footpath control|Tree_)|joint|fence/i;
const PATHS = /^(Footpaths|Roads)_OSM/; // narrow, so within PATH_M
const CAMPUS = /^Terrain_LiDAR/, CELL_M = 4, FILL = 5, SINK_M = 0.6; // the campus ground as a height grid (heightGrid)
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

let was = 0, now = 0;
const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene('town'), mats = new Map();
doc.getRoot().setDefaultScene(scene);
const attr = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);

// the viewer's own lawn (look.js), green from the first frame: the aerial ground's colour is pale until the land map is in
const LAWN = doc.createMaterial('Lawn').setRoughnessFactor(1).setMetallicFactor(0).setExtras({ cat: 'grass' });
mats.set(LAWN, LAWN);

/** One primitive welded in world space: { P, I }. */
function weld(prim, W) {
  const pos = prim.getAttribute('POSITION'), idx = prim.getIndices().getArray(), at = new Map(), P = [], I = [], el = [];
  const map = Uint32Array.from({ length: pos.getCount() }, (_, i) => {
    pos.getElement(i, el);
    const v = [0, 1, 2].map(k => W[k] * el[0] + W[4 + k] * el[1] + W[8 + k] * el[2] + W[12 + k]);
    const key = v.map(x => Math.round(x * WELD)).join(); let j = at.get(key);
    if (j === undefined) { at.set(key, j = P.length / 3); P.push(...v); }
    return j;
  });
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [map[idx[t]], map[idx[t + 1]], map[idx[t + 2]]];
    if (a !== b && b !== c && a !== c) I.push(a, b, c);
  }
  return { P: new Float32Array(P), I: new Uint32Array(I) };
}
function primitive(P, I, m) {
  const f = finish(P, I); now += I.length / 3;
  if (!mats.has(m)) mats.set(m, doc.createMaterial(m.getName()).setBaseColorFactor(m.getBaseColorFactor()).setRoughnessFactor(m.getRoughnessFactor())
    .setMetallicFactor(m.getMetallicFactor()).setDoubleSided(m.getDoubleSided()).setExtras({ cat: m.getExtras().cat ?? '' }));
  return doc.createPrimitive().setMaterial(mats.get(m)).setAttribute('POSITION', attr('VEC3', f.p)).setAttribute('NORMAL', attr('VEC3', f.n)).setIndices(attr('SCALAR', f.index));
}

for (const name of TILES) {
  const light = `${DIR}/lite/${name}.glb`, file = existsSync(light) ? light : `${DIR}/${name}.glb`;
  if (!existsSync(file)) continue;
  const part = doc.createNode(name), campus = []; scene.addChild(part);
  for (const node of (await io.read(file)).getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing') || DROP.test(mesh.getName())) continue;
    const { min, max } = getBounds(node), size = Math.max(max[0] - min[0], max[2] - min[2]);
    if (size < MIN_M && max[1] - min[1] < MIN_M) continue;
    const out = doc.createMesh(mesh.getName());
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4) continue;
      let { P, I } = weld(prim, node.getWorldMatrix()); was += I.length / 3;
      if (CAMPUS.test(mesh.getName())) { for (const v of P) campus.push(v); continue; }
      if (!/skyline/i.test(mesh.getName())) [I] = MeshoptSimplifier.simplify(I, P, 3, 0, PATHS.test(mesh.getName()) ? PATH_M : size > WIDE_M ? FAR_M : ERR_M, ['ErrorAbsolute', 'Prune']);
      if (I.length) out.addPrimitive(primitive(P, I, prim.getMaterial()));
    }
    if (out.listPrimitives().length) part.addChild(doc.createNode(mesh.getName()).setMesh(out)); else out.dispose();
  }
  if (campus.length) {
    const { P, I } = heightGrid(campus, { cell: CELL_M, fill: FILL, sink: SINK_M }), [J] = MeshoptSimplifier.simplify(I, P, 3, 0, 0.5, ['ErrorAbsolute']);
    part.addChild(doc.createNode('Terrain').setMesh(doc.createMesh('Terrain').addPrimitive(primitive(P, J, LAWN))));
  }
}
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 8 }));
await io.write(OUT, doc);
console.log(`town_lite: ${was} -> ${now} triangles, ${statSync(OUT).size} bytes`);
