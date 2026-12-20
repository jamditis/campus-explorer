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

const DIR = process.argv[2], OUT = `${DIR}/lite/town.glb`;
if (!DIR) { console.error('usage: node town_lite.mjs DIR'); process.exit(64); }
const TILES = ['context', 'n_context', 'sw_context'], MIN_M = 60, WIDE_M = 5000, ERR_M = 2, FAR_M = 8, PATH_M = 0.3, WELD = 50;
const DROP = /^(Rail |Contact wire|Roof_|el_vent|Footpath control|Tree_)|joint|fence/i;
const PATHS = /^(Footpaths|Roads)_OSM/; // narrow, so within PATH_M
const CAMPUS = /^Terrain_LiDAR/, CELL_M = 4, FILL = 5, SINK_M = 0.6; // the campus ground as a height grid (campusGrid)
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
/** The campus ground's vertices [x, y, z, ...] as one height grid: { P, I }. */
function campusGrid(V) {
  const sum = new Map(), key = (i, j) => i * 65536 + j, at = k => [Math.floor(k / 65536), k % 65536];
  let x0 = Infinity, z0 = Infinity;
  for (let i = 0; i < V.length; i += 3) { x0 = Math.min(x0, V[i]); z0 = Math.min(z0, V[i + 2]); }
  x0 -= (FILL + 1) * CELL_M; z0 -= (FILL + 1) * CELL_M;
  for (let i = 0; i < V.length; i += 3) {
    const k = key(Math.round((V[i] - x0) / CELL_M), Math.round((V[i + 2] - z0) / CELL_M)), c = sum.get(k) ?? [0, 0];
    c[0] += V[i + 1]; c[1]++; sum.set(k, c);
  }
  const h = new Map([...sum].map(([k, [y, n]]) => [k, y / n])), round = [-1, 0, 1].flatMap(i => [-1, 0, 1].map(j => [i, j]));
  for (let n = 0; n < FILL; n++) {
    const add = new Map();
    for (const [k, y] of h) for (const [di, dj] of round) {
      const [i, j] = at(k), m = key(i + di, j + dj); if (h.has(m)) continue;
      const c = add.get(m) ?? [0, 0]; c[0] += y; c[1]++; add.set(m, c);
    }
    for (const [k, [y, c]] of add) h.set(k, y / c);
  }
  const id = new Map([...h.keys()].map((k, n) => [k, n])), P = [], I = [];
  for (const [k, y] of h) {
    const [i, j] = at(k), [b, c, d] = [key(i + 1, j), key(i, j + 1), key(i + 1, j + 1)].map(q => id.get(q)), a = id.get(k);
    P.push(x0 + i * CELL_M, y - SINK_M, z0 + j * CELL_M);
    if (b !== undefined && c !== undefined && d !== undefined) I.push(a, c, b, b, c, d);
  }
  return { P: new Float32Array(P), I: new Uint32Array(I) };
}
/** Only the vertices in use, with normals weighted by triangle area. */
function finish(P, I) {
  const remap = new Map(), p = [];
  const index = Uint32Array.from(I, i => {
    let j = remap.get(i);
    if (j === undefined) { remap.set(i, j = p.length / 3); p.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); }
    return j;
  });
  const n = new Float32Array(p.length);
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
    const [ux, uy, uz, vx, vy, vz] = [0, 1, 2].map(k => p[b + k] - p[a + k]).concat([0, 1, 2].map(k => p[c + k] - p[a + k]));
    for (const k of [a, b, c]) { n[k] += uy * vz - uz * vy; n[k + 1] += uz * vx - ux * vz; n[k + 2] += ux * vy - uy * vx; }
  }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; for (let k = 0; k < 3; k++) n[i + k] /= l; }
  return { p: new Float32Array(p), n, index };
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
    const { P, I } = campusGrid(campus), [J] = MeshoptSimplifier.simplify(I, P, 3, 0, 0.5, ['ErrorAbsolute']);
    part.addChild(doc.createNode('Terrain').setMesh(doc.createMesh('Terrain').addPrimitive(primitive(P, J, LAWN))));
  }
}
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 8 }));
await io.write(OUT, doc);
console.log(`town_lite: ${was} -> ${now} triangles, ${statSync(OUT).size} bytes`);
