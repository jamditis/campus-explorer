// What the tiles in memory share, with viewer/world.js itself over tiles made here.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus, levelsOf } from './world-rig.mjs';
import { TILE_SIZE } from '../viewer/schedule.js';
import { createSquares } from '../viewer/town-squares.js';

const materials = [{ name: 'Brick', pbrMetallicRoughness: { baseColorFactor: [0.5, 0.2, 0.1, 1] } }, { name: 'Roof' }, { name: 'Lamp_globe' }];
const house = more => glb({ materials, parts: [{ name: 'Wall', at: [0, 2, 0], size: [4, 4, 1] }, { name: 'Roof', at: [0, 5, 0], size: [5, 1, 5], mat: 1 }, { name: 'Lamp', at: [3, 2, 3], size: [1, 1, 1], mat: 2 }], ...more });
/** `n` tiles in a row to the east, each with its levels. */
const row = (n, file = house()) => {
  const tiles = Array.from({ length: n }, (_, i) => ({ file: `t_${i}_0.glb`, center: [i * TILE_SIZE, 0] })), files = Object.fromEntries(tiles.map(t => [t.file, file]));
  return { tiles, files, levels: levelsOf(tiles, files) };
};
/** Until `what()` holds: as many looks as `ms` has room for, and not the time itself, so that a busy machine, where each turn of the page takes longer, has as many turns. */
const until = async (what, ms = 5000) => { for (let looks = ms / 20; !what(); looks--) { assert.ok(looks > 0, `not in time: ${what}`); await new Promise(r => setTimeout(r, 20)); } };
/** Every square has its last level, and what else is asked for is in. */
const outlined = world => world.squares.length > 0 && world.squares.every(s => s.files.at(-1).root) && !world.levels.waiting.length;
const mat = (root, name) => root.getObjectByName(name).material;

test('equal materials of all tiles are one, those that look.js lights by tile are not, and one goes when no tile wears it', async () => {
  const freed = new Set(), roots = [], { app, world, close } = await campus({ ...row(15), profile: 'lite', prepare(root) {
    if (root.getObjectByName('Lamp')) { roots.push(root); mat(root, 'Lamp').userData.lampDay = 0; } root.traverse(o => { if (o.isMesh) o.material.addEventListener('dispose', e => freed.add(e.target)); });
  } });
  try {
    await until(() => outlined(world)); const [first, next] = world.tiles, brick = mat(first.root, 'Wall'), lamp = mat(first.root, 'Lamp'), last = t => t.square.files[2].root.children[0].material;
    assert.equal(mat(next.root, 'Wall'), brick); assert.equal(last(next), last(first), 'and those of the levels'); assert.notEqual(last(first), brick); assert.notEqual(mat(next.root, 'Roof'), brick); assert.notEqual(mat(next.root, 'Lamp'), lamp);
    app.camera.position.x = 2 * TILE_SIZE; await until(() => !first.root && world.tiles[3].root);
    assert.ok(freed.has(lamp)); assert.ok(!freed.has(brick), 'its own tile has gone, the others wear it still'); assert.equal(mat(world.tiles[3].root, 'Wall'), brick);
    world.dispose(); assert.ok(freed.has(brick)); await until(() => roots.every(r => freed.has(mat(r, 'Lamp')))); // one that was being dressed goes at its next turn
  } finally { close(); }
});

