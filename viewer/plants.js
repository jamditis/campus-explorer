// Bed plants by distance (trees.js calls this for the instanced meshes that LOW_PLANT names): each update writes the
// plants in view to their whole meshes (near) or to one of two lighter versions of them (viewer/plant-math.js), which
// are made once per mesh in idle time. The opening view has thousands of plants in it, each of 100 to 360 triangles.
import { PLANT_BANDS, PLANT_KEEP, plantBand, thinPlant } from './plant-math.js';

const SHADOW = 3; // metres round a plant in which it still counts as in view: its shadow falls into the picture

/** The lighter version of a plant's geometry with one piece in `keep`, kept on the geometry. */
function lighter(THREE, geo, keep) {
  const made = geo.userData.lighter ??= {};
  if (made[keep]) return made[keep];
  const p = geo.attributes.position, position = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) position.set([p.getX(i), p.getY(i), p.getZ(i)], i * 3); // as the GPU sees them: quantized ones too
  const thin = thinPlant(position, geo.index?.array ?? Uint32Array.from({ length: p.count }, (_, i) => i), keep), out = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(geo.attributes)) {
    if (a.isInstancedBufferAttribute) continue;
    const array = name === 'position' ? thin.position : new Float32Array(thin.vertices.length * a.itemSize);
    if (name !== 'position') thin.vertices.forEach((v, i) => { for (let k = 0; k < a.itemSize; k++) array[i * a.itemSize + k] = a.getComponent(v, k); });
    out.setAttribute(name, new THREE.BufferAttribute(array, a.itemSize));
  }
  out.setIndex(new THREE.BufferAttribute(thin.index, 1));
  out.computeBoundingBox(); out.computeBoundingSphere();
  return made[keep] = out;
}

/** @param THREE three.js, @param later runs a piece of work in idle time */
export function createPlants(THREE, later = fn => fn()) {
  let groups = [], bands = PLANT_BANDS.medium;
  const lists = g => g.light ? [g.list, ...g.light] : [g.list];

  /** Take over the meshes of one kind of plant: the same parent and the same instances. */
  function add(list) {
    const n = list[0].count, box = new THREE.Box3(), m = new THREE.Matrix4(), ball = new THREE.Sphere(), s = new THREE.Sphere();
    for (const o of list) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox); }
    box.getBoundingSphere(ball);
    const g = { list, n, mats: list.map(o => o.instanceMatrix.array.slice(0, n * 16)), at: [], light: null };
    for (let i = 0; i < n; i++) { list[0].getMatrixAt(i, m); s.copy(ball).applyMatrix4(m.premultiply(list[0].matrixWorld)); g.at.push(s.clone()); }
    for (const o of list) { o.userData.treeLod = true; o.frustumCulled = false; } // out of look.js's size culling: the picks are here
    groups.push(g);
    later(() => { if (groups.includes(g)) g.light = PLANT_KEEP.map((keep, b) => list.map(o => twin(o, lighter(THREE, o.geometry, keep), b))); });
  }
  function twin(o, geo, b) {
    const t = new THREE.InstancedMesh(geo, o.material, o.instanceMatrix.count);
    t.name = `${o.name}_far${b + 1}`; t.count = 0; t.visible = false; t.frustumCulled = false;
    t.castShadow = o.castShadow; t.receiveShadow = o.receiveShadow; t.userData.treeLod = true;
    t.position.copy(o.position); t.quaternion.copy(o.quaternion); t.scale.copy(o.scale);
    o.parent.add(t); t.updateMatrixWorld(true);
    return t;
  }
  const show = (o, n, bare) => { o.count = n; o.instanceMatrix.needsUpdate = true; o.visible = n > 0 && !(bare && [].concat(o.material)[0]?.userData.falls); };

  const seen = new THREE.Sphere();
  /** Pick what draws for the eye at `eye` (THREE.Vector3). `bare`: the leaves that fall lie under the snow. */
  function update(eye, frustum, bare = false) {
    for (const g of groups) {
      const all = lists(g), count = all.map(() => 0);
      for (let i = 0; i < g.n; i++) {
        const p = g.at[i], d = p.center.distanceTo(eye), band = plantBand(d, p.radius, bands);
        seen.center.copy(p.center); seen.radius = p.radius + SHADOW;
        if (band < 0 || !frustum.intersectsSphere(seen)) continue;
        const b = g.light ? band : 0;
        all[b].forEach((o, j) => o.instanceMatrix.array.set(g.mats[j].subarray(i * 16, i * 16 + 16), count[b] * 16));
        count[b]++;
      }
      all.forEach((list, b) => { for (const o of list) show(o, count[b], bare); });
    }
  }
  /** Every plant whole, whatever the camera sees (for a picture from another camera). The next update undoes it. */
  function showAll() {
    for (const g of groups) {
      g.list.forEach((o, j) => { o.instanceMatrix.array.set(g.mats[j]); show(o, g.n, false); });
      for (const list of g.light ?? []) for (const o of list) show(o, 0, false);
    }
  }
  return {
    add, update, showAll,
    /** Forget the plants of a tile that was dropped from memory; `gone(object)` says which. */
    remove(gone) { groups = groups.filter(g => !gone(g.list[0])); },
    reset() { groups = []; },
    setQuality(name) { bands = PLANT_BANDS[name] ?? PLANT_BANDS.medium; },
    /** Plants drawn whole, in the first and in the second lighter version. */
    get stats() { return [0, 1, 2].map(b => groups.reduce((s, g) => s + (lists(g)[b]?.[0].count ?? 0), 0)); },
  };
}
