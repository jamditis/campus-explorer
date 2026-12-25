// A tree whose foot hangs over the ground gets it onto the ground, in the lists that trees_out.mjs wrote; its top stays, for that
// is what was measured (treefall.mjs rooted). The street trees were placed for the far field's coarse ground, some plain trees for
// ground that an area has graded since, and a tree whose trunk its file does not tell has a foot that is a guess; one hung 13 m up.
// The viewer brought them down in the page, with a ray for each street tree, and a phone, which never holds all the ground, left them hanging.
//   node trees_ground.mjs TILES_DIR   (rewrites the lists of the tiles and of their far versions, and the solid trunks; a second run changes nothing)
// The ground under a tree is the highest surface of any tile up to 1 m over its foot, of any material but leaves and trunks
// (treefall.mjs). site.sh runs it right after trees_out.mjs: it needs each tile's geometry inside its file.
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { ROW } from '../../viewer/trees-math.js';
import { buildGlb, parseGlb } from './tex.mjs';
import { fallOf, footOfWood, rooted, treeAt } from './treefall.mjs';

const dir = process.argv[2]; if (!dir) { console.error('usage: node trees_ground.mjs TILES_DIR'); process.exit(64); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const CELL = 8, FLAT = 1e-6, cellOf = (x, z) => `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`, NOT_GROUND = /^(Leaf|Bark)_/;

// every tree of the lists, by ground cell
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), lists = new Map(), cells = new Map();
for (const f of files) {
  const list = parseGlb(readFileSync(join(dir, f))).json.scenes?.[0]?.extras?.treeList; if (!list) continue;
  const trees = Array.from({ length: list.rows.length / ROW }, (_, i) => { const [x, y, z] = list.rows.slice(i * ROW + 8, i * ROW + 11); return { x, y, z, heights: [] }; });
  lists.set(f, trees); for (const t of trees) { const k = cellOf(t.x, t.z); if (!cells.has(k)) cells.set(k, []); cells.get(k).push(t); }
}

/** A primitive's points in the world. */
function worldOf(prim, M) {
  const P = prim.getAttribute('POSITION'), n = P.getCount(), W = new Float64Array(3 * n), v = [0, 0, 0];
  for (let i = 0; i < n; i++) { P.getElement(i, v); for (let k = 0; k < 3; k++) W[3 * i + k] = M[k] * v[0] + M[4 + k] * v[1] + M[8 + k] * v[2] + M[12 + k]; }
  return W;
}
/** The heights of a primitive's triangles at every tree over or under them. */
function under(prim, M) {
  const W = worldOf(prim, M), I = prim.getIndices(), n = W.length / 3;
  for (let i = 0, c = I ? I.getCount() : n; i + 2 < c; i += 3) {
    const [a, b, d] = [0, 1, 2].map(k => 3 * (I ? I.getScalar(i + k) : i + k)), x = [W[a], W[b], W[d]], z = [W[a + 2], W[b + 2], W[d + 2]];
    const det = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2]); if (Math.abs(det) < FLAT) continue; // upright
    for (let i0 = Math.floor(Math.min(...x) / CELL), i1 = Math.floor(Math.max(...x) / CELL); i0 <= i1; i0++) for (let j = Math.floor(Math.min(...z) / CELL), j1 = Math.floor(Math.max(...z) / CELL); j <= j1; j++) for (const t of cells.get(`${i0},${j}`) ?? []) {
      const u = ((z[1] - z[2]) * (t.x - x[2]) + (x[2] - x[1]) * (t.z - z[2])) / det, w = ((z[2] - z[0]) * (t.x - x[2]) + (x[0] - x[2]) * (t.z - z[2])) / det;
      if (u >= 0 && w >= 0 && u + w <= 1) t.heights.push(u * W[a + 1] + w * W[b + 1] + (1 - u - w) * W[d + 1]);
    }
  }
}
// the trunks that the walker meets (trees_out.mjs): a node each, whose origin may lie far from the trunk
const woods = new Map(); // tile -> [[node's place in the file, foot], ...]
if (cells.size) for (const f of files) {
  const doc = await io.read(join(dir, f)); woods.set(f, []);
  for (const [at, node] of doc.getRoot().listNodes().entries()) {
    if (!node.getMesh() || node.getExtension('EXT_mesh_gpu_instancing')) continue; // copies are plants, posts and furniture
    const prims = node.getMesh().listPrimitives(), M = node.getWorldMatrix();
    if (lists.has(f) && prims.every(p => p.getMaterial()?.getName() === 'Bark_tree')) {
      const P = prims.map(p => worldOf(p, M)), I = []; let from = 0;
      prims.forEach((p, k) => { const n = P[k].length / 3, ix = p.getIndices()?.getArray() ?? Array.from({ length: n }, (_, i) => i); for (const i of ix) I.push(from + i); from += n; });
      woods.get(f).push([at, footOfWood(P.flatMap(a => [...a]), I)]);
    }
    for (const p of prims) if (p.getMode() === 4 && !NOT_GROUND.test(p.getMaterial()?.getName() ?? '')) under(p, M);
  }
}

let all = 0, down = 0, most = 0, trunks = 0;
for (const [f, trees] of lists) {
  const falls = trees.map(t => fallOf(t.y, t.heights)), n = falls.filter(Boolean).length; all += trees.length; if (!n) continue;
  down += n; most = Math.max(most, ...falls);
  for (const file of [join(dir, f), join(dir, 'lod', f)]) {
    if (!existsSync(file)) continue;
    const { json, bin } = parseGlb(readFileSync(file)), extras = json.scenes[0].extras, was = extras.treeList;
    if (was?.rows.length !== trees.length * ROW) throw new Error(`${file}: not the trees of ${f}`);
    extras.treeList = rooted(was, falls);
    if (file === join(dir, f)) for (const [at, foot] of woods.get(f)) { // a far version has no trunks to meet
      const fall = falls[treeAt(foot, trees)], o = json.nodes[at]; if (!fall) continue;
      if (o.matrix) o.matrix[13] -= fall; else o.translation = (o.translation ?? [0, 0, 0]).map((v, k) => (k === 1 ? v - fall : v));
      trunks++;
    }
    writeFileSync(file, buildGlb(json, bin));
  }
}
console.log(`trees on the ground: ${down} of ${all} feet came down, ${most.toFixed(2)} m at the most, with ${trunks} solid trunks`);
