// The landing of a camera move (viewer/camera.js) in a town whose squares can be out (town-squares.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.matchMedia = () => ({ matches: true }); // reduced motion: the move is there at once, and only the landing is left
const THREE = await import('three'), { createCamera } = await import('../viewer/camera.js');
const pose = () => ({ position: new THREE.Vector3(50, 60, 50), target: new THREE.Vector3(0, 0, 0) });
function page(world) {
  const camera = new THREE.PerspectiveCamera(), controls = { target: new THREE.Vector3(), update() {} };
  const app = { camera, controls, canvas: null, state: { mode: 'orbit' }, on() {}, invalidate() {}, world: { warm: async () => {}, prioritize() {}, groundAt: () => 10, isLoaded: () => true, ...world } };
  return { controls, cam: createCamera(app) };
}

test('a move to a square that does not come back ends where it is, and one whose square comes lands on its ground', async () => {
  const gone = page({ bringRound: async () => false, isLoaded: () => false }); assert.equal(await gone.cam.flyTo(pose(), { land: true }), true); assert.equal(gone.controls.target.y, 0);
  const there = page({ bringRound: async () => true }); assert.equal(await there.cam.flyTo(pose(), { land: true }), true); assert.equal(there.controls.target.y, 10);
  const left = page({ bringRound: async () => null }); assert.equal(await left.cam.flyTo(pose(), { land: true }), false, 'the visitor left the town');
});
