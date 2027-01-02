// The tiles a phone holds in full (viewer/near-math.js), and viewer/world.js that keeps to them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus, levelsOf } from './world-rig.mjs';
import { TILE_SIZE } from '../viewer/schedule.js';
import { SMALL, LARGE, DESK, ROOMY, nearFor, createWay, nearness, pointsOf, chooseTiles, loadOrder, LATER, bytesOf, contentsOf, createAsks, guessContents, pictureBytes, unreachableOnLite, detailWords, downloadOf, KEEP } from '../viewer/near-math.js';

/** A square with one cell, its ground at `y`; a tile in it. */
const plot = (i, j, y = 0) => { const x = i * TILE_SIZE, z = j * TILE_SIZE; return { errors: [0, 0.12, 0.25, 1], cells: [{ box: [x - 80, y, z - 80, x + 80, y, z + 80] }] }; };
const tile = (i, j, more) => ({ file: `t_${i}_${j}.glb`, square: plot(i, j), bytes: 1, center: [i * TILE_SIZE, j * TILE_SIZE], ...more });
const row = (n, more) => Array.from({ length: n }, (_, i) => tile(i, 0, more)), files = list => [...list].map(t => t.file).sort();
/** The choice for a visitor at `x` with `here` in memory; a tile holds 10 bytes. */
const choose = (tiles, points, { ring = 120, cap = 1e9, here = [], parts = t => [[t.file, 10]], ...more } = {}) => chooseTiles(tiles, [].concat(points), { ring, cap }, { has: t => here.includes(t), parts, ...more });

test('a phone that reports 8 GB holds more; one that reports less, or nothing, as an iPhone, holds no more than nine files did', () => {
  assert.equal(nearFor(8), LARGE); assert.equal(nearFor(16), LARGE); for (const memory of [4, 2, 0.5, undefined]) assert.equal(nearFor(memory), SMALL);
  assert.ok(SMALL.cap <= 321e6 && SMALL.ring < LARGE.ring);
});

test('a computer holds more, the most where it reports 8 GB; its ring goes by the screen, so it has none here', () => {
  assert.equal(nearFor(8, true), ROOMY); for (const memory of [undefined, 4]) assert.equal(nearFor(memory, true), DESK, 'Safari and Firefox do not say');
  assert.ok(LARGE.cap < DESK.cap && DESK.cap < ROOMY.cap && DESK.levels < ROOMY.levels); assert.ok(DESK.byEye && ROOMY.byEye && DESK.ring === undefined);
});

test('the squares within the ring are asked for, the nearest first, and stay until one and a half rings', () => {
  const tiles = row(6), at = x => ({ x, z: 0 });
  assert.deepEqual(files(choose(tiles, at(0)).want), ['t_0_0.glb', 't_1_0.glb']); assert.deepEqual(files(choose(tiles, at(0), { ring: 280 }).want), ['t_0_0.glb', 't_1_0.glb', 't_2_0.glb']);
  const here = [tiles[0], tiles[1]], left = 80 + 120 * KEEP;
  assert.deepEqual(choose(tiles, at(left - 1), { here }).drop, []); assert.deepEqual(choose(tiles, at(left + 1), { here }).drop, [tiles[0]]);
  assert.deepEqual(choose(tiles, at(800), { here }).drop, [tiles[0], tiles[1]], 'the farthest goes first');
  assert.deepEqual(choose(tiles, at(800), { here, bare: s => (s === tiles[0].square ? 3 : 1) }).drop, [tiles[1]], 'one whose square no level can stand for yet stays');
});

test('what lies ahead on the way counts as near', () => {
  const tiles = row(6), way = createWay(); for (let i = 0; i <= 60; i++) way.add(i * 0.5, 0, i * 50); // 10 m/s to x = 30
  const lead = way.lead(120); assert.ok(Math.abs(lead.x - 80) < 1 && Math.abs(lead.z) < 1e-9, `${lead.x}`);
  assert.ok(!choose(tiles, { x: 30, z: 0 }).want.has(tiles[2])); assert.ok(choose(tiles, [{ x: 30, z: 0 }, { x: 121, z: 0 }]).want.has(tiles[2]));
  assert.equal(way.lead(20).x, 50, 'never farther on than asked'); way.add(30, 0, 3600); way.add(30, 0, 9000); assert.ok(Math.abs(way.lead(120).x - 30) < 1, 'one who stands goes nowhere');
  way.add(900, 0, 9016); assert.equal(way.lead(120).x, 900, 'a jump is no way');
});

test('tiles load by the metres that brought them here: from the eye or from the place ahead, whichever is nearer; the town comes last', () => {
  const tiles = row(8), town = { file: 'context.glb', bytes: 1 }, points = [{ x: 320, z: 0 }, { x: 640, z: 0 }], { want, rank } = choose(tiles, points, { ring: 300 }), order = loadOrder([town, ...want], rank, points[1], { x: 1, z: 0 });
  assert.deepEqual(order.slice(0, 2).map(t => t.file).sort(), ['t_2_0.glb', 't_4_0.glb']); assert.equal(order.at(-1), town); // one who flies on is over square 2 now and over 4 in 5 s
  const at = t => order.indexOf(tiles[t]); assert.ok(at(1) < at(6), 'beside the eye before what is two squares past the place ahead'); assert.ok(at(3) < at(1)); assert.ok(at(5) < at(1), 'as near each: ahead first');
});

