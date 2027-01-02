// The lighter levels of the squares in the scene (viewer/levels.js), with viewer/world.js over tiles made here.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus, levelsOf } from './world-rig.mjs';
import { TILE_SIZE as S } from '../viewer/schedule.js';
import { SMALL } from '../viewer/near-math.js';
import { fakeGl } from './fake-gl.mjs';

const wall = glb({ parts: [{ name: 'Wall', at: [0, 2, 0], size: [4, 4, 1] }] }), rest = ms => new Promise(r => setTimeout(r, ms));
/** Until `what()` holds: as many looks as `ms` has room for, and not the time itself, so that a busy machine, where each turn of the page takes longer, has as many turns. */
const until = async (what, ms = 5000) => { for (let looks = ms / 5; !what(); looks--) { assert.ok(looks > 0, `not in time: ${what}`); await rest(5); } };
/** `n` squares in a row to the east with `each` tiles in every one, and their levels. */
function street(n, each = 1, more = {}) {
  const at = i => [i * S, 0], one = Array.from({ length: n }, (_, i) => ({ file: `s_${i}.glb`, center: at(i) })), files = {}, levels = levelsOf(one, files);
  const tiles = one.flatMap((_, i) => Array.from({ length: each }, (_, k) => ({ file: `t_${i}_${k}.glb`, center: at(i) }))); for (const t of tiles) files[t.file] = wall;
  levels.squares.forEach((s, i) => { s.tiles = tiles.filter(t => t.center[0] === i * S).map(t => t.file); });
  return { tiles, files, levels, ...more };
}
const go = ({ app }, x, y = 2) => { app.camera.position.set(x, y, 0); app.emit('camera'); }, settled = world => world.levels.waiting.length === 0;
/** Every download whose name `f` picks waits until open(). */
function gate(f) { const get = globalThis.fetch; let open; const shut = new Promise(r => { open = r; }); globalThis.fetch = async (url, o) => { if (f(String(url.url ?? url))) await shut; return get(url, o); }; return { open }; }
/** What each square draws: its full tiles 0, a level, `-` for nothing; and never two at once, nor a part of the full tiles while a level stands. */
const drawn = world => world.squares.map(s => {
  const roots = s.tiles.map(t => t.root).filter(Boolean), full = roots.filter(r => r.visible).length, low = s.files.filter(f => f.root?.visible && f.root.children[0].visible);
  assert.ok(low.length + !!full <= 1, `${s.at}: ${low.map(f => f.k)} and ${full} full tiles`); return low.length ? low[0].k : full ? 0 : '-';
}).join(' ');

test('every square stands in its last level first, then each asks for what the eye would tell apart, and nothing more', async () => {
  const c = await campus(street(14, 1, { whole: true })), { world, asked } = c;
  try {
    await until(() => settled(world)); const levels = asked.filter(f => f.startsWith('levels/')), last = levels.map(f => f[7] === '3').lastIndexOf(true); assert.equal(last, 13, `${levels.slice(0, 20)}`);
    // 50 degrees over 800 pixels: the first level is as good from 206 m, the second from 429, the last from 1715; one that stands already stays from 1429 on (level-math.js KEEP)
    await until(() => /^0 0 1 1 2 2 2 2 2 2 ([23]) \1 3 3$/.test(drawn(world))); assert.equal(levels.length, 14 + 2 + 8); assert.equal(world.levels.in, 24);
  } finally { c.close(); }
});

test('the full tiles of a square take over when all of them are in, and until then the level stands', async () => {
  const c = await campus(street(2, 3, { wait: false })), g = gate(u => u.endsWith('t_1_2.glb')), { world } = c;
  try {
    await until(() => world.tiles.filter(t => t.root).length === 5 && settled(world)); assert.equal(drawn(world), '0 1'); assert.equal(world.viewState().ready, true);
    g.open(); await until(() => world.tiles.every(t => t.root)); assert.equal(drawn(world), '0 0');
  } finally { c.close(); }
});

test('where no level came, the tiles that are in show, also when one of the square is missing', async () => {
  const set = street(3, 2, { whole: true }), was = console.warn; for (const s of set.levels.squares) for (const f of s.files) set.files[f] = undefined; console.warn = () => {};
  const c = await campus({ ...set, wait: false }), g = gate(u => u.endsWith('t_2_1.glb')), { world } = c;
  try { await until(() => world.tiles.filter(t => t.root).length === 5); assert.equal(drawn(world), '0 0 0'); assert.ok(world.squares[2].cells[0].now < 0); g.open(); await until(() => world.tiles[5].root); assert.equal(drawn(world), '0 0 0'); } finally { console.warn = was; c.close(); }
});

