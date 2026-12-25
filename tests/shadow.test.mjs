import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.js';
import { SLACK, STEP, atRest, evenGround, flightBox, lightAxes, shadowBox, shadowHalf, stands, stepOver } from '../viewer/shadow-math.js';

const near = (a, b, eps = 1e-6, what = '') => assert.ok(Math.abs(a - b) <= eps, `${what} ${a} is not ${b}`);
const unit = (...v) => { const n = Math.hypot(...v); return v.map(x => x / n); };
const SUN = unit(-0.483, 0.663, 0.572), PX = 2048;
/** The map's camera for a box, as three.js sets it (LightShadow.updateMatrices). */
function mapCamera(b, dir) {
  const c = new THREE.OrthographicCamera(-b.reach, b.reach, b.reach, -b.reach, 10, 4000), at = new THREE.Vector3(...b.at);
  c.position.copy(at).addScaledVector(new THREE.Vector3(...dir), 1500); c.lookAt(at); c.updateMatrixWorld(); return c;
}
/** A place's spot in the map, in its points. */
const spot = (b, dir, p) => { const v = new THREE.Vector3(...p).project(mapCamera(b, dir)); return [(v.x * 0.5 + 0.5) * PX, (v.y * 0.5 + 0.5) * PX, v.z]; };
const walkAt = (x, z = 0, y = 130) => ({ at: [x, y, z], half: 45, box: 45, slack: SLACK.walk });

test('the shadow area is 0.9 x the view distance, 45 to 700 m, in steps of 1.25', () => {
  assert.equal(shadowHalf(0), 45);
  assert.equal(shadowHalf(50), 45);
  assert.equal(+shadowHalf(60).toFixed(3), 56.25);
  assert.ok(shadowHalf(5000) <= 700 * 1.13 && shadowHalf(5000) >= 700 / 1.13);
});

test('the axes are those that three.js lays the map by, an overhead light too', () => {
  for (const dir of [SUN, unit(0.25, 1, 0), unit(1, 0.02, 0), [0, 1, 0]]) {
    const m = new THREE.Matrix4().lookAt(new THREE.Vector3(...dir), new THREE.Vector3(), new THREE.Vector3(0, 1, 0)).elements, a = lightAxes(dir);
    for (let k = 0; k < 3; k++) { near(a.x[k], m[k]); near(a.y[k], m[4 + k]); }
  }
});

test('wherever the box goes, a point of the ground keeps its place between the points of the map', () => {
  for (const dir of [SUN, unit(0.7, 0.05, -0.7), unit(0.1, 1, 0.2)]) {
    let b = null; const seen = new Set();
    for (let i = 0; i < 400; i++) {
      b = shadowBox(b, walkAt(i * 0.37, i * 0.21, 130 + i * 0.03), dir, PX);
      const [u, v] = spot(b, dir, [20, 128, 10]); seen.add(b.at.join());
      const [u0, v0] = spot(shadowBox(null, walkAt(0), dir, PX), dir, [20, 128, 10]);
      for (const d of [u - u0, v - v0]) near(d, Math.round(d), 0.01, 'a shadow moved by a part of a point');
    }
    assert.ok(seen.size > 5, 'the box moved');
  }
});

test('the box holds all that must have shadows at every step, on foot, in flight and after a jump', () => {
  let b = null; const x = lightAxes(SUN);
  const holds = want => { for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const p = want.at.map((v, k) => v + want.half * 0.999 * (i * x.x[k] + j * x.y[k])), [u, v] = spot(b, SUN, p); assert.ok(u >= 0 && u <= PX && v >= 0 && v <= PX, `${u} ${v}`); } };
  for (let i = 0; i < 300; i++) { const want = walkAt(i * 0.3, Math.sin(i / 9) * 6); b = shadowBox(b, want, SUN, PX); holds(want); }
  for (let i = 0; i < 300; i++) {
    const f = flightBox(20 + i / 2, unit(Math.sin(i / 60), -0.3, Math.cos(i / 60))), want = { at: [i * 0.7 + f.ahead[0], 130, f.ahead[1]], half: f.half, box: stepOver(f.half, b.box), slack: SLACK.fly };
    b = shadowBox(b, want, SUN, PX); holds(want);
  }
  const far = walkAt(5000, -3000); b = shadowBox(b, far, SUN, PX); holds(far); near(b.at[0], 5000, 0.1); // a jump: right at the place, not ahead of it
});

