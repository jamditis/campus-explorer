// The tiles a phone holds in full (viewer/near-math.js), and viewer/world.js that keeps to them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus } from './world-rig.mjs';
import { TILE_SIZE } from '../viewer/schedule.js';
import { SMALL, LARGE, nearFor, createWay, nearness, chooseTiles, bytesOf, contentsOf, createAsks, guessContents, pictureBytes, unreachableOnLite, KEEP } from '../viewer/near-math.js';

const tile = (i, j, more) => ({ file: `t_${i}_${j}.glb`, lod: `lod/t_${i}_${j}.glb`, far: true, bytes: 1, center: [i * TILE_SIZE, j * TILE_SIZE], ...more });
const row = (n, more) => Array.from({ length: n }, (_, i) => tile(i, 0, more)), files = list => [...list].map(t => t.file).sort();
/** The choice for a visitor at `x` with `here` in memory; a tile holds 10 bytes. */
const choose = (tiles, points, { ring = 120, cap = 1e9, here = [], parts = t => [[t.file, 10]], ...more } = {}) => chooseTiles(tiles, [].concat(points), { ring, cap }, { has: t => here.includes(t), parts, ...more });

test('a phone that reports 8 GB holds more; one that reports less, or nothing, as an iPhone, holds no more than nine files did', () => {
  assert.equal(nearFor(8), LARGE); assert.equal(nearFor(16), LARGE); for (const memory of [4, 2, 0.5, undefined]) assert.equal(nearFor(memory), SMALL);
  assert.ok(SMALL.cap <= 321e6 && SMALL.ring < LARGE.ring);
});

test('the squares within the ring are asked for, the nearest first, and stay until one and a half rings', () => {
  const tiles = row(6), at = x => ({ x, z: 0 });
  assert.deepEqual(files(choose(tiles, at(0)).want), ['t_0_0.glb', 't_1_0.glb']); assert.deepEqual(files(choose(tiles, at(0), { ring: 280 }).want), ['t_0_0.glb', 't_1_0.glb', 't_2_0.glb']);
  const here = [tiles[0], tiles[1]], left = 80 + 120 * KEEP;
  assert.deepEqual(choose(tiles, at(left - 1), { here }).drop, []); assert.deepEqual(choose(tiles, at(left + 1), { here }).drop, [tiles[0]]);
  assert.deepEqual(choose(tiles, at(800), { here }).drop, [tiles[0], tiles[1]], 'the farthest goes first');
  assert.deepEqual(choose([{ ...tiles[0], far: null }, tiles[1]], at(800), { here: [] }).drop, []);
});

test('what lies ahead on the way counts as near', () => {
  const tiles = row(6), way = createWay(); for (let i = 0; i <= 60; i++) way.add(i * 0.5, 0, i * 50); // 10 m/s to x = 30
  const lead = way.lead(120); assert.ok(Math.abs(lead.x - 80) < 1 && Math.abs(lead.z) < 1e-9, `${lead.x}`);
  assert.ok(!choose(tiles, { x: 30, z: 0 }).want.has(tiles[2])); assert.ok(choose(tiles, [{ x: 30, z: 0 }, { x: 121, z: 0 }]).want.has(tiles[2]));
  assert.equal(way.lead(20).x, 50, 'never farther on than asked'); way.add(30, 0, 3600); way.add(30, 0, 9000); assert.ok(Math.abs(way.lead(120).x - 30) < 1, 'one who stands goes nowhere');
  way.add(900, 0, 9016); assert.equal(way.lead(120).x, 900, 'a jump is no way');
});

test('the height of a flight counts, over the lowest ground of the tile; what is in memory stays under it', () => {
  const tiles = row(3, { low: 100 }), over = y => ({ x: 0, y, z: 0 });
  assert.equal(choose(tiles, over(102)).want.size, 2); assert.deepEqual(files(choose(tiles, over(200)).want), ['t_0_0.glb']); assert.equal(choose(tiles, over(250)).want.size, 0);
  assert.deepEqual(choose(tiles, over(250), { here: tiles.slice(0, 2) }).drop, []); assert.equal(choose(row(3), over(250)).want.size, 2, 'its ground is not known yet');
});

