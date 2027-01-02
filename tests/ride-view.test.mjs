// The hidden train ride in the scene (viewer/ride.js) with the real world and walker, without a browser: where it sets the visitor down in Bloomfield and at the stations of the campus.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE, glb, plain, campus, levelsOf } from './world-rig.mjs';
import { campusTiles } from './campus-tiles.mjs';
import { SCENES } from '../viewer/ride-scenes.js';
import { STOPS, BOARD_M } from '../viewer/ride-math.js';
import { parseTracks, planDay, consist, carPose } from '../viewer/trains-math.js';
import { BODY } from '../viewer/train-model.js';
import { levelOf } from '../viewer/bloomfield-math.js';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url)), rest = ms => new Promise(r => setTimeout(r, ms));
const until = async f => { for (let i = 0; i < 1000; i++) { if (f()) return; await rest(5); } assert.fail(`never: ${f}`); };
// the few elements that the ride and the walker ask for; those that were made last are in `made`, by their class
const pen = new Proxy({}, { get: (o, k) => o[k] ?? (() => ({ addColorStop() {}, width: 1 })) }), made = {};
const node = () => { const on = {}, classes = new Set(); return { prepend() {}, remove() {}, style: {}, dataset: {}, classes, classList: { add(...k) { k.forEach(c => classes.add(c)); }, remove(...k) { k.forEach(c => classes.delete(c)); } }, append() {}, addEventListener(type, f) { on[type] = f; }, click() { on.click(); }, setAttribute() {}, getContext: () => pen, set className(name) { made[name] = this; } }; };
globalThis.removeEventListener ??= () => {}; globalThis.document = { body: node(), documentElement: node(), createElement: node, getElementById: () => null, addEventListener() {} }; globalThis.matchMedia = () => ({ matches: true }); globalThis.requestAnimationFrame ??= f => setTimeout(f, 1);
const { createRide } = await import('../viewer/ride.js'), { createAway } = await import('../viewer/away.js'), { createBloomfield } = await import('../viewer/bloomfield.js'), { createPlayer } = await import('../viewer/player.js');

