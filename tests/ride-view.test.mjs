// The hidden train ride in the scene (viewer/ride.js) with the real world and walker, without a browser: where it sets the visitor down at the campus station.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE, glb, plain, campus, levelsOf } from './world-rig.mjs';
import { campusTiles } from './campus-tiles.mjs';
import { STOPS, BOARD_M } from '../viewer/ride-math.js';
import { parseTracks, consist, carPose } from '../viewer/trains-math.js';
import { BODY } from '../viewer/train-model.js';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url)), rest = ms => new Promise(r => setTimeout(r, ms));
const until = async f => { for (let i = 0; i < 1000; i++) { if (f()) return; await rest(5); } assert.fail(`never: ${f}`); };
// the few elements that the ride and the walker ask for
const pen = new Proxy({}, { get: (o, k) => o[k] ?? (() => ({ addColorStop() {}, width: 1 })) }), node = () => ({ prepend() {}, style: {}, dataset: {}, classList: { add() {}, remove() {} }, append() {}, addEventListener() {}, setAttribute() {}, getContext: () => pen });
globalThis.document = { body: node(), createElement: node, getElementById: () => null, addEventListener() {} }; globalThis.matchMedia = () => ({ matches: true }); 
const { createTrees } = await import('../trees.js'), { createRide } = await import('../viewer/ride.js'), { createAway } = await import('../viewer/away.js'), { createPlayer } = await import('../viewer/player.js');

const START = JSON.parse(read('viewer/newark.json')).spawn, clocks = { add() {}, forget() {} };
/** A visitor in walk mode on a campus of `files`, with the ride at hand. `slow`: a file that comes when open() is called. */
async function visit(set, { slow = null, lost = false, real = false } = {}) {
  const c = await campus(set), { app, world } = c, get = globalThis.fetch, said = [], told = []; let open; const gate = new Promise(r => { open = r; });
  const town = glb({ parts: [{ name: 'Platform', at: [START.x, START.y - 0.5, START.z], size: [90, 1, 90] }, { name: 'Roof', at: [START.x, START.y + 3.6, START.z], size: [90, 0.2, 90] }] });
  globalThis.fetch = async url => (/newark\.json$/.test(url) ? new Response(read('viewer/newark.json')) : /newark\.glb$/.test(url) ? (lost ? new Response('', { status: 404 }) : new Response(real ? plain(read('models/newark/newark.glb')) : town)) : (String(url).endsWith(slow) && await gate, get(url)));
  Object.assign(app, { THREE, clocks, say: t => said.push(t), toast: t => told.push(t), limit: null, home: null, view: { owner: null, define() {}, take() {}, release() {} }, controls: { target: new THREE.Vector3() }, off() {}, spawn: () => null, state: { mode: 'walk', view: 'first' }, look: { ...app.look, invalidateShadows() {}, decorate() {}, visit() {}, forget() {} } });
  const player = app.player = createPlayer(app); app.focus = v => v.copy(player.focus);
  app.setMode = async (mode, { at }) => { player.stop(); player.lookFromCamera(); app.state.mode = mode; return player.teleport(at.x, at.z, at.y); }; // app.js
  await app.setMode('walk', { at: { x: 0, y: null, z: 0 } });
  return { ...c, player, said, told, ride: await createRide(app, { away: createAway(app, { trees: { prepare() {}, visit() {}, leave() {} }, props: { dress() {}, visit() {} } }) }), open, close() { open(); c.close(); } };
}
/** Where the walker looks, level. */
const ahead = p => [-Math.sin(p.yaw), -Math.cos(p.yaw)], along = ({ x, z, face }) => { const d = Math.hypot(face.x - x, face.z - z); return [(face.x - x) / d, (face.z - z) / d]; };

