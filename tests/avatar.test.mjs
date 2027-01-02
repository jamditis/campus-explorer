// The walking character (viewer/avatar.js) with its real files: feet that stand still on the ground, on steps too, and rest when the walker does.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { register } from 'node:module';
import { FOOTING } from '../viewer/footing-glsl.js';
import { createReach, gait, solidity, walkerFile, walkerOf, BEYOND, LATER, MOST, createDrift, createRoom } from '../viewer/avatar-math.js';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis; globalThis.document ??= { hidden: false }; let calm = false; globalThis.matchMedia = () => ({ get matches() { return calm; } });
const THREE = await import('three'), { createAvatar } = await import('../viewer/avatar.js');
const file = name => new URL(`../${name.replace(/^\.\//, '')}`, import.meta.url);
globalThis.fetch = async name => ({ ok: true, arrayBuffer: async () => { const b = readFileSync(file(name)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); } });

/** `ground(x, z)`: its height there. */
async function stand(ground = () => 0, who = 'hawk', push = () => false) {
  const group = new THREE.Group(), seen = { draws: 0, rays: 0 }; let footing = null;
  const app = { player: {}, invalidate() { seen.draws++; }, look: { arrive: async () => {}, invalidateShadows() {}, setWalker(g, write) { footing = write; } }, world: { pushOut: push, raycast(o) { seen.rays++; const y = ground(o.x, o.z); return { point: new THREE.Vector3(o.x, y, o.z), normal: new THREE.Vector3(0, 1, 0), distance: o.y - y }; } } };
  const avatar = createAvatar(app, group); await avatar.wear(who);
  const at = new THREE.Vector3(0, ground(0, 0), 0), bone = n => group.getObjectByName(n).getWorldPosition(new THREE.Vector3());
  avatar.step(0, { at, yaw: 0, grounded: true });
  return { app, avatar, at, bone, group, seen, footing, go(dt, vx, vz) { at.x += vx * dt; at.z += vz * dt; at.y = ground(at.x, at.z); return avatar.step(dt, { at, yaw: 0, grounded: true }); } };
}

test('a cycle of the mixed clips covers the ground it goes over, at every speed', () => {
  const strides = { walk: 1.5, jog: 5.4, sprint: 5.8 }; let was = 0;
  for (let v = 0.05; v < 8; v += 0.05) {
    const { mix, rate } = gait(v, strides), sum = Object.values(mix).reduce((a, b) => a + b);
    assert.ok(Math.abs(sum - 1) < 1e-9 && Object.values(mix).every(w => w >= -1e-12)); assert.ok(rate < 1.6, `${rate} cycles a second at ${v}`); assert.ok(rate > was - 0.05, `slower steps at ${v}`); was = rate;
  }
  assert.equal(gait(0, strides).mix.idle, 1); assert.equal(gait(0, strides).rate, 0);
});

test('each character is one draw under 15,000 triangles and 200 KB, and an unknown choice is the first', async () => {
  for (const id of ['hawk', 'hawkette', 'screech']) {
    assert.ok(statSync(file(`models/walkers/${id}.glb`)).size < 200e3); const { group } = await stand(undefined, id), meshes = []; group.traverse(o => { if (o.isMesh) meshes.push(o); });
    assert.equal(meshes.length, 1); const g = meshes[0].geometry, whole = g.drawRange.count; assert.ok(whole / 3 < 15000);
    meshes[0].onBeforeShadow(); assert.ok(g.drawRange.start === whole && g.drawRange.count < whole * 0.45 && whole + g.drawRange.count === g.index.count); meshes[0].onAfterShadow(); assert.deepEqual(g.drawRange, { start: 0, count: whole }); // the shadow map takes fewer triangles assert.equal(walkerOf(id), id);
  }
  assert.equal(walkerOf('nobody'), 'hawk'); assert.equal(walkerOf(null), 'hawk');
});

