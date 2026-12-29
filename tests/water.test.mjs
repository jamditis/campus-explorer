import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
import { N, REACH, LAYERS, GUST, wavePicture, layAt, slopeIn, waterRate } from '../viewer/water-math.js';
const { createWater } = await import('../viewer/water.js');

const waves = wavePicture(), at = (i, j, c) => waves[4 * ((j & (N - 1)) * N + (i & (N - 1))) + c];
test('the square of waves is level in the mean, uses its bits, and is the same each time', () => {
  assert.equal(waves.length, 4 * N * N); assert.deepEqual(wavePicture(32), wavePicture(32));
  for (const c of [0, 1]) {
    let sum = 0, two = 0; for (let i = c; i < waves.length; i += 4) { sum += waves[i]; two += waves[i] ** 2; } const mean = sum / N / N, off = Math.sqrt(two / N / N - mean ** 2);
    assert.ok(Math.abs(mean - 127.5) < 0.6, `mean ${mean}`); assert.ok(Math.abs(off - 255 / (2 * REACH)) < 0.5, `one deviation of slope is ${off} steps`);
  }
});
test('it repeats without a seam', () => {
  const step = (i, c) => { let d = 0; for (let k = 0; k < N; k++) d += Math.abs(at(i + 1, k, c) - at(i, k, c)) + Math.abs(at(k, i + 1, c) - at(k, i, c)); return d / 2 / N; };
  for (const c of [0, 1, 2]) { let mean = 0; for (let i = 0; i < N - 1; i++) mean += step(i, c) / (N - 1); assert.ok(step(N - 1, c) < 1.35 * mean, `channel ${c}: ${step(N - 1, c)} over the edge, ${mean} inside`); }
});
test('the layers run with the wind, each at its speed, and no two repeat together', () => {
  for (const way of [[1, 0], [-0.6, 0.8]]) for (const l of [...LAYERS, GUST]) {
    const [c, s, x0] = layAt(l, way, 10), [, , x1] = layAt(l, way, 10.5), run = 0.5 * l.speed, to = [c, s].map(v => v * l.side), across = to[0] * way[0] + to[1] * way[1];
    assert.ok(Math.abs(Math.hypot(...to) - 1) < 1e-9); assert.ok(across > 0.7, 'mostly with the wind'); // the place of a wave after half a second: `run` metres on along its own way
    assert.ok(Math.abs(((run / l.side + x1 - x0) % 1 + 1.5) % 1 - 0.5) < 1e-9);
  }
  for (const a of LAYERS) for (const b of LAYERS) if (a.side > b.side) for (let k = 1; k < 6; k++) assert.ok(Math.abs(a.side * k / b.side - Math.round(a.side * k / b.side)) > 0.02 || k > 4, `${a.side} and ${b.side}`);
});
test('more wind, steeper waves; a calm lake is nearly a mirror', () => { assert.ok(slopeIn(0) < 0.03); assert.ok(slopeIn(4) > 2 * slopeIn(0) && slopeIn(12) > slopeIn(4)); assert.equal(slopeIn(40), slopeIn(18)); assert.equal(slopeIn(-1), slopeIn(0)); });
test('a still view is drawn again only for water whose waves one can see', () => { assert.deepEqual([waterRate(1, false), waterRate(60, false), waterRate(60, true)], [0, 24, 15]); });

const uniform = value => ({ value }), woods = { canopyMap: uniform(null), canopyBox: uniform(new THREE.Vector4(0, 0, 1, 1)), canopyOn: uniform(1) };
/** A lake 40 m wide at (x, z) in a tile of its own. */
function lake(x, z) { const root = new THREE.Group(), mesh = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial()); mesh.position.set(x, 0, z); root.add(mesh); root.updateMatrixWorld(true); return { root, mesh }; }
const eye = (z, y = 5) => { const c = new THREE.PerspectiveCamera(50, 1.5, 0.1, 9000); c.position.set(0, y, z); c.lookAt(0, 0, 0); c.updateMatrixWorld(true); return c; };

test('each part of the water\'s shader finds its place in three.js, and the square of waves comes after the first picture', async () => {
  let asked = 0; const water = createWater(woods, () => asked++), { mesh } = lake(0, 0), lib = THREE.ShaderLib.standard; water.dress(mesh.material); assert.equal(mesh.material.userData.tp, 'water');
  const sh = { uniforms: {}, vertexShader: lib.vertexShader, fragmentShader: lib.fragmentShader }; mesh.material.onBeforeCompile(sh);
  for (const word of ['varying vec3 vWaPos', 'vWaPos = (modelMatrix']) assert.ok(sh.vertexShader.includes(word), word);
  for (const word of ['uniform sampler2D waMap', 'vec4 wxCrown(', 'waUp = normalize(vec3(-g.x', 'if (waUp.y < 1.0) normal', 'geometryNormal = normalize(', 'texture2D(canopyMap, at)']) assert.ok(sh.fragmentShader.includes(word), word);
  for (const n of ['waMap', 'waLay', 'waGust', 'waSlope', 'waTime', 'canopyMap', 'canopyBox', 'canopyOn', 'wxWoods', 'wxMat']) assert.ok(sh.uniforms[n], n);
  const t = water.uniforms.waMap.value; assert.equal(t.image.width, 1, 'level until the waves are made'); for (let i = 0; i < 200 && !asked; i++) await new Promise(r => setTimeout(r, 10));
  assert.equal(asked, 1); assert.deepEqual([t.image.width, t.image.data.length], [N, 4 * N * N]);
});
test('water that is far, behind the eye, hidden, behind a building or gone asks for no picture', () => {
  const water = createWater(woods), { root, mesh } = lake(0, 0); assert.equal(water.rate(eye(60), 900, false), 0); water.add(root, mesh); water.add(root, mesh); assert.equal(water.count, 1);
  assert.equal(water.rate(eye(60), 900, false), 24); assert.equal(water.rate(eye(60), 900, true), 15); assert.equal(water.rate(eye(8000), 900, false), 0);
  const away = eye(60); away.lookAt(0, 5, 200); away.updateMatrixWorld(true); assert.equal(water.rate(away, 900, false), 0); assert.equal(water.rate(eye(60), 900, false, () => true, performance.now() + 1e5), 0);
  root.visible = false; assert.equal(water.rate(eye(60), 900, false, undefined, performance.now() + 2e5), 0); root.visible = true; water.forget(root); assert.equal(water.rate(eye(60), 900, false), 0);
});
test('the waves go on with the clock, never back, and turn only when the wind turns far', () => {
  const water = createWater(woods), lay = () => water.uniforms.waLay.value.map(v => v.toArray()); water.flow(100, { speed: 3, way: [1, 0] }); const a = lay(); water.flow(100, { speed: 3, way: [1, 0] }); assert.deepEqual(lay(), a);
  water.flow(100.5, { speed: 9, way: [0.95, 0.31] }); const b = lay(); assert.deepEqual(b.map(v => v.slice(0, 2)), a.map(v => v.slice(0, 2))); assert.notDeepEqual(b, a); assert.equal(water.uniforms.waSlope.value, slopeIn(9));
  water.flow(20, { speed: 9, way: [1, 0] }); assert.deepEqual(lay(), b, 'a clock set back does not turn the waves back'); water.flow(20, { speed: 9, way: [0, 1] }); assert.notDeepEqual(lay()[0].slice(0, 2), b[0].slice(0, 2));
});
