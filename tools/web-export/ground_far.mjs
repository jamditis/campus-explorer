// Stand the far houses and far trees on the far ground the viewer draws. landcover.py places them on the 10 m
// 3DEP DEM, but the skirt is a finer mesh (1 m LiDAR next to the campus), so a house on a slope or a bank could
// stand up to several metres above it. Each house (a connected piece of far_houses.glb) is moved so its base is
// 0.3 m under the lowest ground below its corners, and each far tree's base 0.5 m under the ground below it (the
// same depths landcover.py uses). The ground is the lower of the full skirt and the lite profile's skirt
// (skirt_lite.mjs) at each point, so the houses stand on both. Points with no skirt under them (the campus,
// whose own tiles are the ground there) keep their height. A second run changes nothing (a house within
// QUANT of its place is left alone).
// Before the far trees are stood, yards and streets that the land-cover scatter left bare get trees of their own: in
// each 60 m cell of the USFS canopy map (viewer/canopy.webp) inside the far trees' square, as many as the cell's
// canopy share calls for, off every house and street and spaced from the trees already there, where a skirt lies under them.
// A second run adds none (the cells are full).
//   node ground_far.mjs DIR       (DIR: models/main of the site build, with skirt.glb and lite/skirt.glb)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { meshopt, weld } from '@gltf-transform/functions';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { coverKind, kindOf, makeMask, refuse } from './yard_clear.mjs';
import sharp from 'sharp';

const HOUSE_SINK = 0.3, TREE_SINK = 0.5, CELL = 20, WELD = 20; // metres; 1 / 5 cm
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

