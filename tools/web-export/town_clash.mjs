// What stands in what in a town of squares (issue #782): crowns and trunks of trees in houses, props in each other, in trunks and in houses, street signs
// without a name, and how many shapes stand for how many shrubs, trees and cars.
//   usage: node town_clash.mjs [models/bloomfield] [--limit N] [--all]
// Reads the squares as the viewer gets them: walls and roofs from the meshes, trees and props from the lists. A tree is points on the outline that the viewer
// grows it to (viewer/tree-grow-math.js). Exits 1 with more than --limit faults in all. The campus's own trees: tree_walls.mjs.
import { readFileSync, readdirSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { ageOf, habitOf } from '../../viewer/tree-grow-math.js';
import { rowTrees } from '../../viewer/trees-math.js';
import { rowProps } from '../../viewer/props-math.js';
import { addTop, openSided, shareUnderRoof, wallOf } from './sweep_geom.mjs';

const args = process.argv.slice(2), i = args.indexOf('--limit'), limit = i < 0 ? Infinity : Number(args.splice(i, 2)[1]), all = args.includes('--all');
const dir = args.find(a => !a.startsWith('--')) ?? new URL('../../models/bloomfield', import.meta.url).pathname;
const { kinds } = JSON.parse(readFileSync(new URL('../../viewer/kit.json', import.meta.url)));
const HOUSE = /^(wall_|roof_|window|stone_|brick_)/, UP = 2; // what houses are made of; metres over the ground from which it is a house

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const top = new Map(), walls = [], trees = [], props = [], named = new Set(), shapes = {};
for (const file of readdirSync(dir).filter(f => /_-?\d+_-?\d+\.glb$/.test(f))) {
  const doc = await io.read(`${dir}/${file}`), scene = doc.getRoot().listScenes()[0], { treeList, propList } = scene.getExtras();
  if (treeList) trees.push(...rowTrees(treeList));
  if (propList) props.push(...rowProps(propList, kinds));
  for (const node of doc.getRoot().listNodes()) for (const prim of node.getMesh()?.listPrimitives() ?? []) {
    if (!HOUSE.test(prim.getMaterial()?.getName() ?? '')) continue;
    const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), p = [], P = Array.from({ length: pos.getCount() }, (_, k) => { pos.getElement(k, p); return [w[0] * p[0] + w[12], -(w[10] * p[2] + w[14]), w[5] * p[1] + w[13]]; }), ix = prim.getIndices().getArray();
    for (let t = 0; t < ix.length; t += 3) {
      const c = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], wall = wallOf(c);
      if (wall) walls.push(wall); else addTop(top, ...c, prim.getMaterial().getName());
    }
  }
}

/** Points of a tree's crown and trunk: rings on its outline and halfway in. */
function pointsOf(t) {
  const [x, y, z] = [t.base[0], -t.base[2], t.base[1]], S = habitOf(t.kind, ageOf(t.h)), out = [], n = S.outline.length;
  for (let k = 0; k < n; k++) for (const share of [0.5, 1]) for (let a = 0; a < 12; a++) { const r = S.outline[k] * 2 / S.box * t.rad * share; if (r > 0) out.push([x + r * Math.cos(a * Math.PI / 6), y + r * Math.sin(a * Math.PI / 6), z + (k + 0.5) / n * t.h]); }
  for (let k = 1; k < 8; k++) for (let a = 0; a < 4; a++) out.push([x + 0.2 * Math.cos(a * Math.PI / 2), y + 0.2 * Math.sin(a * Math.PI / 2), z + t.h * k / 16]);
  return out;
}
const say = (what, rows) => { console.log(`${what}: ${rows.length}`); for (const r of all ? rows : rows.slice(0, 8)) console.log(`    ${r}`); return rows.length; };
const spot = (x, y) => `(${x.toFixed(1)}, ${y.toFixed(1)})`;
const inHouse = trees.map(t => [shareUnderRoof(pointsOf(t), t.base[1], top).share, t]).filter(([s]) => s > 0).sort((a, b) => b[0] - a[0]);
let faults = say('trees with a part of the crown or the trunk in a house', inHouse.map(([s, t]) => `${(100 * s).toFixed(1)} % of a ${t.kind} at ${spot(t.base[0], -t.base[2])}`));
console.log(`    of ${trees.length} trees; over 2 %: ${inHouse.filter(([s]) => s > 0.02).length}`);

