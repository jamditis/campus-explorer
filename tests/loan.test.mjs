import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
const { createLoan, placesIn, rayMesh } = await import('../viewer/loan.js');

/** A file as the loader gives it: a box whose places share an array with its normals, and a plain one with a list of corners. */
function read() {
  const root = new THREE.Group(), box = new THREE.BoxGeometry(2, 2, 2), n = box.attributes.position.count, both = new Float32Array(n * 6); for (let i = 0; i < n; i++) for (const [k, a] of [box.attributes.position, box.attributes.normal].entries()) both.set(a.array.subarray(i * 3, i * 3 + 3), i * 6 + k * 3);
  const data = new THREE.InterleavedBuffer(both, 6), one = new THREE.BufferGeometry().setAttribute('position', new THREE.InterleavedBufferAttribute(data, 3, 0)).setAttribute('normal', new THREE.InterleavedBufferAttribute(data, 3, 3)).setIndex(box.index.clone());
  root.add(new THREE.Mesh(one), new THREE.Mesh(new THREE.BoxGeometry(4, 1, 4))); return root;
}
const holders = root => root.children.flatMap(o => Object.values(o.geometry.attributes).map(a => a.data ?? a)), upload = root => holders(root).forEach(h => h.onUploadCallback()), hits = root => { root.updateMatrixWorld(true); return new THREE.Raycaster(new THREE.Vector3(0.3, 9, 0.2), new THREE.Vector3(0, -1, 0)).intersectObjects(root.children.map(rayMesh)).map(h => +h.distance.toFixed(3)); };

test('the points leave the page when the chip has them; the places come back from the same file, and a ray meets what it met', () => {
  const root = read(), loan = createLoan(root, placesIn(root)), met = hits(root), all = loan.bytes, [list] = root.children.map(o => o.geometry.index.array); assert.ok(met.length && all > 0);
  loan.lend(); assert.equal(loan.bytes, all, 'nothing was drawn yet: the chip has none of it'); upload(root); assert.equal(loan.bytes, 0); assert.equal(root.children[0].geometry.index.array, list, 'the lists stay'); assert.ok(root.children.every(o => o.geometry.boundingSphere && o.geometry.boundingBox));
  const fresh = read(); loan.back(placesIn(fresh)); assert.deepEqual(hits(root), met); assert.ok(loan.bytes > 0 && loan.bytes < all, 'the normals stay on the chip'); loan.lend(); assert.equal(loan.bytes, 0, 'a second time at once');
  const other = createLoan(fresh, placesIn(fresh)); assert.ok(other.whole); loan.back(placesIn(read())); assert.ok(!loan.whole, 'a new chip could not have it from the page');
});

test('what the dressing made stays, another file is refused, and after a lost context nothing goes before the chip has it again', () => {
  const root = read(), places = placesIn(root), slopes = root.children[1].geometry.attributes.position = root.children[1].geometry.attributes.position.clone(), loan = createLoan(root, places); upload(root); loan.lend(); assert.ok(slopes.array); assert.equal(root.children[0].geometry.attributes.position.data.array, null);
  assert.throws(() => loan.back(places.slice(1))); loan.back(placesIn(read())); loan.lost(); const before = loan.bytes; loan.lend(); assert.equal(loan.bytes, before);
});
