import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';
import { sheds } from '../viewer/treecards-math.js';
import { SWAP, SWAP_S, swapBand } from '../viewer/treelod-math.js';

// the page's import map, for the modules that draw
register('./three-hook.mjs', import.meta.url);
globalThis.requestIdleCallback = f => setImmediate(f);
const THREE = await import('three'), { createGrownTrees } = await import('../viewer/growntrees.js');

test('a tree is its card until its form has grown, comes in over it, and goes over to it and back where it crosses the distance', async ctx => {
  let now = 1000; ctx.mock.method(performance, 'now', () => now); // the clock goes on by a frame with each tick, however long the machine takes for it
  const scene = new THREE.Scene(), wait = ms => new Promise(f => setTimeout(f, ms)); let fresh = 0;
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } };
  const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene, look }, f => { if (f) fresh++; pick(d); }); g.set({ lite: true, bareNear: 50 });
  const t = { name: 'RedMaple', age: 'young', seed: 22, key: 'RedMaple_young_22', sheds: true, down: 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 };
  let d = 30, card = 0; const pick = (at, cut = false) => { d = at; g.begin({ leaf: SWAP.lite, wood: swapBand('lite', 0) }); g.ask(t, d, true); g.put(t, d, cut); g.end(); }, tick = () => { now += 1000 / 60; return g.tick(() => { card++; }); };
  const drawn = () => scene.children.filter(o => o.visible && o.count).length;
  pick(30); assert.equal(t.inLeaf, 0); assert.equal(drawn(), 0);
  for (let i = 0; i < 600 && !fresh; i++) { await wait(10); tick(); } assert.equal(fresh, 1, 'the shadows are drawn once more when it is there');
  assert.ok(t.inLeaf > 0 && t.inLeaf < 0.1, `it begins as its card: ${t.inLeaf}`); assert.equal(drawn(), 2, 'its wood and its leaves');
  const go = to => { const from = now; let was = t.inLeaf, n = 0; while (t.inLeaf !== to && n++ < 200) { tick(); assert.ok(to ? t.inLeaf >= was : t.inLeaf <= was); was = t.inLeaf; } return (now - from) / 1000; };
  let s = go(1); assert.ok(s > 0.9 * SWAP_S && s < SWAP_S + 0.05, `${s} s`); assert.ok(card > 5, 'its card has followed'); pick(30); assert.equal(drawn(), 2); assert.equal(tick(), 0, 'and nothing moves any more');
  pick(SWAP.lite.at + 1); assert.equal(t.toLeaf, 1, 'not yet'); pick(SWAP.lite.at + 2); assert.equal(t.toLeaf, 0); assert.equal(t.inLeaf, 1, 'its meshes draw it on until they are gone');
  s = go(0); assert.ok(s > 0.9 * SWAP_S && s < SWAP_S + 0.05, `${s} s`); pick(SWAP.lite.at + 2); assert.equal(drawn(), 0);
  pick(SWAP.lite.at - 1); assert.equal(t.inLeaf, 0); pick(SWAP.lite.at - 2, true); assert.equal(t.inLeaf, 1, 'the eye has come from elsewhere: it is there at once'); assert.equal(drawn(), 2);
  assert.equal(g.stats.near, 1); assert.equal(g.stats.waiting, 0);
});

test('while the leaves come down only the kinds in reach have both their shapes in memory, and the others get their bare wood when the leaves are gone', async () => {
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, wait = ms => new Promise(f => setTimeout(f, ms));
  const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, () => {}); g.set({ lite: false, bareNear: 70, keep: 0 });
  const tree = seed => ({ name: 'RedMaple', age: 'young', seed, key: `RedMaple_young_${seed}`, sheds: true, down: 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 });
  const near = tree(22), gone = tree(23), pick = list => { g.begin({ leaf: SWAP.medium, wood: SWAP.medium }); for (const t of list) { g.ask(t, 30, true); g.put(t, 30, true); } g.end(); };
  const settled = async (list, most) => { for (let i = 0, still = 0; i < 1500 && still < 20; i++) { await wait(5); g.tick(() => {}); pick(list); assert.ok(g.stats.sets <= most, `${g.stats.sets} sets`); still = g.stats.waiting ? 0 : still + 1; } return g.stats.sets; };
  assert.equal(await settled([near, gone], 2), 2, 'both in leaf');
  g.setBare(0, true); assert.equal(await settled([near], 3), 3, 'the wood of the one that stands in reach');
  g.setBare(1, true); assert.equal(await settled([near], 2), 2, 'both without leaves'); assert.ok(gone.form.sets.bare && !gone.form.sets.leaf);
  g.setBare(0.5, false); assert.equal(await settled([near], 3), 3); g.setBare(0, false); assert.equal(await settled([near], 2), 2); assert.ok(gone.form.sets.leaf && !gone.form.sets.bare);
});

