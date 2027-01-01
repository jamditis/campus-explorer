// The points of a mesh as plain numbers (viewer/points-math.js), and the counting for a square that is done beside the page (viewer/aside-jobs.js): it gives what the page's own gives.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { spread, worldOf } = await import('../viewer/points-math.js'), { JOBS } = await import('../viewer/aside-jobs.js');
const { roundOff, flatOf } = await import('../viewer/shrubs.js'), { roomLightsOf } = await import('../viewer/window-math.js'), { bodies, lampsOf } = await import('../viewer/lamp-math.js'), { rowTrees, treeRows, treeRecord } = await import('../viewer/trees-math.js');
const { sliceFor } = await import('../viewer/pace.js'), { compileGently } = await import('../viewer/compile.js');
const { bringRest, sharing, unpacking } = await import('../viewer/bloomfield-math.js');
const byThree = (a, m) => { const p = new THREE.Vector3(), out = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) p.fromBufferAttribute(a, i).applyMatrix4(m).toArray(out, 3 * i); return out; };
const sent = x => structuredClone(x); // as the worker gets it

test('the points of a mesh are where three.js puts them: whole numbers, shares of one, and attributes that share their memory', () => {
  const m = new THREE.Matrix4().compose(new THREE.Vector3(100, 2, -7000), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), 0.7), new THREE.Vector3(3, 1, 2));
  const mixed = new THREE.InterleavedBuffer(new Int16Array([9, 1, 2, 3, 9, -32768, 32767, 5]), 4), all = [
    new THREE.BufferAttribute(new Float32Array([1, 2, 3, 4, 5, 6]), 3), new THREE.BufferAttribute(new Int16Array([-32768, 32767, 100, 1, 2, 3]), 3, true), new THREE.BufferAttribute(new Uint16Array([0, 65535, 100]), 3, true),
    new THREE.BufferAttribute(new Int16Array([300, -4, 12]), 3), new THREE.BufferAttribute(new Int8Array([127, -128, 3, 0]), 4, true), new THREE.InterleavedBufferAttribute(mixed, 3, 1, true), new THREE.InterleavedBufferAttribute(mixed, 3, 1, false)];
  for (const a of all) assert.deepEqual(worldOf(sent(spread(a, m.elements))), byThree(a, m)); assert.deepEqual([...worldOf(spread(all[3]))], [300, -4, 12]);
});

test('beside the page: the windows, the lamps, the round shrubs and the trees come out as on the page', () => {
  const box = (x, y) => { const o = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.5, 0.1)); o.position.set(x, y, 5); o.updateMatrixWorld(true); return o; }, panes = [box(0, 3), box(1.3, 3), box(20, 9)];
  const at = panes.map(o => ({ at: spread(o.geometry.attributes.position, o.matrixWorld.elements), index: o.geometry.index.array })), own = panes.map((o, i) => ({ xyz: byThree(o.geometry.attributes.position, o.matrixWorld), index: at[i].index }));
  assert.deepEqual(JOBS.rooms(sent({ meshes: at })), roomLightsOf(own)); const counted = JOBS.bodies(sent({ meshes: at })); assert.deepEqual(counted, own.map(o => bodies(o.xyz, o.index)));
  const lamp = { name: 'globe', glass: 'lamp_globe' }, lit = lampsOf(own.map(o => ({ ...lamp, ...o }))); assert.ok(lit.glows.length > 0); assert.deepEqual(lampsOf(counted.map(list => ({ ...lamp, own: list }))), lit);
  const [n] = JOBS.round(sent({ bodies: [flatOf(new THREE.BoxGeometry(2, 2, 2), a => a)] })); assert.deepEqual(n, roundOff(new THREE.BoxGeometry(2, 2, 2)).attributes.normal.array); assert.ok(Math.abs(n[0] ** 2 - 1 / 3) < 1e-6, 'a corner looks out');
  const list = treeRows([treeRecord('PinOak', { c: [10, 8, 20], s: [3, 4, 3], base: [10, 0, 20], h: 12, rad: 6, yaw: 1 })]); assert.deepEqual(JOBS.trees(sent({ list })), rowTrees(list));
});

test('each piece of a square has a turn of its own; one that is not wanted any more ends between two pieces and is dropped', async () => {
  for (const stop of [Infinity, 2]) {
    const did = []; let turns = 0, here = true;
    await bringRest([1], { lines: 1, held: () => null, wanted: () => here, load: async f => f, unpack: async d => d, drop: r => did.push(`drop ${r}`), add: r => did.push(`add ${r}`), apart: async job => { turns++; return job(); },
      dress: async (r, turn) => { for (const k of ['a', 'b', 'c']) await turn(() => { did.push(k); if (did.length === stop) here = false; }); } });
    assert.deepEqual(did, stop === 2 ? ['a', 'b', 'drop 1'] : ['a', 'b', 'c', 'add 1']); assert.equal(turns, stop === 2 ? 3 : 4);
  }
});