test('the foot that carries stands still on the ground, at a stroll, a walk and a run', async () => {
  for (const [speed, most] of [[1.2, 0.25], [2.8, 0.3], [7, 0.35]]) {
    const w = await stand(); for (let i = 0; i < 120; i++) w.go(1 / 60, 0, -speed);
    const seen = Array.from({ length: 120 }, () => { w.go(1 / 60, 0, -speed); return ['toeL', 'toeR'].map(w.bone); }), low = Math.min(...seen.flat().map(p => p.y)); assert.ok(Math.abs(low - 0.03) < 0.025, `the ball of the foot at ${low}`);
    const slips = []; for (let i = 1; i < 120; i++) for (const k of [0, 1]) { const a = seen[i - 1][k], b = seen[i][k]; if (Math.max(a.y, b.y) < low + 0.015) slips.push(Math.abs(b.z - a.z) * 60 / speed); }
    slips.sort((a, b) => a - b); const mid = slips[slips.length >> 1]; assert.ok(slips.length > 8 && mid < most, `${mid} of ${speed} m/s, ${slips.length} looks`);
  }
});

test('on a stair each foot stands on its own step, and the hips come down to the lower one', async () => {
  const step = (x, z) => (z < -0.1 ? 0.17 : 0), flat = await stand(), hips = flat.bone('hips').y;
  const over = (x, z) => (x > 0 ? -0.17 : 0), w = await stand(over); w.at.y = 0; w.avatar.step(0, { at: w.at, yaw: 0, grounded: true });
  const [l, r] = ['footL', 'footR'].map(n => w.bone(n).y), low = w.bone('hips').y; // the character looks along -z: its right is +x
  assert.ok(Math.abs(l - r - 0.17) < 0.02, `${l} ${r}`); assert.ok(Math.abs(hips - low - 0.17) < 0.01); assert.equal(step(0, 0), 0);
});

test('it turns the way it goes, and rests within a second and a half of the stop: no more draws, no more rays', async () => {
  const w = await stand(); for (let i = 0; i < 60; i++) w.go(1 / 60, 2.8, 0); assert.ok(Math.abs(w.avatar.heading + Math.PI / 2) < 0.02);
  let n = 0; w.at.y = 0; while (w.avatar.step(1 / 60, { at: w.at, yaw: -Math.PI / 2, grounded: true }) && n < 300) n++; assert.ok(n < 90, `${n} frames`);
  w.seen.draws = w.seen.rays = 0; for (let i = 0; i < 60; i++) w.avatar.step(1 / 60, { at: w.at, yaw: -Math.PI / 2, grounded: true }); assert.deepEqual(w.seen, { draws: 0, rays: 0 });
});

test('the camera comes in fast but never at a stroke, goes out gently, and a body it comes close to thins out', () => {
  for (const hz of [30, 60, 144]) {
    const reach = createReach(), all = [1]; assert.equal(reach(1, 0), 1); let i = 0; while (all.at(-1) > 0.3 && i++ < hz) all.push(reach(0.3, 1 / hz)); assert.ok(i / hz < 0.3, `${hz} Hz: in after ${i} frames`); reach(0.3, 1 / hz); // a post comes between
    for (let n = 0; n < 2 * hz; n++) all.push(reach(1, 1 / hz)); assert.equal(all.at(-1), 1); assert.ok(all.every((v, n) => v >= 0.3 && v <= 1));
    const pace = all.slice(1).map((v, n) => (v - all[n]) * hz), jolt = pace.slice(1).map((v, n) => Math.abs(v - pace[n]) / 80 * hz); assert.ok(jolt.filter(v => v > 1.01).length <= 2, `${hz} Hz`); // but where it arrives
    assert.equal(reach(0.4, 0), 0.4); // set down: there at once
  }
  for (let n = 1; n < 20; n++) { const off = createReach(); for (let i = 0; i < n; i++) off(0.1, 1 / 60); for (let i = 0; i < 60; i++) assert.ok(off(1, 1 / 60) >= 0.1, `let go after ${n} frames`); } // never through the head
  const by = createReach(); let near = 1, most = 0; for (let i = 0; i < 18; i++) { const was = near; near = by(1, 1 / 60, 0.3); most = Math.max(most, was - near); } assert.ok(near < 0.36 && most < 0.13, `${near} ${most}`); // a wall seen 0.3 s ahead
  const back = createReach(); back(1, 0); for (let i = 0, wall = 1; i < 60; i++) { wall -= 0.01; assert.ok(back(wall, 1 / 60) - wall < 0.02); } // a wall that comes nearer behind: with it
  assert.equal(solidity(3), 1); assert.equal(solidity(0.4), 0); assert.ok(solidity(0.8) > 0 && solidity(0.8) < 1);
});

