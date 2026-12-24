// The rhythm of viewer/scenery.js: what a moving camera asks of the ground, the trees and the shadows. No browser; the world and the look are stand-ins that count.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.fetch = async () => new Response('', { status: 404 }); globalThis.window ??= globalThis; console.warn = () => {};
let clock = 1000; performance.now = () => clock;
const THREE = await import('three'), { createScenery } = await import('../viewer/scenery.js'), { MOST } = await import('../viewer/tuft-math.js');

function page() {
  const on = new Map(), n = { rays: 0, shadows: 0, ground: [], swaps: 0, redraws: 0 }, camera = new THREE.PerspectiveCamera(60, 1.6, 0.1, 5000), scene = new THREE.Scene(), LAWN = { userData: { tp: 'grass' } };
  const world = { profile: 'full', swap: false, ground: () => 100, raycast(o) { n.rays++; const y = world.ground(o.x, o.z); return y === null || y > o.y ? null : { point: new THREE.Vector3(o.x, y, o.z), normal: new THREE.Vector3(0, 1, 0), distance: o.y - y, object: { material: LAWN } }; }, unbuiltOver: () => false, warm: async () => {}, updateLods() { const s = world.swap; world.swap = false; return s; } };
  const look = { quality: 'medium', lawnGround: m => m, invalidateShadows() { n.shadows++; }, mapChanged(swap) { assert.equal(swap, true); n.swaps++; }, setShadowGround(y) { n.ground.push(y); }, setWoods() {} };
  const app = { scene, camera, world, look, renderer: { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } }, state: { mode: 'walk', ready: true }, bounds: new THREE.Box3(new THREE.Vector3(-500, 80, -500), new THREE.Vector3(500, 180, 500)), season: null, time: { date: new Date() }, hold: { run() {} },
    on(k, f) { on.set(k, [...on.get(k) ?? [], f]); }, emit(k, e) { for (const f of on.get(k) ?? []) f(e); }, invalidate() { n.redraws++; } };
  const scenery = createScenery(app); app.emit('scene:start', { manifest: {}, base: 'x/' });
  /** `seconds` of the page's loop, the camera placed by `at(t)`. */
  const run = (seconds, at) => { for (let i = 0; i < seconds * 60; i++) { clock += 1000 / 60; app.emit('frame', { dt: 1 / 60, time: clock }); if (at) { at(i / 60); app.emit('camera'); } } };
  camera.position.set(0, 101.6, 0); run(1); Object.assign(n, { rays: 0, shadows: 0, ground: [], swaps: 0, redraws: 0 });
  return { app, n, run, scenery, camera, world, grass: () => scene.getObjectByName('grass_tufts') };
}

test('a camera that walks and turns asks for no shadow map; a cut does', () => {
  const p = page(); p.run(3, t => p.camera.position.set(t * 1.4, 101.6, 0)); p.run(3, t => p.camera.rotation.set(0, t, 0)); assert.equal(p.n.shadows, 0);
  p.world.swap = true; p.run(1, t => p.camera.rotation.set(0, t, 0)); assert.equal(p.n.swaps, 1); assert.equal(p.n.shadows, 0, 'look.js knows whether the swap stands in the box');
  p.scenery.refresh(clock); assert.equal(p.n.shadows, 1);
});

test('a still camera asks for nothing', () => { const p = page(); p.run(1, () => p.camera.position.set(20, 101.6, 0)); p.run(2); const was = { ...p.n }; p.run(5); assert.equal(p.n.rays, was.rays); assert.equal(p.n.redraws, was.redraws); });

test('the grass stands where it stood while one walks, and a step on costs a few hundred rays', () => {
  const p = page(); assert.ok(p.grass().count > 0.9 * MOST); assert.equal(p.grass().visible, true); p.n.rays = 0;
  p.run(5, t => p.camera.position.set(t * 2, 101.6, 0)); assert.ok(p.n.rays > 1000 && p.n.rays < 9000, `${p.n.rays} rays for 10 m`); // 19,200 when each 5 m asked for all of them
  p.camera.position.y = 130; p.run(1, t => p.camera.position.set(10 + t, 130, 0)); assert.equal(p.grass().visible, false, 'too high for tufts');
});

test('in flight the shadows stand on the ground under the eye, evened out over roofs; on foot and in orbit there is no such height', () => {
  const p = page(); p.app.state.mode = 'fly'; p.app.emit('mode', { mode: 'fly' }); assert.equal(p.n.ground.at(-1), 100);
  p.world.ground = x => (x > 20 && x < 40 ? 125 : 100); p.run(3, t => p.camera.position.set(t * 20, 160, 0)); assert.ok(Math.max(...p.n.ground) > 101 && Math.max(...p.n.ground) < 113, `${Math.max(...p.n.ground)}`); assert.ok(p.n.ground.at(-1) < 102);
  p.world.ground = () => 60; p.run(0.1, () => p.camera.position.set(1500, 160, 0)); p.run(0.5); assert.equal(p.n.ground.at(-1), 60, 'a jump: no way to even out');
  p.world.ground = () => null; p.app.emit('mode', { mode: 'fly' }); assert.equal(p.n.ground.at(-1), 100, 'nothing known: 20 m over the lowest'); p.app.state.mode = 'walk'; p.app.emit('mode', { mode: 'walk' }); assert.equal(p.n.ground.at(-1), null);
});
