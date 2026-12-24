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
function turned([a, b, c, d], [x, y, z]) {
  const tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x);
  return [x + d * tx + b * tz - c * ty, y + d * ty + c * tx - a * tz, z + d * tz + a * ty - b * tx];
}

/** Where a copied mesh stands, in its own space: the middle of its bark's lowest hand's breadth. Packing puts a tree
 *  mesh's origin at a corner of its box, up to 9 m from the trunk. A mesh without bark stands at its origin. */
function standOf(mesh) {
  const bark = mesh.listPrimitives().filter(p => /bark/i.test(p.getMaterial()?.getName() ?? '')), e = [];
  let low = Infinity, high = -Infinity;
  const each = fn => { for (const p of bark) { const a = p.getAttribute('POSITION'); for (let i = 0; i < a.getCount(); i++) fn(a.getElement(i, e)); } };
  each(q => { low = Math.min(low, q[1]); high = Math.max(high, q[1]); });
  if (!bark.length) return [0, 0, 0];
  let n = 0, x = 0, z = 0;
  each(q => { if (q[1] < low + 0.01 * (high - low) + 1e-9) { n++; x += q[0]; z += q[2]; } });
  return [x / n, low, z / n];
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
