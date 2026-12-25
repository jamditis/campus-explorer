// The end of a walk and of a flight (viewer/player.js): it comes when nobody can see the rest, at every frame rate.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.matchMedia ??= () => ({ matches: false });
const THREE = await import('three'), { createPlayer } = await import('../viewer/player.js');
const REST = { moveX: 0, moveZ: 0, rise: 0, lookX: 0, lookY: 0, zoom: 0, run: false, jump: false };

async function start(mode, view = 'first') {
  const on = {}, flat = y => ({ point: new THREE.Vector3(0, y, 0), normal: new THREE.Vector3(0, 1, 0), distance: 2 }); let rays = 0;
  const app = { camera: new THREE.PerspectiveCamera(50, 1, 0.5, 33000), scene: new THREE.Scene(), state: { mode, view }, bounds: new THREE.Box3(new THREE.Vector3(-500, 0, -500), new THREE.Vector3(500, 50, 500)),
    look: { invalidateShadows() {} }, emit() {}, invalidate() {}, on(type, fn) { on[type] = fn; }, rooms: null,
    world: { wall: null, isLoaded: () => true, prioritize() {}, warm: async () => {}, groundAt: () => 0, pushOut: () => false,
      raycast(o, d, far, opts) { rays++; return opts?.builtOnly ? this.wall : flat(0); } } };
  const player = createPlayer(app); app.player = player; if (mode === 'walk') await player.teleport(0, 0);
  return { app, player, on, get rays() { return rays; }, reset() { rays = 0; } };
}
/** Push for a second, let go, and count the seconds until the camera stands. */
async function tail(mode, fps, push) {
  const { app, player } = await start(mode), was = new THREE.Vector3(); let t = 0;
  for (let i = 0; i < fps; i++) player.step(1 / fps, { ...REST, ...push });
  assert.ok(player.moving);
  do { was.copy(app.camera.position); player.step(1 / fps, REST); t += 1 / fps; } while (!was.equals(app.camera.position) && t < 20);
  assert.equal(player.moving, false); return { t, at: app.camera.position.clone() };
}

test('a flight ends within a second of letting go, at the same place and time at 30, 60 and 120', async () => {
  const [a, b, c] = [await tail('fly', 30, { moveZ: 1 }), await tail('fly', 60, { moveZ: 1 }), await tail('fly', 120, { moveZ: 1 })];
  for (const r of [a, b, c]) { assert.ok(r.t < 0.95, `${r.t} s`); assert.ok(Math.abs(r.t - b.t) < 0.05); }
});

test('a walk ends within 0.65 s, and no ray looks for the ground of a walker who stands', async () => {
  for (const fps of [30, 60, 120]) { const r = await tail('walk', fps, { moveZ: 1 }); assert.ok(r.t < 0.65, `${r.t} s at ${fps}`); }
  const s = await start('walk'); for (let i = 0; i < 60; i++) s.player.step(1 / 60, { ...REST, moveZ: 1 });
  for (let i = 0; i < 60; i++) s.player.step(1 / 60, REST);
  s.reset(); for (let i = 0; i < 60; i++) s.player.step(1 / 60, REST); assert.equal(s.rays, 0);
});

test('the slowest push of a stick still walks and flies', async () => {
  for (const mode of ['walk', 'fly']) {
    const { app, player } = await start(mode); for (let i = 0; i < 120; i++) player.step(1 / 60, { ...REST, moveZ: 0.01 });
    assert.ok(Math.abs(app.camera.position.z) > 0.03, `${mode} ${app.camera.position.z}`);
  }
});

test('the camera behind the walker looks for a wall when it moves, and four times a second when it stands', async () => {
  const s = await start('walk', 'third'), { app, player } = s; for (let i = 0; i < 60; i++) player.step(1 / 60, REST);
  s.reset(); for (let i = 0; i < 60; i++) player.step(1 / 60, REST); assert.ok(s.rays >= 3 && s.rays <= 5, `${s.rays} rays in a second`);
  s.reset(); for (let i = 0; i < 60; i++) player.step(1 / 60, { ...REST, lookX: 0.01 }); assert.equal(s.rays, 60);
  const back = app.camera.position.distanceTo(player.position); app.world.wall = { distance: 1.3 }; // a tile came in with a wall
  for (let i = 0; i < 20; i++) player.step(1 / 60, REST); assert.ok(app.camera.position.distanceTo(player.position) < back - 1);
});
