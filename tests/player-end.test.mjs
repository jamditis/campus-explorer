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
  const back = app.camera.position.distanceTo(player.position); app.world.wall = { distance: 1.3, normal: new THREE.Vector3(0, 0, -1) }; // a tile came in with a wall
  for (let i = 0; i < 20; i++) player.step(1 / 60, REST); assert.ok(app.camera.position.distanceTo(player.position) < back - 1);
});

test('a walker sent to a building far off, whose tiles are not in yet, stands outside it and not on its roof (#584)', async () => {
  const { openGroundNear } = await import('../viewer/rooms-math.js'), { app, player } = await start('walk'), asked = []; let here = false; // the hall: 40 m wide round (900, 0), its roof 20 m over the ground
  const under = x => Math.abs(x - 900) < 20, tops = x => (!here ? [] : under(x) ? [20, 0] : [0]);
  Object.assign(app.world, { isLoaded: x => x < 500 || here, prioritize: (x, z) => { asked.push([x, z]); setTimeout(() => { here = true; }, 50); }, groundAt: (x, z, from) => tops(x).find(y => from === null || y <= from) ?? null });
  const outside = () => openGroundNear(900, 0, tops);
  assert.equal(await player.teleport(900, 0, null, { outside }), true); assert.deepEqual(asked, [[900, 0]]); assert.ok(!under(player.position.x) && Math.abs(player.position.x - 900) < 30, `${player.position.x}`); assert.ok(player.position.y < 1);
  assert.equal(await player.teleport(100, 0, null, { outside: () => null }), true); assert.equal(player.position.x, 100); // nothing to go round
});

test('a move that waits for the walking paths holds the walker still, and a newer move ends it', async () => {
  const { player } = await start('walk'); let come; const first = player.teleport(50, 0, null, { outside: () => new Promise(r => { come = r; }) }); await new Promise(r => setTimeout(r, 5));
  for (let i = 0; i < 30; i++) player.step(1 / 60, { ...REST, moveZ: 1 }); assert.deepEqual([player.position.x, player.position.z], [0, 0]);
  assert.equal(await player.teleport(5, 5), true); come({ x: 60, z: 0 }); assert.equal(await first, null); assert.deepEqual([player.position.x, player.position.z], [5, 5]);
});

test('back to the start: only the start itself has a known height, home and the middle take the ground that is there', async () => {
  const { app, player } = await start('walk'); app.home = { x: 40, z: 40 }; app.world.groundAt = (x, z, from) => (from === null || from >= 100 ? 100 : null); // ground at 100 m
  assert.equal(await player.respawn(), true); assert.deepEqual([player.position.x, Math.round(player.position.y), player.position.z], [40, 100, 40]);
  app.spawn = () => ({ x: 7, y: 100.3, z: 7, face: { x: 0, z: 0 } }); app.world.groundAt = (x, z, from) => (from === null ? 109 : 100); // a roof over the platform
  assert.equal(await player.respawn(), true); assert.equal(Math.round(player.position.y), 100);
});

test('a walk to another place in the meantime ends the first one, also between the building and the ground outside it', async () => {
  const { app, player } = await start('walk'); let warmed = 0, second = null; app.world.warm = async () => { if (++warmed === 2) second = player.teleport(5, 5); };
  assert.equal(await player.teleport(900, 0, null, { outside: () => ({ x: 930, z: 0 }) }), null); assert.equal(await second, true); assert.deepEqual([player.position.x, player.position.z], [5, 5]);
});

test('a curb with a sloped face is one step up, and a bank of two steps still stops the walker', async () => {
  for (const [high, over] of [[0.15, true], [0.35, true], [0.49, true], [0.8, false]]) {
    const { app, player } = await start('walk'), face = 0.08, n = new THREE.Vector3(0, face, high).normalize(); // it rises toward -z over 8 cm
    const at = z => (z > -2 ? 0 : z < -2 - face ? high : (-2 - z) / face * high);
    app.world.raycast = (o, d, far) => { const y = at(o.z); return y > o.y || o.y - y > far ? null : { point: new THREE.Vector3(o.x, y, o.z), normal: o.z <= -2 && o.z >= -2 - face ? n : new THREE.Vector3(0, 1, 0), distance: o.y - y }; };
    app.world.pushOut = (a, b, r, out) => { if (high <= 0.5 || a.z - r > -2 - face || a.z < -2 - face) return false; out.z = -2 - face + r - a.z; return true; };
    for (let i = 0; i < 90; i++) player.step(1 / 60, { ...REST, moveZ: 1 });
    assert.equal(player.position.z < -3, over, `${high} m: ${player.position.z}`); assert.ok(!over || Math.abs(player.position.y - high) < 1e-6);
  }
});

test('a move that waits long for its place says so until it ends, in both places; a short one and one that is told elsewhere say nothing', async t => {
  for (const away of [null, 'bloomfield']) {
    const { app, player } = await start('walk'), said = []; let come; app.away = away; app.toast = (text, how) => said.push([text, how]); app.world.bringRound = async () => true; t.mock.timers.reset(); t.mock.timers.enable({ apis: ['setTimeout'] });
    const go = (ms, how, answer = { x: 60, z: 0 }) => { const p = player.teleport(50, 0, null, { outside: () => new Promise(r => { come = () => r(answer); }), ...how }); return (async () => { for (let i = 0; i < 20; i++) await null; await new Promise(r => setImmediate(r)); t.mock.timers.tick(ms); come(); return p; })(); };
    assert.equal(await go(900), true); assert.deepEqual(said, [], 'short'); assert.equal(await go(5000, { quiet: true }), true); assert.deepEqual(said, [], 'told elsewhere');
    app.covered = true; await go(5000); assert.deepEqual(said, [], 'behind the loading cover'); app.covered = false;
    assert.equal(await go(5000), true); assert.deepEqual(said, [['Going there', { hold: true }], ['', { ends: 'Going there' }]], String(away));
  }
});

test('a move that is called off or replaced says nothing any more, and its words go at once', async t => {
  const { app, player } = await start('walk'), said = [], waits = []; app.away = 'bloomfield'; app.toast = (text, how) => said.push(how?.ends ? `no ${how.ends}` : text); app.world.bringRound = () => new Promise(r => waits.push(r));
  t.mock.timers.reset(); t.mock.timers.enable({ apis: ['setTimeout'] });
  const a = player.teleport(50, 0); t.mock.timers.tick(1500); assert.deepEqual(said, ['Going there']); player.stop(); assert.deepEqual(said.splice(0), ['Going there', 'no Going there']); waits.pop()(false); assert.equal(await a, null); assert.deepEqual(said, [], 'nor that the place did not load');
  const b = player.teleport(50, 0); t.mock.timers.tick(900); const c = player.teleport(60, 0); t.mock.timers.tick(900); assert.deepEqual(said, [], 'the second one has its own second'); t.mock.timers.tick(200); assert.deepEqual(said, ['Going there']);
  waits[0](false); assert.equal(await b, null); assert.deepEqual(said, ['Going there'], 'the words of the second one stay'); waits[1](false); assert.equal(await c, null); assert.equal(said.length, 3); assert.match(said.find(x => /load|device/.test(x)), /did not load|not on this device/); assert.ok(said.includes('no Going there'));
});
