// The 4 km skirt as ground in the campus box: where no other source's ground covers it, the skirt takes the 1 m
// LiDAR ground with graded carriageways and paths (skirt_dem.py's grid) on a mesh of 1.5 m or finer, instead of its
// own coarse surface (about 10 m triangles in the ring of campus tiles no area has built; #216). Runs after skirt.mjs.
//   node skirt_ground.mjs SKIRT.glb DEM_DIR TILES_DIR GROUND_PATTERNS.json
//   node skirt_ground.mjs --pending SKIRT.glb   exit 0 when the skirt still needs the step, 10 when it has had it
//   (any other code is a failure)
// - Covered: a 1 m cell under any other tile's ground (ground_patterns.json; instanced meshes and ground wider than
//   FAR_SPAN, the far fields, do not count), grown by one cell. There the skirt lies under that ground (the main
//   model's geometry-node patches lower it) and keeps its heights, so the two never meet.
// - Weight: 0 on covered cells, on the skirt's own borders (the cuts the scripted areas made, whose ground meets the
//   skirt there) and at the box edge; 1 from GAP + BLEND metres away (BOX_BLEND at the box edge), smoothstep
//   between. A vertex moves from its own height toward the grid's by its weight, so every seam stays where it is.
// - Mesh: edges longer than MAX_EDGE that reach a weight above 0 are split at their middle, all at once each round
//   (a triangle with 1, 2 or 3 split edges becomes 2, 3 or 4), so the mesh stays conforming: a split edge is split
//   in every triangle on it, in every primitive. Border edges are never split.
// - The changed triangles are then simplified, every border of them locked (the rest of the skirt, the primitives'
//   own seams): to PAVED_ERR on the grid's graded paving (and the cells round it), so the grade is not lost, and to
//   SOFT_ERR elsewhere, about the LiDAR's own vertical accuracy (3DEP quality level 2: 10 cm RMSE).
// Marks each primitive with the grid's id (`lidar`). A skirt that carries a mark has had the step and is left alone,
// whatever grid it names: its heights are the grid's already, so a second grid would be blended into the first one's
// result, not into the skirt's own. A new grid reaches the next skirt the export writes (it carries no mark).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
import { compactPrimitive, getBounds, prune } from '@gltf-transform/functions';
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { pattern } from './volume.mjs';
import { toModel } from './glbcut.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const MAX_EDGE = 1.5, GAP = 1.0, BLEND = 4.0, BOX_BLEND = 50.0, FAR_SPAN = 3000, ROUNDS = 8, PAVED_ERR = 0.03, SOFT_ERR = 0.10;
const NAME = /^Context_skirt/;
const args = process.argv.slice(2), pending = args[0] === '--pending';
const [file, demDir, tilesDir, groundFile] = pending ? args.slice(1) : args;
if (!file || (!pending && !groundFile)) {
  console.error('usage: node skirt_ground.mjs SKIRT.glb DEM_DIR TILES_DIR GROUND_PATTERNS.json | --pending SKIRT.glb'); process.exit(2);
}

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(file), root = doc.getRoot(), before = statSync(file).size, { json } = await io.readAsJSON(file);
const uris = root.listTextures().map(t => t.getURI());
const prims = [];
for (const node of root.listNodes()) {
  const mesh = node.getMesh();
  if (!mesh || !NAME.test(node.getName()) || node.getExtension('EXT_mesh_gpu_instancing')) continue;
  for (const prim of mesh.listPrimitives()) if (prim.getMode() === 4 && prim.getIndices()) prims.push({ node, prim });
}
const had = prims.find(p => p.prim.getExtras().lidar)?.prim.getExtras().lidar;
if (pending) process.exit(prims.length && !had ? 0 : 10);
if (!prims.length || had) {
  console.log(`skirt ground ${basename(file)}: ${prims.length ? `done already (grid ${had})` : 'no skirt'}`); process.exit(0);
}
const head = JSON.parse(readFileSync(`${demDir}/skirt_dem.json`, 'utf8'));
const raw = readFileSync(`${demDir}/skirt_dem.f32`);
const DEM = new Float32Array(raw.buffer, raw.byteOffset, raw.byteLength / 4);
const [X0, Y0, X1, Y1] = head.box, C = head.cell, NX = head.cols, NY = head.rows;
const PAVED = readFileSync(`${demDir}/skirt_dem_paved.u8`);  // 1: graded paving, or within 2 cells of it
if (DEM.length !== NX * NY || PAVED.length !== NX * NY) throw new Error('skirt_dem.f32 or skirt_dem_paved.u8 does not match skirt_dem.json');

