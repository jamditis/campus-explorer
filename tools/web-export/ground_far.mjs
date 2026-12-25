// The town on the ground that the viewer draws. town.py puts every house and tree of the land where the scan has it; here
//  - a house or tree goes that a campus tile has built too (far_clear.mjs): its building, road, path, pitch or water lies
//    there, or a scripted area's own ground, or one of its trees. So a house that a new area builds leaves by itself;
//  - each house is moved so that its foot is HOUSE_SINK under the lowest ground below its corners, and each tree's foot
//    TREE_SINK under the ground below it. The ground is the skirt with the first model's terrain; of the full one and the
//    lite profile's (skirt_lite.mjs, terrain_lite.mjs) the lower at each point, so they stand on both. A headstone is so low
//    that it would be half in the ground of one: its foot is HOUSE_SINK under the lower of the full land and just at the
//    lite one's (footOn, far_clear.mjs). Where neither lies they keep the scan's height.
// A second run changes nothing (a house within QUANT of its place is left alone).
//   node ground_far.mjs DIR       (DIR: models/main of the site build, after trees_out.mjs; without its lite/ folder too)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { meshopt, prune, weld } from '@gltf-transform/functions';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { areaTile, besideTrees, footOn, houseTaken, housesOf, OWN, treeTaken } from './far_clear.mjs';
import { KINDS, kindOf, makeMask } from './tile_mask.mjs';
import { parseGlb } from './tex.mjs';
import { rowTrees } from '../../viewer/trees-math.js';

const HOUSE_SINK = 0.3, TREE_SINK = 0.5, CELL = 20, HALF = 2000; // metres
const QUANT = 0.1; // a house within this of its place stays: 16-bit positions over 4 km step 6 cm, and a second run rounds again
const DIR = process.argv[2];
if (!DIR) { console.error('usage: node ground_far.mjs DIR'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** World-space positions of every plain triangle mesh in a document, per primitive. */
function* worldPrims(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const W = node.getWorldMatrix(), el = [];
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION'); if (!pos || prim.getMode() !== 4) continue;
      const P = new Float64Array(pos.getCount() * 3);
      for (let i = 0; i < pos.getCount(); i++) {
        pos.getElement(i, el);
        for (let k = 0; k < 3; k++) P[i * 3 + k] = W[k] * el[0] + W[4 + k] * el[1] + W[8 + k] * el[2] + W[12 + k];
      }
      yield { node, prim, P, idx: prim.getIndices()?.getArray() ?? Uint32Array.from(P.keys()).subarray(0, P.length / 3) };
    }
  }
}

/** Height of the ground in some files at (x, z): the highest triangle there of the meshes that `is` takes, or null. Triangles binned on a CELL grid. */
async function groundOf(files, is = () => true) {
  const cells = new Map();
  for (const file of files) for (const { node, P, idx } of worldPrims(await io.read(file))) {
    if (!is(node)) continue;
    for (let t = 0; t < idx.length; t += 3) {
      const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, T = [P[a], P[a + 1], P[a + 2], P[b], P[b + 1], P[b + 2], P[c], P[c + 1], P[c + 2]];
      const x0 = Math.floor(Math.min(T[0], T[3], T[6]) / CELL), x1 = Math.floor(Math.max(T[0], T[3], T[6]) / CELL);
      const z0 = Math.floor(Math.min(T[2], T[5], T[8]) / CELL), z1 = Math.floor(Math.max(T[2], T[5], T[8]) / CELL);
      for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
        const k = `${x},${z}`; let l = cells.get(k); if (!l) cells.set(k, l = []); l.push(T);
      }
    }
  }
  return (x, z) => {
    let best = null;
    for (const T of cells.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) {
      const d = (T[5] - T[8]) * (T[0] - T[6]) + (T[6] - T[3]) * (T[2] - T[8]);
      if (Math.abs(d) < 1e-9) continue;
      const l1 = ((T[5] - T[8]) * (x - T[6]) + (T[6] - T[3]) * (z - T[8])) / d;
      const l2 = ((T[8] - T[2]) * (x - T[6]) + (T[0] - T[6]) * (z - T[8])) / d, l3 = 1 - l1 - l2;
      if (l1 < -1e-6 || l2 < -1e-6 || l3 < -1e-6) continue;
      const y = l1 * T[1] + l2 * T[4] + l3 * T[7];
      if (best === null || y > best) best = y;
    }
    return best;
  };
}

const here = files => files.map(f => `${DIR}/${f}`).filter(existsSync);
// the land of each profile: the skirt and the first model's terrain with its aprons; where they overlap, the upper one shows
const land = node => { const n = `${node.getName()} ${node.getMesh().getName()}`; return /skirt|terrain|lidar|dtm/i.test(n) && !/farfield/i.test(n); };
const lands = [];
for (const files of [['skirt.glb', 'context.glb', 'n_context.glb'], ['lite/skirt.glb', 'lite/context.glb', 'n_context.glb']]) if (existsSync(`${DIR}/${files[0]}`)) lands.push(await groundOf(here(files), land));
/** The lower of the two profiles' lands at (x, z), or null where neither lies. */
function ground(x, z) {
  let low = null;
  for (const g of lands) { const y = g(x, z); if (y !== null && (low === null || y < low)) low = y; }
  return low;
}