test('the dressing of a square does not begin behind a film, nor when the town is not wanted any more', async () => {
  for (const stays of [true, false]) {
    const did = []; let free, film = null, here = true;
    const over = bringRest([1], { lines: 1, held: () => film, wanted: () => here, load: async f => f, unpack: async d => { film = new Promise(done => { free = () => { film = null; done(); }; }); return d; }, dress: async r => did.push(`dress ${r}`), drop: r => did.push(`drop ${r}`), add: r => did.push(`add ${r}`), apart: async job => job() });
    await new Promise(done => setImmediate(done)); assert.deepEqual(did, [], 'the film plays'); here = stays; free(); await over;
    assert.deepEqual(did, stays ? ['dress 1', 'add 1'] : ['drop 1']);
  }
});

test('the worker sends each kind of answer: lists as a copy, numbers with their memory, a picture as it is', async () => {
  const got = new Map(); globalThis.ImageBitmap = class {}; globalThis.createImageBitmap = async () => new ImageBitmap();
  globalThis.self = { postMessage(m, move = []) { if (m.ready) return; for (const x of move) assert.ok(x instanceof ArrayBuffer || x instanceof ImageBitmap, `job ${m.id}: this does not move`); got.set(m.id, { ...m, move: move.length }); } };
  await import('../viewer/aside-worker.js'); const ask = (id, job, args) => self.onmessage({ data: { id, job, args } }), at = spread(new THREE.BoxGeometry(1, 1, 1).attributes.position);
  const list = treeRows([treeRecord('PinOak', { c: [10, 8, 20], s: [3, 4, 3], base: [10, 0, 20], h: 12, rad: 6, yaw: 1 })]);
  await ask(1, 'trees', { list }); await ask(2, 'bodies', { meshes: [{ at, index: null }] }); await ask(3, 'rooms', { meshes: [{ at, index: null }] }); await ask(4, 'smaller', { image: { close() {} }, how: {} });
  assert.deepEqual([1, 2, 3, 4].map(i => [got.get(i).error, got.get(i).move]), [[undefined, 0], [undefined, 0], [undefined, 1], [undefined, 1]]); assert.deepEqual(got.get(1).out, rowTrees(list));
});

test('the town waits for a tile of the campus that is being unpacked, and not for one on a slow line', () => {
  const t = (state, got) => ({ state, got, bytes: 10 }); assert.equal(unpacking([t('ready', 10), t('loading', 10)]), true); assert.equal(unpacking([t('ready', 10), t('loading', 9), t('queued', 0)]), false); assert.equal(unpacking([]), false);
});

test('small pieces of work share a turn, and a long one ends it', async () => {
  let t = 0, waits = 0; const turn = sharing(async () => { waits++; }, undefined, () => t), piece = async ms => { await turn(); t += ms; return waits; };
  assert.deepEqual([await piece(2), await piece(2), await piece(1), await piece(20), await piece(1), await piece(1)], [1, 1, 1, 1, 2, 2]); t += 100; assert.equal(await piece(1), 3, 'what comes later waits again');
});

test('where pictures are slow, a turn does more work, so that a load does not take a picture for each small piece', async () => {
  assert.deepEqual([0, 17, 60, 180, 1000].map(sliceFor), [6, 6, 20, 60, 100]);
  const turns = async picture => { let t = 0, n = 0; const turn = sharing(async () => { n++; t += picture; return picture; }, sliceFor, () => t); for (let i = 0; i < 90; i++) { await turn(); t += 5; } return n; };
  assert.equal(await turns(17), 45); assert.equal(await turns(180), 8);
});

test('the shaders of a place take fewer pictures where pictures are slow', async () => {
  const builds = async picture => { let t = 0, n = 0; const meshes = Array.from({ length: 40 }, (_, i) => ({ material: { type: 'M', name: `${i}` } })), renderer = { info: { programs: [] }, compile() { t += 5; return new Set(); } };
    await compileGently(renderer, { traverse: f => meshes.forEach(f) }, null, null, { now: () => t, pause: async () => { n++; t += picture; } }); return n; };
  assert.equal(await builds(17), 20); assert.ok(await builds(180) <= 6);
});

test('the lights of the scene are looked for once in each turn of the shaders, and each compile gets them', async () => {
  const sun = { isLight: true }, house = {}, got = []; let walks = 0; const proto = { traverseVisible(f) { walks++; f(house); f(sun); } }, scene = Object.create(proto), meshes = Array.from({ length: 8 }, (_, i) => ({ material: { type: 'M', name: `${i}` } }));
  const renderer = { info: { programs: [] }, compile(_, __, target) { assert.equal(target, scene); const l = []; target.traverseVisible(o => l.push(o)); got.push(l); this.info.programs.push(1); return new Set(); } };
  await compileGently(renderer, { traverse: f => meshes.forEach(f) }, null, scene, { now: () => 0, pause: async () => { assert.equal(scene.traverseVisible, proto.traverseVisible, 'the picture walks the scene itself'); } });
  assert.equal(got.length, 8); assert.ok(got.every(l => l.length === 1 && l[0] === sun)); assert.equal(walks, 5);
});
