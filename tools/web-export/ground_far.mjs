// Stand the far houses and far trees on the far ground the viewer draws. landcover.py places them on the 10 m
// 3DEP DEM, but the skirt is a finer mesh (1 m LiDAR next to the campus), so a house on a slope or a bank could
// stand up to several metres above it. Each house (a connected piece of far_houses.glb) is moved so its base is
// 0.3 m under the lowest ground below its corners, and each far tree's base 0.5 m under the ground below it (the
// same depths landcover.py uses). The ground is the lower of the full skirt and the lite profile's skirt
// (skirt_lite.mjs) at each point, so the houses stand on both. Points with no skirt under them (the campus,
// whose own tiles are the ground there) keep their height. A second run changes nothing (a house within
// QUANT of its place is left alone).
//   node ground_far.mjs DIR       (DIR: models/main of the site build, with skirt.glb and lite/skirt.glb)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { meshopt } from '@gltf-transform/functions';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';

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
let moved = 0, houses = 0, lift = 0, drop = 0;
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
  }
  if (moved) {
    await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
    doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    await io.write(HOUSES, doc);
  }
}

// ---- trees: Float32 [x, y, z, crown radius, height] (landcover.py, far_thin.py) ----
const TREES = `${DIR}/far_trees.bin`;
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
console.log(`ground_far: ${moved} of ${houses} houses moved (up to +${lift.toFixed(2)} / ${drop.toFixed(2)} m), ${treesMoved} of ${trees} far trees`);