test('in orbit the ring lies round what the eye looks at, and what the eye sees as a far version for long is not asked for', () => {
  const tiles = row(6), look = eye => ({ x: 400, z: 0, eye: { x: eye, y: 0, z: 0 }, reach: 260 });
  assert.deepEqual(files(choose(tiles, look(400)).want), ['t_2_0.glb', 't_3_0.glb']); assert.equal(choose(tiles, look(1200)).want.size, 0);
  assert.deepEqual(files(choose(tiles, look(0)).want), ['t_2_0.glb']);
  assert.deepEqual(files(choose(tiles, look(-100)).want), ['t_2_0.glb'], 'it is on its way before the eye is so near that it shows'); assert.equal(choose(tiles, look(-160)).want.size, 0); assert.equal(nearness({ ...tiles[2], lod: null }, [look(1200)]).far, 0);
});

test('the cap holds: the nearest come first, what is in memory stays while it fits, the farthest goes first', () => {
  const tiles = row(5), at = { x: 0, z: 0 }, ring = 600;
  let c = choose(tiles, at, { ring, cap: 30 }); assert.deepEqual(files(c.want), ['t_0_0.glb', 't_1_0.glb', 't_2_0.glb']); assert.deepEqual(files(c.cut), ['t_3_0.glb', 't_4_0.glb']);
  c = choose(tiles, at, { ring, cap: 30, here: tiles.slice(1) }); assert.deepEqual(c.drop, [tiles[4], tiles[3]]); assert.deepEqual(files(c.want), ['t_0_0.glb', 't_1_0.glb', 't_2_0.glb']);
  const parts = t => [[t.file, t === tiles[1] ? 100 : 10]]; // one that does not fit: nothing farther is asked for, and what is there stays
  assert.deepEqual(files(choose(tiles, at, { ring, cap: 30, parts }).want), ['t_0_0.glb']); assert.deepEqual(files(choose(tiles, at, { ring, cap: 30, parts, here: [tiles[2]] }).want), ['t_0_0.glb', 't_2_0.glb']);
});

test('a picture that tiles share counts once', () => {
  const tiles = row(3), parts = t => [[t.file, 1], ['brick', 20]];
  assert.equal(choose(tiles, { x: 0, z: 0 }, { ring: 600, cap: 23, parts }).want.size, 3); assert.equal(choose(tiles, { x: 0, z: 0 }, { ring: 600, cap: 22, parts }).want.size, 2); assert.equal(bytesOf(tiles, parts), 23);
});

test('two tiles at the edge of the cap do not take turns', () => {
  const tiles = [tile(-1, 0), tile(0, 0), tile(1, 0)], opt = here => ({ cap: 20, here }); let here = [...choose(tiles, { x: 4, z: 0 }, opt([])).want], loads = 0; assert.deepEqual(files(here), ['t_0_0.glb', 't_1_0.glb']);
  for (let k = 0; k < 20; k++) { const { want } = choose(tiles, { x: k % 2 ? 4 : -4, z: 0 }, opt(here)); loads += [...want].filter(t => !here.includes(t)).length; here = [...want]; } assert.equal(loads, 0);
  assert.ok(choose(tiles, { x: -40, z: 0 }, opt(here)).want.has(tiles[0]), 'but one who goes there gets it');
});

test('what someone waits for, and what has no far version, comes and stays whatever the ring and the cap say', () => {
  const tiles = [tile(0, 0), tile(1, 0), tile(9, 0), tile(12, 0, { lod: undefined, far: null }), tile(20, 0, { lod: undefined, interior: true }), tile(21, 0, { lod: undefined, late: true })];
  const c = choose(tiles, { x: 0, z: 0 }, { cap: 20, asked: t => t === tiles[2], here: tiles }); assert.deepEqual(files(c.want), ['t_12_0.glb', 't_9_0.glb']); assert.equal(c.want.size + c.drop.length, 6);
});

