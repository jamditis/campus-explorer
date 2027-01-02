// Which version of each bed plant draws (viewer/plants.js), with the vendored three.js.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.js';
import { createPlants } from '../viewer/plants.js';
import { PLANT_BANDS, PLANT_SEEN, thinPlants } from '../viewer/plant-math.js';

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

test('plants out of the picture are left out, and still throw their shadow: the box of the shadow map picks its own', () => {
  const o = plant([0, 10, 30, 60]), plants = createPlants(THREE), seen = { intersectsSphere: s => s.center.x - s.radius < 8 }, box = { intersectsSphere: s => s.center.x + s.radius > 8 }, out = [];
  plants.add([o]); plants.update(new THREE.Vector3(), seen); assert.deepEqual(drawn(o), [1, 0, 0]);
  plants.cast(box, out); assert.deepEqual(out.map(c => [c.count, c.castShadow, c.parent]), [[2, true, null], [1, true, null]], 'two whole ones, a lighter one, and no place in the scene');
  assert.deepEqual([12, 28].map(i => out[0].instanceMatrix.array[i]), [10, 30]); assert.deepEqual(drawn(o), [1, 0, 0]); assert.ok(o.parent.children.every(c => !c.castShadow), 'what the picture shows throws none');
  out.length = 0; plants.cast({ intersectsSphere: () => false }, out); assert.deepEqual(out, []);
  o.parent.visible = false; plants.cast(box, out); assert.deepEqual(out, [], 'a level of the square stands in place of the tile'); o.parent.visible = true;
});

test('nothing goes to the GPU while the same plants draw', () => {
  const o = plant(xs), sent = [], plants = createPlants(THREE, fn => fn(), undefined, (a, n) => sent.push([a, n])), left = { intersectsSphere: s => s.center.x - s.radius < 80 };
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere); assert.deepEqual(sent.map(([, n]) => n), [1, 2, 1]); sent.length = 0;
  plants.update(new THREE.Vector3(1, 0, 0), everywhere); assert.equal(sent.length, 0);
  plants.update(new THREE.Vector3(), left); assert.deepEqual(sent.map(([, n]) => n), [1], 'one version changed'); assert.deepEqual(drawn(o), [1, 1, 0]);
});

test('until the lighter versions are made every plant in view draws whole', () => {
  const o = plant(xs), work = [], plants = createPlants(THREE, fn => work.push(fn));
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(drawn(o), [4]);
  for (const fn of work) fn(); plants.update(new THREE.Vector3(), everywhere);
  assert.deepEqual(drawn(o), [1, 2, 1]);
});

test('the lighter versions are asked for once for each shape, and a dropped tile takes none', () => {
  const o = plant(xs), asked = [], plants = createPlants(THREE, fn => fn(), (shapes, done) => asked.push({ shapes, done })); plants.add([o]);
  assert.equal(asked.length, 1); const { position, index } = asked[0].shapes[0]; assert.equal(position.length, 540); assert.equal(index.length, 180); assert.notEqual(index, o.geometry.index.array, 'a copy: the worker gets only these');
  plants.update(new THREE.Vector3(), everywhere); assert.deepEqual(drawn(o), [4]);
  asked[0].done(thinPlants(asked[0].shapes)); plants.update(new THREE.Vector3(), everywhere); assert.deepEqual(drawn(o), [1, 2, 1]);
  const same = new THREE.InstancedMesh(o.geometry, o.material, 1); new THREE.Group().add(same); plants.add([same]); assert.equal(asked.length, 1, 'kept on the shape'); assert.equal(same.parent.children.length, 3);
  const gone = plant([1]); plants.add([gone]); plants.remove(x => x === gone); asked[1].done(thinPlants(asked[1].shapes)); assert.equal(gone.parent.children.length, 1);
});

test('a dropped tile is forgotten', () => {
  const o = plant(xs), plants = createPlants(THREE);
  plants.add([o]); plants.update(new THREE.Vector3(), everywhere);
  plants.remove(gone => gone === o);
  assert.deepEqual(plants.stats, [0, 0, 0]);
});