test('a level that did not come is asked for again, and a coarser one stands meanwhile', async () => {
  const set = street(5, 1, { whole: true }), name = 'levels/2_s_4.glb', file = set.files[name]; set.files[name] = undefined; const was = console.warn; let told = 0; console.warn = () => { told++; };
  const c = await campus({ ...set, wait: false }), { world } = c;
  try {
    await until(() => world.squares[4]?.files[1].fails === 1); await until(() => drawn(world).endsWith('0')); assert.equal(told, 1); await until(() => world.levels.waiting.length === 1); assert.deepEqual(world.levels.waiting, [name]);
    set.files[name] = file; await until(() => settled(world), 7000); assert.ok(drawn(world).endsWith('2'));
  } finally { console.warn = was; c.close(); }
});

test('a tile that never comes leaves its square to the levels, and holds no first view for ever', async () => {
  const set = street(2, 2); set.files['t_1_1.glb'] = ''; const was = console.error; console.error = () => {};
  const c = await campus({ ...set, wait: false }), { app, world } = c;
  try { app.camera.lookAt(400, 2, 0); await until(() => world.tiles[3]?.fails === 1 && settled(world)); assert.equal(drawn(world), '0 1'); assert.equal(world.viewState().ready, true); } finally { console.error = was; c.close(); }
});

test('on a phone the levels keep to their cap: the last of all squares stay, and the others share what is short', async () => {
  const was = { ...SMALL }, probe = await campus(street(1, 1, { profile: 'lite' })); await until(() => settled(probe.world)); const one = probe.world.squares[0].files[2].weight[0][1] / 2; probe.close(); // the last level counts twice: in the page and on the chip
  const set = street(14, 1, { profile: 'lite' }); for (const s of set.levels.squares) s.bytes = [one / 11, one / 8, 2 * one / 5]; // so that the guess is what it holds
  Object.assign(SMALL, { levels: (14 * 2 + 3.5) * one }); const c = await campus(set), { world } = c; let most = 0; c.app.on('level', () => { most = Math.max(most, world.levels.held); });
  try {
    await until(() => settled(world)); assert.equal(world.levels.in, 17); assert.deepEqual(world.levels.cut, []); await until(() => drawn(world) === '0 0 2 2 2 3 3 3 3 3 3 3 3 3'); // the worst is 1.2 pixels off
    for (const x of [4, 9, 13, 2]) { go(c, x * S); await until(() => settled(world) && world.near.waiting.length === 0); assert.ok(world.squares.every(s => s.files[2].root)); assert.ok(!drawn(world).includes('-')); }
    assert.ok(most <= SMALL.levels + one, `${most / one}`);
  } finally { Object.assign(SMALL, was); c.close(); }
});

test('a view that asks for more than a phone may hold is ready once all is in that will come', async () => {
  const was = { ...SMALL }, probe = await campus(street(1, 1, { profile: 'lite' })); await until(() => settled(probe.world)); const one = probe.world.squares[0].files[2].weight[0][1] / 2; probe.close();
  const set = street(9, 1, { profile: 'lite', wait: false }); for (const s of set.levels.squares) s.bytes = [one / 11, one / 8, 2 * one / 5];
  Object.assign(SMALL, { levels: (9 * 2 + 0.2) * one }); const c = await campus(set), { app, world } = c;
  try {
    app.renderer.domElement.height = 1600; app.camera.lookAt(800, 2, 0); await until(() => settled(world) && world.levels.cut.length > 0 && world.levels.in === 9);
    assert.equal(world.viewState().ready, true, 'what is not in stays 3 pixels off, and nobody waits for that'); assert.deepEqual(world.viewWaiting().tiles, []);
  } finally { Object.assign(SMALL, was); c.close(); }
});

test('full tiles that no level can stand for yet stay on a phone, and go when one can', async () => {
  const c = await campus(street(9, 1, { profile: 'lite', wait: false })), g = gate(u => /levels\/[12]_s_5/.test(u)), { world } = c;
  try {
    await until(() => world.tiles[1]?.root && world.levels.waiting.length === 1); go(c, 5 * S); await until(() => world.tiles[5].root && !world.tiles[0].root); await until(() => drawn(world).startsWith('2 2 1 1 0 0 0'));
    go(c, 8 * S); await until(() => world.tiles[8].root && !world.tiles[4].root); await rest(700); assert.ok(world.tiles[5].root, 'the last level is 2.1 pixels off there'); g.open(); await until(() => !world.tiles[5].root); assert.match(drawn(world), /^(\S ){5}1 /);
  } finally { c.close(); }
});