test('for a walker the files whose own meshes lie ahead come first, in the order of the way, and then the rest of the square', () => {
  const file = (name, box, more = {}) => ({ file: name, center: [0, 0], box, ...more }), behind = file('behind.glb', [-60, -70, 60, -50]), next = file('next.glb', [-60, 90, 60, 120]), then = file('then.glb', [-60, 125, 60, 160]), leaves = file('leaves.glb', [-60, 90, 60, 120], { late: true }), plain = { file: 'plain.glb', center: [0, 0] };
  const tiles = [leaves, then, plain, behind, next], rank = new Map(tiles.map(t => [t, t.late ? 0.5 : 0])), names = walker => loadOrder(tiles, rank, { x: 0, z: 85 }, { x: 0, z: 1 }, walker).map(t => t.file);
  assert.deepEqual(names({ x: 0, z: 50 }).slice(0, 2), ['next.glb', 'then.glb']); assert.equal(names({ x: 0, z: 50 }).at(-1), 'leaves.glb');
  assert.deepEqual(names(null).slice(0, 2), ['then.glb', 'plain.glb'], 'in flight and from above the squares say it');
});

test('the tiles of a square come and go together, by its nearest cell, wherever each of them lies', () => {
  const square = plot(0, 0), [a, b, c] = ['a.glb', 'b.glb', 'leaves.glb'].map((file, i) => tile(i, 0, { file, square, late: i === 2 })), at = x => ({ x, z: 0 });
  assert.equal(choose([a, b, c], at(-190)).want.size, 3); assert.equal(choose([a, b, c], at(-210)).want.size, 0); assert.deepEqual(files(choose([a, b, c], at(-210), { here: [b] }).want), ['b.glb'], 'past the ring nothing new comes');
  assert.deepEqual(files(choose([a, b, c], at(0), { cap: 20 }).want), ['a.glb', 'b.glb'], 'its hedge comes last'); assert.equal(choose([a, b, c], at(0), { cap: 10 }).want.size, 0, 'half of a square shows nothing');
});

test('the height of a flight counts, over the ground of the square; what is in memory stays under it', () => {
  const tiles = row(3).map((t, i) => ({ ...t, square: plot(i, 0, 100) })), over = y => ({ x: 0, y, z: 0 });
  assert.equal(choose(tiles, over(102)).want.size, 2); assert.deepEqual(files(choose(tiles, over(200)).want), ['t_0_0.glb']); assert.equal(choose(tiles, over(250)).want.size, 0);
  assert.deepEqual(choose(tiles, over(250), { here: tiles.slice(0, 2) }).drop, []); assert.equal(choose(row(3, { square: undefined }), over(250)).want.size, 2, 'a campus without levels does not know the ground');
});

test('in orbit the ring lies round what the eye looks at, and what a level is as good for is not asked for', () => {
  const tiles = row(6), look = eye => ({ x: 400, z: 0, eye: { x: eye, y: 0, z: 0 }, reach: 260 });
  assert.deepEqual(files(choose(tiles, look(400)).want), ['t_2_0.glb', 't_3_0.glb']); assert.equal(choose(tiles, look(1200)).want.size, 0);
  assert.deepEqual(files(choose(tiles, look(0)).want), ['t_2_0.glb']);
  assert.deepEqual(files(choose(tiles, look(-100)).want), ['t_2_0.glb'], 'it is on its way before the eye is so near that it shows'); assert.equal(choose(tiles, look(-160)).want.size, 0); assert.equal(nearness({ ...tiles[2], square: undefined }, [look(1200)]).far, 0);
});

test('on a computer the ring lies round the eye, in orbit too, and round the place ahead of it; a phone looks at the point that the orbit turns round', () => {
  const eye = { x: 1, y: 90, z: 2 }, focus = { x: 300, y: 5, z: 40 }, lead = { x: 60, z: 2 }, of = more => pointsOf({ mode: 'orbit', focus, eye, lead, reach: 260, ...more });
  assert.deepEqual(of({ byEye: true }), [{ x: 1, y: 90, z: 2 }, { x: 60, y: 90, z: 2 }]);
  assert.deepEqual(of({}), [{ x: 300, z: 40, eye, reach: 260 }, { x: 60, z: 2, eye, reach: 260 }]);
  for (const byEye of [true, false]) {
    assert.deepEqual(of({ mode: 'walk', byEye }), [{ x: 300, z: 40 }, { x: 60, z: 2 }], 'on foot the height says nothing');
    assert.deepEqual(of({ mode: 'fly', byEye }), [{ x: 300, y: 5, z: 40 }, { x: 60, y: 5, z: 2 }]);
  }
  const begin = { x: 0, z: 0, ring: 120 }, view = { x: 9, y: 9, z: 9, only: true }, lens = { zoom: 5, sees: () => true };
  assert.deepEqual(of({ byEye: true, begin }).at(-1), begin); assert.deepEqual(of({ byEye: true, views: [view] }).length, 3);
  assert.deepEqual(of({ byEye: true, lens }), [{ x: 1, y: 90, z: 2, ...lens }, { x: 60, y: 90, z: 2 }]);
  assert.deepEqual(of({ byEye: true, lens: { ...lens, only: true }, views: [view] }), [{ x: 1, y: 90, z: 2, ...lens, only: true }, view], 'the film: nothing beside what it shows');
});

test('a long lens brings nearer what it looks at, a view that is to come counts by what it sees, and a point can have a ring of its own', () => {
  const tiles = row(9), first = b => b[3] <= 4 * TILE_SIZE, far = (t, p) => nearness(t, [{ x: 0, y: 0, z: 0, ...p }], 200).far; // first: it sees the squares 0 to 3
  assert.equal(far(tiles[3]), 400); assert.equal(far(tiles[3], { zoom: 4, sees: first }), 100); assert.equal(far(tiles[5], { zoom: 4, sees: first }), 720, 'beside the picture nothing is nearer');
  assert.equal(far(tiles[5], { only: true, sees: first }), Infinity); assert.equal(far(tiles[1], { only: true, sees: first }), 80);
  assert.equal(far(tiles[1], { ring: 100 }), 160); assert.equal(far(tiles[2], { ring: 100 }), 480);
  const both = nearness(tiles[2], [{ x: 0, z: 0 }, { x: 320, z: 0, later: 1 }], 200); assert.deepEqual([both.far, both.later, both.ground], [240, LATER, 240]); assert.equal(nearness(tiles[2], [{ x: 900, z: 0, later: 1 }], 200).later, Infinity);
});