/** Height of a ground mesh at (x, z): the highest triangle there, or null. Triangles binned on a CELL grid. */
async function groundOf(file) {
  const cells = new Map();
  for (const { P, idx } of worldPrims(await io.read(file))) {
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

const grounds = await Promise.all(['skirt.glb', 'lite/skirt.glb'].map(f => `${DIR}/${f}`).filter(existsSync).map(groundOf));
/** The lowest of the far grounds at (x, z), or null where none of them lies. */
function ground(x, z) {
  let low = null;
  for (const g of grounds) { const y = g(x, z); if (y !== null && (low === null || y < low)) low = y; }
  return low;
}

// ---- houses ----
const HOUSES = `${DIR}/far_houses.glb`;
let moved = 0, bare = 0, houses = 0, lift = 0, drop = 0;
const houseBoxes = []; // [x0, z0, x1, z1] of each house, for the yard trees
if (existsSync(HOUSES)) {
  const doc = await io.read(HOUSES);
  for (const { node, prim, P, idx } of [...worldPrims(doc)]) {
    const n = P.length / 3, par = Int32Array.from({ length: n }, (_, i) => i), at = new Map();
    const find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
    const join = (a, b) => { a = find(a); b = find(b); if (a !== b) par[a] = b; };
    for (let i = 0; i < n; i++) { // flat-shaded faces do not share vertices: join by position
      const k = `${Math.round(P[i * 3] * WELD)},${Math.round(P[i * 3 + 1] * WELD)},${Math.round(P[i * 3 + 2] * WELD)}`;
      if (at.has(k)) join(i, at.get(k)); else at.set(k, i);
    }
    for (let t = 0; t < idx.length; t += 3) { join(idx[t], idx[t + 1]); join(idx[t + 1], idx[t + 2]); }
    const parts = new Map();
    for (let i = 0; i < n; i++) { const r = find(i); let l = parts.get(r); if (!l) parts.set(r, l = []); l.push(i); }
    for (const list of parts.values()) {
      houses++;
      const hb = [Infinity, Infinity, -Infinity, -Infinity];
      for (const i of list) { hb[0] = Math.min(hb[0], P[i * 3]); hb[1] = Math.min(hb[1], P[i * 3 + 2]); hb[2] = Math.max(hb[2], P[i * 3]); hb[3] = Math.max(hb[3], P[i * 3 + 2]); }
      houseBoxes.push(hb);
      let y0 = Infinity; for (const i of list) y0 = Math.min(y0, P[i * 3 + 1]);
      let g = null;
      for (const i of list) if (P[i * 3 + 1] < y0 + 0.05) { const y = ground(P[i * 3], P[i * 3 + 2]); if (y !== null && (g === null || y < g)) g = y; }
      if (g === null) continue;
      const dy = g - HOUSE_SINK - y0;
      if (Math.abs(dy) < QUANT) continue;
      for (const i of list) P[i * 3 + 1] += dy;
      moved++; if (dy > 0) lift = Math.max(lift, dy); else drop = Math.min(drop, dy);
    }
    // the positions are written in world space, so the node keeps no transform (the meshopt step quantizes again)
    node.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
    const pos = prim.getAttribute('POSITION');
    prim.setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(Float32Array.from(P)).setBuffer(pos.getBuffer()));
    // the walls and roofs are flat, so the viewer works their normals out (viewer/scenery.js) and the corners that
    // several faces share are stored once: half the download
    if (prim.getAttribute('NORMAL')) { prim.setAttribute('NORMAL', null); bare++; }
  }
  if (moved || bare) {
    await doc.transform(weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
    doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    await io.write(HOUSES, doc);
  }
}

// ---- yard trees: the canopy map's share, where the far trees leave the ground bare ----
const TREES = `${DIR}/far_trees.bin`;
// metres: canopy cell, a yard tree's mean crown radius, the far trees' half square; share of the canopy a cell's
// trees cover (the rest is the canopy the ground's own crown pattern draws), most trees added in one build (cells
// are filled nearest the campus first, so the cap trims the far edge).
// UNVERIFIED: set by eye against the suburb east of campus.
const YARD = { cell: 60, crown: 4.5, half: 1950, fill: 0.35, cap: 15000 };
let yard = 0, refusedText = 'none';
if (existsSync(TREES)) {
  const canopyFile = new URL('../../viewer/canopy.webp', import.meta.url);
  const meta = JSON.parse(readFileSync(new URL('../../viewer/canopy.json', import.meta.url)));
  const { data, info } = await sharp(readFileSync(canopyFile)).extractChannel(0).raw().toBuffer({ resolveWithObject: true });
  // viewer frame: x east, z south; the map's rows run north to south from the box's north edge (Blender y1 = -z)
  const X0 = meta.box[0], Z0 = -meta.box[3], C = meta.cell;
  const b = readFileSync(TREES), old = new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4);
  const inCell = new Map(), key = (x, z) => `${Math.floor((x - X0) / C)},${Math.floor((z - Z0) / C)}`;
  const put = t => { const k = key(t[0], t[2]); let l = inCell.get(k); if (!l) inCell.set(k, l = []); l.push(t); };
  for (let i = 0; i < old.length; i += 5) put([old[i], old[i + 1], old[i + 2], old[i + 3]]);
  const H = 20, homes = new Map(); // houses on a 20 m grid
  for (const hb of houseBoxes) for (let x = Math.floor(hb[0] / H); x <= Math.floor(hb[2] / H); x++) for (let z = Math.floor(hb[1] / H); z <= Math.floor(hb[3] / H); z++) {
    const k = `${x},${z}`; let l = homes.get(k); if (!l) homes.set(k, l = []); l.push(hb);
  }
  // the streets of the context model (Roads_OSM, MID_streets_*): a tree stands with its crown's middle half off them
  const R = 10, roads = new Map();
  for (const f of ['context.glb', 'n_context.glb'].map(f => `${DIR}/${f}`).filter(existsSync)) {
    for (const { node, P, idx } of worldPrims(await io.read(f))) {
      if (!/road|street/i.test(node.getMesh().getName()) || /tree|trunk/i.test(node.getMesh().getName())) continue;
      for (let t = 0; t < idx.length; t += 3) {
        const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, T = [P[a], P[a + 2], P[b], P[b + 2], P[c], P[c + 2]];
        for (let x = Math.floor(Math.min(T[0], T[2], T[4]) / R); x <= Math.floor(Math.max(T[0], T[2], T[4]) / R); x++)
          for (let z = Math.floor(Math.min(T[1], T[3], T[5]) / R); z <= Math.floor(Math.max(T[1], T[3], T[5]) / R); z++) {
            const k = `${x},${z}`; let l = roads.get(k); if (!l) roads.set(k, l = []); l.push(T);
          }
      }
    }
  }
  const inTri = (x, z, T) => {
    const d = (T[3] - T[5]) * (T[0] - T[4]) + (T[4] - T[2]) * (T[1] - T[5]); if (Math.abs(d) < 1e-9) return false;
    const l1 = ((T[3] - T[5]) * (x - T[4]) + (T[4] - T[2]) * (z - T[5])) / d, l2 = ((T[5] - T[1]) * (x - T[4]) + (T[0] - T[4]) * (z - T[5])) / d;
    return l1 >= 0 && l2 >= 0 && l1 + l2 <= 1;
  };
  const onRoad = (x, z, r) => [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]].some(([dx, dz]) =>
    (roads.get(`${Math.floor((x + dx) / R)},${Math.floor((z + dz) / R)}`) ?? []).some(T => inTri(x + dx, z + dz, T)));
  // r stays under H, so a house that reaches within r of (x, z) is in its cell or one beside it
  const near = (map, i, j) => [-1, 0, 1].flatMap(di => [-1, 0, 1].flatMap(dj => map.get(`${i + di},${j + dj}`) ?? []));
  const onHouse = (x, z, r) => near(homes, Math.floor(x / H), Math.floor(z / H)).some(hb => x > hb[0] - r && x < hb[2] + r && z > hb[1] - r && z < hb[3] + r);
  // the campus tiles by kind and the land-cover map's paved ground and water (yard_clear.mjs): no yard tree on them
  const mask = makeMask(YARD.half + 50);
  for (const f of readdirSync(DIR).filter(f => f.endsWith('.glb') && !/^(skirt|far_houses)\.glb$/.test(f))) {
    for (const { node, prim, P, idx } of worldPrims(await io.read(`${DIR}/${f}`))) {
      const k = kindOf([node.getName(), node.getMesh().getName(), prim.getMaterial()?.getName()]);
      if (k < 0) continue;
      for (let t = 0; t < idx.length; t += 3) {
        const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3;
        mask.paint([P[a], P[a + 2], P[b], P[b + 2], P[c], P[c + 2]], k);
      }
    }
  }
  const LC = `${DIR}/landcover.webp`, LC_HALF = 2000;
  const lc = existsSync(LC) ? await sharp(readFileSync(LC)).removeAlpha().raw().toBuffer({ resolveWithObject: true }) : null;
  // landcover.py's pixel of viewer (x, z): x east, z south, rows from the north edge
  const landCover = (x, z) => {
    if (!lc) return null;
    const i = Math.floor((x + LC_HALF) / (2 * LC_HALF) * lc.info.width), j = Math.floor((z + LC_HALF) / (2 * LC_HALF) * lc.info.height);
    if (i < 0 || j < 0 || i >= lc.info.width || j >= lc.info.height) return null;
    const o = (j * lc.info.width + i) * 3; return coverKind(lc.data[o], lc.data[o + 1], lc.data[o + 2]);
  };
  const refused = {};
  const hash = (i, j, n) => { let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(n, 2246822519); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  const add = [];
  const c0 = Math.floor((-YARD.half - X0) / C), c1 = Math.floor((YARD.half - X0) / C), r0 = Math.floor((-YARD.half - Z0) / C), r1 = Math.floor((YARD.half - Z0) / C);
  const order = [];
  for (let row = r0; row <= r1; row++) for (let col = c0; col <= c1; col++) order.push([col, row, Math.hypot(X0 + (col + 0.5) * C, Z0 + (row + 0.5) * C)]);
  order.sort((p, q) => p[2] - q[2]);
  // the cap counts each cell's share as filled (trees there up to its want), so a second run, which finds the same
  // cells full, stops at the same cell and adds none
  let filled = 0;
  for (const [col, row] of order) {
    if (filled >= YARD.cap) break;
    const cover = data[row * info.width + col] / 255;
    const want = Math.round(cover * C * C / (Math.PI * YARD.crown * YARD.crown) * YARD.fill);
    const here = inCell.get(`${col},${row}`) ?? [];
    for (let n = 0, tries = 0; here.length < want && tries < want * 4; n++, tries++) {
      const x = X0 + (col + hash(col, row, 3 * n)) * C, z = Z0 + (row + hash(col, row, 3 * n + 1)) * C;
      const r = YARD.crown * (0.7 + 0.6 * hash(col, row, 3 * n + 2)), h = r * (2.2 + 0.8 * hash(row, col, n));
      if (Math.abs(x) > YARD.half || Math.abs(z) > YARD.half || onHouse(x, z, r * 0.6) || onRoad(x, z, r * 0.5)) continue;
      if (near(inCell, col, row).some(t => Math.hypot(t[0] - x, t[2] - z) < 0.8 * (t[3] + r))) continue; // its own room, across cell edges too
      if (ground(x, z) === null) continue; // no skirt: the campus, whose tiles bring their own trees
      const why = refuse(mask, landCover, x, z, r); // the skirt also runs under parts of the campus (#522's trees on a pitch)
      if (why) { refused[why] = (refused[why] ?? 0) + 1; continue; }
      const t = [x, 0, z, r, h]; here.push(t); if (here.length === 1) inCell.set(`${col},${row}`, here); add.push(t);
    }
    filled += Math.min(here.length, want);
  }
  refusedText = Object.entries(refused).map(([k, n]) => `${k} ${n}`).join(', ') || 'none';
  // the list as written, checked again on its own: a yard tree that a later change lets through stops the build
  const bad = add.filter(t => refuse(mask, landCover, t[0], t[2], t[3]));
  if (bad.length) { console.error(`ground_far: ${bad.length} yard trees on campus ground, paving or water, first at ${bad[0][0].toFixed(1)}, ${bad[0][2].toFixed(1)}`); process.exit(1); }
  if (add.length) {
    const a = new Float32Array(old.length + add.length * 5); a.set(old);
    add.forEach((t, i) => a.set(t, old.length + i * 5));
    writeFileSync(TREES, a); yard = add.length;
  }
}

// ---- trees: Float32 [x, y, z, crown radius, height] (landcover.py, far_thin.py, the yard trees above) ----
let trees = 0, treesMoved = 0;
if (existsSync(TREES)) {
  const b = readFileSync(TREES), a = new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4);
  for (let i = 0; i < a.length; i += 5) {
    trees++;
    const g = ground(a[i], a[i + 2]);
    if (g === null) continue;
    const y = Math.fround(g - TREE_SINK);
    if (Math.abs(y - a[i + 1]) >= 0.005) { a[i + 1] = y; treesMoved++; }
  }
  if (treesMoved) writeFileSync(TREES, a);
}
console.log(`ground_far: ${moved} of ${houses} houses moved (up to +${lift.toFixed(2)} / ${drop.toFixed(2)} m), ${yard} yard trees added (places refused: ${refusedText}), ${treesMoved} of ${trees} far trees`);