/** An answer that breaks off in the middle. */
const cutOff = body => { let n = 0; return new Response(new ReadableStream({ pull(c) { if (n++) c.error(new TypeError('cut off')); else c.enqueue(new Uint8Array(body).slice(0, body.byteLength / 2)); } })); };
// The spot of the fake squares below, not the real arrival spot (viewer/bloomfield.json): their file names and the land 300 m east of it are made for this one.
const TOWN = JSON.parse(read('viewer/bloomfield.json')), START = { x: -230.3, y: 42.36, z: 7449.4, lookAt: { x: -212, y: 44.86, z: 7465 } }, clocks = { add() {}, forget() {} }, doors = { ...clocks, lock() {} };
/** A visitor in walk mode on a campus of `files`, with the ride and Bloomfield (its platform under a roof, in one square) at hand. `slow`: a file that comes when open() is called; `lost`: Bloomfield's files do not come; `late`: they come when open() is called; `lack`: the one that fails at the first time; `broken`: the platform's square breaks off in the middle at the first time; `beside`: a second square, 300 m east of the platform, whose file is 'late' or fails so many times; `high`: how many metres over its plain ground it lies, as land or as a `roof`. */
async function visit(set, { slow = null, lost = false, late = false, near = false, lack = null, broken = false, beside = null, high = null, roof = false } = {}) {
  const c = await campus(set), { app, world } = c, get = globalThis.fetch, said = [], told = [], asked = []; let open; const gate = new Promise(r => { open = r; });
  const square = glb({ parts: [{ name: 'Platform', at: [START.x, START.y - 0.5, START.z], size: [90, 1, 90] }, { name: 'Roof', at: [START.x, START.y + 3.6, START.z], size: [90, 0.2, 90] }] }), far = glb({ parts: [{ name: 'Far', at: [START.x, 0, START.z], size: [500, 1, 500] }] }), east = glb({ parts: [{ name: high === null ? 'Lot' : roof ? 'Roof' : 'BF_lot_asphalt', at: [START.x + 300, (high === null ? START.y : levelOf(TOWN.ground, START.x + 300, START.z) + high) - 0.5, START.z], size: [90, 1, 90] }] });
  const file = (name, { byteLength } = square) => ({ file: name, bytes: byteLength, sha256: '0'.repeat(64) }), meta = { ...TOWN, platform: START, far: file('bloomfield_far.glb', far), squares: [{ ...file('bloomfield_-2_-3.glb'), at: [START.x, START.z], ...(near && { near: file('bloomfield_near_-2_-3.glb') }) }, ...(beside === null ? [] : [{ ...file('bloomfield_0_-3.glb', east), at: [START.x + 300, START.z] }])] };
  globalThis.fetch = async url => {
    const f = String(url.url ?? url); if (/viewer\/bloomfield\.json$/.test(f)) return new Response(JSON.stringify(meta)); if (/bloomfield-trains\.json$/.test(f)) return new Response(read('viewer/bloomfield-trains.json'));
    asked.push(f); if (/woods(_lite)?\.bin/.test(f)) return lost ? new Response('', { status: 404 }) : new Response(readFileSync(new URL(`../models/bloomfield/${/woods(_lite)?\.bin/.exec(f)[0]}`, import.meta.url))); if (/models\/bloomfield\//.test(f)) { if (late) await gate; const tries = asked.filter(a => a === f).length, first = tries === 1; if (/_0_-3/.test(f)) { if (beside === 'late') await gate; return tries <= beside ? new Response('', { status: 404 }) : new Response(east); } return lost || (lack && first && f.includes(lack)) ? new Response('', { status: 404 }) : broken && first && /_-2_-3/.test(f) ? cutOff(square) : new Response(/_far/.test(f) ? far : square); }
    if (slow && f.endsWith(slow)) await gate; return get(url);
  };
  Object.assign(app, { THREE, clocks, doors, sun: { elevation: 30 }, bringSmallRooms() {}, cancelFly() {}, say: t => said.push(t), toast: t => told.push(t), limit: null, home: null, view: { owner: null, define() {}, take() {}, release() {} }, controls: { target: new THREE.Vector3(), update() {} }, off() {}, spawn: () => null, state: { mode: 'walk', view: 'first', ready: true }, renderer: Object.assign(app.renderer, { domElement: { width: 16, height: 10, addEventListener() {} } }), setLens() {}, refreshView() {}, look: { ...app.look, update() {}, render() {}, setFilm() {}, invalidateShadows() {}, decorate() {}, async decorateApart() {}, async roundApart() {}, visit() {}, forget() {} }, invalidate: () => setTimeout(() => app.emit('drawn')) });
  const player = app.player = createPlayer(app); app.settle = () => player.settle(() => null); app.focus = v => v.copy(player.focus);
  app.setMode = async (mode, { at } = {}) => { player.stop(); if (mode === 'orbit') { app.state.mode = mode; return; } player.lookFromCamera(); app.state.mode = mode; return player.teleport(at.x, at.z, at.y); }; // app.js
  await app.setMode('walk', { at: { x: 0, y: null, z: 0 } });
  const town = createBloomfield(app, { away: createAway(app, { trees: { prepare() {}, visit() {}, join() {}, leave() {}, addFar(rows, of) { (app.woods ??= []).push([rows.length / 5, of]); } }, props: { dress() {}, visit() {}, missed() {}, load: async () => {}, compile: async () => { app.kitMade = (app.kitMade ?? 0) + 1; await app.kitWait; }, ready: async () => {} } }) });
  app.toBloomfield = async how => { await town.go(how); return true; }; app.toMontclair = stop => town.leave(stop); // app.js
  return { ...c, town, player, said, told, asked, ride: createRide(app), open, close() { open(); c.close(); } };
}
/** Where the walker looks, level. */
const ahead = p => [-Math.sin(p.yaw), -Math.cos(p.yaw)], along = ({ x, z, face }) => { const d = Math.hypot(face.x - x, face.z - z); return [(face.x - x) / d, (face.z - z) / d]; };

test('the ride home ends on the platform, under its canopy and not on the station\'s roof, also when a phone or a computer has the platform only while the train runs', async () => {
  const { x, y, z } = STOPS.msu, slab = (name, top, size) => ({ name, at: [x, top - 0.1, z], size: [size, 0.2, size] }), lawn = (cx, top, cz) => ({ name: 'Lawn', at: [cx, top - 1, cz], size: [160, 2, 160] });
  const files = { 't_-1_6.glb': glb({ parts: [lawn(-80, y - 5, -1040)] }), 'sw_t_-1_6.glb': glb({ parts: [slab('Platform', y, 60), slab('Canopy', y + 3.4, 60), slab('Roof', y + 6.5, 60)] }) }, tiles = Object.keys(files).map(file => ({ file, center: [-80, -1040] }));
  for (let i = 0; i < 5; i++) { const file = `t_${i}_0.glb`; files[file] = glb({ parts: [lawn(i * 160, 100, 0)] }); tiles.push({ file, center: [i * 160, 0] }); } // where the walk begins
  for (const [profile, slow] of [['full', null], ['full', 'sw_t_-1_6.glb'], ['lite', 'sw_t_-1_6.glb'], ['lite', 't_-1_6.glb']]) { // null: the whole campus is loaded
    const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile, whole: !slow }, { slow }), { player, ride, app, world } = c, p = player.position;
    try {
      assert.equal(world.tiles.some(t => t.root && t.center[1] < 0), !slow, `${profile}: the station is far from the start`); await app.toBloomfield(); assert.equal(app.away, 'bloomfield'); assert.ok(Math.hypot(p.x - START.x, p.y - START.y, p.z - START.z) < 0.05, `on Bloomfield's platform, under its roof, not at ${p.toArray()}`);
      const home = ride.rideBack('msu'); if (slow) {
        await until(() => c.asked.some(f => f.endsWith(slow))); await rest(200); assert.equal(app.away, 'bloomfield', 'the train is still under way while the platform loads'); c.open();
      }
      await home; assert.ok(player.placed && player.grounded); assert.ok(Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`);
      const [a, b] = [ahead(player), along(STOPS.msu)]; assert.ok(a[0] * b[0] + a[1] * b[1] > 0.999, 'looks along the platform'); assert.equal(c.said.at(-1), 'Montclair State University station.');
      if (!slow) { await app.toBloomfield(); assert.equal(app.away, 'bloomfield', 'a second trip in the same visit'); await ride.rideBack('msu'); assert.ok(Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05); }
    } finally { c.close(); }
  }
});

test('the woods round the town come with the first trip, a share of them for a phone, and not again with the next', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }];
  for (const [profile, f] of [['full', TOWN.woods], ['lite', TOWN.woods.lite]]) {
    const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile, whole: true }), { app } = c, trees = Math.floor((f.bytes - 4) / 8);
    try {
      await app.toBloomfield(); assert.deepEqual(app.woods, [[trees, 'guest']], profile);
      await app.toMontclair(); await app.toBloomfield(); assert.equal(app.woods.length, 1); assert.equal(c.asked.filter(a => /woods/.test(a)).length, 1);
    } finally { c.close(); }
  }
});

test('a computer loads what only a near eye sees when the visitor comes near and hides it from afar; a phone never asks for it', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }];
  for (const profile of ['full', 'lite']) {
    const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile, whole: true }, { near: true }), { app } = c, part = () => app.scene.getObjectByName('bloomfield_near_-2_-3'), eye = app.camera.position;
    const look = async () => { await rest(300); app.emit('frame', { dt: 0.3, time: performance.now() }); };
    try {
      app.world.profile === profile || assert.fail(`the page has the profile ${app.world.profile}`);
      await app.toBloomfield(); eye.set(START.x, START.y + 1.65, START.z); await look();
      if (profile === 'lite') { await rest(100); await look(); assert.ok(!part() && !c.asked.some(f => /_near_/.test(f)), 'a phone'); continue; }
      await until(() => part() && !app.townFine.loading); await look(); assert.ok(part().visible, 'near');
      eye.y += 300; await look(); assert.ok(!part().visible, 'from high above'); eye.y -= 300; await look(); assert.ok(part().visible); assert.equal(c.asked.filter(f => /_near_/.test(f)).length, 1, 'once');
      await app.toMontclair(); assert.ok(!part(), 'it goes with the town');
    } finally { c.close(); }
  }
});

test('the trip goes on without a file that the visitor does not stand on, and the file comes after the arrival', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }], c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile: 'lite' }, { lack: 'bloomfield_far' }), { app, told, player } = c, warn = console.warn; console.warn = () => {};
  try {
    await app.toBloomfield(); assert.equal(app.away, 'bloomfield'); assert.deepEqual(told, []); assert.ok(app.world.isReady(START.x, START.z)); assert.ok(player.placed);
    await until(() => { app.emit('frame', { dt: 0.3, time: performance.now() }); return app.scene.getObjectByName('bloomfield_far'); }); assert.equal(c.asked.filter(f => /_far/.test(f)).length, 2);
  } finally { console.warn = warn; c.close(); }
});

test('a walk that waits for a square holds no trip up: Go back brings the square first, and one that failed is asked for again while the visitor arrives', async () => {
  const files = { 't_-1_6.glb': glb({ parts: [{ name: 'Platform', at: [STOPS.msu.x, STOPS.msu.y - 0.5, STOPS.msu.z], size: [60, 1, 60] }] }) }, tiles = [{ file: 't_-1_6.glb', center: [-80, -1040] }]; for (let i = 0; i < 5; i++) { const file = `t_${i}_0.glb`; files[file] = glb({ parts: [{ name: 'Lawn', at: [i * 160, 99, 0], size: [160, 2, 160] }] }); tiles.push({ file, center: [i * 160, 0] }); } // where the walk begins
  const set = { files, tiles, levels: levelsOf(tiles, files), profile: 'lite' }, east = START.x + 300, { warn } = console; console.warn = () => {};
  const a = await visit(set, { beside: 'late', slow: 't_-1_6.glb' }), draws = app => setInterval(() => app.emit('frame', { dt: 0.05, time: performance.now() }), 50); let timer = draws(a.app);
  a.app.trainsLost = true; // the film is its still picture
  try {
    await a.app.toBloomfield(); a.player.position.set(east, START.y, START.z); const home = a.ride.rideBack('msu'); await until(() => a.asked.some(f => f.endsWith('t_-1_6.glb')));
    const button = made['ride-button ride-end ride-back']; await until(() => button.hidden === false); button.click(); await rest(200); a.open(); await home; assert.equal(a.app.away, 'bloomfield'); assert.ok(a.app.world.isReady(east, START.z)); assert.ok(a.player.placed && Math.abs(a.player.position.x - east) < 0.05);
  } finally { clearInterval(timer); a.close(); }
  const b = await visit(set, { beside: 1 }); timer = draws(b.app);
  try {
    await b.app.toBloomfield({ at: START, stand: () => b.app.setMode('walk', { at: { x: east, y: null, z: START.z } }) }); assert.ok(b.app.world.isReady(east, START.z)); assert.ok(b.player.placed && Math.abs(b.player.position.x - east) < 0.05);
  } finally { clearInterval(timer); console.warn = warn; b.close(); }
});

test('one who stands on plain ground is raised with it when the square that comes lies higher than a step', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }], east = START.x + 300, low = levelOf(TOWN.ground, east, START.z); // a curved sheet; the plain ground drawn there is two flat triangles in each cell of 40 m, up to a quarter of the cell's twist beside it
  const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile: 'lite' }, { beside: 'late', high: 2.3 }), { app, player } = c;
  try {
    await app.toBloomfield(); assert.ok(Math.abs(app.world.groundAt(east, START.z) - low) < 0.15); player.position.set(east, low + 0.02, START.z); c.open();
    await until(() => app.world.isReady(east, START.z)); await until(() => !player.busy); await rest(100); assert.deepEqual(player.position.toArray().map(v => +v.toFixed(1)), [east, low + 2.32, START.z].map(v => +v.toFixed(1)));
  } finally { c.close(); }
  const d = await visit({ files, tiles, levels: levelsOf(tiles, files), profile: 'lite' }, { beside: 'late', high: 2.3, roof: true });
  try {
    await d.app.toBloomfield(); d.player.position.set(east, low + 0.02, START.z); d.app.home = new THREE.Vector3(START.x, START.y, START.z); d.open();
    await until(() => d.app.world.isReady(east, START.z)); await until(() => !d.player.busy && Math.abs(d.player.position.x - START.x) < 20); // not on a low roof: back to the start
  } finally { d.close(); }
});

test('on a phone a square far from the visitor leaves the page and is there again before one stands in it; offline, with its file gone from the device, a far tap says so and the visitor stays', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }], east = START.x + 300, { warn } = console;
  for (const profile of ['lite', 'full']) {
    const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile, whole: profile === 'full' }, { beside: 0 }), { app, player, told } = c, { world } = app, p = player.position, timer = setInterval(() => app.emit('frame', { dt: 0.05, time: performance.now() }), 50), tries = () => c.asked.filter(f => /_0_-3/.test(f)).length; let asks = globalThis.fetch;
    try {
      await app.toBloomfield({ arrive: true }); await until(() => world.isReady(east, START.z)); const top = world.groundAt(east, START.z); app.scene.getObjectByName('bloomfield_0_-3').traverse(o => { if (o.isMesh) for (const a of Object.values(o.geometry.attributes)) (a.data ?? a).onUploadCallback?.(); });
      p.x -= 60; await rest(400); assert.ok(world.isReady(east, START.z), 'this device does not keep its file'); const file = c.asked.find(f => /_0_-3/.test(f)), here = 'http://here/';
      document.baseURI = here; globalThis.caches = { has: async () => true, open: async () => ({ keys: async () => [{ url: new URL(file, here).href }] }) }; Object.defineProperty(globalThis.navigator, 'serviceWorker', { value: { controller: {} }, configurable: true }); p.x -= 21; if (profile === 'full') { await rest(600); assert.ok(world.isReady(east, START.z), 'a computer keeps them'); continue; }
      await until(() => !world.isReady(east, START.z)); const lot = app.scene.getObjectByName('bloomfield_0_-3').children[0]; assert.equal(lot.geometry.attributes.position.array, null); assert.equal(world.groundAt(east, START.z), null); assert.ok(Math.abs(world.roughGroundAt(east, START.z) - levelOf(TOWN.ground, east, START.z)) < 1e-6);
      console.warn = () => {}; Object.defineProperty(globalThis.navigator, 'onLine', { value: false, configurable: true }); globalThis.fetch = async () => { throw new TypeError('offline'); }; const stood = p.clone(); assert.equal(await player.teleport(east, START.z), null); assert.ok(p.equals(stood) && player.placed && !player.busy); assert.match(told.at(-1), /offline/);
      delete globalThis.navigator.onLine; globalThis.fetch = asks; const n = tries(); assert.equal(await player.teleport(east, START.z), true); assert.equal(tries(), n + 1); assert.ok(Math.abs(p.y - top) < 0.05 && Math.abs(p.x - east) < 0.05); assert.ok(lot.geometry.attributes.position.array);
    } finally { clearInterval(timer); console.warn = warn; delete globalThis.navigator.onLine; delete globalThis.navigator.serviceWorker; delete globalThis.caches; globalThis.fetch = asks; c.close(); }
  }
});

test('a train to Bloomfield that does not get there leaves the visitor on the platform, on the campus, and able to try again', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }) }, tiles = [{ file: name, center: [-80, -1040] }];
  const c = await visit({ files, tiles, whole: true, at: { x, z } }, { lost: true }), { player, ride, app, told } = c, p = player.position, { routes } = parseTracks(JSON.parse(read('viewer/tracks.json')));
  try {
    app.trains = { tracks: { routes }, warm: async () => {}, next: () => '', now: [{ at: 'msu', route: 'outMain', s: routes.outMain.stops.msu.at }] };
    assert.ok(await player.teleport(x, z, y)); const warn = console.warn; console.warn = () => {}; try { await ride.board(); } finally { console.warn = warn; }
    assert.ok(!app.away && !app.scene.getObjectByName('bloomfield_-2_-3')); assert.match(told.at(-1), /Bloomfield did not load/); assert.ok(!document.body.classes.has('riding') && !app.covered, 'the page is the visitor\'s again'); assert.equal(app.state.mode, 'walk');
    assert.ok(player.placed && Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`);
  } finally { c.close(); }
});