test('what someone asked for by name stays until all of it is in, and a minute more', () => {
  const asks = createAsks(), isIn = new Set(), dead = new Set(), go = (now, cap = 1e9) => asks.letGo(now, cap, { isIn: t => isIn.has(t), gaveUp: t => dead.has(t), bytes: l => l.length * 10 });
  asks.add('hall', 0); asks.add('lawn', 0); asks.add('lost', 0); isIn.add('hall'); assert.equal(go(500), false);
  assert.equal(go(100000), false, 'a slow network: the hall is in, the lawn still to come, and someone waits for both'); isIn.add('lawn'); dead.add('lost');
  assert.equal(go(100600), false); assert.equal(go(159000), false, 'its collision is being built'); assert.equal(go(160000), true); assert.ok(!asks.has('hall') && !asks.has('lawn')); assert.ok(asks.has('lost'), 'its next try comes first still'); assert.equal(go(160600), false);
  asks.add('hall', 200000); assert.equal(go(259000), false); asks.add('hall', 259000); assert.equal(go(300000), false, 'asked for again'); assert.equal(go(319000), true);
});

test('asks that come to more than the memory go, the oldest first, but not what someone waits for now', () => {
  const asks = createAsks(), go = (now, cap) => asks.letGo(now, cap, { isIn: () => true, gaveUp: () => false, bytes: l => l.length * 10 });
  for (const [t, at] of [['a', 0], ['b', 10], ['c', 5000], ['d', 5000]]) asks.add(t, at); assert.equal(asks.find(() => true), 'd', 'the last ask comes first');
  assert.equal(go(5300, 25), true); assert.deepEqual(asks.filter(() => true), ['c', 'd']); assert.equal(go(5600, 15), false); assert.equal(go(8000, 15), true); assert.deepEqual(asks.filter(() => true), ['d']);
});

test('a room and a hedge, which have no far version, go with their square', () => {
  const tiles = [tile(0, 0), tile(0, 0, { file: 'leaves_t_0_0.glb', lod: undefined, far: undefined, late: true }), tile(0, 0, { file: 'room_t_0_0.glb', lod: undefined, far: undefined, interior: true }), tile(0, 1, { far: null })];
  const { drop } = choose(tiles, { x: 800, z: 0 }, { here: tiles }); assert.deepEqual(files(drop), ['leaves_t_0_0.glb', 'room_t_0_0.glb', 't_0_0.glb'], 'the one whose far version is still to come stays');
});

test('a hedge comes after the square it stands in', () => {
  const tiles = [tile(0, 0, { file: 'leaves_t_0_0.glb', lod: undefined, late: true }), tile(0, 0)], c = choose(tiles, { x: 0, z: 0 }, { cap: 10 }); assert.deepEqual(files(c.want), ['t_0_0.glb']);
});

test('what a tile holds: its arrays twice, each once, and its pictures with their smaller copies, also when they have gone to the chip', () => {
  const box = new THREE.BoxGeometry(1, 1, 1), root = new THREE.Group(), own = box.index.array.byteLength + ['position', 'normal', 'uv'].reduce((n, k) => n + box.attributes[k].array.byteLength, 0);
  root.add(new THREE.Mesh(box), new THREE.Mesh(box), new THREE.InstancedMesh(box, undefined, 10)); const brick = { image: { width: 64, height: 32 }, name: 'brick' }, sizes = new Map(), all = () => contentsOf(root, 'a.glb', [brick], t => t.name, sizes);
  assert.deepEqual(all(), [['a.glb', 2 * (own + 10 * 64)], ['brick', pictureBytes(brick.image)]]); assert.ok(Math.abs(pictureBytes(brick.image) - 64 * 32 * 16 / 3) < 1e-6);
  brick.image = { width: 1, height: 1 }; assert.equal(all()[1][1], 64 * 32 * 16 / 3);
  const guess = guessContents({ file: 'b.glb', bytes: 100, tex: ['geo/x.bin', 'tex/brick.webp', 'tex/new.webp'] }, { 'geo/x.bin': 50 }, f => (f === 'tex/brick.webp' ? 'brick' : f), sizes);
  assert.equal(guess[0][0], 'b.glb'); assert.ok(guess[0][1] > 300 && guess[0][1] < 1500); assert.deepEqual(guess[1], ['brick', 64 * 32 * 16 / 3]); assert.ok(guess[2][1] > 1e6);
});