test('a file that fails leaves the one that is there, and the next try puts the new one in its place', async () => {
  const { avatar, group } = await stand(), meshes = () => { const l = []; group.traverse(o => { if (o.isMesh) l.push(o); }); return l; }, was = meshes()[0], real = globalThis.fetch;
  globalThis.fetch = async () => ({ ok: false, status: 503 }); await assert.rejects(avatar.wear('screech'), /503/); globalThis.fetch = real; assert.deepEqual(meshes(), [was]);
  let asks = 0; globalThis.fetch = (...a) => { asks++; return real(...a); };
  await Promise.all([avatar.wear('screech'), avatar.wear('screech')]); globalThis.fetch = real; assert.equal(asks, 1, 'the press and the change of the view ask for the same one');
  assert.equal(meshes().length, 1); assert.notEqual(meshes()[0], was);
});

test('the one who is there stays until the shaders of the next are built, and for good when the visitor goes back to it meanwhile', async () => {
  const { avatar, group, app: { look } } = await stand(), meshes = () => group.getObjectsByProperty('isSkinnedMesh', true), was = meshes()[0]; let built, asked; const begun = new Promise(r => { asked = r; });
  look.arrive = () => { asked(); return new Promise(r => { built = r; }); }; const next = avatar.wear('screech'); await begun; assert.deepEqual(meshes(), [was]);
  await avatar.wear('hawk'); built(); await next; assert.deepEqual(meshes(), [was]);
});

test("Screech's foot stands still too, with no knees, and on a stair they stand between their feet", async () => {
  for (const speed of [1.2, 2.8, 7]) {
    const w = await stand(undefined, 'screech'); for (let i = 0; i < 120; i++) w.go(1 / 60, 0, -speed);
    const seen = Array.from({ length: 120 }, () => { w.go(1 / 60, 0, -speed); return ['toeL', 'toeR'].map(w.bone); }), low = Math.min(...seen.flat().map(p => p.y)); assert.ok(Math.abs(low - 0.03) < 0.025, `the ball of the foot at ${low}`);
    const slips = []; for (let i = 1; i < 120; i++) for (const k of [0, 1]) { const a = seen[i - 1][k], b = seen[i][k]; if (Math.max(a.y, b.y) < low + 0.015) slips.push(Math.abs(b.z - a.z) * 60 / speed); }
    slips.sort((a, b) => a - b); assert.ok(slips.length > 8 && slips[slips.length >> 1] < 0.35, `${slips[slips.length >> 1]} of ${speed} m/s, ${slips.length} looks`);
  }
  const flat = await stand(undefined, 'screech'), w = await stand(x => (x > 0 ? -0.17 : 0), 'screech'); w.at.y = 0; w.avatar.step(0, { at: w.at, yaw: 0, grounded: true });
  assert.ok(Math.abs(w.bone('footL').y - w.bone('footR').y - 0.17) < 0.02); assert.ok(Math.abs(flat.bone('hips').y - w.bone('hips').y - 0.085) < 0.01);
});