test('the shape of a level leaves the page once the chip has it, but the last one; after a lost context the files come again, and the last level stands meanwhile', async () => {
  const f = fakeGl(); f.canvas.height = 800; const renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl }), c = await campus(street(5, 1, { profile: 'lite', renderer })), { app, world, asked } = c;
  const meshes = k => world.squares.flatMap(s => s.files[k - 1].root?.children ?? []), page = k => meshes(k).map(o => o.geometry.attributes.position.array).filter(Boolean).length, draw = () => { f.sent.draws.length = 0; renderer.render(app.scene, app.camera); return f.sent.draws.length; };
  try {
    app.look.invalidateShadows = () => {}; app.camera.lookAt(800, 2, 0); app.camera.updateMatrixWorld(); await until(() => settled(world) && drawn(world) === '0 0 1 1 2'); assert.ok(meshes(1).length >= 2); assert.deepEqual([1, 2, 3].map(page), [0, 0, 5]); assert.equal(draw(), 5);
    const n = asked.length; f.lose(); draw(); f.back(); assert.match(drawn(world), /^0 0 [03] [03] 3$/); // full tiles of the first batch may still be in assert.equal(draw(), 5, 'nothing is drawn that has no shape'); await until(() => settled(world) && drawn(world) === '0 0 1 1 2'); assert.ok(asked.length >= n + 3 && !asked.slice(n).some(u => u.startsWith('levels/3'))); assert.equal(draw(), 5); assert.equal(page(1), 0);
  } finally { c.close(); }
});

test('no level loads while data saver holds the rest back, nor while another place is shown', async () => {
  const c = await campus(street(6, 1, { stream: false, whole: true })), { world, asked } = c, n = () => asked.filter(f => f.startsWith('levels/')).length;
  try {
    await until(() => world.paused); go(c, 50); await rest(50); assert.equal(n(), 0); world.holdCampus(true); world.resume(); await rest(150); assert.equal(n(), 0); world.holdCampus(false); await until(() => settled(world)); assert.ok(n() >= 6);
  } finally { c.close(); }
});