test('the box stays while the middle of the view is inside the slack, and then goes ahead', () => {
  let b = shadowBox(null, walkAt(0), SUN, PX), moves = 0, last = 0; const gaps = [];
  for (let s = 0; s <= 100; s += 0.05) { const n = shadowBox(b, walkAt(s), SUN, PX); if (n.moved) { moves++; gaps.push(s - last); last = s; } b = n; }
  // 45 m x 1/8 is 5.6 m of drift; from the second move on, 1.75 times that along the way
  assert.ok(gaps[0] > 5.5 && gaps[1] > 9.8 && moves <= 11, gaps.map(g => g.toFixed(1)).join(' '));
  let sway = 0; for (let i = 0; i < 400; i++) { const n = shadowBox(b, walkAt(100 + Math.sin(i / 8) * 1.2), SUN, PX); if (n.moved) sway++; b = n; }
  assert.ok(sway <= 1, `an eye that sways moved it ${sway} times`);
});

test('a new size, a new light and a new map move it; a map that is drawn anyway lets it catch up', () => {
  const b = shadowBox(null, walkAt(0), SUN, PX); assert.equal(b.moved, true);
  assert.equal(shadowBox(b, walkAt(1), SUN, PX).moved, false); assert.equal(shadowBox(b, walkAt(1), SUN, PX, true).moved, false);
  assert.equal(shadowBox(b, { ...walkAt(1), half: 56.25, box: 56.25 }, SUN, PX).moved, true);
  assert.equal(shadowBox(b, walkAt(4), SUN, PX).moved, false); assert.equal(shadowBox(b, walkAt(4), SUN, PX, true).moved, true);
  assert.equal(shadowBox(b, walkAt(1), SUN, 512).moved, true);
  assert.equal(shadowBox(b, walkAt(0), unit(-0.48, 0.67, 0.572), PX).moved, true);
  const up = shadowBox(b, walkAt(0, 0, 130 + 2000), [0, 1, 0], PX); assert.equal(up.moved, true);
});

test('the shadows end round the middle of the view, not at the box: they do not jump when it moves', () => {
  let b = null, was = null; const x = lightAxes(SUN);
  const edge = want => { // how far to one side of the view's middle, along the map's own axis, they end
    const { fade: [cx], reach, half } = { ...b, half: want.half }, at = want.at.reduce((s, v, k) => s + (v - b.at[k]) * x.x[k], 0);
    near(b.fade[2], reach / half); return (cx - 0.5) * 2 * reach - at + reach / b.fade[2];
  };
  for (let i = 0; i < 500; i++) { const want = walkAt(i * 0.2); b = shadowBox(b, want, SUN, PX); const e = edge(want); if (was !== null) near(e, was, 1e-6); was = e; }
  near(was, 45, 1e-6);
});

test('in flight the box lies on the ground ahead, as wide as the eye is high', () => {
  const level = flightBox(50, [0, 0, -1]), down = flightBox(50, unit(0, -1, -0.2)), steep = flightBox(50, [0, -1, 0]);
  near(level.half, 145); assert.ok(level.ahead[1] < -0.3 * level.half && level.ahead[1] >= -0.4 * level.half); assert.equal(level.ahead[0], 0);
  near(down.ahead[1], -10, 0.01); assert.deepEqual(steep.ahead.map(Math.abs), [0, 0]);
  assert.equal(flightBox(3, [0, 0, -1]).half, 45); assert.equal(flightBox(-4, unit(0, -0.1, -1)).half, 45); assert.equal(flightBox(2000, [0, 0, -1]).half, shadowHalf(5000));
});