test('no function of the trees or the weather is called before it is there, in the leaves, the wood and the cards', async () => {
  // three draws nothing of a mesh whose shader does not compile
  const { joinChunks } = await import('../viewer/weather-glsl.js'), { leafMaterial, leafDepth } = await import('../viewer/leaves.js'), { woodMaterial, woodDepth } = await import('../viewer/growntrees.js'), { cardMaterial } = await import('../viewer/treecards.js');
  const chunk = { ...THREE.ShaderChunk }; joinChunks(chunk); const whole = s => s.replace(/^[ \t]*#include +<([\w\d./]+)>/gm, (_, n) => whole(chunk[n]));
  const meta = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url), 'utf8')), sway = { time: { value: 0 }, k: { value: 1 }, wind: { value: 1 } }, sun = { value: new THREE.Vector3(0, 1, 0) }, map = new THREE.Texture();
  const bare = map, maps = { cover: map, tone: map, open: map };
  const all = { leaves: leafMaterial(map, { sway }), 'shade of the leaves': leafDepth(map), wood: woodMaterial({ barkWood: m => m, swayUniforms: sway }), 'shade of the wood': woodDepth(), cards: cardMaterial(meta, maps, sun), 'cards that can stand bare': cardMaterial(meta, maps, sun, { bare }), 'shade of the cards': cardMaterial(meta, maps, sun, { depth: true, bare }) };
  for (const [name, m] of Object.entries(all)) {
    const { vertexShader, fragmentShader } = THREE.ShaderLib[m.isMeshDepthMaterial ? 'depth' : 'standard'], sh = { uniforms: {}, vertexShader, fragmentShader }; m.onBeforeCompile(sh, null);
    for (const side of [sh.vertexShader, sh.fragmentShader]) {
      const text = whole(side).replace(/\/\/.*$/gm, '').replace(/\/\*[^]*?\*\//g, ''), seen = new Set();
      for (const [, type, f] of text.matchAll(/(?:\b(bool|float|vec[234]|void) +)?\b((?:wx|tree|leaf|card|limb)[A-Z]\w*) *\((?! *\))/g)) { if (!seen.has(f)) assert.ok(type, `${name}: ${f} is called before it is declared`); seen.add(f); }
    }
    for (const u of new Set([...`${sh.vertexShader}${sh.fragmentShader}`.matchAll(/uniform \w+ ((?:card|leaf|tree|sway)\w+)/g)].map(m => m[1]))) assert.ok(sh.uniforms[u], `${name}: nothing sets ${u}`);
  }
});

test('leaves and cards blend only into a target with samples: many GPUs draw nothing that blends into the floats of the minimap', async () => {
  const { readTarget, TARGET, cardMaterial } = await import('../viewer/treecards.js'), { leafMaterial } = await import('../viewer/leaves.js');
  const map = new THREE.Texture(), meta = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url), 'utf8')), mats = [leafMaterial(map), cardMaterial(meta, { cover: map, tone: map, open: map }, { value: new THREE.Vector3() })];
  const draw = (target, m) => readTarget({ getRenderTarget: () => target, getContextAttributes: () => ({ antialias: true }), domElement: { height: 600 } }, null, null, null, m);
  for (const m of mats) {
    draw({ height: 256, samples: 0 }, m); assert.equal(m.blending, THREE.NoBlending); assert.equal(TARGET.value.y, 1);
    draw(null, m); assert.equal(m.blending, THREE.CustomBlending, 'on the page its alpha stays 1'); assert.equal(TARGET.value.y, 4); draw({ height: 256, samples: 2 }, m); assert.equal(m.blending, THREE.CustomBlending);
  }
  readTarget({ getRenderTarget: () => null, getContextAttributes: () => null, domElement: { height: 600 } }, null, null, null, mats[0]); assert.equal(TARGET.value.y, 1, 'a chip that has just gone says nothing, and the frame under way ends');
  const wood = new THREE.MeshStandardMaterial(); draw({ height: 256, samples: 0 }, wood); assert.equal(wood.blending, THREE.NormalBlending); draw({ height: 256, samples: 0 }, new THREE.BufferGeometry()); // three.js hands a shadow's geometry over here
});