test('a shared image is decoded once for all tiles, and goes from the page once the GPU has it', async () => {
  let decodes = 0; const was = ['createImageBitmap', 'ImageBitmap', 'HTMLImageElement', 'ImageData'].map(k => [k, globalThis[k]]), closed = new Set();
  globalThis.HTMLImageElement ??= class {}; globalThis.ImageData ??= class { constructor(data, width, height) { Object.assign(this, { data, width, height }); } };
  globalThis.ImageBitmap = class { constructor(w, h) { this.width = w; this.height = h; } close() { this.width = this.height = 0; closed.add(this); } };
  globalThis.createImageBitmap = async (im, o = {}) => { if (!o.resizeWidth) decodes++; return new ImageBitmap(o.resizeWidth ?? 2048, o.resizeHeight ?? 2048); };
  const n = 15, brick = pic => ({ materials: [{ name: 'Brick', pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }, { name: 'Roof' }, { name: 'Lamp_globe' }], ...pic });
  const set = row(n, house(brick({ images: ['tex/brick.webp'] }))); set.files['tex/brick.webp'] = new Uint8Array(4);
  for (const { files } of set.levels.squares) set.files[files[2]] = house(brick({ inside: [new Uint8Array([1, 2, 3, 4])] }));
  const { app, world, asked, close } = await campus({ ...set, profile: 'lite' });
  try {
    await until(() => outlined(world)); const [first, next] = world.tiles, t = mat(first.root, 'Wall').map, im = t.image, times = () => asked.filter(f => f === 'tex/brick.webp').length;
    assert.equal(mat(next.root, 'Wall').map, t); assert.equal(im.width, 1024, 'the small one of a phone'); assert.equal(times(), 1); assert.equal(decodes, 1 + n, 'the last levels have their own');
    t.onUpdate(t); assert.ok(closed.has(im)); assert.equal(t.image.width, 1); assert.equal(world.pictures.sent, 1);
    app.camera.position.x = 2 * TILE_SIZE; await until(() => !first.root && world.tiles[3].root);
    const last = mat(world.tiles[3].root, 'Wall').map; assert.equal(last, t, 'a tile that comes later shows what the GPU has'); assert.equal(times(), 1);
    let gone = 0, shade = null; const asks = []; app.invalidate = lazy => asks.push(lazy); app.look.invalidateShadows = () => { shade = t.image.width; }; t.addEventListener('dispose', () => gone++); app.renderer.domElement.dispatchEvent(new Event('webglcontextrestored')); await until(() => t.image.width === 1024);
    assert.ok(asks.length && asks.every(Boolean), 'each picture that is back can wait for its redraw: on a slow GPU they would hold one another up');
    await until(() => shade !== null); assert.equal(shade, 1024, 'the shadows are drawn again when the pictures are in: leaves throw theirs by the picture');
    assert.equal(times(), 2); assert.equal(world.pictures.sent, 0); assert.equal(gone, 1); world.dispose(); assert.deepEqual(world.pictures, { files: 0, here: 0, sent: 0, stowed: 0 }); assert.equal(gone, 2);
  } finally { close(); for (const [k, v] of was) globalThis[k] = v; }
});

// a lawn of 40,000 triangles over 200 m, with a block on it: its parts are 50 m wide
const lawn = () => ({ files: { 't_0_0.glb': glb({ box: new THREE.BoxGeometry(1, 1, 1, 100, 1, 100), parts: [{ name: 'Lawn', at: [0, -0.5, 0], size: [200, 1, 200] }, { name: 'Block', at: [30, 1, 0], size: [2, 2, 2] }] }) }, tiles: [{ file: 't_0_0.glb', center: [0, 0] }] });
const DOWN = new THREE.Vector3(0, -1, 0), down = (world, x, z, opts) => world.raycast(new THREE.Vector3(x, 3, z), DOWN, 10, opts), ready = (world, x, z) => !!down(world, x, z, { builtOnly: true });

test('a big mesh gets its collision part by part, where someone asks, and a hit names the mesh of the tile', async () => {
  const { app, world, close } = await campus({ ...lawn(), idle: false });
  try {
    assert.ok(!ready(world, 5, 5)); assert.ok(world.unbuiltOver(new THREE.Vector3(5, -2, 5)));
    const h = down(world, 5, 5); assert.equal(h.object, world.tiles[0].root.getObjectByName('Lawn')); assert.ok(Math.abs(h.point.y) < 1e-6 && h.normal.y > 0.999); assert.ok(ready(world, 5.5, 5)); assert.ok(!ready(world, 90, 90), 'the far end waits');
    await world.warm(90, 90, 5); assert.ok(ready(world, 90, 90)); assert.ok(!ready(world, -90, -90)); assert.ok(!world.unbuiltOver(new THREE.Vector3(90, -2, 90)));
    const out = new THREE.Vector3(); assert.ok(world.pushOut(new THREE.Vector3(31.2, 0.8, 0), new THREE.Vector3(31.2, 1.4, 0), 0.3, out)); assert.ok(Math.abs(out.x - 0.1) < 1e-3, `out ${out.x}`);
    const art = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1)); art.position.set(-40, 0.5, 0); world.addSolid(art); assert.ok(Math.abs(down(world, -40, 0).point.y - 1) < 1e-6); world.removeSolid(art); assert.ok(Math.abs(down(world, -40, 0).point.y) < 1e-6);
    const many = new THREE.Mesh(new THREE.BoxGeometry(4, 1, 4, 40, 1, 40), Array.from({ length: 6 }, () => new THREE.MeshBasicMaterial())); many.position.set(-40, 0.5, 20); world.addSolid(many);
    const top = down(world, -40, 20); assert.equal(top.object, many, 'a big one with a material for each side comes apart too'); assert.ok(Math.abs(top.point.y - 1) < 1e-6); assert.equal(many.material.length, 6); world.removeSolid(many); assert.ok(Math.abs(down(world, -40, 20).point.y) < 1e-6);
  } finally { close(); }
});

