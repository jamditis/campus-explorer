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

/** The value that halves the weight of `list`, pairs of [value, weight]. */
function halfway(list) {
  list.sort((a, b) => a[0] - b[0]);
  let rest = list.reduce((s, [, w]) => s + w, 0) / 2;
  for (const [v, w] of list) if ((rest -= w) <= 0) return v;
  return 0;
}

/** Where a copied mesh stands, in its own space: the foot of its trunk. Packing puts a tree mesh's origin at a corner
 *  of its box, up to 9 m from the trunk. The trunk is where half of the bark's area lies to each side; the lowest bark
 *  would not do, because a pin oak's lowest twigs hang 2.5 m under its foot. A mesh without bark stands at its origin. */
export function standOf(mesh) {
  const faces = [];
  let low = Infinity, high = -Infinity;
  for (const p of mesh.listPrimitives()) {
    if (!/bark/i.test(p.getMaterial()?.getName() ?? '')) continue;
    const a = p.getAttribute('POSITION'), ix = p.getIndices(), n = ix?.getCount() ?? a.getCount();
    for (let i = 0; i + 2 < n; i += 3) faces.push([0, 1, 2].map(k => a.getElement(ix ? ix.getScalar(i + k) : i + k, [])));
  }
  if (!faces.length) return [0, 0, 0];
  const wide = faces.map(([a, b, c]) => {
    const u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]);
    return Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]);
  });
  const [x, z] = [0, 2].map(k => halfway(faces.map((f, i) => [(f[0][k] + f[1][k] + f[2][k]) / 3, wide[i]])));
  for (const f of faces) for (const q of f) { low = Math.min(low, q[1]); high = Math.max(high, q[1]); }
  let foot = Infinity;
  for (const f of faces) for (const q of f) if (Math.hypot(q[0] - x, q[2] - z) <= 0.06 * (high - low)) foot = Math.min(foot, q[1]);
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