test('unreachableOnLite names a tile that a phone standing on it would not load', () => {
  const heavy = more => tile(9, 0, { bytes: SMALL.cap / 8, ...more });
  assert.deepEqual(unreachableOnLite([...row(3), { file: 'skirt.glb', bytes: 1 }, heavy()]), []); assert.deepEqual(unreachableOnLite([...row(3), heavy(), heavy({ file: 'second.glb', overlay: true, center: [1520, 0] })]), ['second.glb']);
  assert.deepEqual(unreachableOnLite([tile(0, 0, { tex: Array.from({ length: 200 }, (_, i) => `tex/${i}.webp`) })]), ['t_0_0.glb']);
});

// ---- viewer/world.js: a row of squares to the east, each with a far version ----
const file = glb({ parts: [{ name: 'Wall', at: [0, 2, 0], size: [4, 4, 1] }] }), S = TILE_SIZE;
const street = (n, more = {}) => ({ profile: 'lite', tiles: Array.from({ length: n }, (_, i) => ({ file: `t_${i}_0.glb`, lod: `lod/t_${i}_0.glb`, center: [i * S, 0] })), files: Object.fromEntries(Array.from({ length: n }, (_, i) => [[`t_${i}_0.glb`, file], [`lod/t_${i}_0.glb`, file]]).flat()), ...more });
const until = async (what, ms = 5000) => { for (const end = performance.now() + ms; !what();) { assert.ok(performance.now() < end, `not in time: ${what}`); await new Promise(r => setTimeout(r, 10)); } };
const inNow = world => world.tiles.flatMap((t, i) => (t.root ? [i] : [])).join(' '), rest = ms => new Promise(r => setTimeout(r, ms));
/** Go to x in steps of 5 m, as a flight of 40 m/s would, with the `camera` event of each picture. */
const go = async ({ app }, x) => { for (const c = app.camera.position; Math.abs(c.x - x) > 1e-6;) { c.x += Math.max(-5, Math.min(5, x - c.x)); app.emit('camera'); await rest(5); } };
/** Every download of `name` waits until open(). */
function gate(name) { const get = globalThis.fetch; let open, asked = 0; const shut = new Promise(r => { open = r; }); globalThis.fetch = async (url, o) => { if (String(url.url ?? url).endsWith(`main/${name}`)) { asked++; await shut; } return get(url, o); }; return { open, get asked() { return asked; } }; }

test('on lite the squares within the ring are in memory, and go one at a time behind the visitor', async () => {
  const c = await campus(street(12)), { app, world } = c, gone = [];
  try {
    await until(() => inNow(world) === '0 1'); assert.deepEqual([world.near.ring, world.near.cap, world.near.waiting, world.near.cut], [SMALL.ring, SMALL.cap, [], []]); assert.ok(world.near.held > 1000); assert.equal(world.tiles[0].low, 0);
    app.on('tile:gone', ({ tile }) => gone.push([tile.file, performance.now()])); await go(c, 6 * S); await until(() => inNow(world) === '5 6 7' && !world.near.waiting.length);
    await until(() => gone.length >= 2); assert.equal(gone[0][0], 't_0_0.glb'); app.camera.position.x = 0; app.emit('camera'); await until(() => inNow(world) === '0 1'); const times = gone.slice(-3).map(g => g[1]); assert.ok(times[1] - times[0] > 10 && times[2] - times[1] > 10, `${times}`);
  } finally { c.close(); }
});

test('the visitor is followed while a file is still on its way, and one that comes too late is not unpacked', async () => {
  const dressed = [], c = await campus(street(12, { prepare: (root, tile, { far }) => { if (!far) dressed.push(tile.file); } })), { app, world } = c;
  try {
    await until(() => inNow(world) === '0 1' && world.lods === 12); const g = gate('t_5_0.glb'); await go(c, 4 * S); await until(() => g.asked); await go(c, 10 * S); await until(() => inNow(world) === '9 10 11'); assert.equal(world.tiles[5].state, 'loading');
    const was = world.progress.loaded; g.open(); await until(() => world.tiles[5].state === 'queued'); await rest(50); assert.ok(!dressed.includes('t_5_0.glb')); assert.equal(world.progress.loaded, was); assert.equal(g.asked, 1);
    await go(c, 5 * S); await until(() => world.tiles[5].root); assert.ok(dressed.includes('t_5_0.glb'));
  } finally { c.close(); }
});