// the boxes that a walker cannot enter, in plan
const boxes = props.filter(p => kinds[p.kind].solid).map(p => {
  const [x0, y0, x1, y1, h] = kinds[p.kind].solid.map(v => v * p.scale), c = Math.cos(p.turn), s = Math.sin(p.turn), at = (u, v) => [p.x + u * c - v * s, -p.z + u * s + v * c];
  return { p, h, ring: [at(x0, y0), at(x1, y0), at(x1, y1), at(x0, y1)], reach: Math.hypot(Math.max(-x0, x1), Math.max(-y0, y1)) };
});
/** How deep two convex rings lie in each other, metres; 0 when they do not. */
function depth(a, b) {
  let least = Infinity;
  for (const r of [a, b]) for (let k = 0; k < r.length; k++) {
    const [p, q] = [r[k], r[(k + 1) % r.length]], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l < 1e-6) continue;
    const n = [(q[1] - p[1]) / l, (p[0] - q[0]) / l], on = o => o.map(v => v[0] * n[0] + v[1] * n[1]), A = on(a), B = on(b);
    least = Math.min(least, Math.min(Math.max(...A), Math.max(...B)) - Math.max(Math.min(...A), Math.min(...B)));
  }
  return Math.max(0, least);
}
const RUN = /^(fence_|hedge)/, grid = new Map(), cellOf = (x, y) => `${Math.floor(x / 8)},${Math.floor(y / 8)}`;
for (const b of boxes) { const k = cellOf(b.p.x, -b.p.z); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(b); }
const near = (x, y) => [-1, 0, 1].flatMap(a => [-1, 0, 1].flatMap(c => grid.get(cellOf(x + a * 8, y + c * 8)) ?? []));
const pairs = [];
boxes.forEach((b, n) => { b.n = n; });
for (const b of boxes) for (const o of near(b.p.x, -b.p.z)) if (o.n > b.n && !(RUN.test(b.p.kind) && RUN.test(o.p.kind)) && Math.abs(o.p.y - b.p.y) < Math.min(b.h, o.h) && depth(b.ring, o.ring) > 0.04) pairs.push(`${b.p.kind} and ${o.p.kind} at ${spot(b.p.x, -b.p.z)}`);
faults += say('props in each other', pairs);
const trunk = t => { const [x, y, r] = [t.base[0], -t.base[2], 0.18]; return [[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]]; };
faults += say('trunks in props', trees.flatMap(t => near(t.base[0], -t.base[2]).filter(b => depth(b.ring, trunk(t)) > 0.04).map(b => `${t.kind} and ${b.p.kind} at ${spot(t.base[0], -t.base[2])}`)));
// a seat or a bin under a roof without walls, as on a station platform, stands where it should
const SEAT = /^(bench|bin_town)$/, sheltered = p => SEAT.test(p.kind) && openSided(p.x, -p.z, p.y, walls);
faults += say('props in houses', boxes.filter(b => !sheltered(b.p) && shareUnderRoof([...b.ring, [b.p.x, -b.p.z]].map(q => [...q, b.p.y + 0.3]), b.p.y + UP - 2.5, top).share > 0.5).map(b => `${b.p.kind} at ${spot(b.p.x, -b.p.z)}`));
faults += say('street signs without their names', props.filter(p => p.kind.startsWith('sign_street_name') && !(p.says?.own && p.says?.cross)).map(p => spot(p.x, -p.z)));
for (const p of props) { const f = p.kind.replace(/^(shrub|car|lamp|utility|sign|meter|fence|hydrant|cart|signal|beacon).*/, '$1'); (shapes[f] ??= {})[p.kind] = (shapes[f][p.kind] ?? 0) + 1; }
for (const t of trees) (shapes.tree ??= {})[t.kind] = (shapes.tree[t.kind] ?? 0) + 1;
const most = Object.entries(shapes).map(([f, k]) => [f, Object.values(k).reduce((a, b) => a + b), Object.keys(k).length, Object.entries(k).sort((a, b) => b[1] - a[1])[0]]).sort((a, b) => b[1] - a[1]);
console.log('copies, by family:'); for (const [f, n, k, [name, m]] of most.slice(0, all ? 99 : 12)) console.log(`    ${String(n).padStart(5)} ${f}: ${k} shapes, the most common ${name} ${m} times`);
console.log(`town_clash: ${faults} faults`);
process.exit(faults > limit ? 1 : 0);