test('glass holds the walker out, inside a building with rooms too; it is open only while no rooms are known', async () => {
  const pane = { files: { 't_0_0.glb': glb({ materials: [{ name: 'Glass', extras: { glass: true } }], parts: [{ name: 'Pane', at: [0, 1, 0], size: [2, 2, 2] }] }) }, tiles: [{ file: 't_0_0.glb', center: [0, 0] }] };
  const { app, world, close } = await campus(pane), out = new THREE.Vector3(), pushed = () => world.pushOut(new THREE.Vector3(1.2, 0.8, 0), new THREE.Vector3(1.2, 1.4, 0), 0.3, out.set(0, 0, 0));
  const rooms = x => [{ building: 'b', y0: 0, y1: 3, levels: [{ y: 0, name: '1' }], ring: [[x - 9, -9], [x + 9, -9], [x + 9, 9], [x - 9, 9]] }];
  try {
    assert.ok(!pushed(), 'no rooms yet: nobody knows which building one can go into');
    app.rooms = { volumes: rooms(0) }; assert.ok(pushed(), 'a partition between two rooms'); assert.ok(Math.abs(out.x - 0.1) < 1e-3, `out ${out.x}`);
    app.rooms = { volumes: rooms(100) }; assert.ok(pushed(), 'the window of a shell');
  } finally { close(); }
});

test('collision is built before a walker, not for one who flies or stands, and in idle time only once the view is still', async () => {
  const { app, world, close } = await campus({ ...lawn(), idle: false }), frames = (n, dx) => { for (let i = 0; i < n; i++) { app.camera.position.x += dx; app.emit('camera'); } };
  try {
    app.camera.position.set(-80, 1.65, 10); app.state.mode = 'orbit'; frames(60, 0.05); assert.ok(!ready(world, -70, 10));
    app.state.mode = 'walk'; frames(1, 0); frames(20, 0); assert.ok(!ready(world, -70, 10), 'a look round');
    frames(40, 0.05); assert.ok(ready(world, -70, 10)); assert.ok(ready(world, -30, 10)); assert.ok(!ready(world, -70, 80)); assert.ok(!ready(world, 90, 10));
    await new Promise(r => setTimeout(r, 700)); assert.ok(!ready(world, 90, 10)); app.idle = true; await until(() => ready(world, 90, 90) && ready(world, -90, 90));
  } finally { close(); }
});

