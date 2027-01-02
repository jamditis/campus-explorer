// The street kit in the viewer (viewer/props-math.js): the list of a square, a prop's place, its level, its walls and its lamp; and that the lists of the town and the kit's file belong together.
import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { LEVELS, ROW, lampPoints, levelAt, matrixOf, rowProps, solidBoxes, wordsOf } from '../viewer/props-math.js';
import { shrubPart, ownGreen } from '../viewer/cat.js';

register('./three-hook.mjs', import.meta.url);
const read = p => readFileSync(new URL(`../${p}`, import.meta.url)), kit = JSON.parse(read('viewer/kit.json'));
const near = (a, b, what) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-9, `${what}: ${a} is not ${b}`));
const at = (m, [x, y, z]) => [0, 1, 2].map(k => m[k] * x + m[4 + k] * y + m[8 + k] * z + m[12 + k]);
const glb = b => JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)));

test('a prop that faces east looks along x; turned a quarter it looks north, and its left is then west', () => {
  near(at(matrixOf(5, 1, 7, 0, 1), [1, 0, 0]), [6, 1, 7], 'ahead');
  const m = matrixOf(0, 0, 0, Math.PI / 2, 2);
  near(at(m, [1, 0, 0]), [0, 0, -2], 'ahead is north (-z), twice as far'); near(at(m, [0, 0, -1]), [-2, 0, 0], 'left is west'); near(at(m, [0, 1, 0]), [0, 2, 0], 'up stays up');
});

test('a pitch puts the nose down and a roll lifts the left side, wherever the prop looks', () => {
  for (const turn of [0, 1, 4]) {
    assert.ok(at(matrixOf(0, 0, 0, turn, 1, 0.1), [1, 0, 0])[1] < -0.09, 'nose down');
    assert.ok(at(matrixOf(0, 0, 0, turn, 1, 0, 0.1), [0, 0, -1])[1] > 0.09, 'left side up');
  }
});

test('a list gives a record for each prop and leaves out what the kit does not know', () => {
  const row = (k, x) => [k, x, 0, 0, 0, 1, -1, 0, 0]; assert.equal(row(0, 0).length, ROW);
  const props = rowProps({ kinds: ['bench', 'spaceship'], rows: [...row(0, 1), ...row(1, 2), ...row(0, 3)] }, { bench: {} });
  assert.deepEqual(props.map(p => [p.kind, p.x]), [['bench', 1], ['bench', 3]]);
});

test('a prop is drawn lighter with its distance and not at all past its reach, sooner on a phone', () => {
  assert.deepEqual([5, 40, 100, 300].map(d => levelAt(d, 200, LEVELS.medium)), [0, 1, 2, -1]);
  assert.equal(levelAt(150, 200, LEVELS.lite), -1);
  for (const b of Object.values(LEVELS)) assert.ok(b.near < b.mid);
});

test('the walls of a prop stand round it, and its lamp is over it', () => {
  const kinds = { lamp: { solid: [-1, -2, 1, 2, 3], lamp: { glass: 'lens', at: [1, 4, 0] } }, sign: {} }, props = rowProps({ kinds: ['lamp', 'sign'], rows: [0, 10, 5, 20, Math.PI / 2, 1, -1, 0, 0, 1, 0, 0, 0, 0, 1, -1, 0, 0] }, kinds);
  const { position, index } = solidBoxes(props, kinds), side = k => position.filter((_, i) => i % 3 === k);
  assert.equal(position.length, 24); assert.equal(index.length, 36);
  near([Math.min(...side(0)), Math.max(...side(0)), Math.min(...side(1)), Math.max(...side(1)), Math.min(...side(2)), Math.max(...side(2))], [8, 12, 4.7, 8, 19, 21], 'box');
  near(lampPoints(props, kinds, 'lens'), [10, 9, 19], 'lamp'); assert.deepEqual(lampPoints(props, kinds, 'globe'), []);
  const two = { ...kinds, lamp: { ...kinds.lamp, lamp: { glass: 'lens', at: [1, 4, 0, -1, 4, 0] } } }; near(lampPoints(props, two, 'lens'), [10, 9, 19, 10, 9, 21], 'a post with two heads');
  // the faces look outward, or the walker's rays would pass
  let volume = 0;
  for (let i = 0; i < 36; i += 3) { const [a, b, c] = [0, 1, 2].map(k => position.slice(index[i + k] * 3, index[i + k] * 3 + 3).map((v, j) => v - [10, 5, 20][j])); volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; }
  assert.ok(volume > 0, 'closed and turned outward');
});

