import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { glideShare, orbitNear, pictureShift, GLIDE_END, SEEN_PX } from '../viewer/glide-math.js';

register('./three-hook.mjs', import.meta.url);
globalThis.window ??= globalThis;
const THREE = await import('three'), { OrbitControls } = await import('../vendor/addons/controls/OrbitControls.js');
const near = (a, b, by, what = '') => assert.ok(Math.abs(a - b) <= by, `${what} ${a} is not ${b}`);
const lens = (camera, height, d) => ({ tan: Math.tan(camera.fov * Math.PI / 360), aspect: camera.aspect, height, near: d });

test('pictureShift is what a projection gives: a turn, a step aside, both', () => {
  const camera = new THREE.PerspectiveCamera(50, 1.6, 0.5, 33000), h = 800, d = 40;
  camera.position.set(100, 200, 300); camera.lookAt(20, 130, 40); camera.updateMatrixWorld();
  const a = camera.matrixWorld.clone(), spots = [[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1]];
  const at = (z, u, v) => new THREE.Vector3(u * Math.tan(25 * Math.PI / 180) * 1.6 * z, v * Math.tan(25 * Math.PI / 180) * z, -z).applyMatrix4(a);
  for (const [turn, x, y, z] of [[0.01, 0, 0, 0], [0, 0.3, 0, 0], [0, 0, 0, -2], [0.002, 0.1, -0.05, 0.2], [0.00001, 0, 0, 0]]) {
    camera.position.set(100, 200, 300); camera.lookAt(20, 130, 40); camera.rotateY(turn); camera.translateX(x); camera.translateY(y); camera.translateZ(z); camera.updateMatrixWorld();
    let most = 0;
    for (const [u, v] of spots) for (const far of [d, 1e7]) { const p = at(far, u, v).project(camera); most = Math.max(most, Math.hypot((p.x - u) * h * 1.6 / 2, (p.y - v) * h / 2)); }
    near(pictureShift(a.elements, camera.matrixWorld.elements, lens(camera, h, d)), most, most * 0.001 + 1e-4, `turn ${turn}, step ${x} ${y} ${z}:`);
  }
  assert.ok(pictureShift(a.elements, a.elements, lens(camera, h, d)) < 1e-9, 'the same pose');
  camera.rotateY(2); camera.updateMatrixWorld(); assert.equal(pictureShift(a.elements, camera.matrixWorld.elements, lens(camera, h, d)), Infinity);
});

/** A drag of 0.6 s in orbit, and how the view goes on after it, with the loop's own rules (app.js). */
function drag({ fps, dist = 400, h = 800, pxPerS = 500, share = glideShare, pan = false }) {
  const on = new Map(), dom = { style: {}, addEventListener() {}, removeEventListener() {}, getRootNode: () => dom, clientHeight: h, clientWidth: h * 1.6, ownerDocument: null };
  const camera = new THREE.PerspectiveCamera(50, 1.6, 0.5, 33000), controls = new OrbitControls(camera, dom); void on;
  controls.enableDamping = true; controls.target.set(0, 130, 0); camera.position.set(0, 130 + dist * 0.5, dist * 0.866); controls.update();
  const dt = 1 / fps, shift = (a, d) => pictureShift(a.elements, camera.matrixWorld.elements, lens(camera, h, d));
  const step = () => { controls.dampingFactor = share(dt); controls.update(); camera.updateMatrixWorld(); };
  for (let i = 0; i < Math.round(0.6 * fps); i++) { if (pan) controls._panOffset.x += pxPerS * dt * 0.9; else controls._rotateLeft(2 * Math.PI * pxPerS * dt / h); step(); }
  const angle = () => Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z), lifted = angle(), path = []; let shown = camera.matrixWorld.clone(), pictures = 0, n = 0;
  for (; n < 3000; n++) {
    const was = camera.matrixWorld.clone(); step(); path.push(angle() - lifted);
    if (shift(shown, dist / 2) > SEEN_PX) { pictures++; shown = camera.matrixWorld.clone(); }
    if (shift(was, dist / 2) < GLIDE_END * dt) break;
  }
  const rest = Math.abs(controls._sphericalDelta.theta), whole = Math.abs(path.at(-1)) + rest;
  return { pictures, seconds: n / fps, path, rest, whole, px: 2 * Math.tan(25 * Math.PI / 180) / h };
}

test('the glide feels the same at 30, 60 and 120 frames a second, and at 60 as it did', () => {
  near(glideShare(1 / 60), 0.08, 1e-12);
  const at = [30, 60, 120].map(fps => drag({ fps }));
  for (const [i, fps] of [[0, 30], [2, 120]]) {
    near(at[i].seconds, at[1].seconds, 0.06, `${fps}:`);
    for (const s of [0.2, 0.5, 1]) near(at[i].path[Math.round(s * fps) - 1] / at[i].whole, at[1].path[Math.round(s * 60) - 1] / at[1].whole, 0.01, `${fps}, ${s} s:`);
  }
});

test('a glide ends when it no longer shows: half the pictures, and under a pixel of the way is left', () => {
  for (const dist of [60, 400, 2000]) for (const fps of [30, 60, 120]) {
    const d = drag({ fps, dist }); assert.ok(d.seconds < 1.75, `${d.seconds} s at ${dist} m`); assert.ok(d.pictures <= 1.75 * fps);
    assert.ok(d.rest / d.px < 1.2, `${d.rest / d.px} pixels left at ${dist} m`);
  }
  assert.ok(drag({ fps: 60 }).pictures < 105, 'of 175 to 198 before'); assert.ok(drag({ fps: 60, pan: true }).seconds < 1.75);
});

test('the near plane of an orbit goes out with the height of the eye, so that two surfaces 1 cm apart stay two', () => {
  const step = (d, n) => d * d / (n * 2 ** 24); // metres that one number of a 24 bit depth stands for, d metres off
  assert.equal(orbitNear(2, 0.5), 0.5); assert.equal(orbitNear(-3, 0.5), 0.5); assert.equal(orbitNear(6000, 0.5), 8);
  for (const d of [100, 300, 500]) assert.ok(step(d, orbitNear(d * 0.8, 0.5)) < 0.003, `${d} m`);
  assert.ok(step(300, 0.5) > 0.01, 'as it was');
});
