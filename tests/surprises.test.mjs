import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { readFileSync } from 'node:fs';
import { createEvents } from '../viewer/events.js';
import { BALL_S, CLOSE_S, HOP_S, MANY, flockAt, hopAt, openSky } from '../viewer/birds-math.js';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three');
globalThis.matchMedia ??= () => ({ matches: false });
const { createSurprises } = await import('../viewer/surprises.js');
const { create: createEyes, starers } = await import('../viewer/rock-eyes.js');
const { createArt } = await import('../viewer/finds-art.js');
const { rocks } = JSON.parse(readFileSync(new URL('../viewer/finds.json', import.meta.url), 'utf8')).art;
const gap = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

test('the code of a surprise is asked for near its spot and in its own place only', async () => {
  const asked = [], spot = (name, place, x) => ({ name, place, x, z: 0, r: 50, code: async () => { asked.push(name); return { create: () => name }; } });
  const app = { ...createEvents(), away: null, camera: { position: new THREE.Vector3(500, 2, 0) } }, out = createSurprises(app, [spot('a', null, 0), spot('b', 'bloomfield', 0)]);
  assert.deepEqual(asked, []); app.camera.position.x = 20;
  await new Promise(r => setTimeout(r, 520)); app.emit('frame', {}); await new Promise(r => setTimeout(r, 5));
  assert.deepEqual([asked, out.a, out.b], [['a'], 'a', undefined]);
});

test('each cluster of painted rocks has one that stares, and the rock of the photograph is none of them', () => {
  const ids = starers(rocks), at = ids.map(id => rocks.find(r => r.id === id)); assert.ok(!ids.includes(247));
  for (const r of rocks) assert.ok(at.some(s => Math.hypot(s.x - r.x, s.z - r.z) < 90), `rock ${r.id} has none near it`);
  for (const a of at) for (const b of at) assert.ok(a === b || Math.hypot(a.x - b.x, a.z - b.z) >= 25);
});

test('an eye looks at whoever goes round its rock, from outside the rock', () => {
  const rock = rocks.find(r => r.id === 68), app = { THREE, ...createEvents(), scene: new THREE.Scene(), world: { isLoaded: () => true, isReady: () => true, groundAt: () => 130, addSolid() {}, removeSolid() {} }, invalidate() {}, redraw() {}, rests: () => false,
    state: { mode: 'walk' }, player: { placed: true, focus: new THREE.Vector3() }, camera: new THREE.PerspectiveCamera() };
  app.finds = { art: createArt(app, { rocks: [rock] }) }; const made = createEyes(app), look = new THREE.Vector3();
  for (let a = 0; a < 6.3; a += 0.4) {
    app.player.focus.set(rock.x + 4 * Math.sin(a), 130, rock.z + 4 * Math.cos(a)); for (let i = 0; i < 180; i++) app.emit('frame', { dt: 1 / 60 });
    const { group } = made.eyes.get(68), to = app.player.focus.clone().setY(131.5).sub(group.position), far = Math.hypot(group.position.x - rock.x, group.position.z - rock.z);
    look.set(0, 0, 1).applyQuaternion(group.quaternion); assert.ok(look.angleTo(to) < 0.02, `off by ${look.angleTo(to)} at ${a}`); assert.ok(far > 0.3 && group.position.y > 130.2, `${far}`);
  }
});

test('a bird that hops over the lawn starts and ends where it stood, without a jump', () => {
  const a = [0, 40, 0], b = [30, 41, 10], p = [0, 0, 0];
  for (let i = 0; i < 15; i++) {
    hopAt(p, i, 0, a, b); assert.ok(gap(p, a) < 1e-6); let was = [...p], high = 0;
    for (let t = 0; t <= HOP_S; t += 1 / 60) { hopAt(p, i, t, a, b); assert.ok(gap(p, was) < 0.6, `bird ${i} at ${t}`); was = [...p]; high = Math.max(high, p[1]); }
    assert.ok(gap(p, b) < 1e-6 && high > 43);
  }
});

test('the flock closes into a ball, stays together and leaves without a jump', () => {
  const sky = { at: [0, 54, 0], r: 7 }, at = Array.from({ length: MANY }, () => [0, 0, 0]), from = at.map((_, i) => [40 * Math.cos(i), 48, 40 * Math.sin(i)]), to = at.map(() => [150, 75, 0]); let was = null;
  for (let t = 0; t <= BALL_S; t += 1 / 30) {
    at.forEach((p, i) => { flockAt(p, i, t, from[i], to[i], sky); assert.ok(p.every(Number.isFinite)); if (was) assert.ok(gap(p, was[i]) < 1.9, `bird ${i} at ${t.toFixed(2)}: ${gap(p, was[i]).toFixed(2)} m`); });
    was = at.map(p => [...p]);
    if (t > CLOSE_S + 2 && t < BALL_S - 14) { const c = [0, 1, 2].map(k => at.reduce((s, p) => s + p[k], 0) / MANY), far = at.map(p => gap(p, c)).sort((a, b) => a - b); assert.ok(far[MANY * 0.9] < 11, `${far[MANY * 0.9]} at ${t}`); }
  }
  at.forEach((p, i) => { flockAt(p, i, BALL_S, from[i], to[i], sky); assert.ok(gap(p, to[i]) < 1e-6); });
});

test('the ball hangs before the visitor, and before a tree that stands in the way', () => {
  const eye = { x: 0, y: 42, z: 0 }, ahead = { x: 0, z: -1 }, free = openSky(eye, ahead, []), tree = { c: { x: 0, y: 48, z: -19 }, s: { x: 7, y: 7, z: 5 } }, near = openSky(eye, ahead, [tree]);
  assert.ok(Math.abs(free.at[0]) < 1e-9 && free.at[2] < -18 && free.k === 1 && free.at[1] > 44);
  assert.ok(near.at[2] + near.r > -19 && near.k < 1 || Math.abs(near.at[0]) > 7, JSON.stringify(near));
});