test('the kit keeps each kind of glass and leaf that the viewer tells apart by name', () => {
  const names = glb(read(`models/kit/${kit.file}`)).materials.map(m => m.name);
  for (const n of ['kit_paint', 'kit_gloss', 'kit_glass', 'lamp_lens', 'lamp_globe']) assert.ok(names.includes(n), n);
});

test('every bush and hedge of the kit wears the leaves of the viewer in its own colour', () => {
  const g = glb(read(`models/kit/${kit.file}`)), of = kind => g.meshes[g.nodes.find(n => n.name.startsWith(`${kind}_0`)).mesh].primitives.map(p => g.materials[p.material].name).filter(shrubPart);
  for (const kind of Object.keys(kit.kinds).filter(k => /^(shrub|hydrangea|hedge|arborvitae)/.test(k))) { const coats = of(kind); assert.equal(coats.length, 1, kind); assert.ok(ownGreen(coats[0]), `${kind}: ${coats[0]}`); }
  assert.notEqual(ownGreen(of('shrub_red')[0]), ownGreen(of('shrub_gold')[0]), 'a red bush and a golden one');
});

test('the kit is the file that viewer/kit.json names, with three levels of every prop that a square of Bloomfield asks for', () => {
  const file = read(`models/kit/${kit.file}`); assert.equal(file.length, kit.bytes); assert.equal(createHash('sha256').update(file).digest('hex'), kit.sha256);
  const names = glb(file).nodes.map(n => n.name ?? ''), asked = new Set(); let props = 0;
  for (const f of readdirSync(new URL('../models/bloomfield/', import.meta.url))) {
    if (!f.endsWith('.glb')) continue;
    const list = glb(read(`models/bloomfield/${f}`)).scenes[0].extras?.propList; if (!list) continue;
    assert.equal(list.rows.length % ROW, 0); props += list.rows.length / ROW; list.kinds.forEach(k => asked.add(k));
  }
  if (!props) return; // the squares are built after the sources (tools/town/README.md)
  for (const k of asked) { assert.ok(kit.kinds[k], k); for (const l of [0, 1, 2]) assert.ok(names.some(n => n.startsWith(`${k}_${l}`)), `${k} at level ${l}`); }
  for (const [k, { tris }] of Object.entries(kit.kinds)) assert.ok(tris[0] >= tris[1] && tris[1] >= tris[2], `${k}: ${tris}`);
});