/** A renderer that draws nothing, and whose shaders for the tile `name` are ready only after open(). */
function slowShaders(name) {
  const M = {}; let open = false, asked = 0; const program = { isReady: () => open };
  return { open: () => { open = true; }, get asked() { return asked; }, renderer: { compile: r => (r.name === name ? (asked++, new Set([M])) : new Set()), properties: { get: m => (m === M ? { currentProgram: program } : {}) }, getRenderTarget: () => null, setRenderTarget() {}, render() {}, initTexture() {}, info: { render: {} }, domElement: new EventTarget(), getContext: () => ({ isContextLost: () => false }) } };
}

test('a square that is ready only after the visitor has gone on, and stands still, goes again', async () => {
  const s = slowShaders('t_5_0'), c = await campus(street(12, { renderer: s.renderer })), { world } = c;
  try {
    await until(() => inNow(world) === '0 1' && world.lods === 12); await go(c, 4 * S); await until(() => s.asked); await go(c, 10 * S); await until(() => inNow(world) === '9 10 11'); await rest(3000); assert.equal(world.tiles[5].state, 'loading'); // the way has come to rest too: nothing asks again
    s.open(); await until(() => world.tiles[5].state !== 'loading'); await until(() => inNow(world) === '9 10 11'); assert.equal(world.tiles[5].state, 'queued');
  } finally { c.close(); }
});

test('of a square that is turned away once it is unpacked nothing stays in memory', async () => {
  let c, away = true; c = await campus(street(12, { prepare: (root, tile, { far }) => { if (c && !far && away && tile.file === 't_5_0.glb') { away = false; c.app.camera.position.x = 10 * S; } } })); const { world } = c;
  try { await until(() => inNow(world) === '0 1' && world.lods === 12); const g = gate('t_5_0.glb'); await go(c, 4 * S); await until(() => g.asked); g.open(); await until(() => !away && world.tiles[5].state === 'queued'); assert.equal(world.tiles[5].root, null); assert.equal(world.tiles[5].plain ?? null, null); } finally { c.close(); }
});

test('the cap of the memory holds while the visitor goes on, and the square underfoot is always in', async () => {
  const was = { ...SMALL }, c0 = await campus(street(1)); await until(() => c0.world.tiles[0].root); const one = c0.world.near.held; c0.close();
  const set = street(12); for (const t of set.tiles) t.bytes = one / 7.5; // so that the guess is what it holds
  Object.assign(SMALL, { cap: 2.5 * one }); const c = await campus(set), { app, world } = c; let most = 0;
  try {
    app.on('tile', () => { most = Math.max(most, world.near.held); }); for (const x of [2 * S, 5.5 * S, 5.4 * S, 5.6 * S, S]) { await go(c, x); await until(() => world.near.waiting.length === 0); const at = Math.round(x / S); await until(() => world.tiles[at].root); }
    assert.ok(most <= SMALL.cap && most > one, `${most / one}`); await until(() => world.near.cut.length); assert.deepEqual(world.near.waiting, []);
  } finally { Object.assign(SMALL, was); c.close(); }
});

test('a square asked for by name comes from anywhere and waits there', async () => {
  const c = await campus(street(12)), { world } = c;
  try { await until(() => inNow(world) === '0 1'); world.prioritize(9 * S, 0); await until(() => world.isReady(9 * S, 0)); await go(c, S); await rest(100); assert.match(inNow(world), /^0 1 2.* 9$/); assert.equal(world.viewWaiting().urgent, 0); } finally { c.close(); }
});

