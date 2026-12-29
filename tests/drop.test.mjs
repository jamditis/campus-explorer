import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
const { dropOn, isDrop } = await import('../viewer/drop.js');

let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
/** `n` triangles in a box of 160 m, as a level has them: whole steps of 5 mm; `turned`: the mesh stands askew. */
function soup(n, { indexed = true, turned = false } = {}) {
  const P = new Int16Array(n * 9), g = new THREE.BufferGeometry(); for (let i = 0; i < n; i++) { const c = [rnd(), rnd() * 0.2, rnd()].map(v => (v - 0.5) * 30000); for (let k = 0; k < 9; k++) P[i * 9 + k] = c[k % 3] + (rnd() - 0.5) * 4000; }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); if (indexed) g.setIndex(Array.from({ length: n * 3 }, (_, i) => i));
  const o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); o.scale.setScalar(0.005); o.position.set(100, 130, -40); if (turned) o.rotation.x = 0.3; return o;
}
const down = (x, z, top = 300, far = 1000) => { const c = new THREE.Raycaster(new THREE.Vector3(x, top, z), new THREE.Vector3(0, -1, 0)); c.far = far; return c; };

test('straight down it meets what three.js meets: the same place, the same slope', () => {
  const root = new THREE.Group(); root.add(soup(400), soup(300, { indexed: false }), soup(50, { turned: true })); root.updateMatrixWorld(true); let hits = 0;
  for (let i = 0; i < 400; i++) {
    const c = down(20 + rnd() * 160, -120 + rnd() * 160, i % 2 ? 300 : 130), [real] = c.intersectObject(root, true), hit = dropOn(root, c); assert.equal(!!hit, !!real);
    if (!hit) continue; hits++; assert.ok(Math.abs(hit.distance - real.distance) < 1e-3 && hit.point.distanceTo(real.point) < 1e-3); assert.equal(hit.object, real.object);
    assert.ok(Math.abs(Math.abs(hit.face.normal.dot(real.face.normal)) - 1) < 1e-6);
  }
  assert.ok(hits > 200, `${hits}`);
});
test('nothing lies past the reach of the ray, and shapes that only the chip still has are passed over', () => {
  const o = soup(400); o.updateMatrixWorld(true); const spot = Array.from({ length: 200 }, () => [20 + rnd() * 160, -120 + rnd() * 160]).find(([x, z]) => dropOn(o, down(x, z)));
  const { distance } = dropOn(o, down(...spot)); assert.equal(dropOn(o, down(...spot, 300, distance - 0.01)), undefined); o.geometry.attributes.position.array = null; assert.equal(dropOn(o, down(...spot)), undefined);
});
test('only a ray straight down is one', () => { assert.ok(isDrop(down(0, 0).ray)); assert.ok(!isDrop({ direction: { x: 0.01, y: -1, z: 0 } })); assert.ok(!isDrop({ direction: { x: 0, y: 1, z: 0 } })); });