test('the ride home ends on the platform, under its canopy and not on the station\'s roof, also when a phone or a computer has the platform only after the landing', async () => {
  const { x, y, z } = STOPS.msu, slab = (name, top, size) => ({ name, at: [x, top - 0.1, z], size: [size, 0.2, size] }), lawn = (cx, top, cz) => ({ name: 'Lawn', at: [cx, top - 1, cz], size: [160, 2, 160] });
  const files = { 't_-1_6.glb': glb({ parts: [lawn(-80, y - 5, -1040)] }), 'sw_t_-1_6.glb': glb({ parts: [slab('Platform', y, 60), slab('Canopy', y + 3.4, 60), slab('Roof', y + 6.5, 60)] }) }, tiles = Object.keys(files).map(file => ({ file, center: [-80, -1040] }));
  for (let i = 0; i < 5; i++) { const file = `t_${i}_0.glb`; files[file] = glb({ parts: [lawn(i * 160, 100, 0)] }); tiles.push({ file, center: [i * 160, 0] }); } // where the walk begins
  for (const [profile, slow] of [['full', null], ['full', 'sw_t_-1_6.glb'], ['lite', 'sw_t_-1_6.glb'], ['lite', 't_-1_6.glb']]) { // null: the whole campus is loaded
    const c = await visit({ files, tiles, levels: levelsOf(tiles, files), profile, whole: !slow }, { slow }), { player, ride, app, world } = c, p = player.position;
    try {
      assert.equal(world.tiles.some(t => t.root && t.center[1] < 0), !slow, `${profile}: the station is far from the start`); await ride.go('newark'); assert.equal(app.away, 'newark'); assert.ok(Math.hypot(p.x - START.x, p.y - START.y, p.z - START.z) < 0.05, `on Newark's platform, under its roof, not at ${p.toArray()}`);
      const home = ride.go('msu'); if (slow) {
        await until(() => app.away === null); await rest(300); assert.ok(player.busy, 'waits for the platform'); player.step(0.5, { lookX: 0, lookY: 0, moveX: 0, moveZ: 0 });
        assert.ok(Math.hypot(app.camera.position.x - x, app.camera.position.y - y - 1.65, app.camera.position.z - z) < 0.1, `the eye waits where the visitor will stand, not at ${app.camera.position.toArray()}`); c.open();
      }
      await home; assert.ok(player.placed && player.grounded); assert.ok(Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`);
      const [a, b] = [ahead(player), along(STOPS.msu)]; assert.ok(a[0] * b[0] + a[1] * b[1] > 0.999, 'looks along the platform'); assert.equal(c.said.at(-1), 'Montclair State University station.');
      if (!slow) { await ride.go('newark'); assert.equal(app.away, 'newark', 'a second trip in the same visit'); await ride.go('msu'); assert.ok(Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05); }
    } finally { c.close(); }
  }
});

test('a train to Newark that does not get there leaves the visitor on the platform, on the campus, and able to try again', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }) }, tiles = [{ file: name, center: [-80, -1040] }];
  const c = await visit({ files, tiles, whole: true, at: { x, z } }, { lost: true }), { player, ride, app, told } = c, p = player.position, { routes } = parseTracks(JSON.parse(read('viewer/tracks.json')));
  try {
    app.trains = { tracks: { routes }, now: [{ at: 'msu', route: 'outMain', s: routes.outMain.stops.msu.at }] };
    assert.ok(await player.teleport(x, z, y)); const warn = console.warn; console.warn = () => {}; try { await ride.board(); } finally { console.warn = warn; }
    assert.ok(!app.away && !app.scene.getObjectByName('newark')); assert.match(told.at(-1), /did not leave/); assert.equal(app.state.mode, 'walk');
    assert.ok(player.placed && Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`);
  } finally { c.close(); }
});

test('the same train goes to Bloomfield as well, and from its platform home to the stop that was chosen', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }) }, tiles = [{ file: name, center: [-80, -1040] }];
  const c = await visit({ files, tiles, whole: true, at: { x, z } }), { player, ride, app } = c, { routes } = parseTracks(JSON.parse(read('viewer/tracks.json'))), went = [];
  try {
    app.trains = { tracks: { routes }, next: () => '', now: [{ at: 'msu', route: 'outMain', s: routes.outMain.stops.msu.at }] };
    app.toBloomfield = async how => { went.push(how); app.away = 'bloomfield'; return true; }; app.toMontclair = async stop => { went.push(stop); app.away = null; }; // app.js
    assert.ok(await player.teleport(x, z, y)); await ride.board('Bloomfield');
    assert.ok(went[0].arrive && Math.hypot(went[0].from.at.x - x, went[0].from.at.z - z) < 0.05 && went[0].from.mode === 'walk', 'by train, and back to this platform when the town does not load');
    await ride.board(); assert.equal(went.length, 1, 'no train goes on from Bloomfield to Newark'); await ride.rideBack('heights'); assert.equal(went[1], STOPS.heights); assert.equal(app.away, null);
  } finally { c.close(); }
});