test('nothing of the campus loads or goes while Newark is shown, and the place in Newark is no place on the campus', async () => {
  const c = await campus(street(12)), { app, world, asked } = c;
  try {
    await until(() => inNow(world) === '0 1' && world.lods === 12); const n = asked.length; world.holdCampus(true); world.useGuest(new THREE.Mesh(new THREE.BoxGeometry(20, 1, 20))); await go(c, 5 * S); await rest(700); assert.equal(asked.length, n); assert.equal(inNow(world), '0 1');
    world.clearGuest(); world.holdCampus(false); await rest(700); assert.equal(asked.length, n); assert.equal(inNow(world), '0 1'); app.camera.position.x = 8 * S; app.emit('camera'); await until(() => inNow(world) === '7 8 9');
  } finally { c.close(); }
});

test('back from Newark, a file that comes in before the visitor stands on the campus again asks for nothing by the place in Newark; the ground to stand on comes', async () => {
  const c = await campus(street(12)), { app, world, asked } = c;
  try {
    await until(() => inNow(world) === '0 1' && world.lods === 12); const g = gate('t_2_0.glb'); await go(c, S); await until(() => g.asked); const n = asked.length;
    world.holdCampus(true); app.camera.position.x = 8 * S; app.emit('camera'); world.holdCampus(false); app.emit('camera'); g.open(); await until(() => world.tiles[2].root); await rest(700);
    assert.equal(asked.length, n + 1); assert.match(inNow(world), /^0 1 2( 3)?$/);
    world.prioritize(6 * S, 0); await until(() => world.isReady(6 * S, 0)); app.camera.position.x = 2 * S; app.emit('camera'); await until(() => inNow(world) === '1 2 3 6');
  } finally { c.close(); }
});

test('from afar only the start of the walk is asked for, until the visitor looks elsewhere; close to it the ring', async () => {
  const look = new THREE.Vector3(), files = street(12, { begin: { x: 0, z: 0 }, focus: look, up: 900 }), c = await campus(files), { app, world } = c, eye = app.camera.position;
  try {
    await until(() => inNow(world) === '0 1'); assert.deepEqual(world.near.waiting, []);
    look.x = eye.x = 7 * S; app.emit('camera'); await until(() => inNow(world) === ''); eye.y = 100; app.emit('camera'); await until(() => inNow(world) === '6 7 8');
  } finally { c.close(); }
});

test('on lite the far versions come beside the near tiles, so no square stands empty while those load', async () => {
  const was = { ...SMALL }; Object.assign(SMALL, { ring: 600 }); const c = await campus(street(12, { wait: false })), g = gate('t_4_0.glb'), { world } = c; let complete = false; c.app.on('scene:complete', () => { complete = true; });
  try { await until(() => world.lods === 12); assert.ok(!complete && g.asked && !world.tiles[4].root); g.open(); await until(() => complete); } finally { Object.assign(SMALL, was); c.close(); }
});

test('while data saver holds the rest back, the places that someone goes to do not pile up past the cap', async () => {
  const was = { ...SMALL }, c0 = await campus(street(1)); await until(() => c0.world.tiles[0].root); const one = c0.world.near.held; c0.close();
  Object.assign(SMALL, { cap: 6.5 * one }); const c = await campus(street(12, { stream: false })), { app, world } = c;
  try {
    await until(() => world.paused); for (let i = 4; i < 12; i++) { world.prioritize(i * S, 0); await until(() => world.isReady(i * S, 0)); app.camera.position.x = i * S; app.emit('camera'); }
    await until(() => world.near.held <= SMALL.cap && !world.tiles[0].root, 6000); assert.ok(world.paused && world.tiles[11].root && world.tiles[10].root);
  } finally { Object.assign(SMALL, was); c.close(); }
});

test('Load everything takes the ring and the cap away', async () => {
  const c = await campus(street(12)), { world } = c;
  try { await until(() => inNow(world) === '0 1'); world.holdCampus(true); world.holdCampus(false); // Newark did not come: the visitor has not moved
    await world.loadAll(); assert.equal(world.near, null); assert.ok(world.tiles.every(t => t.root)); await go(c, 5 * S); await rest(100); assert.ok(world.tiles.every(t => t.root)); } finally { c.close(); }
});
