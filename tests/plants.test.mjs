// Which version of each bed plant draws (viewer/plants.js), with the vendored three.js.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.js';
import { createPlants } from '../viewer/plants.js';
import { PLANT_BANDS, PLANT_SEEN } from '../viewer/plant-math.js';

const everywhere = { intersectsSphere: () => true };
/** A kind of plant 1 m high and wide, 60 cards of a triangle and more, one plant at each x. */
function plant(xs, material = new THREE.MeshBasicMaterial()) {
  const geo = new THREE.BufferGeometry(), v = [], uv = [];
  for (let i = 0; i < 60; i++) { const a = i * 2.4, y = i / 60, x = Math.cos(a) / 2, z = Math.sin(a) / 2; v.push(x, y, z, x + 0.1, y, z, x, y + 0.1, z); uv.push(0, 0, 1, 0, 0, 1); }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(Array.from({ length: v.length / 3 }, (_, i) => i));
  const o = new THREE.InstancedMesh(geo, material, xs.length), m = new THREE.Matrix4();
  xs.forEach((x, i) => o.setMatrixAt(i, m.makeTranslation(x, 0, 0)));
  o.name = 'SW_clump_green'; new THREE.Group().add(o); o.updateMatrixWorld(true);
  return o;
}
const drawn = o => o.parent.children.map(c => (c.visible ? c.count : 0));
const xs = [5, 60, 90, 300, 300 + PLANT_SEEN * 2];

test('each plant draws once, as whole as its distance asks', () => {
  const o = plant(xs), plants = createPlants(THREE);
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(PLANT_BANDS.medium, [40, 110]);
  assert.deepEqual(drawn(o), [1, 2, 1]); // 5 m; 60 and 90 m; 300 m; the last one is out of sight
  assert.deepEqual(plants.stats, [1, 2, 1]);
  const [whole, one, two] = o.parent.children.map(c => c.geometry.index.count);
  assert.ok(whole === 2 * one && whole === 6 * two, `${whole} ${one} ${two}`);
  assert.equal(o.parent.children[2].instanceMatrix.array[12], 300);
  assert.equal(o.parent.children[1].geometry.attributes.uv.count, one);
});

test('plants out of the picture are left out, but not those whose shadow falls into it', () => {
  const o = plant([0, 10, 30]), plants = createPlants(THREE);
  plants.add([o]); plants.update(new THREE.Vector3(), { intersectsSphere: s => s.center.x - s.radius < 8 });
  assert.deepEqual(drawn(o), [2, 0, 0]);
});

test('until the lighter versions are made every plant in view draws whole', () => {
  const o = plant(xs), work = [], plants = createPlants(THREE, fn => work.push(fn));
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(drawn(o), [4]);
  work.forEach(fn => fn()); plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(drawn(o), [1, 2, 1]);
});

test('another camera gets every plant whole, and the next pick undoes it', () => {
  const o = plant(xs), plants = createPlants(THREE);
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere); plants.showAll();
  assert.deepEqual(drawn(o), [5, 0, 0]);
  assert.deepEqual(Array.from({ length: 5 }, (_, i) => o.instanceMatrix.array[i * 16 + 12]), xs);
  plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(drawn(o), [1, 2, 1]);
});

test('leaves that lie under the snow are not drawn, and a dropped tile is forgotten', () => {
  const material = new THREE.MeshBasicMaterial(); material.userData.falls = true;
  const o = plant(xs, material), plants = createPlants(THREE);
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere, true);
  assert.deepEqual(drawn(o), [0, 0, 0]);
  plants.remove(gone => gone === o);
  assert.deepEqual(plants.stats, [0, 0, 0]);
});
