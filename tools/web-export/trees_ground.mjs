// A tree whose foot hangs over the ground gets it onto the ground, in the lists that trees_out.mjs wrote; its top stays, for that
// is what was measured (treefall.mjs rooted). The street trees were placed for the far field's coarse ground, some plain trees for
// ground that an area has graded since, and a tree whose trunk its file does not tell has a foot that is a guess; one hung 13 m up.
// The viewer brought them down in the page, with a ray for each street tree, and a phone, which never holds all the ground, left them hanging.
// A tree on a street, a lot, a drive, a curb or in water goes to the nearest soil within 6 m
// (under the sky, off the walks, 2 m from every other trunk), else out of the list, its solid trunk with it.
//   node trees_ground.mjs TILES_DIR   (rewrites the lists of the tiles and their solid trunks; a second run changes nothing)
// The ground under a tree is the highest surface of any tile up to 1 m over its foot, of any material but leaves and trunks; on a
// bank the lowest such ground under the edge of its trunk (treefall.mjs). site.sh runs it right after trees_out.mjs: it needs each tile's geometry inside its file.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { rowTrees } from '../../viewer/trees-math.js';
import { buildGlb, parseGlb } from './tex.mjs';
import { APART, aroundOf, asideOf, fallOf, footOfWood, groundOf, NO_TREE, placed, rimOf, rooted, treeAt } from './treefall.mjs';

const dir = process.argv[2]; if (!dir) { console.error('usage: node trees_ground.mjs TILES_DIR'); process.exit(64); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const CELL = 8, FLAT = 1e-6, cellOf = (x, z) => `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`, NOT_GROUND = /^(Leaf|Bark)_/;

// every tree of the lists, and the points where its ground is looked for, by ground cell: the middle of its foot and the edge of its trunk
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), lists = new Map(); let cells = new Map();
const probe = (x, z) => { const p = { x, z, hits: [] }, k = cellOf(x, z); if (!cells.has(k)) cells.set(k, []); cells.get(k).push(p); return p.hits; };
for (const f of files) {
  const list = parseGlb(readFileSync(join(dir, f))).json.scenes?.[0]?.extras?.treeList; if (!list) continue;
  lists.set(f, rowTrees(list).map(t => { const [x, y, z] = t.base, { r, at } = rimOf(t); return { x, y, z, r, hits: probe(x, z), rim: at.map(p => probe(...p)) }; }));
}

/** A primitive's points in the world. */
function worldOf(prim, M) {
  const P = prim.getAttribute('POSITION'), n = P.getCount(), W = new Float64Array(3 * n), v = [0, 0, 0];
  for (let i = 0; i < n; i++) { P.getElement(i, v); for (let k = 0; k < 3; k++) W[3 * i + k] = M[k] * v[0] + M[4 + k] * v[1] + M[8 + k] * v[2] + M[12 + k]; }
  return W;
}
/** The height and the material of a primitive's triangles at every point over or under them. */
function under(prim, M) {
  const W = worldOf(prim, M), I = prim.getIndices(), n = W.length / 3, mat = prim.getMaterial()?.getName() ?? '';
  for (let i = 0, c = I ? I.getCount() : n; i + 2 < c; i += 3) {
    const [a, b, d] = [0, 1, 2].map(k => 3 * (I ? I.getScalar(i + k) : i + k)), x = [W[a], W[b], W[d]], z = [W[a + 2], W[b + 2], W[d + 2]];
    const det = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2]); if (Math.abs(det) < FLAT) continue; // upright
    for (let i0 = Math.floor(Math.min(...x) / CELL), i1 = Math.floor(Math.max(...x) / CELL); i0 <= i1; i0++) for (let j = Math.floor(Math.min(...z) / CELL), j1 = Math.floor(Math.max(...z) / CELL); j <= j1; j++) for (const t of cells.get(`${i0},${j}`) ?? []) {
      const u = ((z[1] - z[2]) * (t.x - x[2]) + (x[2] - x[1]) * (t.z - z[2])) / det, w = ((z[2] - z[0]) * (t.x - x[2]) + (x[0] - x[2]) * (t.z - z[2])) / det;
      if (u >= 0 && w >= 0 && u + w <= 1) t.hits.push({ y: u * W[a + 1] + w * W[b + 1] + (1 - u - w) * W[d + 1], mat });
    }
  }
}
const isGround = p => p.getMode() === 4 && !NOT_GROUND.test(p.getMaterial()?.getName() ?? '');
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
    for (const p of prims) if (isGround(p)) under(p, M);
  }
}

// where the trees go that stand where none can: the ground round each is looked for in a second reading
const moves = new Map(), astray = []; cells = new Map();
for (const [f, trees] of lists) trees.forEach((t, i) => {
  if (!NO_TREE.test(groundOf(t.y, t.hits)?.mat ?? '')) return;
  const at = new Map(aroundOf(t.x, t.z).map(([x, z, k, l]) => [`${k},${l}`, probe(x, z)])); astray.push({ f, i, y: t.y, at });
});
if (astray.length) for (const f of files) for (const node of (await io.read(join(dir, f))).getRoot().listNodes()) {
  if (node.getMesh() && !node.getExtension('EXT_mesh_gpu_instancing')) for (const p of node.getMesh().listPrimitives()) if (isGround(p)) under(p, node.getWorldMatrix());
}
const feet = [...lists.values()].flat().map(t => [t.x, t.z]); // of every tree, and of those that have moved
for (const { f, i, y, at } of astray) {
  const { x, z } = lists.get(f)[i], go = asideOf(y, (k, l) => at.get(`${k},${l}`), (dx, dz) => !feet.some(([a, b]) => (a !== x || b !== z) && Math.hypot(a - x - dx, b - z - dz) < APART));
  if (!moves.has(f)) moves.set(f, []); moves.get(f)[i] = go; if (go) feet.push([x + go[0], z + go[2]]);
}

let all = 0, down = 0, most = 0, trunks = 0;
for (const [f, trees] of lists) {
  const go = moves.get(f) ?? [], low = a => a.map(h => h.y), falls = trees.map((t, i) => (go[i] === undefined ? fallOf(t.y, low(t.hits), t.rim.map(low), t.r) : 0)), n = falls.filter(Boolean).length; all += trees.length; if (!n && !go.length) continue;
  down += n; most = Math.max(most, ...falls);
  const file = join(dir, f), { json, bin } = parseGlb(readFileSync(file)), extras = json.scenes[0].extras;
  extras.treeList = placed(rooted(extras.treeList, falls), go);
  for (const [at, foot] of woods.get(f)) {
    const i = treeAt(foot, trees), o = json.nodes[at], by = go[i] ?? [0, -(falls[i] ?? 0), 0];
    if (go[i] === null) delete o.mesh; // the tree is out, and nobody runs into its trunk
    else if (!by.some(Boolean)) continue;
    else if (o.matrix) by.forEach((v, k) => { o.matrix[12 + k] += v; });
    else o.translation = (o.translation ?? [0, 0, 0]).map((v, k) => v + by[k]);
    trunks++;
  }
  writeFileSync(file, buildGlb(json, bin));
}
console.log(`trees on the ground: ${down} of ${all} feet came down, ${most.toFixed(2)} m at the most, with ${trunks} solid trunks`);
const gone = astray.filter(({ f, i }) => moves.get(f)[i] === null).length;
console.log(`trees on streets, lots, curbs and water: ${astray.length - gone} moved to soil, ${gone} taken out`);