// grid sampling (row 0 north, cell centres carry the values)
const cellOf = (x, y) => [Math.floor((x - X0) / C), Math.floor((Y1 - y) / C)];
function bilinear(A, x, y) {
  const fx = Math.min(Math.max((x - X0) / C - 0.5, 0), NX - 1.001), fy = Math.min(Math.max((Y1 - y) / C - 0.5, 0), NY - 1.001);
  const i = Math.floor(fx), j = Math.floor(fy), tx = fx - i, ty = fy - j, o = j * NX + i;
  return (A[o] * (1 - tx) + A[o + 1] * tx) * (1 - ty) + (A[o + NX] * (1 - tx) + A[o + NX + 1] * tx) * ty;
}
const inBox = (x, y) => x > X0 && x < X1 && y > Y0 && y < Y1;

// 1. covered cells: every other tile's ground, top down
const pat = JSON.parse(readFileSync(groundFile, 'utf8')), GROUND = pattern(pat.ground), NOT_GROUND = pattern(pat.not_ground);
const covered = new Uint8Array(NX * NY);
let coverTris = 0;
const mark = (i, j) => { if (i >= 0 && j >= 0 && i < NX && j < NY) covered[j * NX + i] = 1; };
for (const f of readdirSync(tilesDir).filter(f => f.endsWith('.glb') && f !== basename(file)).sort()) {
  const tdoc = await io.read(`${tilesDir}/${f}`);
  for (const node of tdoc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing') || NAME.test(node.getName())) continue;
    const { min, max } = getBounds(node);
    if (max[0] < X0 || min[0] > X1 || -min[2] < Y0 || -max[2] > Y1) continue;
    if (max[0] - min[0] > FAR_SPAN || max[2] - min[2] > FAR_SPAN) continue;
    const w = node.getWorldMatrix(), e = [0, 0, 0];
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      if (!GROUND.test(`${mesh.getName()} ${prim.getMaterial()?.getName() ?? ''}`) || NOT_GROUND.test(mesh.getName())) continue;
      const pos = prim.getAttribute('POSITION'), n = pos.getCount(), XY = new Float64Array(n * 2), idx = prim.getIndices().getArray();
      for (let i = 0; i < n; i++) { pos.getElement(i, e); const m = toModel(w, e); XY[2 * i] = m[0]; XY[2 * i + 1] = m[1]; }
      for (let t = 0; t < idx.length; t += 3) {
        const a = idx[t], b = idx[t + 1], c = idx[t + 2];
        const ax = XY[2 * a], ay = XY[2 * a + 1], bx = XY[2 * b], by = XY[2 * b + 1], cx = XY[2 * c], cy = XY[2 * c + 1];
        if (Math.max(ax, bx, cx) < X0 || Math.min(ax, bx, cx) > X1 || Math.max(ay, by, cy) < Y0 || Math.min(ay, by, cy) > Y1) continue;
        coverTris++;
        const det = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        const [i0, j1] = cellOf(Math.min(ax, bx, cx), Math.min(ay, by, cy)), [i1, j0] = cellOf(Math.max(ax, bx, cx), Math.max(ay, by, cy));
        mark(...cellOf((ax + bx + cx) / 3, (ay + by + cy) / 3));
        if (det === 0) continue;
        for (let j = Math.max(j0, 0); j <= Math.min(j1, NY - 1); j++) for (let i = Math.max(i0, 0); i <= Math.min(i1, NX - 1); i++) {
          const px = X0 + (i + 0.5) * C - ax, py = Y1 - (j + 0.5) * C - ay;
          const l1 = (px * (cy - ay) - py * (cx - ax)) / det, l2 = ((bx - ax) * py - (by - ay) * px) / det;
          if (l1 >= -1e-6 && l2 >= -1e-6 && l1 + l2 <= 1 + 1e-6) covered[j * NX + i] = 1;
        }
      }
    }
  }
}