// ---- what the campus tiles have built, and their trees ----
const mask = makeMask(HALF), OWN_TREES = [], GROUND = KINDS.findIndex(k => k.name === 'ground');
for (const f of readdirSync(DIR).filter(f => f.endsWith('.glb') && !/^(skirt|far_houses|leaves_.*|skyline|plain)\.glb$/.test(f))) {
  const list = parseGlb(readFileSync(`${DIR}/${f}`)).json.scenes?.[0]?.extras?.treeList;
  if (list) for (const t of rowTrees(list)) OWN_TREES.push([t.base[0], t.base[2], (t.s[0] + t.s[2]) / 2]);
  for (const { node, prim, P, idx } of worldPrims(await io.read(`${DIR}/${f}`))) {
    const k = kindOf([node.getName(), node.getMesh().getName(), prim.getMaterial()?.getName()]);
    if (k < 0) continue;
    for (let t = 0; t < idx.length; t += 3) {
      const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3;
      mask.paint([P[a], P[a + 2], P[b], P[b + 2], P[c], P[c + 2]], k === GROUND && areaTile(f) ? OWN : k);
    }
  }
}
const say = gone => Object.entries(gone).map(([k, n]) => `${k} ${n}`).join(', ') || 'none', count = (gone, why) => { gone[why] = (gone[why] ?? 0) + 1; };

// ---- houses ----
const HOUSES = `${DIR}/far_houses.glb`, housesGone = {};
let moved = 0, bare = 0, houses = 0, lift = 0, drop = 0, tris = 0;
if (existsSync(HOUSES)) {
  const doc = await io.read(HOUSES), out = [];
  for (const { node, prim, P, idx } of [...worldPrims(doc)]) {
    const stays = [];
    for (const h of housesOf(P, idx)) {
      const why = houseTaken(mask, h); if (why) { count(housesGone, why); continue; }
      houses++; for (const t of h.tris) stays.push(idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]);
      let y0 = Infinity; for (const i of h.points) y0 = Math.min(y0, P[i * 3 + 1]);
      const foot = h.points.filter(i => P[i * 3 + 1] < y0 + QUANT), under = lands.map(g => foot.map(i => g(P[i * 3], P[i * 3 + 2])).filter(y => y !== null)).map(l => l.length ? Math.min(...l) : null);
      const at = footOn(under, h.points.map(i => [P[i * 3], P[i * 3 + 2]]), HOUSE_SINK);
      if (at === null) continue;
      const dy = at - y0;
      if (Math.abs(dy) < QUANT) continue;
      for (const i of h.points) P[i * 3 + 1] += dy;
      moved++; if (dy > 0) lift = Math.max(lift, dy); else drop = Math.min(drop, dy);
    }
    // the positions are written in world space, so the node keeps no transform (the meshopt step quantizes again)
    node.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
    const buffer = prim.getAttribute('POSITION').getBuffer(); tris += stays.length / 3;
    prim.setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(Float32Array.from(P)).setBuffer(buffer));
    prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(Uint32Array.from(stays)).setBuffer(buffer));
    // the walls and roofs are flat, so the viewer works their normals out (viewer/scenery.js) and the corners that
    // several faces share are stored once: half the download
    if (prim.getAttribute('NORMAL')) { prim.setAttribute('NORMAL', null); bare++; }
    if (!stays.length) out.push(node);
  }
  for (const node of out) { node.getMesh().dispose(); node.dispose(); }
  if (moved || bare || Object.keys(housesGone).length) {
    await doc.transform(weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
    doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    await io.write(HOUSES, doc);
  }
}

// ---- trees: Float32 [x, y, z, crown radius, height] (town.py, far_thin.py) ----
const TREES = `${DIR}/far_trees.bin`, treesGone = {};
let trees = 0, treesMoved = 0;
if (existsSync(TREES)) {
  const b = readFileSync(TREES), a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), beside = besideTrees(OWN_TREES), stays = [];
  for (let i = 0; i < a.length; i += 5) {
    const why = treeTaken(mask, a[i], a[i + 2]) ?? (beside(a[i], a[i + 2], a[i + 3]) ? 'tree' : null); if (why) { count(treesGone, why); continue; }
    trees++; const g = ground(a[i], a[i + 2]), y = g === null ? a[i + 1] : Math.fround(g - TREE_SINK);
    if (Math.abs(y - a[i + 1]) >= 0.005) { a[i + 1] = y; treesMoved++; }
    stays.push(...a.subarray(i, i + 5));
  }
  if (treesMoved || stays.length < a.length) writeFileSync(TREES, Float32Array.from(stays));
}
console.log(`ground_far: ${houses} houses and stones, ${tris} triangles (on what a tile has built: ${say(housesGone)}), ${moved} moved (up to +${lift.toFixed(2)} / ${drop.toFixed(2)} m); ${trees} trees (gone: ${say(treesGone)}), ${treesMoved} moved`);
