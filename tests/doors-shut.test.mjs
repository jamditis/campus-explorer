import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import * as THREE from '../vendor/three.module.js';

register('./three-hook.mjs', import.meta.url);
const { createDoors } = await import('../viewer/doors.js');

test('a door of another place opens for a walker only while a room is behind it', () => {
  const on = {}, none = () => {}, camera = new THREE.PerspectiveCamera(); camera.position.set(0, 1, 1.5);
  const app = { on: (name, f) => { on[name] = f; }, emit: none, invalidate: none, camera, state: { mode: 'walk' }, player: { placed: true, position: new THREE.Vector3(0, 0, 1.5) }, world: { refit: o => o.updateMatrixWorld(true) }, look: { invalidateShadows: none } };
  const root = new THREE.Group(), leaf = new THREE.Mesh(new THREE.BoxGeometry(1, 2, 0.05)); leaf.name = 'DOOR_a'; leaf.position.y = 1;
  leaf.userData.door = { id: 'a', kind: 'swing', hinge: [-0.5, 0, 0], axis: [0, 0, 1], open: 90 }; root.add(leaf);
  const doors = createDoors(app), walk = () => { for (let i = 0; i < 100; i++) on.frame({ dt: 0.1 }); return doors.open('a'); };
  doors.add(root, { shut: true }); assert.equal(walk(), 0);
  doors.free('a', true); assert.equal(walk(), 1);
  doors.free('a', false); assert.equal(walk(), 0);
  doors.forget(root); doors.add(root); assert.equal(walk(), 1, 'the campus\'s own doors open');
});