test('another place has solids of its own while it is shown, and a tile that comes meanwhile belongs to the campus', async () => {
  const n = 13, x = (n - 1) * TILE_SIZE, set = row(n), name = `t_${n - 1}_0.glb`; set.files[name] = glb({ parts: [{ name: 'Shed', at: [x, 2, 0], size: [4, 4, 4] }] });
  const { app, world, close } = await campus({ ...set, profile: 'lite' }), town = new THREE.Mesh(new THREE.BoxGeometry(20, 1, 20)), train = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2)), top = x => world.raycast(new THREE.Vector3(x, 30, 0), DOWN, 60)?.object ?? null;
  try {
    await until(() => outlined(world)); const last = world.tiles.at(-1), get = globalThis.fetch; let open, asked = false; const gate = new Promise(r => { open = r; }); assert.ok(!last.root); assert.equal(top(0).name, 'Roof');
    globalThis.fetch = async (url, o) => { if (String(url.url ?? url).endsWith(`main/${name}`)) { asked = true; await gate; } return get(url, o); };
    app.camera.position.x = x; await until(() => asked); town.updateMatrixWorld(); world.holdCampus(true); world.useGuest(); world.addGuest(town); world.addSolid(train); assert.equal(top(0), train);
    open(); await until(() => last.root); assert.equal(top(x), null, 'it is not in the other place'); world.removeSolid(train); assert.equal(top(0), town);
    world.clearGuest(); world.holdCampus(false); assert.equal(top(x).name, 'Shed'); assert.notEqual(top(0), town); globalThis.fetch = get;
  } finally { close(); }
});

test('in a town a view asks for the squares that it shows, before those of the next one, and is ready when they stand or will not come', async () => {
  const { app, world, close } = await campus(row(2)), at = (x, z) => ({ at: [x, z], file: `${x}_${z}` }), list = [{ wide: true, file: 'far' }, at(0, 7000), at(320, 7000), at(640, 7000), at(0, 7480)], [, here, next, last] = list;
  const squares = createSquares(list, (s, x, z) => Math.hypot(Math.max(0, Math.abs(x - s.at[0]) - 80), Math.max(0, Math.abs(z - s.at[1]) - 80)), () => 0), eye = { x: 0, z: 7480 }, view = (x, more) => ({ position: [x, 40, 7060], target: [x, 0, 7000], fov: 30, ...more });
  try {
    app.bounds.min.set(-80, 0, 6920); app.bounds.max.set(720, 50, 7560); world.holdCampus(true); world.useGuest({ squares });
    assert.equal(world.foreseen(), true, 'nothing is foreseen'); world.foresee([view(320), view(640, { later: 1 })], { only: true }); assert.equal(world.foreseen(), false);
    assert.deepEqual([squares.next(eye), squares.next(eye)], [next, last]); squares.came(next); assert.equal(world.foreseen(), true, 'the next view does not hold this one');
    world.foresee([view(0)]); assert.equal(squares.next(eye), here); for (let i = 0; i < 3; i++) squares.failed(here); assert.equal(world.foreseen(), true, 'it will not come');
    squares.lend(next); world.foresee([view(320)]); assert.equal(world.foreseen(), true, 'one that is out is drawn as before'); assert.equal(squares.next(eye, 0)?.file, undefined, 'and is not asked for');
    world.clearGuest(); world.holdCampus(false); assert.equal(world.foreseen(), true);
  } finally { close(); }
});

test('a tile that fails after it was prepared is given back to who prepared it', async () => {
  const held = new Set(), was = console.error; console.error = () => {}; let failed = 0;
  const { app, close } = await campus({ ...row(2), levels: undefined, wait: false, prepare(root, tile) { if (tile.file === 't_1_0.glb') { held.add(root); throw new Error('no room'); } }, release: root => held.delete(root) });
  app.on('tile:error', () => failed++);
  try { await until(() => failed > 0); assert.equal(held.size, 0); } finally { close(); console.error = was; }
});

for (const [what, kind] of [['a tile', /^t_/], ['a level', /^lv_/]]) test(`${what} that is being dressed when the campus goes is let go of: nothing more is done to it, and it does not join the scene`, async () => {
  const held = new Set(), faults = [], was = console.error, warn = console.warn; console.error = console.warn = (...a) => faults.push(a); let open, late = 0; const wait = new Promise(r => { open = r; });
  const { app, world, close } = await campus({ ...row(3), wait: false, async prepare(root, tile, turn) { if (!kind.test(root.name)) return; await turn(() => { held.add(root); }); await wait; await turn(() => { late++; }); }, release: root => held.delete(root) });
  try {
    await until(() => held.size > 0); const [root] = held; world.dispose(); open(); await until(() => !held.size); assert.equal(late, 0); assert.equal(root.parent, null); assert.deepEqual(faults, []); assert.equal(app.scene.getObjectByName('Wall'), undefined);
  } finally { close(); console.error = was; console.warn = warn; }
});
