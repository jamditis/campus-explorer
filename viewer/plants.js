// Bed plants by distance (trees.js calls this for the instanced meshes that LOW_PLANT names): each update writes the
// plants in view to their whole meshes (near) or to one of two lighter versions of them (viewer/plant-math.js), which
// are made once per mesh, in a worker (aside.js). The opening view has thousands of plants in it, each of 100 to 360 triangles.
// Their shadows come from meshes of their own (`cast`), which hold the plants in the box of the shadow map.
import { PLANT_BANDS, PLANT_KEEP, plantBand, thinPlants } from './plant-math.js';

/** A plant's points as the GPU sees them, quantized ones too, and its triangles: what thinPlant needs. */
function shapeOf(geo) {
  const p = geo.attributes.position, position = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) { position[i * 3] = p.getX(i); position[i * 3 + 1] = p.getY(i); position[i * 3 + 2] = p.getZ(i); }
  return { position, index: geo.index?.array.slice() ?? Uint32Array.from({ length: p.count }, (_, i) => i) };
}
/** The lighter version of a plant's geometry with one piece in `keep`, from what thinPlant made of it; kept on the geometry. */
function lighter(THREE, geo, keep, thin) {
  const made = geo.userData.lighter ??= {};
  if (made[keep]) return made[keep];
  const out = new THREE.BufferGeometry();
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

/** @param THREE three.js, @param later runs a piece of work in idle time, @param thin (shapes, done) hands the lighter versions of some shapes to `done`, [one for each of PLANT_KEEP] for each shape, @param send (attribute, n) sends the first `n` places of an instanced attribute to the GPU */
export function createPlants(THREE, later = fn => fn(), thin = (shapes, done) => done(thinPlants(shapes)), send = a => { a.needsUpdate = true; }) {
  let groups = [], bands = PLANT_BANDS.medium;
  const lists = g => g.light ? [g.list, ...g.light] : [g.list], eye = new THREE.Vector3();

  /** Take over the meshes of one kind of plant: the same parent and the same instances. */
  function add(list) {
    const n = list[0].count, box = new THREE.Box3(), m = new THREE.Matrix4(), ball = new THREE.Sphere(), s = new THREE.Sphere(), b = new THREE.Box3();
    for (const o of list) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox); }
    box.getBoundingSphere(ball);
    // `ball` and `box` round them all; `laid`, `thrown`: which of them each version's meshes hold now, for the picture and for the shadows
    const g = { list, n, mats: list.map(o => o.instanceMatrix.array.slice(0, n * 16)), at: [], ball: new THREE.Sphere(), box: new THREE.Box3(), light: null, laid: [], thrown: [], shade: [] };
    for (let i = 0; i < n; i++) { list[0].getMatrixAt(i, m); s.copy(ball).applyMatrix4(m.premultiply(list[0].matrixWorld)); g.at.push(s.clone()); g.box.union(s.getBoundingBox(b)); }
    g.ball.setFromPoints(g.at.map(p => p.center)); g.ball.radius += Math.max(...g.at.map(p => p.radius));
    for (const o of list) { o.userData.treeLod = true; o.frustumCulled = o.castShadow = false; } // out of look.js's size culling: the picks are here
    groups.push(g);
    const here = fn => later(() => { if (groups.includes(g)) fn(); });
    here(() => {
      const light = made => { g.light = PLANT_KEEP.map((keep, b) => list.map((o, i) => twin(o, lighter(THREE, o.geometry, keep, made?.[i][b]), b))); };
      if (list.every(o => PLANT_KEEP.every(k => o.geometry.userData.lighter?.[k]))) light(); else thin(list.map(o => shapeOf(o.geometry)), made => here(() => light(made)));
    });
  }
  function twin(o, geo, b) {
    const t = new THREE.InstancedMesh(geo, o.material, o.instanceMatrix.count);
    t.name = `${o.name}_far${b + 1}`; t.count = 0; t.visible = false; t.frustumCulled = false;
    t.receiveShadow = o.receiveShadow; t.userData.treeLod = true;
    t.position.copy(o.position); t.quaternion.copy(o.quaternion); t.scale.copy(o.scale);
    o.parent.add(t); t.updateMatrixWorld(true);
    return t;
  }
  /** The mesh that throws the shadow of `o`: the same shape, with places of its own. */
  function shadeOf(o) {
    const t = new THREE.InstancedMesh(o.geometry, o.material, o.instanceMatrix.count); t.name = `${o.name}_shade`; t.frustumCulled = false; t.castShadow = t.receiveShadow = t.userData.treeLod = true;
    t.matrixAutoUpdate = false; t.matrix.copy(o.matrixWorld); t.matrixWorld.copy(o.matrixWorld); return t;
  }

  /** Whether nothing above a plant hides it: a level of its square that is drawn in place of the tile has the plants in it. */
  const shown = o => !o || (o.visible && shown(o.parent));
  const now = [[], [], []];
  /** Which plants of `g` stand in `view` (a frustum), by the version that draws at their distance. */
  function pick(g, view) {
    for (const ids of now) ids.length = 0;
    if (!view.intersectsSphere(g.ball)) return;
    for (let i = 0; i < g.n; i++) {
      const p = g.at[i], band = plantBand(p.center.distanceTo(eye), p.radius, bands);
      if (band >= 0 && view.intersectsSphere(p)) now[g.light ? band : 0].push(i);
    }
  }
  /** Write what pick() found to the meshes of each version. Where they hold it already nothing goes to the GPU. */
  function lay(g, all, holds) {
    all.forEach((list, b) => {
      const ids = now[b], was = holds[b], n = ids.length;
      if (was?.length !== n || ids.some((v, k) => v !== was[k])) {
        holds[b] = ids.slice(); if (n) list.forEach((o, j) => { ids.forEach((i, k) => o.instanceMatrix.array.set(g.mats[j].subarray(i * 16, i * 16 + 16), k * 16)); send(o.instanceMatrix, n); });
      }
      for (const o of list) { o.count = n; o.visible = n > 0; }
    });
  }
  /** Pick what draws for the eye at `at` (THREE.Vector3). Returns how far off the nearest bed is, metres. */
  function update(at, frustum) { let near = Infinity; eye.copy(at); for (const g of groups) { pick(g, frustum); lay(g, lists(g), g.laid); near = Math.min(near, g.box.distanceToPoint(at)); } return near; }
  /** The meshes that throw the shadows of the plants in `box`, the frustum of the shadow map, in the picture or not: put into the list `out`. */
  function cast(box, out) {
    for (const g of groups) {
      if (!box.intersectsSphere(g.ball) || !shown(g.list[0].parent)) continue;
      const all = lists(g).map((list, b) => g.shade[b] ??= list.map(shadeOf)); pick(g, box); lay(g, all, g.thrown);
      for (const list of all) for (const o of list) if (o.visible) out.push(o);
    }
  }
  const drop = g => { for (const list of g.shade) for (const o of list) o.dispose(); };
  return {
    add, update, cast,
    /** Forget the plants of a tile that was dropped from memory; `gone(object)` says which. */
    remove(gone) { groups = groups.filter(g => { if (!gone(g.list[0])) return true; drop(g); return false; }); },
    reset() { groups.forEach(drop); groups = []; },
    setQuality(name) { bands = PLANT_BANDS[name] ?? PLANT_BANDS.medium; },
    /** Plants drawn whole, in the first and in the second lighter version. */
    get stats() { return [0, 1, 2].map(b => groups.reduce((s, g) => s + (lists(g)[b]?.[0].count ?? 0), 0)); },
  };
}
