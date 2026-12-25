// Trees that grow through a building (#243): the part of every tree's bark and leaves that lies under a roof.
//   usage: node tree_walls.mjs [models/main] [--limit 0.02] [--all]
// Reads the published tiles (about 30 s), lists each tree with more than the limit inside a building, worst first, and
// exits 1 when there is one. --all lists every tree that touches a building. A tree that fails must be moved or taken
// out in its source (the export can join two single trees into one mesh: look at both): the main .blend for t_ tiles,
// the area's plan in blender/scripted/ for sw_ tiles.
import { readdirSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { toModel } from './glbcut.mjs';
import { kind } from './pave.mjs';
import { addTop, shareUnderRoof } from './sweep_geom.mjs';

const args = process.argv.slice(2), all = args.includes('--all'), at = args.indexOf('--limit');
const limit = at < 0 ? 0.02 : Number(args[at + 1]);
if (!(limit >= 0 && limit < 1)) { console.error('tree_walls: --limit takes a number from 0 to 1'); process.exit(2); }
const dir = args.find((a, i) => !a.startsWith('--') && (at < 0 || i !== at + 1)) ?? new URL('../../models/main', import.meta.url).pathname;
// parts that are no building: ground is left out by pave.mjs's kind(), these by name
const LOOSE = /bark|leaf|foliage|tree|shrub|hedge|lamp|sign|rail|fence|wire|pole|lawn|grass|terrain|ground|mulch|curb|walk|stair|step/i;
const SAMPLES = 6000; // points read of one tree's part, held as numbers in a row: as an array each, those of 4,350 trees fill 4 GB

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const top = new Map(), trees = new Map();

function addTree(file, name, w, inst, prim, pos, mat, cat) {
  const T = inst?.getAttribute('TRANSLATION'), R = inst?.getAttribute('ROTATION'), K = inst?.getAttribute('SCALE');
  const bark = cat === 'bark' || /bark|trunk|branch/i.test(mat), step = Math.max(1, Math.floor(pos.getCount() / SAMPLES));
  for (let k = 0; k < (T ? T.getCount() : 1); k++) {
    const t = T ? T.getElement(k, []) : [0, 0, 0], [a, b, c, d] = R ? R.getElement(k, []) : [0, 0, 0, 1], s = K ? K.getElement(k, []) : [1, 1, 1];
    const id = `${file} ${name} ${toModel(w, t).map(v => v.toFixed(2))}`; // a plain node has its place in w
    if (!trees.has(id)) trees.set(id, { file, name, bark: [], leaf: [] });
    const points = new Float32Array(3 * Math.ceil(pos.getCount() / step)); trees.get(id)[bark ? 'bark' : 'leaf'].push(points);
    for (let i = 0, n = 0; i < pos.getCount(); i += step, n += 3) {
      const p = pos.getElement(i, []), x = p[0] * s[0], y = p[1] * s[1], z = p[2] * s[2];
      const tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x); // turned by the quaternion
      points.set(toModel(w, [x + d * tx + b * tz - c * ty + t[0], y + d * ty + c * tx - a * tz + t[1], z + d * tz + a * ty - b * tx + t[2]]), n);
    }
  }
}

// every tile with trees or buildings, the areas' own tiles (sw_diner_t_...) too; rooms (sw_in_...) stand inside a building
for (const file of readdirSync(dir).filter(f => /^(?!sw_in_)(([a-z0-9]+_)*t_.*|context)\.glb$/.test(f))) {
  const doc = await io.read(`${dir}/${file}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh) continue;
    const w = node.getWorldMatrix(), inst = node.getExtension('EXT_mesh_gpu_instancing'), name = mesh.getName(), tree = /^Tree_/i.test(name);
    if (inst && !tree) continue;
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION'); if (prim.getMode() !== 4 || !pos) continue;
      const mat = prim.getMaterial()?.getName() ?? '', cat = prim.getMaterial()?.getExtras()?.cat ?? '';
      if (tree) { addTree(file, name, w, inst, prim, pos, mat, cat); continue; }
      if (kind(name, mat, cat) || LOOSE.test(`${cat} ${mat} ${node.getName()}`)) continue;
      const P = Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, [])));
      const ix = prim.getIndices()?.getArray() ?? [...P.keys()];
      for (let t = 0; t < ix.length; t += 3) addTop(top, P[ix[t]], P[ix[t + 1]], P[ix[t + 2]], `${node.getName()} (${file})`);
    }
  }
}

if (!trees.size || !top.size) { console.error(`tree_walls: no trees or no roofs read from ${dir}`); process.exit(2); }
const found = [], unpack = parts => parts.flatMap(p => Array.from({ length: p.length / 3 }, (_, i) => [p[3 * i], p[3 * i + 1], p[3 * i + 2]]));
for (const { file, name, ...parts } of trees.values()) {
  const bark = unpack(parts.bark), leaf = unpack(parts.leaf), points = bark.concat(leaf), stem = bark.length ? bark : leaf;
  const foot = stem.reduce((m, p) => p[2] < m[2] ? p : m), { share, name: roof } = shareUnderRoof(points, foot[2], top);
  if (share > 0) found.push({ file, name, foot, share, roof });
}
found.sort((a, b) => b.share - a.share);
const bad = found.filter(r => r.share > limit);
for (const r of all ? found : bad) console.log(`${(100 * r.share).toFixed(1)} % of ${r.name} at (${r.foot.slice(0, 2).map(v => v.toFixed(1)).join(', ')}) in ${r.file} is inside ${r.roof}`);
console.log(`tree_walls: ${trees.size} trees, ${found.length} touch a building, ${bad.length} over ${100 * limit} %`);
process.exit(bad.length ? 1 : 0);