test('Screech wobbles after a run, stays where the walker is, rests, and fidgets while they stand, unless the visitor wants less motion', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const w = await stand(undefined, 'screech'), rest = () => { let n = 0, tilt = 0; while (w.avatar.step(1 / 60, { at: w.at, yaw: 0, grounded: true }) && n < 600) { n++; tilt = Math.max(tilt, Math.abs(w.group.getObjectByName('spine1').rotation.x)); assert.deepEqual(w.group.position, w.at); } return { n, tilt }; };
  for (let i = 0; i < 90; i++) w.go(1 / 60, 0, -7); assert.ok(w.group.getObjectByName('tongue').scale.x > 0.95); // the tongue is out
  for (const hz of [30, 60, 120]) { // as player.js lets a run out
    for (let i = 0; i < 90; i++) w.go(1 / 60, 0, -7); let v = 7, tilt = 0; while (v > 0) { v = v < 0.02 ? 0 : v * Math.exp(-12 / hz); w.go(1 / hz, 0, -v); if (v < 0.3) tilt = Math.max(tilt, Math.abs(w.group.getObjectByName('spine1').rotation.x)); }
    const stop = rest(); assert.ok(stop.n > 30 && stop.n < 150 && Math.max(tilt, stop.tilt) > 0.15, `${hz} Hz: ${tilt} ${JSON.stringify(stop)}`);
  }
  assert.ok(w.group.getObjectByName('tongue').scale.x < 0.01);
  for (let i = 0; i < 90; i++) w.go(1 / 60, 0, -7); const wall = rest(); assert.ok(wall.n > 60 && wall.tilt > 0.15, JSON.stringify(wall)); // stopped at once
  for (let i = 0; i < 90; i++) w.go(1 / 60, 0, -2); assert.ok(rest().n < 75); // no wobble after a walk
  w.seen.draws = 0; t.mock.timers.tick(14000); assert.equal(w.seen.draws, 0); t.mock.timers.tick(6500); assert.equal(w.seen.draws, 1);
  const { n } = rest(); assert.ok(n > 180 && n < 260, `${n} frames`); w.seen.draws = 0; assert.equal(rest().n, 0); assert.equal(w.seen.draws, 0);
  document.hidden = true; t.mock.timers.tick(60000); document.hidden = false; assert.equal(w.seen.draws, 0);
  calm = true; w.go(1 / 60, 0, -7); for (let i = 0; i < 90; i++) w.go(1 / 60, 0, -7); assert.ok(rest().n < 75); w.seen.draws = 0; t.mock.timers.tick(60000); assert.equal(w.seen.draws, 0); calm = false;
  await w.avatar.wear('hawk'); t.mock.timers.tick(60000); assert.equal(w.group.getObjectByName('eye'), undefined);
});

test('a wide body is drawn off a wall, in the middle of a narrow way, and rests there; the walker stays where it is', async () => {
  // walls that face each other at x = -left and x = right, as world.pushOut finds them
  const between = (left, right) => (a, b, r, out) => { let hit = false; if (right - (a.x + out.x) < r) { out.x = right - r - a.x; hit = true; } if (a.x + out.x + left < r) { out.x = r - left - a.x; hit = true; } return hit; };
  const one = await stand(undefined, 'screech', between(9, 0.3)); assert.ok(Math.abs(one.group.position.x + 0.35) < 0.02, `${one.group.position.x}`); assert.equal(one.at.x, 0);
  const door = await stand(undefined, 'screech', between(0.45, 0.45)); assert.ok(Math.abs(door.group.position.x) < 0.06, `${door.group.position.x}`);
  const free = await stand(undefined, 'screech', between(2, 2)); assert.equal(free.group.position.x, 0);
  let shut = true; const by = await stand(undefined, 'screech', (...a) => between(9, shut ? 0.3 : 9)(...a)), idle = () => { for (let i = 0; i < 120; i++) by.avatar.step(1 / 60, { at: by.at, yaw: 0, grounded: true }); return by.group.position.x; };
  assert.ok(idle() < -0.3); shut = false; assert.equal(idle(), 0); shut = true; assert.ok(idle() < -0.3); by.seen.draws = 0; idle(); assert.equal(by.seen.draws, 0); // a door beside them while they stand
  for (let i = 0; i < 60; i++) one.go(1 / 60, 0, -2); let n = 0; while (one.avatar.step(1 / 60, { at: one.at, yaw: 0, grounded: true }) && n < 300) n++; assert.ok(n < 90, `${n} frames`);
});