/** A visit that opens on the view from above, straight down here, while it loads. */
const opening = async (more = {}) => { const c = await campus(street(14, 4, { wait: false, begin: { x: 0, z: 0 }, focus: new THREE.Vector3(), up: 300, ...more })); c.app.camera.rotation.x = -Math.PI / 2; return c; };
test('the opening view from above comes from the levels alone: the full tiles of the walk\'s start follow once it stands', async () => {
  const c = await opening(), g = gate(u => u.includes('levels/')), { app, world, asked } = c, full = () => world.tiles.filter(t => t.state !== 'queued').length; let ready = 0; app.on('scene:ready', () => ready++);
  try {
    await until(() => ready && world.levels.loading); await rest(80); // a gate holds a download back before it is in `asked`
    assert.equal(full(), 0); assert.equal(app.bounds.max.y, 4); // the heights that a view and the floor go by are there all the same
    g.open(); await until(() => world.viewState().ready); await until(() => settled(world) && world.tiles[0].root); assert.ok(full() >= 4); assert.equal(new Set(asked).size, asked.length); // nothing twice
  } finally { c.close(); }
});
test('for a visitor who asks to walk first, the squares of the start come before any level', async () => {
  const c = await opening(), g = gate(u => /\/t_\d/.test(u)), { app, world, asked } = c; let there = false; app.on('scene:start', () => world.startIn().then(() => { there = true; }));
  try {
    await until(() => world.tiles[0]?.state === 'loading'); await rest(150);
    assert.deepEqual([asked.filter(f => f.startsWith('levels/')), there], [[], false]); g.open(); await until(() => there); assert.ok(world.isLoaded(0, 0)); await until(() => world.viewState().ready && settled(world)); assert.equal(new Set(asked).size, asked.length);
    await world.startIn(); assert.ok(world.levels.in > 0); // later it holds nothing up
  } finally { c.close(); }
});
test('once the squares of the start are in, the full tiles ahead of the walker come beside the levels, which are not waited for', async () => {
  const c = await opening(), g = gate(u => u.includes('levels/')), { app, world, asked } = c; let there = false; app.on('scene:start', () => world.startIn().then(() => { there = true; }));
  try {
    await until(() => there && asked.includes('t_1_0.glb')); assert.equal(world.levels.in, 0);
    g.open(); await until(() => world.viewState().ready && settled(world)); assert.equal(new Set(asked).size, asked.length);
  } finally { c.close(); }
});
test('while a view is held up, or someone waits for tiles by name, the levels out of view leave them the line', async () => {
  const c = await opening(), { app, world, asked } = c, view = gate(u => /1_s_1\.glb/.test(u)), named = gate(u => /\/t_9_/.test(u)); app.covered = true;
  const far = () => asked.filter(f => f.startsWith('levels/') && +f.match(/_(\d+)\.glb/)[1] > 3).length; // 300 m up the view ends in the third square
  try {
    await until(() => world.levels.in > 0); await rest(150); assert.equal(far(), 0); assert.ok(!world.viewState().ready);
    world.prioritize(9 * S, 0); view.open(); await until(() => world.viewState().ready); app.covered = false; await rest(150); assert.equal(far(), 0);
    named.open(); await until(() => settled(world) && world.squares.every(s => s.files[2].root)); assert.equal(far() > 9, true); assert.equal(new Set(asked).size, asked.length);
  } finally { c.close(); }
});
test('while the loading picture covers the view, no coarser level comes for a square that is to show a finer one: nobody would see it', async () => {
  const c = await opening(), { app, world, asked } = c, fine = gate(u => /1_s_1\.glb/.test(u)), last = () => asked.filter(f => /^levels\/3_s_[012]\./.test(f)).length; app.covered = true;
  try {
    await until(() => world.levels.in > 0); await rest(150); assert.equal(last(), 0); assert.ok(!world.viewState().ready);
    fine.open(); await until(() => world.viewState().ready); assert.ok(world.squares[1].files[0].root);
    app.covered = false; await until(() => settled(world) && last() === 3); assert.equal(new Set(asked).size, asked.length); // they come when a walker may need them, and for the rays
  } finally { c.close(); }
});
test('until the last level of a square is in, its finer one tells the heights and keeps its shapes in the page for that; then they leave', async () => {
  const f = fakeGl(); f.canvas.height = 800; const renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl }), c = await opening({ renderer }), { app, world } = c, base = gate(u => /3_s_0\.glb/.test(u)), full = gate(u => /\/t_\d/.test(u)); app.covered = true;
  const s = () => world.squares[0], fine = () => s().files.find(g => g.root && !g.base), shape = () => { let a; fine().root.traverse(o => { a ??= o.geometry?.attributes.position; }); return (a.data ?? a).array; };
  try {
    await until(() => s() && fine() && world.viewState().ready); assert.ok(!s().files[2].root); assert.ok(shape()); assert.ok(Math.abs(world.roughGroundAt(0, 0) - 4) < 0.01);
    app.covered = false; base.open(); await until(() => s().files[2].root); assert.equal(fine() && shape(), null); assert.ok(Math.abs(world.roughGroundAt(0, 0) - 4) < 0.01);
  } finally { full.open(); c.close(); }
});
test('when the finer level does not come, the coarser one does, before the full tiles, and the view opens', async () => {
  const was = console.warn; console.warn = () => {}; const set = street(14, 4, { wait: false, begin: { x: 0, z: 0 }, focus: new THREE.Vector3(), up: 300 }); set.files['levels/1_s_1.glb'] = undefined;
  const c = await campus(set), { app, world, asked } = c; app.covered = true; app.camera.rotation.x = -Math.PI / 2;
  try { await until(() => world.squares[1]?.files[0].fails && world.viewState().ready); const at = asked.indexOf('levels/3_s_1.glb'); assert.ok(at >= 0 && at < asked.indexOf('t_1_0.glb')); assert.ok(world.squares[1].cells[0].now >= 0); } finally { console.warn = was; c.close(); }
});
test('what stands round the campus with no square of its own is on its way before the last level of the opening view is in', async () => {
  const set = street(14, 4, { wait: false, begin: { x: 0, z: 0 }, focus: new THREE.Vector3(), up: 300 }); set.tiles.push({ file: 'far_houses.glb' }); set.files['far_houses.glb'] = wall;
  const c = await campus(set), { app, world, asked } = c, fine = gate(u => /1_s_1\.glb/.test(u)); app.covered = true; app.camera.rotation.x = -Math.PI / 2;
  try { await until(() => asked.includes('far_houses.glb')); assert.ok(!world.viewState().ready && !world.squares[1].files[0].root); fine.open(); await until(() => world.townIn && world.viewState().ready); assert.equal(new Set(asked).size, asked.length); } finally { c.close(); }
});
test('a shared view, and data saver, still have the squares round their place before the scene is ready', async () => {
  for (const more of [{ begin: null }, { stream: false }]) {
    const c = await opening(more), { app, world } = c; let first = null; app.on('scene:ready', () => { first = world.tiles.slice(0, 4).map(t => t.state); });
    try { await until(() => first); assert.deepEqual(first, Array(4).fill('ready')); await world.startIn(); } finally { c.close(); }
  }
});

