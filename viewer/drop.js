// What a ray straight down meets first on meshes that have no collision tree (three-mesh-bvh), the detail levels of the squares: the readout and the labels ask
// for heights there while the view moves. Seen from above a triangle is flat, so a few products tell whether it lies under the point; three.js's own test builds
// vectors for each triangle and takes ten times as long.
import * as THREE from 'three';

/** Whether matrix elements `e` only move and scale: the ray is as straight down in the numbers of the mesh. */
const upright = e => [1, 2, 4, 6, 8, 9].every(i => e[i] === 0) && e[0] > 0 && e[5] > 0 && e[10] > 0;
const at = new THREE.Vector3(), one = new THREE.Vector3(), two = new THREE.Vector3();

/** The highest point of mesh `o` under (`x`, `z`), below `top`: { y, i }, `i` the first corner of its triangle, or null. In the numbers of the mesh. */
function highest({ geometry: g }, x, z, top) {
  const p = g.attributes.position, list = (p.data ?? p).array, w = p.data?.stride ?? 3, off = p.offset ?? 0, idx = g.index?.array, n = idx?.length ?? p.count; let y = -Infinity, i0 = -1;
  if (!list) return null; // the chip alone has it (world.js lendShapes)
  for (let i = 0; i < n; i += 3) {
    const a = (idx ? idx[i] : i) * w + off, b = (idx ? idx[i + 1] : i + 1) * w + off, c = (idx ? idx[i + 2] : i + 2) * w + off;
    const ax = list[a] - x, bx = list[b] - x, cx = list[c] - x; if ((ax > 0 && bx > 0 && cx > 0) || (ax < 0 && bx < 0 && cx < 0)) continue;
    const az = list[a + 2] - z, bz = list[b + 2] - z, cz = list[c + 2] - z; if ((az > 0 && bz > 0 && cz > 0) || (az < 0 && bz < 0 && cz < 0)) continue;
    const u = bx * cz - cx * bz, v = cx * az - ax * cz, q = ax * bz - bx * az; if ((u < 0 || v < 0 || q < 0) && (u > 0 || v > 0 || q > 0)) continue;
    const sum = u + v + q; if (sum === 0) continue; // on its edge
    const h = (u * list[a + 1] + v * list[b + 1] + q * list[c + 1]) / sum; if (h > y && h <= top) { y = h; i0 = i; }
  }
  return i0 < 0 ? null : { y, i: i0 };
}

/** As `caster.intersectObject(root, true)[0]` for a ray straight down, within `caster.far`: { distance, point, object, face: { normal } }, or undefined. */
export function dropOn(root, caster) {
  const { origin } = caster.ray; let best;
  root.traverse(o => {
    if (!o.isMesh) return; const { elements: e } = o.matrixWorld, far = Math.min(caster.far, best?.distance ?? Infinity);
    if (o.isInstancedMesh || !upright(e) || o.geometry.attributes.position.normalized) { const [hit] = caster.intersectObject(o, false); if (hit && hit.distance <= far) best = hit; return; }
    const got = highest(o, (origin.x - e[12]) / e[0], (origin.z - e[14]) / e[10], (origin.y - e[13]) / e[5]); if (!got) return;
    const distance = origin.y - (got.y * e[5] + e[13]); if (distance > far) return;
    const { position: p } = o.geometry.attributes, corner = k => { const q = got.i + k; return o.geometry.index ? o.geometry.index.getX(q) : q; };
    at.fromBufferAttribute(p, corner(0)); one.fromBufferAttribute(p, corner(1)).sub(at); two.fromBufferAttribute(p, corner(2)).sub(at);
    best = { distance, point: new THREE.Vector3(origin.x, origin.y - distance, origin.z), object: o, face: { normal: one.cross(two).normalize().clone() } };
  });
  return best;
}
/** Whether `ray` goes straight down. */
export const isDrop = ({ direction: d }) => d.x === 0 && d.z === 0 && d.y < 0;