test('a train to Bloomfield whose code does not come leaves the visitor on the platform, with the page as it was', async () => {
  const { x, y, z } = STOPS.msu, name = 't_-1_6.glb', files = { [name]: glb({ parts: [{ name: 'Platform', at: [x, y - 0.1, z], size: [60, 0.2, 60] }] }) }, tiles = [{ file: name, center: [-80, -1040] }];
  const c = await visit({ files, tiles, whole: true, at: { x, z } }), { player, ride, app } = c, p = player.position, { routes } = parseTracks(JSON.parse(read('viewer/tracks.json')));
  const { classList } = document.body, { remove } = classList; let black = true; classList.remove = k => { if (k === 'riding') black = false; }; // ride-film.js end
  try {
    app.trains = { tracks: { routes }, next: () => '', now: [{ at: 'msu', route: 'outMain', s: routes.outMain.stops.msu.at }] }; app.toBloomfield = async () => false; // app.js
    assert.ok(await player.teleport(x, z, y)); await ride.board('Bloomfield');
    assert.ok(!black, 'the black is gone'); assert.ok(player.placed && Math.hypot(p.x - x, p.y - y, p.z - z) < 0.05, `stands at ${p.toArray()}`);
  } finally { classList.remove = remove; c.close(); }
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

// Newark Broad Street as the file has it, by the walker's own steps: from the train down the covered stair to Broad Street, back up, and along the whole platform
test('Newark: the way from the platform down to the street and back is open', async () => {
  globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); const c = await visit({ files: { 't_0_-1.glb': glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }) }, tiles: [{ file: 't_0_-1.glb', center: [0, 0] }] }, { real: true }), { player, ride } = c, p = player.position;
  const still = { moveX: 0, moveZ: 1, rise: 0, lookX: 0, lookY: 0, yaw: 0, pitch: 0, dYaw: 0, dPitch: 0, run: false, jump: false };
  try {
    await ride.go('newark'); assert.ok(player.placed && Math.abs(p.y - START.y) < 0.1, `stands at ${p.toArray()}`);
    for (const [what, x, z, y] of [['the top of the stair', -83.22, -606.1, 19.1], ['its foot', -62.55, -600.21, 10.9], ['the walk', -62.47, -591.35, 10.9], ['Broad Street', -62.46, -576.79, 10.6], ['the foot again', -62.55, -600.21, 10.9], ['the top again', -83.22, -606.1, 19.1], ['the far end of the platform', -250, -654.9, 20.3]]) {
      let best = Infinity, stuck = 0; for (let i = 0; i < 9000 && best > 0.4 && stuck < 90; i++) { player.faceToward(x, z); player.step(1 / 30, still); const d = Math.hypot(p.x - x, p.z - z); if (d < best - 0.02) { best = d; stuck = 0; } else stuck++; }
      assert.ok(best <= 0.4, `${what}: stopped at ${p.toArray().map(v => v.toFixed(2))}`); assert.ok(Math.abs(p.y - y) < 0.7, `${what}: at ${p.y.toFixed(2)} m`);
    }
  } finally { c.close(); }
});

