// Which way a pick of trees and plants looks past the edges of the picture (viewer/pick-math.js), against three.js's own cameras.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.js';
import { EDGE, holds, openOf, spareOf, turnOf, widen } from '../viewer/pick-math.js';

const D = Math.PI / 180;
function camera(yaw = 0, pitch = 0, fov = 68, aspect = 1.6) {
  const c = new THREE.PerspectiveCamera(fov, aspect, 0.5, 5000); c.rotation.set(pitch * D, -yaw * D, 0, 'YXZ'); c.updateMatrixWorld(); c.updateProjectionMatrix(); return c;
}
const open = c => openOf(c.projectionMatrix.elements), at = c => c.matrixWorld.elements;
/** What a pick with the view `v` from the camera `c` takes, `spare` metres beside it too, as trees.js `aim` has it. */
function taken(v, c, spare) {
  const n = c.near, f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().makePerspective(-v.l * n, v.r * n, v.u * n, -v.d * n, n, c.far).multiply(c.matrixWorld.clone().invert()));
  for (const p of f.planes) p.constant += spare; return f;
}

test('how far a view opens comes from its projection, a shifted one too; a parallel one has none', () => {
  const o = open(camera()), v = Math.tan(34 * D); for (const [k, x] of [['u', v], ['d', v], ['l', v * 1.6], ['r', v * 1.6]]) assert.ok(Math.abs(o[k] - x) < 1e-9, k);
  const s = openOf(new THREE.Matrix4().makePerspective(-0.2, 0.7, 0.4, -0.1, 0.5, 100).elements); for (const [k, x] of [['l', 0.4], ['r', 1.4], ['u', 0.8], ['d', 0.2]]) assert.ok(Math.abs(s[k] - x) < 1e-9, k);
  assert.equal(openOf(new THREE.Matrix4().makeOrthographic(-5, 5, 5, -5, 0, 10).elements), null);
});