// 2. the skirt as one mesh in the model frame: vertices shared by position across primitives
const V = [], key = new Map(), T = [];  // V: x, y, z per vertex; T: a, b, c, prim per triangle
for (const [pi, { node, prim }] of prims.entries()) {
  const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), n = pos.getCount(), e = [0, 0, 0];
  const g = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    pos.getElement(i, e); const m = toModel(w, e), k = `${Math.round(m[0] * 1e3)},${Math.round(m[1] * 1e3)},${Math.round(m[2] * 1e3)}`;
    let id = key.get(k);
    if (id === undefined) { id = V.length / 3; key.set(k, id); V.push(...m); }
    g[i] = id;
  }
  const idx = prim.getIndices().getArray();
  for (let t = 0; t < idx.length; t += 3) T.push(g[idx[t]], g[idx[t + 1]], g[idx[t + 2]], pi);
  prims[pi].g = g;
}
const ek = (a, b) => a < b ? a * 2 ** 26 + b : b * 2 ** 26 + a;
const border = new Set();
{
  const count = new Map();
  for (let t = 0; t < T.length; t += 4) for (const k of [ek(T[t], T[t + 1]), ek(T[t + 1], T[t + 2]), ek(T[t + 2], T[t])]) count.set(k, (count.get(k) ?? 0) + 1);
  for (const [k, n] of count) if (n === 1) border.add(k);
}

// 3. weight: distance (8-neighbour chamfer, metres) from covered cells and the skirt's borders
const INF = 1e9, D = new Float32Array(NX * NY).fill(INF);
for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
  let c = 0;
  for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
    const ii = i + di, jj = j + dj;
    if (ii >= 0 && jj >= 0 && ii < NX && jj < NY && covered[jj * NX + ii]) c = 1;
  }
  if (c) D[j * NX + i] = 0;
}
for (const k of border) {
  const a = Math.floor(k / 2 ** 26), b = k % 2 ** 26, ax = V[3 * a], ay = V[3 * a + 1], bx = V[3 * b], by = V[3 * b + 1];
  if (!inBox(ax, ay) && !inBox(bx, by)) continue;
  const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / (C / 2)));
  for (let s = 0; s <= n; s++) {
    const [i, j] = cellOf(ax + (bx - ax) * s / n, ay + (by - ay) * s / n);
    if (i >= 0 && j >= 0 && i < NX && j < NY) D[j * NX + i] = 0;
  }
}
{
  const R2 = Math.SQRT2 * C;
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const o = j * NX + i; let d = D[o];
    if (i > 0) d = Math.min(d, D[o - 1] + C);
    if (j > 0) { d = Math.min(d, D[o - NX] + C); if (i > 0) d = Math.min(d, D[o - NX - 1] + R2); if (i < NX - 1) d = Math.min(d, D[o - NX + 1] + R2); }
    D[o] = d;
  }
  for (let j = NY - 1; j >= 0; j--) for (let i = NX - 1; i >= 0; i--) {
    const o = j * NX + i; let d = D[o];
    if (i < NX - 1) d = Math.min(d, D[o + 1] + C);
    if (j < NY - 1) { d = Math.min(d, D[o + NX] + C); if (i < NX - 1) d = Math.min(d, D[o + NX + 1] + R2); if (i > 0) d = Math.min(d, D[o + NX - 1] + R2); }
    D[o] = d;
  }
}
const smooth = t => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
const WG = new Float32Array(NX * NY);
for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
  const x = X0 + (i + 0.5) * C, y = Y1 - (j + 0.5) * C, edge = Math.min(x - X0, X1 - x, y - Y0, Y1 - y);
  WG[j * NX + i] = smooth((D[j * NX + i] - GAP) / BLEND) * smooth(edge / BOX_BLEND);
}
const weight = (x, y) => inBox(x, y) ? bilinear(WG, x, y) : 0;