test('Newark on a phone: every tree of its file stands as those of the campus do, and the first view draws under 1.5 million triangles', async () => {
  globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = f => setTimeout(() => f({ timeRemaining: () => 40 }));
  const lawn = glb({ parts: [{ name: 'Lawn', at: [0, 99, 0], size: [160, 2, 160] }] }), c = await campus({ files: { 't_0_-1.glb': lawn }, tiles: [{ file: 't_0_-1.glb', center: [0, 0] }] }), { app, world } = c, get = globalThis.fetch;
  globalThis.fetch = async url => (/newark\.json$/.test(url) ? new Response(read('viewer/newark.json')) : /newark\.glb$/.test(url) ? new Response(plain(read('models/newark/newark.glb'))) : /^file:/.test(url) ? new Response(readFileSync(new URL(url))) : get(url));
  Object.assign(app, { THREE, clocks, say() {}, toast() {}, limit: null, home: null, view: { owner: null, define() {}, take() {}, release() {} }, controls: { target: new THREE.Vector3() }, off() {}, spawn: () => null, state: { mode: 'walk', view: 'first' }, look: { invalidateShadows() {}, decorate() {}, visit() {}, forget() {}, setWoods() {}, warm: () => Promise.resolve(), barkWood: m => m, swayUniforms: { k: { value: 1 }, t: { value: 0 } } } });
  app.camera = Object.assign(app.camera, { fov: 68 }); app.camera.updateProjectionMatrix(); app.renderer.info.render.frame = 0;
  const player = app.player = createPlayer(app), trees = createTrees(app), all = trees.stats.trees; trees.setLite(true); trees.load(); await until(() => trees.cardsSettled);
  app.setMode = async (mode, { at }) => { player.stop(); player.lookFromCamera(); app.state.mode = mode; return player.teleport(at.x, at.z, at.y); };
  const pic = new THREE.Frustum(), ball = new THREE.Sphere(), drawn = () => { // as three.js draws a picture without shadows
    let sum = 0; trees.update(true); app.scene.updateMatrixWorld(); pic.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(app.camera.projectionMatrix, app.camera.matrixWorldInverse));
    app.scene.traverseVisible(o => {
      if (!o.isMesh) return; const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); if (o.isInstancedMesh && !o.boundingSphere) o.computeBoundingSphere();
      if (!o.frustumCulled || pic.intersectsSphere(ball.copy(o.boundingSphere ?? g.boundingSphere).applyMatrix4(o.matrixWorld))) sum += (g.index?.count ?? g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : 1);
    }); return sum;
  };
  const file = read('models/newark/newark.glb'), planted = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12))).scenes[0].extras.treeList.rows.length / 15;
  try {
    const ride = await createRide(app, { away: createAway(app, { trees, props: { dress() {}, visit() {} } }) }); await ride.go('newark'); assert.equal(trees.stats.trees, planted);
    await trees.grow(); for (let i = 0; i < 4000 && (trees.stats.grown.waiting || !trees.stats.grown.near); i++) { trees.update(true); trees.tick(); await rest(5); }
    const deep = trees.crownsNear(0, 0, 390).map(t => ({ kind: t.kind, by: world.groundAt(t.base.x, t.base.z, t.base.y + 0.4 * t.h) - t.base.y }));
    for (const kind of new Set(deep.map(t => t.kind))) { const by = deep.filter(t => t.kind === kind).map(t => t.by).sort((a, b) => a - b), at = q => by[Math.floor(q * by.length)]; assert.ok(at(0.05) > -0.2 && at(0.5) < 0.3 && at(0.9) < 0.6, `${kind}: its foot stands ${at(0.05)} to ${at(0.9)} m under the ground`); }
    const n = drawn(); assert.ok(trees.stats.grown.near > 0 && trees.stats.impostors === planted); assert.ok(n > 2e5 && n < 1.5e6, `${n} triangles`);
    await ride.go('msu'); assert.equal(trees.stats.trees, all); assert.equal(trees.stats.grown.sets, 0); assert.equal(app.scene.getObjectByName('newark'), undefined);
  } finally { c.close(); }
});
