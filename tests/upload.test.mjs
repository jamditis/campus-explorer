// What goes to the graphics chip, and when (viewer/upload.js): in steps, before a tile is shown.
import test from 'node:test'; import assert from 'node:assert/strict';
import { THREE, campus, glb, levelsOf } from './world-rig.mjs'; import { fakeGl } from './fake-gl.mjs';
const { createLine, createUpload, STEP, REST } = await import('../viewer/upload.js');
const sleep = ms => new Promise(r => setTimeout(r, ms));

test('things leave the line in their order, a step holds no more than its bytes, and a larger one goes alone', async () => {
  const steps = [], line = createLine(t => t.cost, s => steps.push(s.map(t => t.id))), through = [];
  const things = list => list.map(([id, cost]) => ({ id, cost }));
  line.add(things([['a', 2], ['b', 2], ['c', 3], ['big', 9]])).then(() => through.push('first')); line.add(things([['d', 1], ['there', 0], ['e', 4]])).then(() => through.push('second'));
  line.step(4); assert.deepEqual(steps, [['a', 'b']]);
  line.step(4); assert.deepEqual(steps.at(-1), ['c'], 'the big one waits for a step of its own');
  await null; assert.deepEqual(through, []);
  line.step(4); assert.deepEqual(steps.at(-1), ['big']); await null; assert.deepEqual(through, ['first']);
  line.step(4); line.step(4); assert.deepEqual(steps.slice(-2), [['d'], ['e']], 'what the chip has does not go');
  await null; assert.deepEqual(through, ['first', 'second']); assert.equal(line.length, 0); line.step(4); assert.equal(steps.length, 5);
});

test('a job that nobody waits for makes room, and one that cannot be sent holds up nothing', async () => {
  const steps = [], line = createLine(() => 1, s => { steps.push(s); if (s[0] === 'bad') throw new Error('no'); }), out = []; let wanted = true;
  const warn = console.warn; console.warn = () => {};
  try {
    line.add(['a', 'b', 'c'], () => wanted).then(() => out.push('gone')); line.add(['bad']).then(() => out.push('bad')); line.add(['d']).then(() => out.push('d')); line.add([]).then(() => out.push('empty'));
    line.step(2); wanted = false; line.step(1); await null; assert.deepEqual(steps, [['a', 'b'], ['bad']]); assert.deepEqual(out, ['gone', 'bad']);
    line.step(1); await null; assert.deepEqual(steps.at(-1), ['d']); assert.deepEqual(out, ['gone', 'bad', 'd', 'empty']);
  } finally { console.warn = warn; }
  line.add(['x']).then(() => out.push('x')); line.clear(); await null; assert.equal(out.at(-1), 'x'); assert.equal(line.length, 0);
});

/** A renderer of three.js that sends to nowhere, and the app's part that upload.js takes. */
function rig() {
  const f = fakeGl(), on = {}, renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl });
  const app = { renderer, covered: false, on(n, g) { (on[n] ??= []).push(g); }, emit(n) { for (const g of on[n] ?? []) g(); } };
  const take = () => { const n = f.sent.buffers + f.sent.pictures; f.sent.buffers = f.sent.pictures = 0; return n; };
  return { ...f, renderer, app, take, upload: createUpload(app) };
}
const picture = (n, data = new Uint8Array(n * n * 4)) => Object.assign(new THREE.DataTexture(data, n, n), { needsUpdate: true });
const blob = n => { const g = new THREE.BufferGeometry(); for (const [k, s] of [['position', 3], ['normal', 3], ['uv', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * s), s)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(n), 1)); return g; };
const bytes = n => n * 36;
/** The clock of upload.js in the hands of the test: pass(ms) lets time go by, and its timers run on the way; in busy(ms) none has its turn. Beside them no time passes, however slow the machine is. */
function clock(t) {
  let now = 1000; t.mock.method(performance, 'now', () => now); t.mock.timers.enable({ apis: ['setTimeout'] });
  return { pass(ms) { for (let i = 0; i < ms; i++) { now++; t.mock.timers.tick(1); } }, busy(ms) { now += ms; } };
}

test('all that a tile draws is on the chip before, and its first picture sends nothing', async () => {
  const { app, renderer, upload, take, sent } = rig(), root = new THREE.Group(), map = picture(64), shape = blob(300);
  const copies = new THREE.InstancedMesh(blob(30), new THREE.MeshStandardMaterial({ map }), 50); copies.setColorAt(0, new THREE.Color());
  const two = blob(60); two.addGroup(0, 30, 0); two.addGroup(30, 30, 1);
  const hidden = new THREE.Mesh(blob(90), new THREE.MeshStandardMaterial()); hidden.visible = false; hidden.position.set(1e4, 0, 0);
  root.add(new THREE.Mesh(shape, new THREE.MeshStandardMaterial({ map })), new THREE.Mesh(shape, new THREE.MeshStandardMaterial()), copies, new THREE.Mesh(two, [new THREE.MeshStandardMaterial(), new THREE.MeshBasicMaterial()]), hidden);
  root.children[0].castShadow = true; root.visible = false; // as a level waits
  const into = new THREE.WebGLRenderTarget(4, 4); renderer.setRenderTarget(into); renderer.info.render.triangles = 77; take();
  await upload.send(root, [map]);
  assert.equal(take(), 64 * 64 * 4 + bytes(300) + bytes(30) + 50 * 64 + copies.instanceColor.array.byteLength + bytes(60) + bytes(90), 'each once');
  assert.ok(sent.programs <= 3, 'one plain program, one for copies, one for copies with colours: none of the tile\'s own');
  assert.equal(renderer.getRenderTarget(), into); assert.equal(renderer.info.render.triangles, 77); assert.equal(hidden.visible, false); assert.ok(root.children.every(o => o.frustumCulled && o.parent === root));
  renderer.setRenderTarget(null); renderer.shadowMap.enabled = true; root.visible = hidden.visible = true; root.children.forEach(o => { o.frustumCulled = false; });
  const scene = new THREE.Scene(), sun = new THREE.DirectionalLight(); sun.castShadow = true; scene.add(sun, root); const n = sent.draws.length;
  renderer.render(scene, new THREE.PerspectiveCamera()); assert.equal(sent.draws.length - n, 7, 'five meshes, one of them twice for its two materials, and a shadow'); assert.equal(take(), 0);
  await upload.send(root, [map]); assert.equal(take(), 0, 'nor again');
  app.emit('drawn');
});