test('the turn between two moments, in the camera\'s own frame: left and up are positive, and a turn on the spot rolls a view that looks down', () => {
  const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ${b}`);
  for (const [a, b, up, left] of [[camera(10), camera(25), 0, -15], [camera(0), camera(-8), 0, 8], [camera(30, 5), camera(30, 17), 12, 0], [camera(30, 5), camera(30, -4), -9, 0], [camera(7, 3), camera(7, 3), 0, 0]]) { const [x, y, z] = turnOf(at(a), at(b)); near(x / D, up); near(y / D, left); near(z, 0); }
  const [x, y, z] = turnOf(at(camera(0, -90)), at(camera(20, -90))); near(x, 0); near(y, 0); near(Math.abs(z / D), 20);
});

test('a pick looks past each edge of the picture, and farther the way the camera turns', () => {
  const o = open(camera()), still = widen(o, [0, 0, 0]), right = widen(o, [0, -90 * D, 0]), up = widen(o, [60 * D, 0, 0]), angle = t => Math.atan(t) / D;
  for (const k of 'lrud') assert.ok(Math.abs(angle(still[k]) - angle(o[k]) - EDGE / D) < 1e-9, k);
  assert.ok(angle(right.r) - angle(o.r) > 24 && right.l === still.l && right.u > still.u, 'and higher: the corners rise'); assert.ok(angle(up.u) - angle(o.u) > 17 && up.d === still.d);
  const wild = widen(openOf(camera(0, 0, 110, 2.4).projectionMatrix.elements), [40, -40, 3]); for (const k of 'lrud') assert.ok(wild[k] > 0 && angle(wild[k]) <= 80.001, k);
});

test('a pick holds while no corner of the picture has left it', () => {
  const a = camera(20, -5), o = open(a), wide = widen(o, [0, 0, 0]), deg = EDGE / D;
  assert.equal(holds(wide, at(a), at(a), o), true);
  assert.equal(holds(wide, at(a), at(camera(20 + deg * 0.6, -5)), o), true); assert.equal(holds(wide, at(a), at(camera(20 + deg * 1.6, -5)), o), false);
  assert.equal(holds(wide, at(a), at(camera(20 - deg * 1.6, -5)), o), false); assert.equal(holds(wide, at(a), at(camera(20, -5 + deg * 1.6)), o), false);
  assert.equal(holds(wide, at(a), at(camera(200, -5)), o), false, 'behind it');
  assert.equal(holds(wide, at(a), at(a), open(camera(0, 0, 90))), false, 'a wider lens');
});

test('no tree in the picture is ever missing from the pick, however fast the camera turns, and picks stay rare', () => {
  for (const [name, fov, aspect] of [['phone upright', 68, 412 / 915], ['laptop', 68, 1.6]]) for (const speed of [45, 90, 180, 400]) for (const pitch of [0, -35]) {
    let was = null, wide = null, picks = 0, before = null, rate = [0, 0, 0]; const fps = 60;
    for (let i = 0; i < 4 * fps; i++) {
      const c = camera(speed * i / fps, pitch, fov, aspect), o = open(c);
      if (before) rate = turnOf(at(before), at(c)).map(v => v * fps); before = c;
      if (!wide || !holds(wide, at(was), at(c), o)) { wide = widen(o, rate); was = c; picks++; }
      for (const [x, y] of [[-o.l, -o.d], [o.r, -o.d], [-o.l, o.u], [o.r, o.u], [0, 0]]) { // the corners of the picture, as a place far off
        const p = new THREE.Vector3(x, y, -1).applyMatrix4(c.matrixWorld).applyMatrix4(was.matrixWorld.clone().invert());
        assert.ok(p.z < 0 && p.x / -p.z >= -wide.l - 1e-9 && p.x / -p.z <= wide.r + 1e-9 && p.y / -p.z >= -wide.d - 1e-9 && p.y / -p.z <= wide.u + 1e-9, `${name} ${speed}`);
      }
    }
    assert.ok(picks / 4 <= Math.max(5, speed / 18), `${name} ${speed} degrees a second: ${picks / 4} picks a second`);
  }
});

test('while a pick holds, nothing that it left out is in the picture, wherever the eye has gone meanwhile', () => {
  let seed = 7; const r = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }, some = v => (2 * r() - 1) * v;
  const ball = new THREE.Sphere(), q = new THREE.Vector3(); let held = 0, over = 0, balls = 0;
  for (let n = 0; n < 4000; n++) {
    const [fov, aspect] = n % 2 ? [68, 412 / 915] : [60, 1.6], yaw = some(180), pitch = some(40), a = camera(yaw, pitch, fov, aspect), b = camera(yaw + some(8), pitch + some(4), fov, aspect), o = open(b);
    a.position.set(some(50), some(5), some(50)); b.position.set(some(1), some(0.4), some(1)).normalize().multiplyScalar(r() * 12).add(a.position); a.updateMatrixWorld(); b.updateMatrixWorld();
    const near = r() < 0.3 ? 0 : r() * 60, spare = spareOf(r() < 0.5 ? near : r() * 60), wide = widen(open(a), [some(1), some(2), 0]); if (!holds(wide, at(a), at(b), o, near, spare)) { over++; continue; } held++;
    const pick = taken(wide, a, spare);
    for (let k = 0; k < 40; k++) { // balls that touch the picture at one of its edges, none nearer to the first eye than `near`
      const u = r(), [x, y] = k % 4 < 2 ? [k % 2 ? o.r : -o.l, -o.d + u * (o.u + o.d)] : [-o.l + u * (o.l + o.r), k % 2 ? o.u : -o.d];
      q.set(x, y, -1).multiplyScalar(1 + r() * 70).applyMatrix4(b.matrixWorld); ball.radius = 0.3 + r() * 7; ball.center.set(some(1), some(1), some(1)).normalize().multiplyScalar(ball.radius * 0.99).add(q);
      if (ball.center.distanceTo(a.position) - ball.radius < near) continue; balls++;
      assert.ok(pick.intersectsSphere(ball), `${n}: ${a.position.distanceTo(b.position).toFixed(1)} m on, ${near.toFixed(1)} m clear`);
    }
  }
  assert.ok(held > 400 && over > 400 && balls > 5000, `${held} ${over} ${balls}`);
});

test('an eye that goes the way it looks needs no other pick, one that goes sideways needs one after some steps, later where nothing is near', () => {
  const go = (x, z, near = 0) => { const a = camera(), b = camera(), wide = widen(open(a), [0, 0, 0]); b.position.set(x, 0, z); b.updateMatrixWorld(); return holds(wide, at(a), at(b), open(b), near, spareOf(near)); }, s = spareOf(0);
  assert.ok(go(0, -30) && go(3, -10)); assert.ok(go(s * 0.9, 0)); assert.ok(!go(s * 1.6, 0) && !go(-s * 1.6, 0) && !go(0, s * 1.6)); assert.ok(go(8, 0, 100) && !go(8, 0, 20));
});
