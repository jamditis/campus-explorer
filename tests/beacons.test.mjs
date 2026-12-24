import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
let reduced = false; globalThis.matchMedia = () => ({ get matches() { return reduced; } });
const THREE = await import('three'), { beaconGlow, createBeacons } = await import('../viewer/beacons.js'), { FLASH_S, flashAt } = await import('../viewer/lamp-math.js');

const MAST = [[-265, 206, 549], [-275, 206, 549], [-266, 249, 549], [-270, 292, 549], [-270, 320.5, 549]];
const glow = () => { const scene = new THREE.Scene(), g = beaconGlow({ scene, map: new THREE.Texture(), dress: m => { m.onBeforeCompile = () => {}; return m; } }); g.set(MAST); return { scene, g }; };
/** An app whose clock the test moves: a frame every 1/60 s for `seconds`; how many draws were asked for. */
function rig({ still = 0, lite = false, battery = false, owner = null, held = false, busy = () => false } = {}) {
  const { scene, g } = glow(), camera = new THREE.PerspectiveCamera(50, 1.6, 0.5, 33000), on = {}; let draws = 0, time = 0;
  camera.position.set(0, 160, 549); camera.lookAt(-270, 240, 549); camera.updateMatrixWorld();
  const app = { camera, look: { beacons: g }, world: { profile: lite ? 'lite' : 'full' }, view: { owner }, batteryLow: battery, sinceInput: () => still + time / 1000,
    weather: { clock: now => (held ? null : now / 1000) }, on: (type, fn) => { on[type] = fn; }, redraw() { if (busy()) return false; draws++; return true; } };
  createBeacons(app);
  return { scene, g, camera, app, run(seconds) { const was = draws; for (let i = 0; i < seconds * 60; i++) { time += 1000 / 60; on.frame({ time }); } return draws - was; } };
}
const PER_S = (() => { let n = 0; for (let i = 1; i <= 6000; i++) if (flashAt(i / 6000 * FLASH_S) !== flashAt((i - 1) / 6000 * FLASH_S)) n++; return n / FLASH_S; })();

test('the beacons are one set of points, no light of the scene, and drawn only while they are on', () => {
  const { scene, g } = glow(); let lights = 0, points = []; scene.traverse(o => { if (o.isLight) lights++; if (o.isPoints) points.push(o); });
  assert.equal(lights, 0); assert.equal(points.length, 1); assert.equal(points[0].visible, false);
  g.light(1); assert.equal(points[0].visible, true); assert.ok(g.on);
  g.show(false); assert.equal(points[0].visible, false, 'not on the minimap'); g.show(true); assert.equal(points[0].visible, true);
  g.light(0); assert.equal(points[0].visible, false); g.light(1); g.set([]); assert.equal(points[0].visible, false); assert.ok(!g.on);
});
test('by day nothing is drawn for them', () => { const r = rig(); assert.equal(r.run(10), 0); });
test('at night a still view is drawn once for each step of a flash, not at the full rate', () => {
  const r = rig(); r.g.light(1); const n = r.run(20);
  assert.ok(Math.abs(n - 20 * PER_S) <= 2, `${n} frames in 20 s for ${PER_S} steps a second`); assert.ok(n / 20 <= 5);
});
test('none of them on the screen: nothing is drawn', () => {
  const r = rig(); r.g.light(1); r.camera.lookAt(270, 160, 549); r.camera.updateMatrixWorld(); r.run(1); assert.equal(r.run(10), 0);
  r.camera.lookAt(-270, 240, 549); r.camera.updateMatrixWorld(); assert.ok(r.run(10) > 20, 'and they go on when the view comes back');
});
test('only the steady lamps, or the mast between two lamps, on the screen: nothing is drawn', () => {
  for (const y of [206, 230, 270, 292]) {
    const r = rig(); r.g.light(1); r.camera.position.set(-270, y, 580); r.camera.fov = 25; r.camera.updateProjectionMatrix(); r.camera.lookAt(-270, y, 549); r.camera.updateMatrixWorld(); r.run(1); assert.equal(r.run(10), 0, `${y} m`);
  }
  const r = rig(); r.g.light(1); r.camera.position.set(-270, 249, 580); r.camera.lookAt(-270, 249, 549); r.camera.updateMatrixWorld(); assert.ok(r.run(10) > 20);
});
test('reduced motion, a held still and a low battery: they burn steadily', () => {
  reduced = true; try { const r = rig(); r.g.light(1); r.run(1); assert.equal(r.run(10), 0); assert.equal(r.g.now, 1); } finally { reduced = false; }
  for (const opts of [{ held: true }, { battery: true }]) { const r = rig(opts); r.g.light(1); r.run(1); assert.equal(r.run(10), 0); assert.equal(r.g.now, 1); }
});
test('long after the last input they rest lit, but not in a film', () => {
  const r = rig({ still: 200 }); r.g.light(1); r.run(1); assert.equal(r.run(10), 0); assert.equal(r.g.now, 1);
  const l = rig({ still: 60, lite: true }); l.g.light(1); l.run(1); assert.equal(l.run(10), 0, 'sooner on a phone');
  const f = rig({ still: 200, owner: 'film' }); f.g.light(1); assert.ok(f.run(10) > 20);
});
test('a slow GPU that turns a frame down is asked again, and gets the step of that moment', () => {
  let n = 0; const r = rig({ busy: () => n++ % 20 !== 0 }); r.g.light(1); const got = r.run(10); assert.ok(got > 15 && got <= 10 * PER_S + 1, `${got}`);
});
test('their shader finds its places in the vendored three.js, and a flash moves a number, not the points', () => {
  const { scene, g } = glow(), mesh = scene.children.find(o => o.isPoints), sh = { uniforms: {}, vertexShader: THREE.ShaderLib.points.vertexShader, fragmentShader: THREE.ShaderLib.points.fragmentShader };
  mesh.material.onBeforeCompile(sh);
  assert.match(sh.vertexShader, /attribute float beat;/); assert.match(sh.vertexShader, /gl_PointSize = max\(/); assert.match(sh.fragmentShader, /diffuseColor\.a \*= /);
  const v = mesh.geometry.attributes.beat.version; g.light(1); assert.equal(g.beat(0.5), true); assert.equal(g.beat(0.5), false); assert.equal(mesh.geometry.attributes.beat.version, v); assert.equal(sh.uniforms.beaconBeat.value, 0.5);
  assert.deepEqual([...mesh.geometry.attributes.beat.array], [0, 0, 1, 0, 1]);
});
