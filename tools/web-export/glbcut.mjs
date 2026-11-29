// Mesh edits that supersede.mjs and rooms_cut.mjs share: the model frame of a node's points, the triangles of a primitive
// rewritten after volume.mjs cut them, and the instances of an instanced node dropped by a test on their origins.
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

/** Instances of an instanced node whose origin lies in a volume go; returns how many went. */
export function dropInstances(node, w, test) {
  const inst = node.getExtension('EXT_mesh_gpu_instancing'), tr = inst.getAttribute('TRANSLATION');
  const count = inst.listAttributes()[0]?.getCount() ?? 0, p = [0, 0, 0], keepRows = [];
  for (let i = 0; i < count; i++) {
    if (tr) tr.getElement(i, p); else p.fill(0);
    if (!test(toModel(w, p))) keepRows.push(i);
  }
  if (keepRows.length === count) return 0;
  if (!keepRows.length) { node.setMesh(null); node.setExtension('EXT_mesh_gpu_instancing', null); return count; }
  for (const sem of inst.listSemantics()) {
    const a = inst.getAttribute(sem), size = a.getElementSize(), src = a.getArray();
    const arr = new src.constructor(keepRows.length * size);
    keepRows.forEach((r, k) => arr.set(src.subarray(r * size, r * size + size), k * size));
    inst.setAttribute(sem, a.clone().setArray(arr));
    if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  }
  return count - keepRows.length;
}