test('the body that keeps light off the ground stands where the character does: soles on the ground, head over hips', async () => {
  for (const who of ['hawk', 'hawkette', 'screech']) {
    const w = await stand(() => 5, who), at = Array.from({ length: FOOTING.size }, () => new THREE.Vector4()); assert.equal(w.footing(at), true);
    for (const n of ['heelL', 'toeL', 'heelR', 'toeR']) assert.ok(Math.abs(at[FOOTING[n]].y - 5) < 0.05, `${who} ${n} at ${at[FOOTING[n]].y}`);
    assert.ok(at[FOOTING.hips].y > 5.2 && at[FOOTING.head].y > at[FOOTING.hips].y + 0.2 && at[FOOTING.head].w > 0.1, who);
  }
});

test('the head of each character turns to a card that the walker has noticed, as far as a neck goes, and back to the view after it', async () => {
  const faces = w => { const q = w.group.getObjectByName('head').getWorldQuaternion(new THREE.Quaternion()); return q.multiply(was.clone().invert()); }, turned = w => 2 * Math.atan2(faces(w).y, faces(w).w); let was;
  for (const id of ['hawk', 'hawkette', 'screech']) {
    const w = await stand(undefined, id), rest = () => { for (let i = 0; i < 120; i++) w.go(1 / 60, 0, 0); }; rest(); was = w.group.getObjectByName('head').getWorldQuaternion(new THREE.Quaternion());
    for (const [x, z, want] of [[5, -5, -Math.PI / 4], [-5, -5, Math.PI / 4], [6, 0.5, -1.1], [0.5, 6, 0]]) { // it looks along -z: its right is +x
      w.app.player.notice = new THREE.Vector3(x, 0.5, z); rest(); assert.ok(Math.abs(turned(w) - want) < 0.12, `${id}: ${turned(w)} for ${x} ${z}`);
    }
    w.app.player.notice = null; rest(); assert.ok(Math.abs(turned(w)) < 0.12, id);
  }
});

test('each file of a character is asked for under the address of its content, so that no stored older one meets this code', () => {
  for (const f of readdirSync(file('models/walkers/')).filter(f => f.endsWith('.glb')))
    assert.equal(walkerFile(f.slice(0, -4)), `./models/walkers/${f}?v=${createHash('sha256').update(readFileSync(file(`models/walkers/${f}`))).digest('hex').slice(0, 12)}`);
});

test('the camera comes in over a parked car, not at a stroke, and stays in past the gap to the next one', () => {
  const room = createRoom(), dt = 1 / 60, way = []; let at = room(() => 0, 0, 0); assert.equal(at, 1);
  // a row of cars 4.6 m long with 1.9 m between them, passed at 2.8 m/s: from 0.6 of the way the roof under the lens fills too much
  const fills = (share, t) => (t * 2.8 % 6.5 < 4.6 && share > 0.6 ? 0.3 : 0.05);
  for (let t = 0; t < 10; t += dt) { const last = at; at = room(fills(at, t), fills(Math.min(1, at + BEYOND), t), dt); way.push(at - last); }
  assert.ok(at <= 0.62 && at > 0.4, `it stands at ${at}`);
  assert.ok(Math.max(...way.map(Math.abs)) / dt < 1.5, 'no jump');
  assert.ok(way.slice(120).every(w => w <= 0), 'it does not swing out in the gaps');
  for (let t = 0; t < 6; t += dt) at = room(0, 0, dt);
  assert.equal(at, 1, 'past the last car it goes back out');
});

test('the camera is in before a wall that it sees coming, and placed at once without time', () => {
  const room = createRoom(), dt = 1 / 60; let at = 1;
  for (let t = 0; t < LATER; t += dt) at = room(0, 0, dt, 0.4);
  assert.ok(at < 0.55, `${at} of the way at the wall`);
  assert.ok(room(share => (share > 0.7 ? MOST + 0.1 : 0), 0, 0) <= 0.7);
  const drift = createDrift(); assert.equal(drift(0.3, 0), 0.3); let last = 0.3, most = 0;
  for (let t = 0; t < 4; t += dt) { const next = drift(1, dt); most = Math.max(most, (next - last) / dt); last = next; }
  assert.equal(last, 1); assert.ok(most <= 1.001); assert.equal(drift(0.5, dt), 0.5, 'a wall is met at once');
});