test('changed places reach the GPU before the next picture: three.js uploads once a frame number, and a shadow pass has used up the next one', async () => {
  const { upload } = await import('../viewer/treecards.js'), renderer = { info: { render: { frame: 7 } } }, a = new THREE.InstancedBufferAttribute(new Float32Array(40), 4);
  upload(renderer, [a], 3); assert.equal(renderer.info.render.frame, 8); assert.deepEqual(a.updateRanges, [{ start: 0, count: 12 }]); assert.equal(a.version, 1);
  upload(renderer, [a], 2); assert.deepEqual(a.updateRanges, [{ start: 0, count: 12 }], 'one range, not one more each time, and it holds what no picture has fetched yet');
  a.clearUpdateRanges(); upload(renderer, [a], 2); assert.deepEqual(a.updateRanges, [{ start: 0, count: 8 }], 'after a picture only what is new');
  for (const f of ['../trees.js', '../viewer/growntrees.js']) assert.ok(!/addUpdateRange/.test(readFileSync(new URL(f, import.meta.url), 'utf8')), `${f} sends by upload()`);
});

test('shapes that no tree needs stay while there is room for them, and wood that the leaves still hide asks for no new picture', async () => {
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, wait = ms => new Promise(f => setTimeout(f, ms)); let fresh = 0;
  const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, f => { if (f) fresh++; }); g.set({ lite: false, bareNear: 70 });
  const t = { name: 'RedMaple', age: 'young', seed: 22, key: 'RedMaple_young_22', sheds: true, down: 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 };
  const settled = async done => { for (let i = 0; i < 1000 && !done(); i++) { await wait(5); g.tick(() => {}); g.begin({ leaf: SWAP.medium, wood: SWAP.medium }); g.ask(t, 30, true); g.put(t, 30, true); g.end(); } assert.ok(done()); };
  await settled(() => t.form?.sets.leaf?.on); assert.equal(fresh, 1); g.setBare(0, true); await settled(() => t.form.sets.bare?.on); assert.equal(fresh, 1, 'it stands behind the leaves'); assert.equal(g.busy, false);
  const { leaf, bare } = t.form.sets; g.setBare(1, true); assert.equal(t.form.sets.leaf, leaf); g.setBare(0, false); assert.equal(t.form.sets.bare, bare, 'the next snow finds it'); assert.equal(g.busy, false);
  g.set({ lite: false, bareNear: 70, keep: leaf.bytes + 1 }); g.setBare(1, true); assert.equal(t.form.sets.leaf, null, 'no room for both'); assert.equal(t.form.sets.bare, bare);
});

test('before a snow the bare wood in reach comes with no picture drawn between, and no leaves grow that are about to fall', async () => {
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, wait = ms => new Promise(f => setTimeout(f, ms)); let fresh = 0;
  const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, f => { if (f) fresh++; }); g.set({ lite: false, bareNear: 70 }); g.setBare(0, true);
  const list = [22, 23, 24, 25].map(seed => ({ name: 'RedMaple', age: 'young', seed, key: `RedMaple_young_${seed}`, sheds: true, down: 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 }));
  g.begin({ leaf: SWAP.medium, wood: SWAP.medium }); for (const t of list) { g.ask(t, 30, true); g.put(t, 30, true); } g.end(); // one pick, and no frame after it
  assert.equal(g.busy, true); for (let i = 0; i < 600 && g.busy; i++) await wait(5); assert.equal(g.busy, false); await wait(30);
  assert.equal(fresh, 0); assert.ok(list.every(t => t.form.sets.bare.on && !t.form.sets.leaf));
});