test('the kit leaves no lamp of its own behind: the lamps of the campus are as many after a visit as before; its signals shine where they stand', async t => {
  const { Group, Mesh } = await import('three'), { createProps } = await import('../viewer/props.js'), lit = [], lamps = new Set(['campus']), seen = [], old = { fetch: globalThis.fetch, warn: console.warn }, file = b => ({ ok: true, blob: async () => b, json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) });
  t.after(() => { globalThis.fetch = old.fetch; console.warn = old.warn; delete globalThis.createImageBitmap; delete globalThis.document; });
  globalThis.createImageBitmap = async () => ({ width: 8, height: 8, close() {} }); globalThis.document = { createElement: () => ({ getContext: () => ({ drawImage() {} }) }) };
  globalThis.fetch = async url => file(read(String(url).replace(/^\.\//, '').replace(/\?.*/, ''))); console.warn = (...a) => seen.push(a.join(' '));
  const app = { on() {}, invalidate() {}, world: {}, scene: { add() {} }, camera: { position: { distanceTo: () => 0 } }, look: { signals: { mesh: new Mesh(), set: l => lit.push(l) }, decorateApart: async r => lamps.add(r), forget: r => lamps.delete(r) } }; // look.js keeps the lamps by root (`lamps`)
  const all = createProps(app); await all.load();
  assert.deepEqual(seen, [], 'the kit came'); assert.equal(lamps.size, 1);
  const root = new Group(); root.userData.propList = { kinds: ['signal_mast', 'bench', 'beacon_head_two'], rows: [0, 10, 40, 7000, 0, 1, -1, 0, 0, 1, 0, 40, 7000, 0, 1, -1, 0, 0, 2, 50, 40, 7000, 0, 1, -1, 0, 0] };
  all.dress(root); all.visit([root]); const of = (lo, hi) => lit.at(-1).filter(l => l.at[0] > lo && l.at[0] < hi), mast = of(5, 20), beacon = of(40, 60);
  assert.deepEqual(mast.map(l => l.lit).sort(), ['green', 'green', 'hand', 'red']); assert.deepEqual(beacon.map(l => l.lit).sort(), ['amber', 'amber', 'amber', 'amber', 'red', 'red', 'red', 'red']); assert.equal(lit.at(-1).length, 12);
  for (const l of [...mast, ...beacon]) { assert.ok(l.r > 0.1 && l.r < 0.17, `${l.lit}: ${l.r} m`); assert.ok(Math.abs(Math.hypot(...l.way) - 1) < 1e-6 && Math.abs(l.way[1]) < 0.02, `${l.lit} looks along ${l.way}`); }
  assert.ok(mast.filter(l => l.lit !== 'green').every(l => l.way[0] > 0.99), 'the red light and the hand look the way the mast does');
  all.visit(null); assert.equal(lit.at(-1).length, 0);
});

test('a kit that fails once holds nothing up and comes by itself: squares dressed before it get their props then, and a sign its words when those come later still', async t => {
  const { Group, Mesh, Vector3 } = await import('three'), { createProps } = await import('../viewer/props.js'), on = new EventTarget(), was = ['fetch', 'addEventListener', 'removeEventListener', 'createImageBitmap', 'document'].map(k => [k, globalThis[k]]), { warn } = console;
  t.after(() => { console.warn = warn; for (const [k, v] of was) if (v === undefined) delete globalThis[k]; else globalThis[k] = v; }); console.warn = () => {};
  globalThis.addEventListener = (...a) => on.addEventListener(...a); globalThis.removeEventListener = (...a) => on.removeEventListener(...a);
  globalThis.createImageBitmap = async () => ({ width: 8, height: 8, close() {} }); globalThis.document = Object.assign(new EventTarget(), { createElement: () => ({ getContext: () => ({ drawImage() {} }) }) });
  let asked = 0, sheets = 0, draws = 0; globalThis.fetch = async url => { if (/kit\.json/.test(url) && !asked++ || /words\.json/.test(url) && !sheets++) throw new TypeError('lost'); return new Response(read(String(url).replace(/^\.\//, '').replace(/\?.*/, ''))); };
  let told, group; const came = new Promise(go => { told = go; }), app = { on() {}, emit: told, invalidate() { draws++; }, world: {}, renderer: { properties: { get: () => ({}) } }, scene: { add(o) { group = o; o.parent = this; } }, camera: { position: new Vector3(10, 1, 20) }, look: { signals: { mesh: new Mesh(), set() {}, far() {} }, decorateApart: async () => {}, forget() {} } };
  const all = createProps(app), root = new Group(); root.userData.propList = { kinds: ['sign_street_name', 'bench'], rows: [0, 10, 0, 20, 0, 1, -1, 0, 0, 1, 12, 0, 20, 0, 1, -1, 0, 0], says: { 0: { own: 'Park Street', cross: 'State Street' } } };
  await all.load(); all.dress(root); all.visit([root]); assert.equal(all.count, 0); assert.equal(all.missed(root), null, 'not yet');
  on.dispatchEvent(new Event('online')); assert.equal(await came, 'kit'); assert.equal(asked, 2);
  const own = all.missed(root); all.dress(own); all.visit([root, own]); assert.equal(all.count, 2); assert.ok(own.getObjectByName('prop_solids')); assert.equal(all.missed(root), null, 'once');
  assert.equal(group.getObjectByName('prop_words'), undefined); const before = draws; on.dispatchEvent(new Event('online')); for (let i = 0; i < 100 && draws === before; i++) await new Promise(go => setTimeout(go, 10));
  const words = group.getObjectByName('prop_words'); assert.deepEqual([words.visible, words.count], [true, 4], 'written without a move of the camera');
  await all.load(); assert.equal(asked, 2, 'the next visit has it');
});

test('a walker\'s view of Bloomfield aims at the town, its heights counted from the ground', () => {
  for (const p of JSON.parse(read('tools/viewer-test/poses/bloomfield.json'))) if (p.mode === 'walk' && p.ground) assert.ok(p.camera[1] < 30 && p.target[1] < 30, `${p.name} looks at ${p.target[1]} m over the ground`);
});

test('the words stand upright on both faces of a sign, the right way round for who reads them, each from its place on the sheet', () => {
  const words = JSON.parse(read('viewer/words.json')), file = read(`models/kit/${words.file}`);
  assert.equal(file.length, words.bytes); assert.equal(createHash('sha256').update(file).digest('hex'), words.sha256);
  const [sign] = rowProps({ kinds: ['sign_street_name'], rows: [0, 10, 0, 20, 0, 1, -1, 0, 0], says: { 0: { own: 'Park Street', cross: 'State Street' } } }, kit.kinds);
  const all = wordsOf(sign, kit.kinds, words); assert.equal(all.length, 4);
  for (const q of all) {
    const along = q.m.slice(0, 3), up = q.m.slice(4, 7), face = q.m.slice(8, 11), out = [0, 1, 2].map(k => q.m[12 + k] - [10, 0, 20][k]);
    assert.ok(up[1] > 0.1 && Math.abs(along[1]) < 1e-6, 'upright'); assert.ok(face[0] * out[0] + face[2] * out[2] > 0, 'it looks away from the post');
    assert.ok(Math.abs(Math.hypot(...face) - 1) < 1e-9);
    const name = q.slot === 'own' ? 'Park Street' : 'State Street', [x, y] = words.names[name]; assert.ok(Math.abs(q.cell[0] * words.size[0] - x) < 1e-6 && Math.abs((1 - q.cell[1] - q.cell[3]) * words.size[1] - y) < 1e-6);
    assert.equal(Math.abs(along[2]) > 0.1, q.slot === 'cross', 'a name runs as its street does: the crossing one across the way of the reader');
  }
  assert.equal(wordsOf(rowProps({ kinds: ['car_sedan'], rows: [0, 5, 0, 5, 1, 1, -1, 0, 0] }, kit.kinds)[0], kit.kinds, words).length, 2, 'a plate before and one behind');
});

test('a kind of prop asks for the same shader before its first copy and after it', async () => {
  const THREE = await import('three'), { copies } = await import('../viewer/props.js');
  const g = new THREE.BufferGeometry(), painted = copies(g, new THREE.MeshStandardMaterial({ name: 'kit_gloss' }), true), plain = copies(g, new THREE.MeshStandardMaterial({ name: 'kit_metal' }));
  assert.ok(painted.isInstancedMesh && painted.count === 0);
  assert.ok(painted.instanceColor !== null, 'three.js makes a shader of its own for copies with colours, and looks for the list, not for its length');
  assert.equal(plain.instanceColor, null);
});