test('a view that moves sends a step after each picture; one that rests or sleeps goes on by the clock', async t => {
  const { pass } = clock(t), { app, upload, take } = rig(), root = new THREE.Group(), n = Math.floor(STEP / 4 / 36), four = 4 * bytes(n);
  for (let i = 0; i < 24; i++) root.add(new THREE.Mesh(blob(n), new THREE.MeshBasicMaterial())); // four in a step
  let through = false; app.emit('drawn'); upload.send(root).then(() => { through = true; });
  pass(20); assert.equal(take(), 0, 'after the next picture');
  for (let i = 0; i < 2; i++) { app.emit('drawn'); assert.equal(take(), four); }
  pass(99); assert.equal(take(), 0, 'the view may still move'); pass(1); await null; assert.equal(take(), 4 * four, 'no picture for a while: all that is left, in one step'); assert.ok(4 * four <= REST); assert.ok(through);
});

test('where a picture takes so long that the page has no time between two, as much goes after each as at rest', t => {
  const { busy } = clock(t), { app, upload, take } = rig(), root = new THREE.Group(), n = Math.floor(STEP / 4 / 36), one = bytes(n);
  for (let i = 0; i < 40; i++) root.add(new THREE.Mesh(blob(n), new THREE.MeshBasicMaterial())); // four in a step, sixteen at rest
  app.emit('drawn'); upload.send(root); app.emit('drawn'); assert.equal(take(), 4 * one); busy(60); app.emit('drawn'); assert.equal(take(), 4 * one); busy(110); app.emit('drawn'); assert.equal(take(), 16 * one); app.emit('drawn'); assert.equal(take(), 4 * one);
});

test('under a cover all goes at once', async () => {
  const { app, upload, take } = rig(), root = new THREE.Group(); app.covered = true; app.emit('drawn');
  for (let i = 0; i < 8; i++) root.add(new THREE.Mesh(blob(1e5), new THREE.MeshBasicMaterial()));
  const through = upload.send(root); assert.equal(take(), 8 * bytes(1e5)); await through;
});

test('many little meshes are more than one step: they are much work', t => {
  clock(t); const { app, upload, sent } = rig(), root = new THREE.Group(); for (let i = 0; i < 300; i++) root.add(new THREE.Mesh(blob(3), new THREE.MeshBasicMaterial()));
  app.emit('drawn'); upload.send(root); app.emit('drawn'); assert.equal(sent.draws.length, 128);
});

test('a lost context holds up nobody, and what was there goes again when it is back', async () => {
  const f = rig(), root = new THREE.Group().add(new THREE.Mesh(blob(300), new THREE.MeshBasicMaterial())), map = picture(8); let gone = 0; map.onUpdate = () => { gone++; };
  f.lose(); await f.upload.send(root, [map]); assert.equal(f.take(), 0); assert.equal(gone, 0, 'the picture stays on the page');
  f.back(); await f.upload.send(root, [map]); assert.equal(f.take(), bytes(300) + 256); assert.equal(gone, 1);
  f.lose(); f.back(); await f.upload.send(root, [map]); assert.equal(f.take(), bytes(300) + 256);
});

test('a tile takes the place of a level when the chip has all of it', async () => {
  const f = fakeGl(), renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl }), box = new THREE.BoxGeometry(1, 1, 1, 40, 40, 40), tiles = [], files = {}, hall = (i, name) => glb({ box, parts: [{ name, at: [i * 160, 5, 0], size: [40, 10, 40] }] });
  for (let i = 0; i < 12; i++) { const t = `t_${i}.glb`; tiles.push({ file: t, center: [i * 160, 0] }); files[t] = hall(i, 'hall'); }
  const levels = levelsOf(tiles, files, (k, t, name) => hall(t.center[0] / 160, name));
  const { app, world, close } = await campus({ files, tiles, levels, renderer, profile: 'lite' }), { camera } = app, look = () => { f.sent.buffers = 0; renderer.render(app.scene, camera); return f.sent.buffers; };
  try {
    camera.position.set(800, 300, 900); camera.lookAt(800, 0, 0); camera.updateMatrixWorld(); const late = world.tiles[9], low = () => late.square.files.some(f => f.root?.visible); world.updateLevels(); assert.ok(!late.root && low());
    assert.equal(look(), 0, 'what is in was there before the first picture: tiles and levels');
    let joined = null; app.on('tile', ({ tile }) => { if (tile === late) joined = look(); }); f.sent.draws.length = 0; camera.position.set(1440, 2, 0); app.emit('drawn'); app.emit('camera');
    for (let i = 0; i < 1000 && f.sent.draws.length < 1; i++) { assert.ok(low() && !late.root); await sleep(2); }
    for (let i = 0; i < 1000 && joined === null; i++) await sleep(5);
    assert.equal(joined, 0); assert.ok(late.root.visible && !low());
  } finally { close(); }
});