test('the last level of every square comes, and the first view is ready, while the full tiles of the start are still on their way', async () => {
  const eye = new THREE.Vector3(), c = await campus(street(14, 4, { wait: false, begin: { x: 0, z: 0 }, focus: eye, up: 300 })), g = gate(u => /t_1_\d/.test(u)), { world } = c;
  try { await until(() => world.squares.length && world.squares.every(s => s.files[2].root)); await until(() => world.viewState().ready); assert.ok(world.tiles[4].state === 'loading' && !world.tiles[4].root); g.open(); await until(() => settled(world) && world.tiles[7].root); } finally { c.close(); }
});

test('Load full campus takes the cap of the levels away too', async () => {
  const was = { ...SMALL }; Object.assign(SMALL, { levels: 1 }); const c = await campus(street(8, 1, { profile: 'lite' })), { world } = c;
  try { await until(() => settled(world)); assert.equal(world.levels.in, 8); await world.loadAll(); await until(() => settled(world)); assert.equal(world.levels.cap, Infinity); assert.ok(world.levels.in > 8); } finally { Object.assign(SMALL, was); c.close(); }
});

// An older manifest that the browser still holds (sw.js answers with it when the network does not), or a local checkout without the site build.
test('a campus without levels: a computer draws the tiles, a phone those near the visitor over the floor, and its first view waits for no more', async () => {
  const { tiles, files } = street(12); let c = await campus({ tiles, files });
  try { assert.ok(c.world.tiles.every(t => t.root?.visible)); assert.deepEqual([c.world.levels.in, c.world.squares], [0, []]); go(c, 900); assert.ok(c.world.tiles.every(t => t.root.visible)); } finally { c.close(); }
  c = await campus({ tiles, files, profile: 'lite' }); const { app, world } = c, floor = () => app.scene.getObjectByName('floor');
  try {
    app.camera.lookAt(1000, 2, 0); await until(() => world.tiles.flatMap((t, i) => (t.root ? [i] : [])).join() === '0,1'); assert.equal(world.viewState().ready, true); assert.ok(floor().visible);
    go(c, 8 * S); await until(() => world.tiles[8].root && !world.tiles[0].root); assert.equal(floor().geometry.attributes.position.count, 4 * world.tiles.filter(t => !t.root).length);
    // another place has ground of its own: a square that comes or goes meanwhile must not bring it back
    world.holdCampus(true); assert.equal(floor().visible, false); const [t] = world.tiles.filter(t => t.root), { root } = t; t.state = 'queued'; app.emit('level'); assert.equal(floor().visible, false, 'the campus\'s floor in another place');
    t.state = 'ready'; t.root = root; world.holdCampus(false); assert.ok(floor().visible, 'and it is back with the campus');
  } finally { c.close(); }
});

test('a campus without levels: a phone whose first view from above shows many tiles brings only those that it will hold', async () => {
  const { tiles, files } = street(14), c = await campus({ tiles, files, profile: 'lite', wait: false, begin: { x: 0, z: 0 }, focus: new THREE.Vector3(), up: 1200 }), { app, world, asked } = c; app.covered = true; app.camera.rotation.x = -Math.PI / 2;
  try { await until(() => world.tiles.some(t => t.root)); await rest(200); assert.deepEqual(asked.filter(f => /^t_/.test(f)).sort(), world.tiles.filter(t => t.root).map(t => t.file).sort()); } finally { c.close(); }
});

test('the floor lies under the squares where nothing stands yet, and under none of them in the end', async () => {
  const c = await campus(street(9, 1, { profile: 'lite', wait: false })), g = gate(u => u.includes('levels/3_s_7')), { app, world } = c, floor = () => app.scene.getObjectByName('floor');
  try { await until(() => floor()?.visible && floor().geometry.attributes.position.count === 4); g.open(); await until(() => !floor().visible); } finally { c.close(); }
});