test('a train goes to Bloomfield, and from its platform home to the stop where the visitor got on', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }) }, tiles = [{ file: name, center: [-80, -1040] }];
  const c = await visit({ files, tiles, whole: true, at: { x, z } }), { player, ride, app } = c, { routes } = parseTracks(JSON.parse(read('viewer/tracks.json'))), went = [];
  try {
    app.trains = { tracks: { routes }, warm: async () => {}, next: () => '', now: [{ at: 'msu', route: 'outMain', s: routes.outMain.stops.msu.at }] };
    app.toBloomfield = async how => { went.push(how); app.away = 'bloomfield'; return true; }; app.toMontclair = async stop => { went.push(stop); app.away = null; }; // app.js
    assert.ok(await player.teleport(x, z, y)); player.position.y += 10; await ride.board(); assert.deepEqual(went, []); player.position.y -= 10; await ride.board();
    assert.deepEqual(went, [{ shots: SCENES.msu }]);
    await ride.board(); assert.equal(went[1], STOPS.msu, 'the same button goes back'); assert.equal(app.away, null);
  } finally { c.close(); }
});

test('who asks only for the town gets off at its station, who asks only for the campus at Montclair Heights; who asks for a place stands there', async () => {
  const { x, y, z } = STOPS.heights, name = 't_-3_-2.glb', start = 't_0_0.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }), [start]: glb({ parts: [{ name: 'Lawn', at: [0, y - 1, 0], size: [160, 2, 160] }] }) };
  const c = await visit({ files, tiles: [{ file: name, center: [-400, 240] }, { file: start, center: [0, 0] }], whole: true }), { player, app, town } = c, p = player.position, off = s => Math.hypot(p.x - s.x, p.y - s.y, p.z - s.z);
  const to = spot => () => app.setMode('walk', { at: spot }), place = { x: START.x + 20, y: START.y, z: START.z + 5 }, lawn = { x: 10, y, z: 10 };
  try {
    assert.ok(off(STOPS.heights) > 500, 'the visitor is far from the station');
    await town.go(); assert.ok(off(START) < 0.05, `the town: ${p.toArray()}`); await town.leave(); assert.ok(off(STOPS.heights) < 0.05, `the campus: ${p.toArray()}`);
    await town.go({ at: place, stand: to(place) }); assert.ok(off(place) < 0.05, `a place in the town: ${p.toArray()}`);
    await town.leave(undefined, to(lawn), lawn); assert.ok(off(lawn) < 0.05, `a place on the campus: ${p.toArray()}`);
  } finally { c.close(); }
});