// 4. refine: split every long edge that reaches a weight above 0, round by round
let tris = Int32Array.from(T), isNew = new Uint8Array(T.length / 4);  // isNew: the triangle was made by a split
for (let round = 0; round < ROUNDS; round++) {
  const mid = new Map();
  const want = (a, b) => {
    const k = ek(a, b);
    if (mid.has(k) || border.has(k)) return;
    const ax = V[3 * a], ay = V[3 * a + 1], bx = V[3 * b], by = V[3 * b + 1];
    if (Math.hypot(bx - ax, by - ay) <= MAX_EDGE) return;
    for (let s = 0; s <= 4; s++) if (weight(ax + (bx - ax) * s / 4, ay + (by - ay) * s / 4) > 0) { mid.set(k, -1); return; }
  };
  for (let t = 0; t < tris.length; t += 4) { want(tris[t], tris[t + 1]); want(tris[t + 1], tris[t + 2]); want(tris[t + 2], tris[t]); }
  if (!mid.size) break;
  for (const k of mid.keys()) {
    const a = Math.floor(k / 2 ** 26), b = k % 2 ** 26;
    mid.set(k, V.length / 3);
    V.push((V[3 * a] + V[3 * b]) / 2, (V[3 * a + 1] + V[3 * b + 1]) / 2, (V[3 * a + 2] + V[3 * b + 2]) / 2);
  }
  const next = [], nextNew = [];
  for (let t = 0; t < tris.length / 4; t++) {
    const a = tris[4 * t], b = tris[4 * t + 1], c = tris[4 * t + 2], p = tris[4 * t + 3];
    const ab = mid.get(ek(a, b)), bc = mid.get(ek(b, c)), ca = mid.get(ek(c, a));
    const n = (ab !== undefined) + (bc !== undefined) + (ca !== undefined);
    if (!n) { next.push(a, b, c, p); nextNew.push(isNew[t]); continue; }
    let out;
    if (n === 3) out = [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]];
    else if (n === 1) out = ab !== undefined ? [[a, ab, c], [ab, b, c]] : bc !== undefined ? [[a, b, bc], [a, bc, c]] : [[a, b, ca], [ca, b, c]];
    else {  // two split edges: rotate so they are ab and bc
      const [p0, p1, p2, m01, m12] = ca === undefined ? [a, b, c, ab, bc] : ab === undefined ? [b, c, a, bc, ca] : [c, a, b, ca, ab];
      out = [[p0, m01, p2], [m01, p1, m12], [m01, m12, p2]];
    }
    for (const q of out) { next.push(q[0], q[1], q[2], p); nextNew.push(1); }
  }
  tris = Int32Array.from(next); isNew = Uint8Array.from(nextNew);
  console.log(`skirt ground: round ${round + 1}, ${mid.size} edges split, ${isNew.length} triangles`);
}

// 5. heights: from the skirt's own toward the grid's, by the weight (border vertices have weight 0)
const nv = V.length / 3, moved = new Uint8Array(nv);
const onBorder = new Uint8Array(nv);
for (const k of border) { onBorder[Math.floor(k / 2 ** 26)] = 1; onBorder[k % 2 ** 26] = 1; }
let movedN = 0, sumDz = 0, maxDz = 0;
for (let v = 0; v < nv; v++) {
  const x = V[3 * v], y = V[3 * v + 1];
  if (onBorder[v]) continue;
  const w = weight(x, y);
  if (!(w > 0)) continue;
  const dz = w * (bilinear(DEM, x, y) - V[3 * v + 2]);
  V[3 * v + 2] += dz; moved[v] = 1; movedN++; sumDz += Math.abs(dz); maxDz = Math.max(maxDz, Math.abs(dz));
}

// 6. per primitive: changed triangles (new, or with a moved vertex), simplified by class, paved or soft
const final = prims.map(() => []), changedTri = prims.map(() => [[], []]);
const paved = (a, b, c) => {
  const [i, j] = cellOf((V[3 * a] + V[3 * b] + V[3 * c]) / 3, (V[3 * a + 1] + V[3 * b + 1] + V[3 * c + 1]) / 3);
  return i >= 0 && j >= 0 && i < NX && j < NY && PAVED[j * NX + i] ? 1 : 0;
};
for (let t = 0; t < isNew.length; t++) {
  const a = tris[4 * t], b = tris[4 * t + 1], c = tris[4 * t + 2], p = tris[4 * t + 3];
  if (isNew[t] || moved[a] || moved[b] || moved[c]) changedTri[p][paved(a, b, c)].push(a, b, c);
  else final[p].push(a, b, c);
}
let was = 0, now = 0;
for (const [pi, P] of prims.entries()) {
  const { prim } = P;
  was += prim.getIndices().getCount() / 3;
  for (const [k, ch] of changedTri[pi].entries()) {
    if (!ch.length) continue;
    const used = [...new Set(ch)], loc = new Map(used.map((v, i) => [v, i])), Pf = new Float32Array(used.length * 3);
    used.forEach((v, i) => { Pf[3 * i] = V[3 * v]; Pf[3 * i + 1] = V[3 * v + 1]; Pf[3 * i + 2] = V[3 * v + 2]; });
    const [J] = MeshoptSimplifier.simplify(new Uint32Array(ch.map(v => loc.get(v))), Pf, 3, 0, k ? PAVED_ERR : SOFT_ERR, ['ErrorAbsolute', 'LockBorder']);
    for (const i of J) final[pi].push(used[i]);
  }
  now += final[pi].length / 3;
}

