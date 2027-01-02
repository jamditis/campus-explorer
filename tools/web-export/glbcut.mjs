// Mesh edits that supersede.mjs and rooms_cut.mjs share: the model frame of a node's points, the triangles of a primitive
// rewritten after volume.mjs cut them, and the instances of an instanced node dropped by a test on the place where they stand.
import { compactPrimitive } from '@gltf-transform/functions';

// model frame (x east, y north, z up) of a point in a node's space: viewer y is up, viewer z is minus north
export const toModel = (w, p) => [w[0] * p[0] + w[4] * p[1] + w[8] * p[2] + w[12], -(w[2] * p[0] + w[6] * p[1] + w[10] * p[2] + w[14]), w[1] * p[0] + w[5] * p[1] + w[9] * p[2] + w[13]];
export const boxMeets = (lo, hi, bx) => !(hi[0] < bx[0] || lo[0] > bx[2] || hi[1] < bx[1] || lo[1] > bx[3]);

/** A primitive's new corners and triangles: every attribute gets the added corners as weighted means. */
export function rewrite(prim, n, added, keep) {
  const idx = prim.getIndices(), total = n + added.length, olds = [idx];
  for (const sem of prim.listSemantics()) {
    const old = prim.getAttribute(sem), copy = old.clone(), size = old.getElementSize();
    if (added.length) { const arr = new (old.getArray().constructor)(total * size); arr.set(old.getArray()); copy.setArray(arr); }
    const e = [], sum = new Array(size);
    for (let k = 0; k < added.length; k++) {
      sum.fill(0);
      for (const [i, wgt] of added[k]) { copy.getElement(i, e); for (let q = 0; q < size; q++) sum[q] += e[q] * wgt; }
      copy.setElement(n + k, sum);
    }
    prim.setAttribute(sem, copy); olds.push(old);
  }
  prim.setIndices(idx.clone().setArray(total > 65535 ? new Uint32Array(keep) : new Uint16Array(keep)));
  for (const old of olds) if (!old.listParents().some(x => x.propertyType !== 'Root')) old.dispose();
  compactPrimitive(prim);
}

/** Takes out the meshes that no node draws (a volume took their place in the scene), with the corners only they use;
 *  returns how many went. Left in, a visitor loads them and never sees them. */
export function dropUnused(doc) {
  const held = x => x.listParents().some(p => p.propertyType !== 'Root');
  let gone = 0;
  for (const mesh of doc.getRoot().listMeshes()) {
    if (mesh.listParents().some(p => p.propertyType === 'Node')) continue;
    const prims = mesh.listPrimitives();
    mesh.dispose(); gone++;
    for (const p of prims) if (!held(p)) p.dispose();
  }
  if (gone) for (const a of doc.getRoot().listAccessors()) if (!held(a)) a.dispose();
  return gone;
}

/** A point turned by a unit quaternion. */
export function turned([a, b, c, d], [x, y, z]) {
  const tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x);
  return [x + d * tx + b * tz - c * ty, y + d * ty + c * tx - a * tz, z + d * tz + a * ty - b * tx];
}

/** The value that halves the weight: `value` of each face, `weight` beside it. */
function halfway(value, weight) {
  const order = Uint32Array.from(value, (_, i) => i).sort((a, b) => value[a] - value[b]);
  let rest = 0; for (const i of order) rest += weight[i];
  rest /= 2;
  for (const i of order) if ((rest -= weight[i]) <= 0) return value[i];
  return 0;
}

/** Where a copied mesh stands, in its own space: the foot of its trunk. Packing puts a tree mesh's origin at a corner
 *  of its box, up to 9 m from the trunk. The trunk is where half of the bark's area lies to each side; the lowest bark
 *  would not do, because a pin oak's lowest twigs hang 2.5 m under its foot. A mesh without bark stands at its origin. */
export function standOf(mesh) {
  const q = []; // the corners of the bark's faces, nine numbers a face
  for (const p of mesh.listPrimitives()) {
    if (!/bark/i.test(p.getMaterial()?.getName() ?? '')) continue;
    const a = p.getAttribute('POSITION'), ix = p.getIndices(), n = ix?.getCount() ?? a.getCount(), c = a.getCount(), P = new Float64Array(3 * c), e = [0, 0, 0];
    for (let i = 0; i < c; i++) P.set(a.getElement(i, e), 3 * i);
    for (let i = 0; i + 2 < n; i += 3) for (let k = 0; k < 3; k++) { const o = 3 * (ix ? ix.getScalar(i + k) : i + k); q.push(P[o], P[o + 1], P[o + 2]); }
  }
  if (!q.length) return [0, 0, 0];
  const n = q.length / 9, wide = new Float64Array(n), mx = new Float64Array(n), mz = new Float64Array(n);
  for (let i = 0, o = 0; i < n; i++, o += 9) {
    const u0 = q[o + 3] - q[o], u1 = q[o + 4] - q[o + 1], u2 = q[o + 5] - q[o + 2], w0 = q[o + 6] - q[o], w1 = q[o + 7] - q[o + 1], w2 = q[o + 8] - q[o + 2];
    wide[i] = Math.hypot(u1 * w2 - u2 * w1, u2 * w0 - u0 * w2, u0 * w1 - u1 * w0);
    mx[i] = (q[o] + q[o + 3] + q[o + 6]) / 3; mz[i] = (q[o + 2] + q[o + 5] + q[o + 8]) / 3;
  }
  const x = halfway(mx, wide), z = halfway(mz, wide);
  let low = Infinity, high = -Infinity, foot = Infinity;
  for (let o = 1; o < q.length; o += 3) { low = Math.min(low, q[o]); high = Math.max(high, q[o]); }
  for (let o = 0; o < q.length; o += 3) if (q[o + 1] < foot && Math.hypot(q[o] - x, q[o + 2] - z) <= 0.06 * (high - low)) foot = q[o + 1];
  return [x, foot < Infinity ? foot : low, z];
}

/** Instances of an instanced node that stand in a volume go; returns how many went. */
export function dropInstances(node, w, test) {
  const inst = node.getExtension('EXT_mesh_gpu_instancing'), tr = inst.getAttribute('TRANSLATION');
  const turn = inst.getAttribute('ROTATION'), size = inst.getAttribute('SCALE'), stand = standOf(node.getMesh());
  const count = inst.listAttributes()[0]?.getCount() ?? 0, p = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1], keepRows = [];
  for (let i = 0; i < count; i++) {
    if (tr) tr.getElement(i, p); else p.fill(0);
    turn?.getElement(i, q); size?.getElement(i, s);
    const at = turned(q, stand.map((v, k) => v * s[k]));
    if (!test(toModel(w, p.map((v, k) => v + at[k])))) keepRows.push(i);
  }
  if (keepRows.length === count) return 0;
  if (!keepRows.length) { node.setMesh(null); node.setExtension('EXT_mesh_gpu_instancing', null); return count; }
  for (const sem of inst.listSemantics()) {
    const a = inst.getAttribute(sem), n = a.getElementSize(), src = a.getArray();
    const arr = new src.constructor(keepRows.length * n);
    keepRows.forEach((r, k) => arr.set(src.subarray(r * n, r * n + n), k * n));
    inst.setAttribute(sem, a.clone().setArray(arr));
    if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  }
  return count - keepRows.length;
}
