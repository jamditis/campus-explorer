// Road surfaces that stop a little short of each other (two sources, or two sheets of one lot) leave a slit with lawn
// in it across the road. In the site build (site.sh), before pave_ground.mjs, each slit up to WIDE wide is filled with
// asphalt (gaps.mjs); pave_ground.mjs then puts the lawn under it. A wider strip, a step between the surfaces, or a
// slit with something in it (a curb, a walk, a bank) stays.
//   node road_gaps.mjs MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { kind, TopIndex } from './pave.mjs';
import { gapQuads, LEVEL, openEdges } from './gaps.mjs';
import { toModel } from './glbcut.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const [dir] = process.argv.slice(2);
if (!dir) { console.error('usage: node road_gaps.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort();
const HEAD = 2; // metres over a road that something in a gap is looked for
const BASE = 'SW_asphalt_base'; // the scripted ground's plain asphalt (blender/scripted/ground.py)

function* prims(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const w = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const m = prim.getMaterial(), cat = m?.getExtras()?.cat ?? '', pos = prim.getAttribute('POSITION'), p = [0, 0, 0];
      const what = kind(mesh.getName(), m?.getName() ?? '', cat);
      yield { mesh, mat: m, what: what === 'paving' && cat === 'asphalt' ? 'road' : what,
        points: () => Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), ix: prim.getIndices().getArray() };
    }
  }
}

// 1. every road surface, its open edges, and the gaps between them (nothing in the way yet)
const roads = new TopIndex(), edges = [], docs = new Map();
for (const f of files) {
  docs.set(f, await io.read(`${dir}/${f}`));
  for (const { mat, what, points, ix } of prims(docs.get(f))) {
    if (what !== 'road') continue;
    const P = points(), flat = [];
    for (let t = 0; t < ix.length; t += 3) if (roads.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]], `${f}\n${mat.getName()}`)) flat.push(ix[t], ix[t + 1], ix[t + 2]);
    edges.push(...openEdges(P, flat));
  }
}
const first = gapQuads(edges, roads), spots = new Set(), CELL = 1, spot = (x, y) => `${Math.floor(x / CELL)} ${Math.floor(y / CELL)}`;
for (const q of first) for (const [x, y] of q) spots.add(spot(x, y));

// 2. what else stands at those gaps: anything built, and soft ground that is a bank and not the lawn in the slit
const other = new TopIndex(0), soft = new TopIndex(0.3);
for (const f of files) for (const { what, points, ix } of prims(docs.get(f))) {
  if (what === 'road') continue;
  const P = points();
  for (let t = 0; t < ix.length; t += 3) {
    const T = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], xs = T.map(p => p[0]), ys = T.map(p => p[1]);
    let near = false;
    const x0 = Math.floor(Math.min(...xs) / CELL), x1 = Math.floor(Math.max(...xs) / CELL), y0 = Math.floor(Math.min(...ys) / CELL), y1 = Math.floor(Math.max(...ys) / CELL);
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > 1e4) continue; // the far ground's large faces
    for (let x = x0; x <= x1 && !near; x++) for (let y = y0; y <= y1 && !near; y++) near = spots.has(`${x} ${y}`);
    if (near) (what === 'soft' ? soft : other).add(...T);
  }
}
const blocked = (x, y, z) => {
  const s = soft.top(x, y);
  return s !== null && s > z + LEVEL && s < z + HEAD || other.all(x, y).some(([h]) => h > z - LEVEL && h < z + HEAD);
};
const quads = gapQuads(edges, roads, blocked);

// the roads under a quad's corners; a quad between the laps has none, so its neighbours' a lap away
const nearest = q => [[0, 1], [3, 2], [1, 0], [2, 3]].flatMap(([i, j]) => [0, 0.03].map(d => { const [p, o] = [q[i], q[j]], l = Math.hypot(p[0] - o[0], p[1] - o[1]) || 1; return roads.at(p[0] + (p[0] - o[0]) / l * d, p[1] + (p[1] - o[1]) / l * d)[1]; }));

// 3. each fill in the tile and the material of the road it starts from; a painted sheet has no plain part, so there the
// scripted ground's plain asphalt
const into = new Map();
for (const q of quads) {
  const label = nearest(q).filter(Boolean);
  const [f, mat] = (label.find(l => !/_painted_/.test(l)) ?? label[0] ?? '').split('\n');
  if (!f) continue;
  const k = `${f}\n${mat}`; into.has(k) ? into.get(k).push(q) : into.set(k, [q]);
}
let base = null; // BASE as some tile has it
for (const doc of docs.values()) base ??= doc.getRoot().listMaterials().find(m => m.getName() === BASE);
const changed = new Set();
for (const [k, list] of into) {
  const [f, name] = k.split('\n'), doc = docs.get(f), root = doc.getRoot();
  let mat = root.listMaterials().find(m => m.getName() === name);
  if (mat.getBaseColorTexture()) {
    mat = root.listMaterials().find(m => m.getName() === BASE) ?? doc.createMaterial(BASE).setExtras({ ...base.getExtras() })
      .setBaseColorFactor(base.getBaseColorFactor()).setRoughnessFactor(base.getRoughnessFactor()).setMetallicFactor(base.getMetallicFactor());
  }
  const buffer = root.listBuffers()[0], P = list.flat(), tris = list.flatMap((_, i) => [4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3]);
  const acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buffer);
  const prim = doc.createPrimitive().setMaterial(mat).setAttribute('POSITION', acc('VEC3', new Float32Array(P.flatMap(([x, y, z]) => [x, z, -y]))))
    .setAttribute('NORMAL', acc('VEC3', new Float32Array(P.flatMap(() => [0, 1, 0])))).setIndices(acc('SCALAR', P.length > 65535 ? new Uint32Array(tris) : new Uint16Array(tris)));
  const node = `SW_ground_road_gap_${mat.getName()}_UNVERIFIED`;
  (root.getDefaultScene() ?? root.listScenes()[0]).addChild(doc.createNode(node).setMesh(doc.createMesh(node).addPrimitive(prim)));
  changed.add(f);
}
for (const f of changed) {
  const doc = docs.get(f), path = `${dir}/${f}`;
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
const area = q => Math.abs(q.reduce((s, p, i) => { const r = q[(i + 1) % 4]; return s + p[0] * r[1] - r[0] * p[1]; }, 0)) / 2;
console.log(`road gaps: ${quads.length} pieces, ${quads.reduce((s, q) => s + area(q), 0).toFixed(1)} m2, in ${changed.size} tiles; ${first.length - quads.length} pieces with something in the way stay open`);
if (process.env.GAPS) for (const q of quads) console.log(q[0].map(v => v.toFixed(2)).join(' '), roads.at(...q[0])[1]?.replaceAll('\n', ' '));