test('a flyer who bobs at the edge of a size does not change it', () => {
  assert.equal(stepOver(45), 45); near(stepOver(46), 56.25); near(stepOver(145), 45 * STEP ** 6);
  let size = 0, changes = 0; for (let i = 0; i < 300; i++) { const next = stepOver(140 + 8 * Math.sin(i / 7), size); assert.ok(next >= 140 + 8 * Math.sin(i / 7)); if (next !== size) changes++; size = next; }
  assert.ok(changes <= 2, `${changes} changes`); assert.ok(stepOver(60, 400) < 80, 'and it does get smaller');
});

test('a roof under a flyer hardly raises the ground, a valley lowers it soon', () => {
  let g = evenGround(null, 130); assert.equal(g, 130);
  for (let i = 0; i < 3; i++) g = evenGround(g, 150); // a hall 25 m deep at 40 m/s
  assert.ok(g < 136, `${g}`); for (let i = 0; i < 4; i++) g = evenGround(g, 100); assert.ok(g < 104, `${g}`);
});

test('how often the map is drawn for the box alone', () => {
  const rate = (speed, want) => { let b = null, n = 0; for (let i = 0; i < 60 * 30; i++) { b = shadowBox(b, want(i / 60 * speed), SUN, PX); if (b.moved) n++; } return n / 30; };
  const flying = high => s => { const f = flightBox(high, unit(1, -0.25, 0)); return { at: [s + f.ahead[0], 130, f.ahead[1]], half: f.half, box: stepOver(f.half), slack: SLACK.fly }; };
  assert.ok(rate(2.8, s => walkAt(s)) < 0.35); assert.ok(rate(7, s => walkAt(s)) < 0.8);
  assert.ok(rate(40, flying(50)) < 0.8); assert.ok(rate(120, flying(110)) < 1);
});

test('a view rests when nobody can see it move: the last of a glide, and the picture that the loop draws after a movement', () => {
  assert.ok(atRest(0, 0, 350) && atRest(3e-6, 1e-6, 0), 'what the loop does not count as a move (app.js cameraChanged)');
  const px = 0.05 * 2 * Math.tan(25 * Math.PI / 180) / 800; assert.ok(atRest(px * 350 / 2, px, 350), 'a twentieth of a pixel in orbit'); assert.ok(atRest(px, px, 0), 'and on foot');
  for (const hz of [30, 60, 90, 120, 144]) {
    assert.ok(!atRest(0.5 / hz, 0, 0), 'a slow step'); assert.ok(!atRest(0, 3 * Math.PI / 180 / hz, 0), 'a slow look round'); assert.ok(!atRest(350 * 0.05 / hz, 0.05 / hz, 350), 'the tour round a building');
  }
  assert.ok(!atRest(Infinity, 0, 0), 'the first picture');
});

test('what throws a shadow stands in the scene, on the layer of the picture and in no hidden group; culled for its size it still stands', () => {
  const scene = new THREE.Scene(), campus = new THREE.Group(), tile = new THREE.Group(), whole = new THREE.Group(), wall = new THREE.Mesh(); whole.add(wall); tile.add(whole);
  assert.equal(stands(wall, scene), false, 'not in yet'); campus.add(tile); scene.add(campus); assert.equal(stands(wall, scene), true);
  wall.visible = false; assert.equal(stands(wall, scene), true); wall.layers.set(2); assert.equal(stands(wall, scene), false, 'on another layer nothing shows'); wall.layers.set(0);
  whole.visible = false; assert.equal(stands(wall, scene), false); whole.visible = true; campus.remove(tile); assert.equal(stands(wall, scene), false, 'gone from memory'); assert.equal(stands(new THREE.Mesh(), scene), false);
});
