import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compileGently, compileReady, unseen } from '../viewer/compile.js';

// A renderer stand-in: compile returns the materials still compiling; properties.get gives each one's program.
function stand(programs, { throws = false } = {}) {
  const props = new Map(Object.entries(programs));
  return {
    compile() { if (throws) throw new Error('lost context'); return new Set(props.keys()); },
    properties: { get: m => props.get(m) ?? {} },
    drop(m) { props.delete(m); },
  };
}
const steps = () => { const q = []; return { wait: f => q.push(f), run: () => { while (q.length) q.shift()(); }, once: () => q.splice(0).forEach(f => f()), q }; };

test('resolves once every program is ready', async () => {
  let ready = false;
  const r = stand({ a: { currentProgram: { isReady: () => true } }, b: { currentProgram: { isReady: () => ready } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 });
  assert.equal(s.q.length, 1, 'still waiting on b');
  ready = true; s.run();
  assert.equal(await p, 0);
});

test('#222: a material whose program has gone (tile unloaded) settles instead of throwing in the timer', async () => {
  const r = stand({ a: { currentProgram: { isReady: () => false } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 });
  r.drop('a'); // properties.get now gives an empty object: no currentProgram
  s.run();
  assert.equal(await p, 0);
  const broken = stand({ a: { currentProgram: { isReady: () => { throw new TypeError('gone'); } } } });
  assert.equal(await compileReady(broken, {}, {}, null, { wait: s.wait, now: () => 0 }), 0);
});

test('settles after the time limit with the count still compiling, and on a failed compile', async () => {
  let t = 0;
  const r = stand({ a: { currentProgram: { isReady: () => false } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: f => { t += 10; s.wait(f); }, now: () => t, limit: 50 });
  s.run();
  assert.equal(await p, 1);
  assert.equal(await compileReady(stand({}, { throws: true }), {}, {}), 0);
});

test('two sets of lights compiled in one task: each promise waits for its own programs', async () => {
  // three.js keeps one current program a material: the second compile replaces the first one's. Before each call held
  // its own, the night's promise was settled by the day's programs, and the first night frame hung the page.
  let now = 'night';
  const linked = { day: true, night: false }, material = {};
  const program = set => ({ isReady: () => linked[set] }), props = new Map([[material, {}]]);
  const r = { compile() { props.get(material).currentProgram = program(now); return new Set([material]); }, properties: { get: m => props.get(m) } };
  const s = steps(), at = {}, settled = [];
  at.night = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 }).then(n => { settled.push('night'); return n; });
  now = 'day';
  at.day = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 }).then(n => { settled.push('day'); return n; });
  await at.day; s.once(); await Promise.resolve();
  assert.deepEqual(settled, ['day'], 'the night is still compiling');
  linked.night = true; s.once();
  assert.equal(await at.night, 0);
});

test('a program thrown away meanwhile (three.js frees one no material uses) is not waited for', async () => {
  const program = { isReady: () => false, usedTimes: 1 }, r = stand({ a: { currentProgram: program } }), s = steps();
  const p = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 });
  program.usedTimes = 0; s.once();
  assert.equal(s.q.length, 0, 'no further wait');
  assert.equal(await p, 0);
});

test('`into`: the compile sees the target the scene will be drawn into, and the renderer gets its own back', async () => {
  const seen = [], into = { composer: true };
  let target = 'screen';
  const r = throws => ({ getRenderTarget: () => target, setRenderTarget: t => { target = t; },
    compile() { seen.push(target); if (throws) throw new Error('lost context'); return new Set(); }, properties: { get: () => ({}) } });
  await compileReady(r(false), {}, {}, null, { into });
  assert.deepEqual([seen.at(-1), target], [into, 'screen']);
  await compileReady(r(false), {}, {}, null, { into: null }); // no composer: the scene goes to the page's canvas
  assert.deepEqual([seen.at(-1), target], [null, 'screen']);
  await compileReady(r(true), {}, {}, null, { into });
  assert.equal(target, 'screen', 'put back when the compile throws');
});

test('what a shadow map is drawn with is compiled for the lights of the scene, as three.js draws it: the picture builds no shader again', async () => {
  const { THREE } = await import('./world-rig.mjs'), { fakeGl } = await import('./fake-gl.mjs'), { shadeOf } = await import('../viewer/compile.js');
  const f = fakeGl(), renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100); renderer.shadowMap.enabled = true;
  const sun = new THREE.DirectionalLight(); sun.castShadow = true; sun.position.set(3, 9, 4); scene.add(sun, sun.target, new THREE.HemisphereLight()); scene.fog = new THREE.Fog(0xffffff, 1, 90);
  const wall = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide })); wall.castShadow = wall.receiveShadow = true; wall.position.z = -5; scene.add(wall);
  const shade = new THREE.Mesh(wall.geometry, new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide })), one = new THREE.WebGLRenderTarget(1, 1), n = () => f.sent.programs;
  await compileReady(renderer, scene, camera, scene, { into: null }); const walls = n(); await compileReady(renderer, new THREE.Group().add(shade), camera, shadeOf(scene), { into: one }); assert.equal(n(), walls + 1);
  renderer.render(scene, camera); assert.equal(n(), walls + 1); assert.ok(f.sent.draws.length >= 2); // the wall in the map and in the picture
});

test('behind a film new shaders are built two at a time, and a kind that is known asks for none', async () => {
  const mesh = name => ({ material: { type: 'MeshStandardMaterial', name } }), programs = [], calls = [], shared = { brick2: 'brick' };
  const renderer = {
    info: { programs }, properties: { get: () => ({ currentProgram: { isReady: () => true } }) },
    compile(list) { const names = []; list.traverse(o => { const n = o.material.name, p = shared[n] ?? n; names.push(n); if (!programs.includes(p)) programs.push(p); }); calls.push(names); return new Set(names); },
  };
  const root = names => ({ traverse: f => names.map(mesh).forEach(f) }), known = new Set(), had = []; const pause = async () => { had.push(programs.length); };
  await compileGently(renderer, root(['brick', 'brick2', 'roof', 'brick', 'glass', 'lawn', 'kerb']), {}, { traverseVisible() {} }, { known, pause, now: () => 0 });
  assert.deepEqual(had, [2, 4], 'brick2 wears the shader of brick and costs no pause'); assert.deepEqual(calls[0], ['brick', 'brick']);
  calls.length = had.length = 0; await compileGently(renderer, root(['roof', 'glass', 'roof']), {}, { traverseVisible() {} }, { known, pause, now: () => 0 });
  assert.deepEqual(calls, [['roof', 'glass', 'roof']]); assert.deepEqual(had, []);
});

test('of what comes later only the meshes whose shader nothing before asked for are compiled, one for each', () => {
  const mesh = (name, key, more = {}) => ({ material: { type: 'MeshStandardMaterial', name, customProgramCacheKey: () => key, side: 0, alphaTest: 0, ...more }, geometry: { attributes: { color: { itemSize: 4 } } } });
  const of = (...all) => ({ traverse: f => all.forEach(f) }), got = list => { const out = []; list.traverse(o => out.push(o)); assert.equal(out.length, list.size); return out; }, seen = new Set();
  const roof = mesh('roof', 'flat'), page = mesh('roof', 'flat_part'), hand = mesh('roof', 'flat'), glass = mesh('roof', 'flat', { transparent: true });
  assert.deepEqual(got(unseen(of({ material: null }, page), seen)), [page]); assert.deepEqual(got(unseen(of(page, hand, roof, glass), seen)), [hand, glass], 'a hand of a clock beside the page of its roof'); assert.equal(unseen(of(roof, page), seen).size, 0);
});