test('what the next view needs comes after all that this one needs, and before what only stays', () => {
  const tiles = row(12), points = [{ x: 70, z: 0 }, { x: 9 * TILE_SIZE, z: 0, later: 1 }], here = [tiles[2]], ring = 120;
  let c = choose(tiles, points, { ring, here }); assert.deepEqual(files(c.want), ['t_0_0.glb', 't_10_0.glb', 't_1_0.glb', 't_2_0.glb', 't_8_0.glb', 't_9_0.glb']);
  assert.deepEqual([...c.want].map(t => tiles.indexOf(t)), [0, 1, 9, 8, 10, 2]); assert.ok(c.rank.get(tiles[1]) < c.rank.get(tiles[9]));
  c = choose(tiles, points, { ring, here, cap: 50 }); assert.deepEqual(c.drop, [tiles[2]], 'it gives its place'); assert.equal(c.want.size, 5);
  assert.deepEqual([...choose(tiles, [...points, { x: 5 * TILE_SIZE, z: 0, later: 2 }], { ring }).want].map(t => tiles.indexOf(t)), [0, 1, 9, 8, 10, 5, 4, 6], 'one view after the other');
  c = choose(tiles, points, { ring, here, cap: 20 }); assert.deepEqual(files(c.want), ['t_0_0.glb', 't_1_0.glb']); assert.equal(c.cut.length, 3);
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

test('what someone waits for, and what stands alone, comes and stays whatever the ring and the cap say', () => {
  const tiles = [tile(0, 0), tile(1, 0), tile(9, 0), tile(12, 0, { square: undefined, alone: true }), tile(20, 0, { square: undefined, interior: true }), tile(21, 0, { square: undefined, late: true })];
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

test('what a tile holds: its arrays twice, each once, and its pictures with their smaller copies, also when they have gone to the chip', () => {
  const box = new THREE.BoxGeometry(1, 1, 1), root = new THREE.Group(), own = box.index.array.byteLength + ['position', 'normal', 'uv'].reduce((n, k) => n + box.attributes[k].array.byteLength, 0);
  root.add(new THREE.Mesh(box), new THREE.Mesh(box), new THREE.InstancedMesh(box, undefined, 10)); const brick = { image: { width: 64, height: 32 }, name: 'brick' }, sizes = new Map(), all = () => contentsOf(root, 'a.glb', [brick], t => t.name, sizes);
  assert.deepEqual(all(), [['a.glb', 2 * (own + 10 * 64)], ['brick', pictureBytes(brick.image)]]); assert.equal(contentsOf(root, 'a.glb', [], null, sizes, 1)[0][1], own + 10 * 64); assert.ok(Math.abs(pictureBytes(brick.image) - 64 * 32 * 16 / 3) < 1e-6);
  brick.image = { width: 1, height: 1 }; assert.equal(all()[1][1], 64 * 32 * 16 / 3);
  const guess = guessContents({ file: 'b.glb', bytes: 100, tex: ['geo/x.bin', 'tex/brick.webp', 'tex/new.webp'] }, { 'geo/x.bin': 50 }, f => (f === 'tex/brick.webp' ? 'brick' : f), sizes);
  const sharp = guessContents({ file: 'b.glb', bytes: 100, tex: ['tex/new.webp'] }, {}, f => f, sizes, false); assert.ok(sharp[0][1] > guess[0][1] * 100 / 150 && sharp[1][1] > guess[2][1], 'a computer keeps every pixel');
  assert.equal(guess[0][0], 'b.glb'); assert.ok(guess[0][1] > 300 && guess[0][1] < 1500); assert.deepEqual(guess[1], ['brick', 64 * 32 * 16 / 3]); assert.ok(guess[2][1] > 1e6);
});

test('unreachableOnLite names a tile that a phone standing on it would not load', () => {
  const own = t => ({ at: t.center, tiles: [t.file], files: [], bytes: [], cells: [{ q: 0, box: [t.center[0] - 80, 0, -80, t.center[0] + 80, 9, 80] }] }), plain = (i, more) => tile(i, 0, { square: undefined, ...more });
  const site = (tiles, squares = tiles.map(own)) => ({ tiles, levels: { errors: [0.12, 0.25, 1], squares } }), street = [0, 1, 2].map(i => plain(i)), heavy = more => plain(9, { bytes: SMALL.cap / 8, ...more });
  assert.deepEqual(unreachableOnLite(site([...street, heavy()])), []); const two = [heavy(), heavy({ file: 'second.glb', overlay: true })];
  assert.deepEqual(unreachableOnLite(site([...street, ...two])), ['second.glb']); assert.deepEqual(unreachableOnLite(site(two, [{ ...own(two[0]), tiles: two.map(t => t.file) }])), two.map(t => t.file), 'a square that does not fit is never seen in full');
  assert.deepEqual(unreachableOnLite(site([plain(0, { tex: Array.from({ length: 200 }, (_, i) => `tex/${i}.webp`) })])), ['t_0_0.glb']); assert.deepEqual(unreachableOnLite({ tiles: street }), [], 'a site without levels');
});

// ---- viewer/world.js: a row of squares to the east, each with its levels ----
const file = glb({ parts: [{ name: 'Wall', at: [0, 2, 0], size: [4, 4, 1] }] }), S = TILE_SIZE;
const street = (n, more = {}) => {
  const tiles = Array.from({ length: n }, (_, i) => ({ file: `t_${i}_0.glb`, center: [i * S, 0] })), files = Object.fromEntries(tiles.map(t => [t.file, file]));
  return { profile: 'lite', tiles, files, levels: levelsOf(tiles, files), ...more };
};
const outlined = world => world.squares.length > 0 && world.squares.every(s => s.files.at(-1).root) && !world.levels.waiting.length; // every square has its last level, and what else is asked for is in
/** Until `what()` holds: as many looks as `ms` has room for, and not the time itself, so that a busy machine, where each turn of the page takes longer, has as many turns. */
const until = async (what, ms = 5000) => { for (let looks = ms / 10; !what(); looks--) { assert.ok(looks > 0, `not in time: ${what}`); await new Promise(r => setTimeout(r, 10)); } };
const inNow = world => world.tiles.flatMap((t, i) => (t.root ? [i] : [])).join(' '), rest = ms => new Promise(r => setTimeout(r, ms));
/** Go to x in steps of 5 m, as a flight of 40 m/s would, with the `camera` event of each picture. */
const go = async ({ app }, x) => { for (const c = app.camera.position; Math.abs(c.x - x) > 1e-6;) { c.x += Math.max(-5, Math.min(5, x - c.x)); app.emit('camera'); await rest(5); } };
/** Every download of `name` waits until open(). */
function gate(name) { const get = globalThis.fetch; let open, asked = 0; const shut = new Promise(r => { open = r; }); globalThis.fetch = async (url, o) => { if (String(url.url ?? url).endsWith(`main/${name}`)) { asked++; await shut; } return get(url, o); }; return { open, get asked() { return asked; } }; }

test('on lite the squares within the ring are in memory, and go one at a time behind the visitor', async () => {
  const c = await campus(street(12)), { app, world } = c, gone = [];
  try {
    await until(() => inNow(world) === '0 1'); assert.deepEqual([world.near.ring, world.near.cap, world.near.waiting, world.near.cut], [SMALL.ring, SMALL.cap, [], []]); assert.ok(world.near.held > 1000);
    app.on('tile:gone', ({ tile }) => gone.push([tile.file, performance.now()])); await go(c, 6 * S); await until(() => inNow(world) === '5 6 7' && !world.near.waiting.length);
    await until(() => gone.length >= 2); assert.equal(gone[0][0], 't_0_0.glb'); app.camera.position.x = 0; app.emit('camera'); await until(() => inNow(world) === '0 1'); const times = gone.slice(-3).map(g => g[1]); assert.ok(times[1] - times[0] > 10 && times[2] - times[1] > 10, `${times}`);
  } finally { c.close(); }
});

test('the visitor is followed while a file is still on its way, and one that comes too late is not unpacked', async () => {
  const dressed = [], c = await campus(street(12, { prepare: (root, tile, { level } = {}) => { if (!level) dressed.push(tile.file); } })), { app, world } = c;
  try {
    await until(() => inNow(world) === '0 1' && outlined(world)); const g = gate('t_5_0.glb'); await go(c, 4 * S); await until(() => g.asked); await go(c, 10 * S); await until(() => inNow(world) === '9 10 11'); assert.equal(world.tiles[5].state, 'loading');
    const was = world.progress.loaded; g.open(); await until(() => world.tiles[5].state === 'queued'); await rest(50); assert.ok(!dressed.includes('t_5_0.glb')); assert.equal(world.progress.loaded, was); assert.equal(g.asked, 1);
    await go(c, 5 * S); await until(() => world.tiles[5].root); assert.ok(dressed.includes('t_5_0.glb'));
  } finally { c.close(); }
});

/** A renderer that draws nothing, and whose shaders for the scene `name` are ready only after open(). */
function slowShaders(name) {
  const M = {}; let open = false, asked = 0; const program = { isReady: () => open };
  return { open: () => { open = true; }, get asked() { return asked; }, renderer: { compile: r => (r.name === name ? (asked++, new Set([M])) : new Set()), properties: { get: m => (m === M ? { currentProgram: program } : {}) }, getRenderTarget: () => null, setRenderTarget() {}, render() {}, initTexture() {}, extensions: { has: () => false }, info: { render: {} }, domElement: new EventTarget(), getContext: () => ({ isContextLost: () => false }) } };
}

test('a square that is ready only after the visitor has gone on, and stands still, goes again', async () => {
  const s = slowShaders('t_5_0'), c = await campus(street(12, { renderer: s.renderer })), { world } = c;
  try {
    await until(() => inNow(world) === '0 1' && outlined(world)); await go(c, 4 * S); await until(() => s.asked); await go(c, 10 * S); await until(() => inNow(world) === '9 10 11'); await rest(3000); assert.equal(world.tiles[5].state, 'loading'); // the way has come to rest too: nothing asks again
    s.open(); await until(() => world.tiles[5].state !== 'loading'); await until(() => inNow(world) === '9 10 11'); assert.equal(world.tiles[5].state, 'queued');
  } finally { c.close(); }
});

test('of a square that is turned away once it is unpacked nothing stays in memory', async () => {
  let c, root = null; c = await campus(street(12, { prepare: (r, tile, { level } = {}) => { if (c && !level && !root && tile.file === 't_5_0.glb') { root = r; c.app.camera.position.x = 10 * S; } } })); const { world } = c;
  try {
    await until(() => inNow(world) === '0 1' && outlined(world)); const g = gate('t_5_0.glb'); await go(c, 4 * S); await until(() => g.asked); g.open(); await until(() => root && world.tiles[5].state === 'queued');
    assert.deepEqual(Object.entries(world.tiles[5]).filter(([, v]) => v?.isObject3D || v === root).map(([k]) => k), []); assert.equal(root.parent, null);
  } finally { c.close(); }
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

test('nothing of the campus loads or goes while another place is shown, and a spot there is none on the campus', async () => {
  const c = await campus(street(12)), { app, world, asked } = c;
  try {
    await until(() => inNow(world) === '0 1' && outlined(world)); const n = asked.length; world.holdCampus(true); world.useGuest(); world.addGuest(new THREE.Mesh(new THREE.BoxGeometry(20, 1, 20))); await go(c, 5 * S); await rest(700); assert.equal(asked.length, n); assert.equal(inNow(world), '0 1');
    world.clearGuest(); world.holdCampus(false); await rest(700); assert.equal(asked.length, n); assert.equal(inNow(world), '0 1'); app.camera.position.x = 8 * S; app.emit('camera'); await until(() => inNow(world) === '7 8 9');
  } finally { c.close(); }
});

test('back from another place, a file that comes in before the visitor stands on the campus again asks for nothing by the spot there; the ground to stand on comes', async () => {
  const c = await campus(street(12)), { app, world, asked } = c;
  try {
    await until(() => inNow(world) === '0 1' && outlined(world)); const g = gate('t_2_0.glb'); await go(c, S); await until(() => g.asked); const n = asked.length;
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

test('on lite the levels come beside the near tiles, so no square stands empty while those load', async () => {
  const was = { ...SMALL }; Object.assign(SMALL, { ring: 600 }); const c = await campus(street(12, { wait: false })), g = gate('t_4_0.glb'), { world } = c; let complete = false; c.app.on('scene:complete', () => { complete = true; });
  try { await until(() => outlined(world)); assert.ok(!complete && g.asked && !world.tiles[4].root); g.open(); await until(() => complete); } finally { Object.assign(SMALL, was); c.close(); }
});

test('while data saver holds the rest back, the places that someone goes to do not pile up past the cap', async () => {
  const was = { ...SMALL }, c0 = await campus(street(1)); await until(() => c0.world.tiles[0].root); const one = c0.world.near.held; c0.close();
  Object.assign(SMALL, { cap: 6.5 * one }); const c = await campus(street(12, { stream: false })), { app, world } = c;
  try {
    await until(() => world.paused); for (let i = 4; i < 12; i++) { world.prioritize(i * S, 0); await until(() => world.isReady(i * S, 0)); app.camera.position.x = i * S; app.emit('camera'); }
    await until(() => world.near.held <= SMALL.cap && !world.tiles[0].root, 6000); assert.ok(world.paused && world.tiles[11].root && world.tiles[10].root);
  } finally { Object.assign(SMALL, was); c.close(); }
});

test('Load full campus takes the ring and the cap away', async () => {
  const c = await campus(street(12)), { world } = c;
  try { await until(() => inNow(world) === '0 1'); world.holdCampus(true); world.holdCampus(false); // the other place did not come: the visitor has not moved
    await world.loadAll(); assert.equal(world.near, null); assert.ok(world.tiles.every(t => t.root)); await go(c, 5 * S); await rest(100); assert.ok(world.tiles.every(t => t.root)); } finally { c.close(); }
});

test('the panel offers the whole campus, says how far it is, and nothing once it is in', () => {
  assert.equal(downloadOf(100.8e6), '50 MB', 'as the server sends it, packed');
  const words = more => { const w = detailWords({ lite: false, whole: false, paused: false, share: 0.254, left: '90 MB', done: false, ...more }); return w && [w.text, w.busy]; };
  assert.deepEqual(words(), ['Load full campus · 90 MB', false]); assert.deepEqual(words({ whole: true }), ['Loading full campus · 25%', true]);
  for (const over of [{ whole: true, done: true }, { done: true }, { lite: true, whole: true, done: true }]) assert.equal(words(over), null); assert.deepEqual(words({ paused: true }), ['Load full campus · 90 MB', false]);
  for (const done of [false, true]) assert.deepEqual(words({ lite: true, done }), ['Load full campus · 90 MB', false]); assert.deepEqual(words({ lite: true, paused: true }), ['Load more detail', false]);
});

// ---- the same on a computer (the full profile). 50 degrees over 800 pixels: a square is drawn in full nearer than 206 m
const desk = (n, more) => street(n, { profile: 'full', ...more }), settledNow = world => outlined(world) && !world.near.waiting.length;

test('a computer holds the squares that its screen shows in full, and lets go of what is far', async () => {
  const c = await campus(desk(14)), { app, world, asked } = c;
  try {
    await until(() => settledNow(world) && inNow(world) === '0 1 2'); const { ring, cap, cut } = world.near; assert.ok(Math.abs(ring - 225.9) < 0.1, `${ring}`); assert.deepEqual([cap, cut], [DESK.cap, []]);
    assert.equal(asked.filter(f => f.startsWith('t_')).length, 4, 'the first four, for the first view'); await go(c, 6 * S); await until(() => settledNow(world) && /^4 5 6 7( 8)?$/.test(inNow(world))); assert.ok(world.squares.every(s => s.cells[0].now >= 0));
    app.renderer.domElement.height = 1600; app.emit('quality'); await until(() => settledNow(world) && world.near.ring > 400 && inNow(world).startsWith('3 4 5 6 7 8 9')); // twice as sharp a screen, twice as far
  } finally { c.close(); }
});

test('a computer has six tiles on their way at once, a phone three: at 120 m/s three do not keep up', async () => {
  for (const [set, many] of [[desk(20), 6], [street(20), 3]]) {
    const c = await campus(set), { app, world } = c, coming = () => world.tiles.filter(t => t.state === 'loading').length;
    try {
      await until(() => !world.near.waiting.length); assert.equal(coming(), 0); app.renderer.domElement.height = 2400; app.camera.position.x = 10 * S; app.emit('camera');
      assert.equal(coming(), Math.min(many, world.near.waiting.length)); assert.equal(coming(), many); await until(() => !world.near.waiting.length);
    } finally { c.close(); }
  }
});

test('while the opening view waits for the town round the campus, a computer has three files on their way as a phone does, the town first', async () => {
  const set = desk(3, { begin: { x: 0, z: 0 }, focus: new THREE.Vector3(), up: 900, wait: false }), more = Array.from({ length: 14 }, (_, i) => ({ file: `u_${i}.glb`, center: [S, 0] })); for (const t of [...more, { file: 'context.glb' }]) { set.tiles.push(t); set.files[t.file] = file; } set.levels.squares[1].tiles.push(...more.map(t => t.file));
  const c = await campus(set), town = gate('context.glb'), { world } = c, coming = () => world.tiles.filter(t => t.state === 'loading').map(t => t.file); let most = 0; const look = setInterval(() => { if (town.asked) most = Math.max(most, coming().length); }, 1);
  try { await until(() => town.asked); await until(() => coming().length === 1 && world.near.waiting.length === 0); assert.equal(most, 3); town.open(); await until(() => world.townIn); } finally { clearInterval(look); c.close(); }
});

test('without levels, with every tile asked for by name, and in a test of a few, no square goes: nothing would stand there', async () => {
  for (const set of [desk(9, { levels: undefined }), desk(9, { whole: true })]) { const c = await campus(set), { world } = c; try { assert.equal(world.near, null); assert.ok(world.tiles.every(t => t.root)); } finally { c.close(); } }
});

test('from above the ring lies round the eye, and round the start of the walk until the opening view is left; a turn on the spot asks for nothing', async () => {
  const look = new THREE.Vector3(), files = desk(16, { begin: { x: 0, z: 0 }, focus: look, up: 900 }), c = await campus(files), { app, world, asked } = c, eye = app.camera.position;
  try {
    await until(() => settledNow(world)); assert.match(inNow(world), /^0 1( |$)/); eye.set(8 * S, 100, 0); app.emit('camera'); await until(() => settledNow(world) && / 7 8 9$/.test(inNow(world))); assert.match(inNow(world), /^0 1 /, 'the target is still at the start');
    const n = asked.length; for (const x of [-3, 6, 12]) { look.set(x * S / 4, 0, 40); app.camera.lookAt(look); app.emit('camera'); await rest(60); } assert.equal(asked.length, n);
    look.x = 8 * S; app.emit('camera'); await until(() => inNow(world) === '7 8 9');
  } finally { c.close(); }
});

test('Load full campus works on a computer too: every tile comes and stays, and the campus is complete again', async () => {
  const c = await campus(desk(12)), { app, world } = c; let told = 0, whole = 0; app.on('profile', () => { told++; }); app.on('scene:complete', () => { whole++; });
  try { await until(() => settledNow(world)); assert.ok(!world.tiles[9].root); await world.loadAll(); assert.equal(world.near, null); assert.ok(world.tiles.every(t => t.root)); assert.deepEqual([told, whole], [1, 1]); await go(c, 5 * S); await rest(100); assert.ok(world.tiles.every(t => t.root)); await world.loadAll(); assert.deepEqual([told, whole], [1, 1]); } finally { c.close(); }
});

test('Load full campus while data saver holds the rest back brings every tile', async () => {
  const c = await campus(desk(12, { stream: false })), { app, world } = c; let whole = false; app.on('scene:complete', () => { whole = true; });
  try { await until(() => world.paused); assert.equal(world.whole, false); world.loadAll(); world.resume(); await until(() => whole); assert.ok(world.whole && world.tiles.every(t => t.root)); } finally { c.close(); }
});

test('what the film is about to show comes while the shot before it runs, after what is needed now, with the levels that it needs; foreseen() says when it may start', async () => {
  const c = await campus(desk(20)), { app, world, asked } = c, at = (x, more) => ({ position: [x * S, 20, 0], target: [x * S + 100, 0, 0], fov: 50, ...more });
  try {
    await until(() => settledNow(world)); const n = asked.length; assert.equal(world.foreseen(), true, 'nothing is foreseen');
    world.foresee([at(8), at(14, { later: 1 })], { only: true }); assert.equal(world.foreseen(), false); await until(() => world.foreseen()); assert.ok([8, 9].every(i => world.tiles[i].root)); await until(() => settledNow(world) && [14, 15].every(i => world.tiles[i].root));
    const order = asked.slice(n).filter(f => f.startsWith('t_')).map(f => +/\d+/.exec(f)[0]); assert.deepEqual(order.map(i => i < 12), [true, true, false, false], `${order}`); assert.ok(!order.includes(7), 'behind the eye of the shot'); assert.ok(world.squares[11].files[0].root, 'the first level where the shot sees one');
    app.camera.position.x = 14 * S; app.camera.lookAt(15 * S, 0, 0); app.emit('camera'); world.foresee([at(14)], { only: true }); assert.equal(world.foreseen(), true); assert.equal(world.squares[14].cells[0].now, 0); assert.equal(world.squares[15].cells[0].now, 0, 'drawn in full at once');
    world.foresee(); await until(() => settledNow(world) && /^(12 )?13 14 15( 16)?$/.test(inNow(world)));
  } finally { c.close(); }
});

test('where the cap has no room for the place the user comes back to, the film keeps its first levels', async () => {
  const was = { ...DESK }, c = await campus(desk(20)), { app, world } = c, at = (x, more) => ({ position: [x * S, 20, 0], target: [x * S + 100, 0, 0], fov: 50, ...more });
  try {
    const stand = x => { app.camera.position.x = x * S; app.emit('camera'); };
    stand(14); await until(() => settledNow(world) && world.tiles[15].root); stand(0); await until(() => settledNow(world) && /^0 1( 2)?$/.test(inNow(world))); // what a tile holds is known once it was in
    DESK.levels = 1; stand(0.1); await until(() => !world.squares[0].files[0].root); DESK.levels = was.levels; stand(0); await until(() => settledNow(world)); assert.ok(!world.squares[0].files[0].root, 'the full tiles stand there'); DESK.cap = 2.5 * world.near.held / inNow(world).split(' ').length;
    const back = { position: app.camera.position.toArray(), target: [100, 0, 0], fov: 50, later: 2, around: true };
    app.camera.position.set(14 * S, 20, 0); app.camera.lookAt(15 * S, 0, 0); app.emit('camera'); world.foresee([at(14), back], { only: true });
    await until(() => settledNow(world) && !world.tiles[0].root); await until(() => world.squares[0].files[0].root);
    app.camera.position.set(...back.position); app.camera.lookAt(...back.target); world.foresee(); app.emit('camera'); assert.equal(world.squares[0].cells[0].now, 1, 'not in its last level as the user comes back');
  } finally { Object.assign(DESK, was); c.close(); }
});

test('a long lens asks for what it looks at from farther off, and for nothing beside it', async () => {
  const c = await campus(desk(20)), { app, world } = c;
  try {
    await until(() => settledNow(world)); app.camera.fov = 12; app.camera.updateProjectionMatrix(); app.camera.lookAt(800, 2, 0); app.emit('camera'); await until(() => settledNow(world) && world.tiles[6].root); assert.ok(!world.tiles[7].root, 'to 206 m times 4.4');
    app.camera.lookAt(-800, 2, 0); app.emit('camera'); await until(() => /^0 1( 2)?$/.test(inNow(world)));
  } finally { c.close(); }
});

test('a phone too brings what the film shows, round the camera and round what it looks at, within its own ring and only what is in the picture', async () => {
  const c = await campus(street(12)), { world } = c, list = () => inNow(world).split(' ').map(Number);
  try {
    await until(() => inNow(world) === '0 1'); world.foresee([{ position: [6 * S, 20, 0], target: [8 * S, 0, 0], fov: 50 }], { only: true });
    await until(() => world.foreseen() && list().includes(8)); assert.ok(list().includes(7), inNow(world)); assert.ok(!list().some(n => (n > 1 && n < 6) || n > 9), `behind the camera: ${inNow(world)}`);
    world.foresee(); await until(() => inNow(world) === '0 1'); assert.equal(world.foreseen(), true);
  } finally { c.close(); }
});

test('a pick meets what stands where the full tiles are not in, and an exact one brings them first', async () => {
  const S0 = S, tiles = Array.from({ length: 12 }, (_, i) => ({ file: `t_${i}_0.glb`, center: [i * S0, 0] })), files = {}; // a wall 4 m high in each square, 0.4 m nearer in the last level
  for (const t of tiles) files[t.file] = glb({ parts: [{ name: 'Wall', at: [t.center[0], 2, 0], size: [1, 4, 40] }] });
  const c = await campus({ profile: 'full', tiles, files, levels: levelsOf(tiles, files, (k, t, name) => glb({ parts: [{ name, at: [t.center[0], 2, 0], size: [1 + k * 0.8 / 3, 4, 40] }] })) }), { app, world } = c;
  try {
    await until(() => settledNow(world)); app.canvas = { getBoundingClientRect: () => ({ left: 0, top: 0, width: 200, height: 100 }) }; app.camera.position.set(8.5 * S0, 2, 0); app.camera.lookAt(9 * S0, 2, 0); app.camera.updateMatrixWorld();
    assert.equal(world.groundAt(9 * S0, 0), null); assert.ok(Math.abs(world.roughGroundAt(9 * S0, 0) - 4) < 1e-6); assert.equal(world.roughGroundAt(9 * S0 + 20, 0), null); assert.equal(world.roughGroundAt(0, 0), null, 'the full tile is in');
    const seen = world.pick(100, 50); assert.ok(seen.rough); assert.ok(Math.abs(seen.point.x - (9 * S0 - 0.9)) < 1e-3, `${seen.point.x}`); assert.ok(seen.normal.x < -0.99);
    const g = gate('t_9_0.glb'), exact = world.pickExact(100, 50); await until(() => g.asked); app.camera.lookAt(0, 2, 0); app.camera.updateMatrixWorld(); g.open(); // the visitor turns while it waits
    const hit = await exact; assert.ok(!hit.rough); assert.ok(Math.abs(hit.point.x - (9 * S0 - 0.5)) < 1e-3, `${hit.point.x}`); assert.equal(hit.object.name, 'Wall');
    app.camera.lookAt(8.5 * S0, 900, 0.1); app.camera.updateMatrixWorld(); assert.equal(await world.pickExact(100, 50), null);
  } finally { c.close(); }
});

test('an exact pick by the edge of a square brings the next square too, where something may stand before what it met', async () => {
  const S0 = S, edge = 8.5 * S0, tiles = Array.from({ length: 12 }, (_, i) => ({ file: `t_${i}_0.glb`, center: [i * S0, 0] })), files = {}, front = { 8: [0.2, -0.1], 9: [0.05, 0.5] }; // metres past the edge: the full wall, and that of the last level
  const wall = (i, name, last) => glb({ parts: [{ name, at: [(front[i] ? edge + front[i][last] : i * S0) + 0.5, 2, 0], size: [1, 4, 40] }] }); tiles.forEach((t, i) => { files[t.file] = wall(i, 'Wall', 0); });
  const c = await campus({ profile: 'full', tiles, files, levels: levelsOf(tiles, files, (k, t, name) => wall(tiles.indexOf(t), name, 1)) }), { app, world } = c;
  try {
    await until(() => settledNow(world)); app.canvas = { getBoundingClientRect: () => ({ left: 0, top: 0, width: 200, height: 100 }) }; app.camera.position.set(8 * S0, 2, 0); app.camera.lookAt(9 * S0, 2, 0); app.camera.updateMatrixWorld();
    const seen = world.pick(100, 50); assert.ok(seen.rough && Math.abs(seen.point.x - (edge - 0.1)) < 1e-3, `${seen.point.x - edge}`);
    const g = gate('t_9_0.glb'); let told = false; const exact = world.pickExact(100, 50).finally(() => { told = true; }); await until(() => world.tiles[8].root && g.asked); await new Promise(f => setTimeout(f, 200)); assert.ok(!told, 'it waits for the next square'); g.open();
    const hit = await exact; assert.ok(!hit.rough && world.isReady(hit.point.x, hit.point.z)); assert.ok(Math.abs(hit.point.x - (edge + 0.05)) < 1e-3, `${hit.point.x - edge}`);
  } finally { c.close(); }
});

test('an exact pick of a square whose tile never comes gives what stands there', async () => {
  const set = desk(3, { whole: true }), was = console.error; console.error = () => {}; set.files['t_1_0.glb'] = ''; const c = await campus({ ...set, wait: false }), { app, world } = c;
  try {
    await until(() => outlined(world) && world.tiles[1].fails); app.canvas = { getBoundingClientRect: () => ({ left: 0, top: 0, width: 200, height: 100 }) }; app.camera.position.set(0, 2, 20); app.camera.lookAt(0, 2, 0); app.camera.updateMatrixWorld();
    world.tiles[1].fails = 3; const hit = await world.pickExact(100, 50); assert.ok(hit); // both squares' walls stand at the origin in this set
    for (const ready of [true, false]) { // a town: what stands there is measured, the plain ground of a square that does not come is not
      const ground = new THREE.Mesh(new THREE.BoxGeometry(20, 20, 1)); ground.updateMatrixWorld(); world.useGuest({ squares: { isReady: () => ready, isLoaded: () => true, prioritize() {} } }); world.addSolid(ground); assert.equal(Boolean(await world.pickExact(100, 50)), ready);
    }
  } finally { console.error = was; c.close(); }
});

// ---- the choice on the start card (world.load `place`) ----
const ring = () => { const s = street(6); s.files['skirt.glb'] = file; s.tiles.push({ file: 'skirt.glb', center: null }); return s; };
const glbs = asked => asked.filter(f => f.endsWith('.glb'));

test('nothing of the campus is asked for until the visitor chooses it', async () => {
  let choose; const c = await campus({ ...ring(), begin: { x: 0, z: 0 }, place: new Promise(r => { choose = r; }), wait: false }), { app, world, asked } = c, said = []; for (const e of ['campus:start', 'scene:ready']) app.on(e, () => said.push(e));
  try {
    await until(() => world.tiles.length); await rest(50); assert.deepEqual(glbs(asked), []); assert.deepEqual(said, []); let bar = null; app.on('progress', p => { bar = { ...p }; }); world.startIn(); choose('walk');
    await until(() => inNow(world).startsWith('0 1') && said.length === 2); assert.deepEqual(said, ['campus:start', 'scene:ready']); assert.ok(world.tiles.find(t => t.file === 'skirt.glb').root);
    assert.ok(bar.loaded > 0 && bar.loaded <= bar.first, 'the bar of a walk ends with the squares round its start, not with the ground');
  } finally { c.close(); }
});
test('a visit that begins in the town gets the campus with the way back, its ground too', async () => {
  const c = await campus({ ...ring(), begin: { x: 0, z: 0 }, place: 'bloomfield', wait: false }), { app, world, asked } = c, said = []; for (const e of ['campus:start', 'scene:ready']) app.on(e, () => said.push(e));
  try {
    await until(() => said.length); world.rest(true); world.holdCampus(true); world.useGuest(); world.rest(false); await rest(100);
    assert.deepEqual(said, ['scene:ready']); assert.deepEqual(glbs(asked), []);
    await world.early(2 * S, 0); assert.deepEqual(said, ['scene:ready', 'campus:start']); assert.deepEqual(glbs(asked).sort(), ['skirt.glb', 't_2_0.glb']); assert.equal(inNow(world), '', 'it waits beside the town');
    app.camera.position.x = 2 * S; world.clearGuest(); world.holdCampus(false); world.prioritize(2 * S, 0); await until(() => world.isReady(2 * S, 0) && world.tiles.find(t => t.file === 'skirt.glb').root);
    await go(c, 2.5 * S); await until(() => world.tiles[3].root && outlined(world)); assert.equal(said.length, 2); assert.equal(glbs(asked).filter(f => f === 'skirt.glb').length, 1);
  } finally { c.close(); }
});
test('with data saver the first batch of the campus comes when the town does not, and no more', async () => {
  for (const whole of [false, true]) {
    const c = await campus({ ...ring(), begin: { x: 0, z: 0 }, place: 'bloomfield', stream: false, whole }), { world } = c;
    try { await until(() => world.paused); world.rest(false); await until(() => world.tiles.find(t => t.file === 'skirt.glb').root && world.isLoaded(0, 0)); await rest(100); assert.ok(!world.tiles[5].root); } finally { c.close(); }
  }
});
test('the campus comes at once when the town does not', async () => {
  const c = await campus({ ...ring(), begin: { x: 0, z: 0 }, place: 'bloomfield', wait: false }), { app, world } = c; let ready = false; app.on('scene:ready', () => { ready = true; });
  try { await until(() => ready); world.rest(false); await until(() => inNow(world).startsWith('0 1') && world.tiles.find(t => t.file === 'skirt.glb').root && outlined(world)); } finally { c.close(); }
});
