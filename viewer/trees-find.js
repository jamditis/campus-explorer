// The trees that a tile's file holds: the viewer grows its own (viewer/growntrees.js) and only takes from the file where a tree stands, how high and how
// wide it is and what kind. The published site has them as a list (trees-math.js treeRows), which tools/web-export/trees_out.mjs makes with this module
// from the tree meshes of the committed tiles: instanced trees, and trees that are meshes of their own (used once in a tile, or a few joined in one mesh).
// All give the same: see trees-math.js treeRecord. A tile that still has its meshes (a local server without the site build) loses them here.
import * as THREE from 'three';
import { treesOf, whole } from './tree-grow-math.js';
import { STAND_IN, standIn, treeRecord, kindIn, rowTrees } from './trees-math.js';

const m0 = o => [].concat(o.material)[0], isLeaf = m => /^Leaf_|needle/i.test(m?.name ?? '') && kindIn(m.name) !== null;
/** What a trunk that nobody sees wears: the walker still meets it (world.js), and a ray finds bark there. */
export const SOLID = Object.assign(new THREE.MeshBasicMaterial({ name: 'Bark_tree', visible: false }), { userData: { cat: 'bark' } });

const v = new THREE.Vector3();
/** About `most` of a mesh's points in the world (all of them: Infinity). */
function points(o, most = Infinity) {
  const p = o.geometry.attributes.position, step = Math.max(1, Math.floor(p.count / most)), out = new Float32Array(Math.ceil(p.count / step) * 3);
  for (let i = 0, n = 0; i < p.count; i += step, n += 3) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); out[n] = v.x; out[n + 1] = v.y; out[n + 2] = v.z; }
  return out;
}
const boxOf = o => { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); return o.geometry.boundingBox; };

/**
 * Take the trees out of `root` (a tile's scene, or its far version's, before look.js decorates it) and return them as records. The plain ones' trunks
 * stay as solids that are not drawn. Shrubs and hedges stay as they are.
 */
export function takeTrees(root) {
  const out = root.userData.treeList ? rowTrees(root.userData.treeList) : [], sets = new Map(), leaves = [], solid = o => { o.material = SOLID; o.visible = false; o.userData.treeLod = true; }; root.updateWorldMatrix(true, true);
  root.traverse(o => {
    if (!o.isMesh) return;
    if (m0(o)?.name === SOLID.name) { solid(o); return; }
    if (!o.isInstancedMesh) { if (isLeaf(m0(o))) leaves.push(o); return; }
    const k = `${o.parent.uuid}:${o.count}`; if (!sets.has(k)) sets.set(k, []); sets.get(k).push(o); // a tree's crown and its wood share a parent and their places
  });
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), at = new THREE.Vector3(), rec = new Float32Array(STAND_IN);
  for (const list of sets.values()) {
    const crowns = list.filter(o => isLeaf(m0(o))); if (!crowns.length || crowns.length === list.length || list.some(o => /shrub/i.test(o.name))) continue;
    const cb = new THREE.Box3(), tb = new THREE.Box3(); for (const o of list) { tb.union(boxOf(o)); if (crowns.includes(o)) cb.union(boxOf(o)); }
    const cc = cb.getCenter(new THREE.Vector3()), cs = cb.getSize(new THREE.Vector3()), kind = kindIn(m0(crowns[0]).name), from = { name: list.map(o => o.name).join(' '), settled: false };
    for (let i = 0; i < list[0].count; i++) {
      list[0].getMatrixAt(i, m4); m4.premultiply(list[0].matrixWorld); m4.decompose(at, q, s);
      const c = v.copy(cc).applyMatrix4(m4).toArray(), base = at.set(cc.x, tb.min.y, cc.z).applyMatrix4(m4); // the foot: under the crown's middle, at the bottom of the whole tree
      rec.set([...c, cs.x * s.x / 2, cs.y * s.y / 2, cs.z * s.z / 2, base.x, base.y, base.z, (tb.max.y - tb.min.y) * s.y / 2, 0, 0, 0]);
      out.push(treeRecord(kind, standIn(rec), { from }));
    }
    for (const o of list) { o.removeFromParent(); o.dispose(); }
  }
  for (const o of leaves) {
    const kind = kindIn(m0(o).name), bark = o.parent !== root && o.parent.children.find(b => b.isMesh && !b.isInstancedMesh && b !== o && !isLeaf(m0(b)) && b.geometry.index); // the two are one mesh of two materials in the file
    const found = whole(treesOf(kind, points(o, 4000), bark && points(bark), bark && bark.geometry.index.array));
    for (const t of found) out.push(treeRecord(kind, { ...t, c: t.lo.map((a, k) => (a + t.hi[k]) / 2), s: t.lo.map((a, k) => (t.hi[k] - a) / 2 * 0.95), rad: Math.max(t.h, t.hi[0] - t.lo[0], t.hi[2] - t.lo[2]) / 2 }, { leafless: t.leafless, ...(t.guessed && { from: { name: 'no trunk', settled: false, guess: true } }) }));
    if (bark) solid(bark);
    o.removeFromParent();
  }
  return out.filter(t => !t.leafless || !out.some(o => o !== t && !o.leafless && Math.hypot(o.base[0] - t.base[0], o.base[2] - t.base[2]) < o.rad / 2)); // its leaves may be in another mesh
}
