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
import { fallOf, rooted } from './treefall.mjs';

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

/** The heights of a primitive's triangles at every tree over or under them. */
function under(prim, M) {
  const P = prim.getAttribute('POSITION'), I = prim.getIndices(), n = P.getCount(), W = new Float64Array(3 * n), v = [0, 0, 0];
  for (let i = 0; i < n; i++) { P.getElement(i, v); for (let k = 0; k < 3; k++) W[3 * i + k] = M[k] * v[0] + M[4 + k] * v[1] + M[8 + k] * v[2] + M[12 + k]; }
  for (let i = 0, c = I ? I.getCount() : n; i + 2 < c; i += 3) {
    const [a, b, d] = [0, 1, 2].map(k => 3 * (I ? I.getScalar(i + k) : i + k)), x = [W[a], W[b], W[d]], z = [W[a + 2], W[b + 2], W[d + 2]];
    const det = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2]); if (Math.abs(det) < FLAT) continue; // upright
    for (let i0 = Math.floor(Math.min(...x) / CELL), i1 = Math.floor(Math.max(...x) / CELL); i0 <= i1; i0++) for (let j = Math.floor(Math.min(...z) / CELL), j1 = Math.floor(Math.max(...z) / CELL); j <= j1; j++) for (const t of cells.get(`${i0},${j}`) ?? []) {
      const u = ((z[1] - z[2]) * (t.x - x[2]) + (x[2] - x[1]) * (t.z - z[2])) / det, w = ((z[2] - z[0]) * (t.x - x[2]) + (x[0] - x[2]) * (t.z - z[2])) / det;
      if (u >= 0 && w >= 0 && u + w <= 1) t.heights.push(u * W[a + 1] + w * W[b + 1] + (1 - u - w) * W[d + 1]);
    }
  }
}
if (cells.size) for (const f of files) {
  const doc = await io.read(join(dir, f));
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getMesh() || node.getExtension('EXT_mesh_gpu_instancing')) continue; // copies are plants, posts and furniture
    for (const p of node.getMesh().listPrimitives()) if (p.getMode() === 4 && !NOT_GROUND.test(p.getMaterial()?.getName() ?? '')) under(p, node.getWorldMatrix());
  }
}

let all = 0, down = 0, most = 0;
for (const [f, trees] of lists) {
  const falls = trees.map(t => fallOf(t.y, t.heights)), n = falls.filter(Boolean).length; all += trees.length; if (!n) continue;
  down += n; most = Math.max(most, ...falls);
  for (const file of [join(dir, f), join(dir, 'lod', f)]) {
    if (!existsSync(file)) continue;
    const { json, bin } = parseGlb(readFileSync(file)), extras = json.scenes[0].extras, was = extras.treeList;
    if (was?.rows.length !== trees.length * ROW) throw new Error(`${file}: not the trees of ${f}`);
    extras.treeList = rooted(was, falls);
    // the trunk that the walker meets is a node of its own
    for (const o of json.nodes ?? []) {
      const prims = json.meshes?.[o.mesh]?.primitives ?? []; if (!prims.length || !prims.every(p => json.materials?.[p.material]?.name === 'Bark_tree')) continue;
      const i = trees.findIndex((t, k) => falls[k] && o.translation && Math.hypot(t.x - o.translation[0], t.z - o.translation[2]) < 1); // its box's middle, as the export writes it
      if (i >= 0) o.translation[1] -= falls[i];
    }
    writeFileSync(file, buildGlb(json, bin));
  }
}
console.log(`trees on the ground: ${down} of ${all} feet came down, ${most.toFixed(2)} m at the most`);