test('the snow waits for the trees that lose their leaves and not for the evergreens, which stand in it as their cards till they have grown', async () => {
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, wait = ms => new Promise(f => setTimeout(f, ms));
  const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, () => {}); g.set({ lite: false, bareNear: 70 }); g.setBare(0, true);
  const tree = (name, seed) => ({ name, age: 'young', seed, key: `${name}_young_${seed}`, sheds: sheds(name), down: 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 });
  const pines = [1, 2, 3].map(i => tree('WhitePine', i)), maple = tree('RedMaple', 22), pick = () => { g.begin({ leaf: SWAP.medium, wood: SWAP.medium }); for (const [i, t] of [...pines, maple].entries()) { g.ask(t, 20 + 10 * i, true); g.put(t, 20 + 10 * i, true); } g.end(); };
  pick(); assert.equal(g.busy, true); for (let i = 0; i < 600 && g.busy; i++) await wait(5); assert.equal(g.busy, false);
  assert.ok(maple.form.sets.bare?.on); assert.ok(pines.filter(t => t.form.sets.leaf).length <= 1, 'the maple went first');
  for (let i = 0; i < 1000 && !pines.every(t => t.form.sets.leaf?.on); i++) { await wait(5); g.tick(() => {}); } assert.ok(pines.every(t => t.form.sets.leaf?.on), 'then the pines');
});

test('in the season a kind grows only what its trees wear: bare wood in winter, leaves in summer, both only on the days between, and the evergreens keep theirs', async () => {
  const { seasonAt, dayOf } = await import('../viewer/season-math.js'), look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, wait = ms => new Promise(f => setTimeout(f, ms));
  for (const [day, maple, oak] of [[dayOf(12, 23), 'bare', 'bare'], [dayOf(6, 21), 'leaf', 'leaf'], [dayOf(4, 17), 'leaf bare', 'bare'], [dayOf(10, 24), 'leaf bare', 'leaf']]) {
    const g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, () => {}), S = seasonAt(day); g.set({ lite: false, bareNear: 70 }); g.setSeason(S.reach);
    const trees = [['RedMaple', 22], ['PinOak', 40], ['WhitePine', 3]].map(([name, seed]) => ({ name, age: 'young', seed, key: `${name}_young_${seed}`, sheds: sheds(name), down: sheds(name) ? S.of(name, 0.5, 0.5, [0, 0, 0]).down : 0, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 }));
    const pick = () => { g.begin({ leaf: SWAP.medium, wood: SWAP.medium }); for (const [i, t] of trees.entries()) { g.ask(t, 20 + i, true); g.put(t, 20 + i, true); } g.end(); }; pick();
    for (let i = 0, still = 0; i < 1500 && still < 20; i++) { await wait(5); g.tick(() => {}); pick(); still = g.stats.waiting ? 0 : still + 1; }
    const has = t => ['leaf', 'bare'].filter(k => t.form.sets[k]?.on).join(' '); assert.deepEqual(trees.map(has), [maple, oak, 'leaf'], `day ${day}`);
  }
});

test('the picture of the trees without leaves has a row for each that sheds, in the summer pictures\' frame, and stays small', async () => {
  const meta = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url), 'utf8')), file = readFileSync(new URL('../viewer/treecards-bare.webp', import.meta.url)); assert.ok(file.length < 250000, `${file.length}`);
  for (const r of meta.rows) assert.equal(r.level > 0.2 && r.level < 1, sheds(r.name), r.name);
  assert.equal(file.toString('latin1', 12, 16), 'VP8L', 'lossless'); const bits = file.readUInt32LE(21); assert.deepEqual([(bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1], meta.grid.map(n => n * meta.frame)); // its size, in the file's head
});

test('on a phone the wood behind a tree\'s card grows as far out as its own leaves are down', async () => {
  const look = { barkWood: m => m, warm: () => Promise.resolve(), swayUniforms: { k: { value: 1 }, t: { value: 0 } } }, g = createGrownTrees({ renderer: { domElement: { addEventListener() {} } }, scene: new THREE.Scene(), look }, () => {});
  g.set({ lite: true, bareNear: 50 }); g.setSeason(() => [0, 1]);
  const trees = [0.04, 1].map((down, i) => ({ name: 'RedMaple', age: 'young', seed: 22 + i, key: `RedMaple_young_${22 + i}`, sheds: true, down, m: new Float32Array(16), colour: [0, 0, 0], clear: 0.1, c: new THREE.Vector3(), form: null, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 }));
  const pick = () => { g.begin({ leaf: SWAP.lite, wood: swapBand('lite', 0) }); for (const t of trees) { g.ask(t, 110, true); g.put(t, 110, true); } g.end(); }; pick();
  for (let i = 0, still = 0; i < 1000 && still < 20; i++) { await new Promise(f => setTimeout(f, 5)); g.tick(() => {}); pick(); still = g.stats.waiting ? 0 : still + 1; }
  assert.deepEqual(trees.map(t => !!t.form.sets.bare?.on), [false, true]); assert.ok(!trees[1].form.sets.leaf);
});