test('the train goes on while Bloomfield loads and nothing of the campus loads beside it; Go back brings the visitor back, and the next trip arrives', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', far = 't_4_0.glb', slab = (cx, top, cz) => glb({ parts: [{ name: 'Platform', at: [cx, top - 0.1, cz], size: [60, 0.2, 60] }] });
  const c = await visit({ files: { [name]: slab(x, y, z), [far]: slab(640, y, 0) }, tiles: [{ file: name, center: [-80, -1040] }, { file: far, center: [640, 0] }], whole: true, at: { x, z } }, { late: true }), { player, app, world, asked } = c, p = player.position;
  const tracks = parseTracks(JSON.parse(read('viewer/tracks.json'))), plan = planDay(JSON.parse(read('viewer/service.json')).timetables[0], tracks); let played = 0;
  try {
    app.trains = { tracks, plan, visit() {}, warm: async () => {}, film: second => { if (second !== null) played++; } }; assert.ok(await player.teleport(x, z, y));
    const trip = app.toBloomfield(); await until(() => asked.some(f => /bloomfield_far/.test(f)) && played);
    assert.ok(app.state.mode === 'orbit' && !app.away && Math.hypot(app.camera.position.x - x, app.camera.position.z - z) > 60, 'the view is with the train on its way'); assert.ok(document.body.classes.has('riding'), 'the panels are away');
    const before = asked.length; world.tiles[1].state = 'queued'; world.resume?.(); await rest(200); assert.deepEqual(asked.slice(before).filter(f => /main/.test(f)), [], 'the campus asks for nothing');
    made['ride-button ride-end ride-back'].click(); await trip;
    assert.ok(!app.away && app.state.mode === 'walk' && Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`); assert.deepEqual(c.told, [], 'no message: the visitor asked for it'); assert.ok(!document.body.classes.has('riding') && !app.covered);
    c.open(); await rest(100); assert.ok(!app.scene.children.some(o => /^bloomfield_/.test(o.name)));
    await app.toBloomfield(); assert.equal(app.away, 'bloomfield'); assert.ok(Math.hypot(p.x - START.x, p.y - START.y, p.z - START.z) < 0.05);
  } finally { c.close(); }
});

test('a link that opens the page in the town shows no film, and says how much of the town is in', async () => {
  const name = 't_0_0.glb', c = await visit({ files: { [name]: glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles: [{ file: name, center: [0, 0] }], whole: true }, { late: true }), { player, app, town, asked } = c, p = player.position, at = { x: START.x + 20, y: START.y, z: START.z + 5 }, shares = []; let played = 0;
  try {
    app.trains = { visit() {}, warm: async () => {}, film: second => { if (second !== null) played++; } }; app.covered = true; app.on('town:bytes', e => shares.push(e.share));
    const trip = town.go({ at, stand: () => app.setMode('walk', { at }), opens: true }); await until(() => asked.some(f => /bloomfield_far/.test(f))); await rest(50);
    assert.ok(!app.away && !document.body.classes.has('riding'), 'the loading cover stays'); c.open(); await trip;
    assert.equal(app.away, 'bloomfield'); assert.ok(Math.hypot(p.x - at.x, p.z - at.z) < 0.05); assert.equal(played, 0); assert.equal(app.covered, true, 'the page lifts its cover itself'); assert.ok(shares.length && shares.every((s, i) => s > 0 && s <= 1 && s >= (shares[i - 1] ?? 0)));
  } finally { c.close(); }
});

test('bytes that came before a download broke off do not count twice', async () => {
  const name = 't_0_0.glb', c = await visit({ files: { [name]: glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles: [{ file: name, center: [0, 0] }], whole: true }, { broken: true }), { app, town, asked } = c, shares = [];
  try {
    app.trains = { visit() {}, warm: async () => {}, film() {} }; app.on('town:bytes', e => shares.push(e.share)); await town.go({ at: START, stand: () => app.setMode('walk', { at: START }), opens: true });
    assert.equal(app.away, 'bloomfield'); assert.equal(asked.filter(f => /_-2_-3/.test(f)).length, 2); assert.equal(shares.at(-1), 1); assert.equal(shares.indexOf(1), shares.length - 1, 'all of it only with the last byte'); assert.ok(shares.some((s, i) => s < shares[i - 1]), 'the first try is taken back');
  } finally { c.close(); }
});

// what the model has at each stop: the name of its platform, how high it is over the rails, and a canopy over it or the open sky
for (const [stop, { floorName, high, covered }] of Object.entries({ msu: { floorName: /platform/i, high: 1.2, covered: true }, heights: { floorName: /^SW_Montclair_Heights/, high: 0.3, covered: false } })) {
  test(`the place of the landing at ${STOPS[stop].name} in the committed tiles: the platform's floor with room over it and round it, the way it looks clear, beside every train that stops`, async () => {
    const dir = new URL('../models/main/', import.meta.url), files = {}, { x, y, z } = STOPS[stop];
    const tiles = campusTiles().filter(t => Math.hypot(t.center[0] - x, t.center[1] - z) < 160); for (const { file } of tiles) files[file] = plain(readFileSync(new URL(file, dir))); // its square, and those whose parts reach over it
    const c = await campus({ files, tiles, at: { x, z }, up: y + 2 }), { world } = c, V = (...a) => new THREE.Vector3(...a);
    try {
      assert.ok(world.tiles.every(t => t.root), world.tiles.map(t => t.error?.message).join()); const floor = world.raycast(V(x, y + 1.2, z), V(0, -1, 0));
      assert.match(floor.object.name, floorName); assert.ok(Math.abs(world.groundAt(x, z, y + 1.2) - y) < 0.05, `the floor is at ${floor.point.y}`); // as teleport asks (player.js)
      const over = world.raycast(V(x, y + 0.5, z), V(0, 1, 0), 30); assert.equal(Boolean(over), covered);
      if (covered) assert.ok(over.distance > 1.9 && world.groundAt(x, z) > y + 2, 'a roof over it: the place needs its height');
      const free = (a, up) => world.raycast(V(x, y + up, z), V(Math.sin(a), 0, Math.cos(a)), 60)?.distance ?? 60, [ax, az] = along(STOPS[stop]);
      for (const up of [0.4, 1, 1.65]) { for (let i = 0; i < 24; i++) assert.ok(free(i * Math.PI / 12, up) > 1, `${up} m up, ${i * 15} degrees`); assert.ok(free(Math.atan2(ax, az), up) > 30, 'the way it looks'); }
    } finally { c.close(); }
    const { routes } = parseTracks(JSON.parse(read('viewer/tracks.json'))), { cars } = consist();
    for (const r of Object.values(routes)) {
      let near = Infinity; for (const car of cars) {
        const p = carPose(r, r.stops[stop].at, car, {}), dx = x - p.x, dz = z - p.z, side = Math.abs(dx * Math.cos(p.yaw) - dz * Math.sin(p.yaw)), on = Math.abs(dx * Math.sin(p.yaw) + dz * Math.cos(p.yaw));
        near = Math.min(near, Math.hypot(dx, dz)); assert.ok(on > car.length / 2 + 1 || side > BODY.half + 1, `${r.name}: ${side} m from the middle of a ${car.kind}`); assert.ok(Math.abs(y - p.y - high) < 0.6 || on > car.length, 'as high as its floor');
      }
      assert.ok(near < BOARD_M, `${r.name} offers no way on: ${near} m`);
    }
  });
}

test('Bloomfield is not shown before the shaders of the street kit are built, also those of what nothing shows yet', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles = [{ file: 't_0_0.glb', center: [0, 0] }];
  const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile: 'lite', whole: true }), { app } = c; let built;
  try {
    app.kitWait = new Promise(r => { built = r; }); const trip = app.toBloomfield();
    await until(() => app.kitMade); await rest(300); assert.ok(!app.away, 'the film goes on');
    built(); await trip; assert.equal(app.away, 'bloomfield'); assert.equal(app.kitMade, 1);
  } finally { c.close(); }
});