// 7. normals of the vertices on changed triangles, from every final triangle round them
const N = new Float64Array(nv * 3), needN = new Uint8Array(nv);
for (const [pi] of prims.entries()) for (let t = 0; t < final[pi].length; t += 3) {
  const a = final[pi][t], b = final[pi][t + 1], c = final[pi][t + 2];
  const ux = V[3 * b] - V[3 * a], uy = V[3 * b + 1] - V[3 * a + 1], uz = V[3 * b + 2] - V[3 * a + 2];
  const wx = V[3 * c] - V[3 * a], wy = V[3 * c + 1] - V[3 * a + 1], wz = V[3 * c + 2] - V[3 * a + 2];
  const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
  for (const v of [a, b, c]) { N[3 * v] += nx; N[3 * v + 1] += ny; N[3 * v + 2] += nz; }
}
for (const [pi] of prims.entries()) for (const ch of changedTri[pi]) for (const v of ch) needN[v] = 1;
for (let v = 0; v < nv; v++) if (moved[v]) needN[v] = 1;

// 8. write each primitive: its old vertices keep their slots, new ones are appended
const invert = m => {  // affine 4x4 (column-major) inverse
  const [a, b, c, , d, e, f, , g, h, i] = m, det = a * (e * i - f * h) - d * (b * i - c * h) + g * (b * f - c * e);
  const r = [(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det, 0, (f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det, 0,
    (d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det, 0, 0, 0, 0, 1];
  for (let k = 0; k < 3; k++) r[12 + k] = -(r[k] * m[12] + r[4 + k] * m[13] + r[8 + k] * m[14]);
  return r;
};
for (const [pi, { node, prim, g }] of prims.entries()) {
  prim.setExtras({ ...prim.getExtras(), lidar: head.id });
  if (!changedTri[pi][0].length && !changedTri[pi][1].length) continue;
  const local = new Map(); g.forEach((v, i) => { if (!local.has(v)) local.set(v, i); });
  const add = [];
  for (const v of final[pi]) if (!local.has(v)) { local.set(v, g.length + add.length); add.push(v); }
  const total = g.length + add.length, inv = invert(node.getWorldMatrix());
  const pos = prim.getAttribute('POSITION'), nor = prim.getAttribute('NORMAL');
  const pos2 = pos.clone().setArray(new (pos.getArray().constructor)(total * 3)), nor2 = nor && nor.clone().setArray(new (nor.getArray().constructor)(total * 3));
  pos2.getArray().set(pos.getArray()); if (nor2) nor2.getArray().set(nor.getArray());
  const toLocal = v => {  // model frame (x east, y north, z up) to the node's frame (y up, z south)
    const x = V[3 * v], y = V[3 * v + 2], z = -V[3 * v + 1];
    return [0, 1, 2].map(k => inv[k] * x + inv[4 + k] * y + inv[8 + k] * z + inv[12 + k]);
  };
  for (const [v, i] of local) {
    if (i >= g.length || moved[v]) pos2.setElement(i, toLocal(v));
    if (nor2 && needN[v]) {
      const x = N[3 * v], y = N[3 * v + 2], z = -N[3 * v + 1], l = Math.hypot(x, y, z) || 1;
      nor2.setElement(i, [x / l, y / l, z / l]);  // the node only scales and moves, so a world normal is a local one
    }
  }
  const idx = final[pi].map(v => local.get(v));
  prim.setAttribute('POSITION', pos2); if (nor2) prim.setAttribute('NORMAL', nor2);
  prim.setIndices(prim.getIndices().clone().setArray(total > 65535 ? new Uint32Array(idx) : new Uint16Array(idx)));
  for (const old of [pos, nor]) if (old && !old.listParents().some(x => x.propertyType !== 'Root')) old.dispose();
  compactPrimitive(prim);
}
await doc.transform(prune({ propertyTypes: ['Accessor'], keepAttributes: true }));
const filtered = (json.bufferViews ?? []).some(v => (v.extensions?.EXT_meshopt_compression?.filter ?? 'NONE') !== 'NONE');
const { FILTER, QUANTIZE } = EXTMeshoptCompression.EncoderMethod;
root.listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: filtered ? FILTER : QUANTIZE });
writeFileSync(file, keepShared(await io.writeBinary(doc), sharedRefs(uris, file, file)));
let cov = 0; for (const c of covered) cov += c;
console.log(`skirt ground ${basename(file)}: grid ${head.id}, ${coverTris} covering triangles over ${(cov * C * C / 1e4).toFixed(1)} ha,`
  + ` ${movedN} vertices moved (mean ${(sumDz / Math.max(movedN, 1)).toFixed(2)} m, max ${maxDz.toFixed(2)} m), ${was} -> ${now} triangles,`
  + ` ${(before / 1e6).toFixed(2)} -> ${(statSync(file).size / 1e6).toFixed(2)} MB`);
