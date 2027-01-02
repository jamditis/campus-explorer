// The tiles stand still: three.js does not bring their matrices up in each picture, and does not walk what is not shown.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus, levelsOf } from './world-rig.mjs';

const { stillScene, stillGroup, freeze } = await import('../viewer/still.js');
const { createDoors } = await import('../viewer/doors.js');
const { createClocks } = await import('../viewer/clocks.js');
const where = o => new THREE.Vector3().setFromMatrixPosition(o.matrixWorld).toArray();
/** What three.js does before each picture. */
const picture = scene => { if (scene.matrixWorldAutoUpdate) scene.updateMatrixWorld(); };
/** The objects that three.js looks at to draw `scene`: an object that is not visible ends the walk (projectObject). */
const walked = scene => { let n = 0; scene.traverseVisible(() => n++); return n; };
/** How many matrices are made in a picture. */
function made(scene) {
  const { updateMatrix } = THREE.Object3D.prototype, multiply = THREE.Matrix4.prototype.multiplyMatrices; let n = 0;
  THREE.Object3D.prototype.updateMatrix = function () { n++; updateMatrix.call(this); };
  THREE.Matrix4.prototype.multiplyMatrices = function (a, b) { n++; return multiply.call(this, a, b); };
  try { picture(scene); } finally { THREE.Object3D.prototype.updateMatrix = updateMatrix; THREE.Matrix4.prototype.multiplyMatrices = multiply; }
  return n;
}
const FAR = { x: 900, z: 0 };
const files = {
  't_0_0.glb': glb({ parts: [{ name: 'Wall', at: [10, 2, 0], size: [4, 4, 1] }, { name: 'Roof', at: [10, 5, 0], size: [5, 1, 5] },
    { name: 'Tree_oak', at: [0, 0, 20], size: [1, 6, 1], many: [[0, 0, 0], [5, 0, 0]] }] }),
  't_1_0.glb': glb({ parts: [{ name: 'Shed', at: [130, 1, 0], size: [3, 3, 3] }] }),
};
const tiles = [{ file: 't_0_0.glb', center: [0, 0] }, { file: 't_1_0.glb', center: [130, 0] }], levels = levelsOf(tiles.slice(0, 1), files); // the shed stands alone

test('a still scene and a still group: nothing under them is brought up again, what moves beside them is', () => {
  const scene = new THREE.Scene(), group = stillGroup('campus'), tile = new THREE.Group(), wall = new THREE.Mesh(), ball = new THREE.Mesh();
  stillScene(scene); scene.add(group, ball); wall.position.x = 3; tile.position.y = 2; tile.add(wall); freeze(tile); group.add(tile);
  picture(scene); assert.deepEqual(where(wall), [3, 2, 0]);
  ball.position.x = 5; assert.equal(made(scene), 2, 'the ball: its own matrix, and that in the world'); assert.deepEqual(where(ball), [5, 0, 0]);
  group.updateMatrixWorld(true); assert.deepEqual(where(wall), [3, 2, 0], 'and one who asks for it gets the whole walk');
});
test('an object that writes its own matrix is still seen beside the tiles: the stars (sky.js)', () => {
  const scene = new THREE.Scene(), stars = new THREE.Points(); stillScene(scene); scene.add(stars); stars.matrixAutoUpdate = false; picture(scene);
  stars.matrix.makeTranslation(0, 7, 0); stars.matrixWorldNeedsUpdate = true; picture(scene); assert.deepEqual(where(stars), [0, 7, 0]);
});

test('the campus: no matrix is made for a tile in a picture, and what is not shown of a square is not walked', async () => {
  const { app, world, close } = await campus({ files, tiles, levels, whole: true });
  try {
    assert.equal(world.levels.in, 1, 'all of its tiles are in: only the last level is asked for'); const { scene, camera } = app, at = name => scene.getObjectByName(name), near = at('t_0_0'), far = at('lv_3_t_0_0');
    picture(scene); assert.equal(made(scene), 0); assert.deepEqual(where(near.getObjectByName('Wall')), [10, 2, 0]);
    const seen = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return o.layers.test(camera.layers); };
    const [wall, tree] = ['Wall', 'Tree_oak'].map(n => near.getObjectByName(n)), low = far.children[0];
    assert.deepEqual([wall, tree, low].map(seen), [true, true, false]); const n = walked(scene);
    camera.position.set(FAR.x, 2, FAR.z); assert.equal(world.updateLevels(), false, 'finer than it need be, rather than coarser'); for (let i = 0; i < 400 && world.levels.waiting.length; i++) await new Promise(r => setTimeout(r, 5));
    const mid = at('lv_2_t_0_0').children[0]; assert.deepEqual([wall, tree, low, mid].map(seen), [false, false, false, true]); assert.equal(walked(scene), n - 2, 'the tile with its three meshes out, a level with one in');
    const hit = world.raycast(new THREE.Vector3(10, 30, 0), new THREE.Vector3(0, -1, 0)); assert.equal(hit.object.name, 'Roof', 'a ray still meets the full tile'); assert.ok(Math.abs(hit.point.y - 5.5) < 1e-6);
    let count = 0; scene.traverse(o => { if (o.isMesh && o.name !== 'floor') count++; }); assert.equal(count, 6, 'traverse finds all of them: materials and quality go to all');
    camera.position.set(0, 2, 0); assert.equal(world.updateLevels(), true); assert.deepEqual([wall, tree, low, mid].map(seen), [true, true, false, false]); assert.equal(world.updateLevels(), false);
  } finally { close(); }
});

test('a door and a clock in a still tile go on moving, for the eye and for the walker', async () => {
  const door = { id: 'hall', kind: 'slide', travel: [2, 0, 0] }, clock = { id: 'tower', hand: 'minute', axis: [0, -1, 0], centre: [0, 0, 30] };
  const { handFrom } = await import('../viewer/clocks-math.js'); assert.ok(handFrom(clock), 'the clock of this test is one');
  const own = { 't_0_0.glb': glb({ parts: [{ name: 'DOOR_hall_main_a', at: [0, 1, -3], size: [1, 2, 0.1], extras: { door } }, { name: 'CLOCK_tower_minute', at: [0, 31, 0], size: [0.1, 2, 0.1], extras: { clock } }] }) };
  const { app, world, close } = await campus({ files: own, tiles: [{ file: 't_0_0.glb', center: [0, 0] }] });
  try {
    Object.assign(app, { player: { placed: true, position: new THREE.Vector3(0, 0, 0) }, time: { date: new Date('2026-12-24T17:00:00Z') }, look: { quality: 'medium', arrive: async () => {}, invalidateShadows() {} } });
    const doors = createDoors(app), clocks = createClocks(app), [tile] = world.tiles; app.emit('tile', { tile }); assert.equal(doors.count, 1); assert.equal(clocks.count, 1);
    const leaf = tile.root.getObjectByName('DOOR_hall_main_a'), hand = tile.root.getObjectByName('CLOCK_tower_minute'); picture(app.scene); const shut = where(leaf), noon = where(hand);
    const way = new THREE.Vector3(0, 0, -1), from = new THREE.Vector3(0, 1, 0); assert.ok(world.raycast(from, way, 5), 'shut: in the way');
    for (let i = 0; i < 100; i++) app.emit('frame', { dt: 0.05 });
    picture(app.scene); assert.ok(where(leaf)[0] - shut[0] > 1.9, `${where(leaf)}`); assert.equal(world.raycast(from, way, 5), null, 'open: nothing in the way');
    app.time.date = new Date('2026-12-24T17:20:00Z'); app.emit('sun', {}); picture(app.scene); assert.ok(Math.hypot(...where(hand).map((v, i) => v - noon[i])) > 0.5, `${noon} ${where(hand)}`);
  } finally { close(); }
});

/**
 * All that moves in the viewer, and how it gets past a group that no picture walks. What comes new belongs in this list.
 * `inside`: it hangs in a tile or a square, writes its own `matrix` and calls its own updateMatrixWorld(true): the leaves of doors, the hands of clocks.
 * `shader`: its mesh stands still and its material moves it: flags, leaves and pictures of trees (sway), water, signals and beacons, rain and snow.
 * `beside`: it has a root of its own in the scene, which three.js walks in each picture: trains, characters, birds, the rooms behind small doors, sun, moon and stars.
 */
const door = { id: 'hall', kind: 'slide', travel: [2, 0, 0] }, clock = { id: 'tower', hand: 'minute', axis: [0, -1, 0], centre: [0, 0, 30] };
function movers() {
  const box = (name, at, extras = {}) => { const o = new THREE.Mesh(new THREE.BoxGeometry(1, 2, 0.1)); o.name = name; o.position.set(...at); Object.assign(o.userData, extras); return o; };
  const root = new THREE.Group(), wing = new THREE.Group(); root.name = 'bloomfield_0_0'; wing.position.set(4, 0, 0); root.position.set(100, 0, 0);
  wing.add(box('DOOR_hall_main_a', [0, 1, -3], { door }), box('CLOCK_tower_minute', [0, 31, 0], { clock }), box('Wall', [1, 1, 1])); root.add(wing); return root;
}
/** A scene with `root` as each place puts it there. */
const PLACES = {
  campus: (app, root) => { const g = stillGroup('campus'); app.scene.add(g); root.updateMatrixWorld(true); g.add(root); freeze(root); app.emit('tile', { tile: { root } }); return { add() {} }; },
  async Bloomfield(app, root) {
    const { createAway } = await import('../viewer/away.js'), none = () => {}, away = createAway(app, { trees: { prepare: none, visit: none, leave: none, join: none }, props: { dress: none, visit: none, missed: none } });
    const spawn = { x: 100, y: 0, z: 0, lookAt: { x: 100, y: 1, z: -1 } }; await away.dress(root);
    await away.enter({ id: 'bloomfield', bounds: { min: [0, 0, 0], max: [1, 1, 1] }, limit: {}, spawn, places: [] }, [root]); app.doors.free('hall', true); return away;
  },
};
async function stage(name) {
  const on = {}, none = () => {}, root = movers(); globalThis.document = { body: { classList: { add: none, remove: none }, dataset: {} } };
  const app = { names: { places: [], rooms: [] }, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), bounds: new THREE.Box3(), state: { mode: 'walk' }, time: { date: new Date('2026-12-24T17:00:00Z') }, setMode: async () => {}, invalidate: none,
    on(n, f) { (on[n] ??= []).push(f); }, emit(n, e) { for (const f of on[n] ?? []) f(e); }, look: { decorate: none, decorateApart: none, roundApart: none, visit: none, forget: none, invalidateShadows: none },
    world: { holdCampus: none, useGuest: none, addGuest: none, clearGuest: none, refit: o => o.updateMatrixWorld(true) },
    player: { placed: true, position: new THREE.Vector3(104, 0, 0), faceToward: none, refresh: none } };
  stillScene(app.scene); app.doors = createDoors(app); app.clocks = createClocks(app); const away = await PLACES[name](app, root); picture(app.scene); return { app, root, away };
}
for (const name of Object.keys(PLACES)) {
  test(`${name}: a group that stands is not walked again, and what hangs in it stands where it should`, async () => {
    const { app, root, away } = await stage(name); assert.equal(made(app.scene), 0); assert.deepEqual(where(root.getObjectByName('Wall')), [105, 1, 1]);
    if (!away.trim) return;
    for (const how of ['add', 'trim']) { const more = movers(); more.position.x = 300; more.updateMatrixWorld(true); away[how](more); picture(app.scene); assert.equal(made(app.scene), 0, how); assert.deepEqual(where(more.getObjectByName('Wall')), [305, 1, 1], how); }
    away.leave({ x: 0, y: 0, z: 0, face: { x: 1, z: 0 } }); assert.equal(app.scene.children.length, 0, 'the town goes, with the group it hung in'); assert.equal(root.parent, null);
  });
  test(`${name}: the doors and the clocks in it move, and so does what has a root of its own beside it`, async () => {
    const { app, root } = await stage(name), leaf = root.getObjectByName('DOOR_hall_main_a'), hand = root.getObjectByName('CLOCK_tower_minute'), shut = where(leaf), noon = where(hand);
    for (let i = 0; i < 100; i++) app.emit('frame', { dt: 0.05 });
    picture(app.scene); assert.ok(where(leaf)[0] - shut[0] > 1.9, `${shut} ${where(leaf)}`);
    app.time.date = new Date('2026-12-24T17:20:00Z'); app.emit('sun', {}); picture(app.scene); assert.ok(Math.hypot(...where(hand).map((v, i) => v - noon[i])) > 0.5, `${noon} ${where(hand)}`);
    const train = new THREE.Group(), car = new THREE.Mesh(); train.add(car); app.scene.add(train); car.matrixAutoUpdate = false; car.matrix.makeTranslation(9, 0, 0); car.matrixWorldNeedsUpdate = true; train.position.z = 2;
    picture(app.scene); assert.deepEqual(where(car), [9, 0, 2]);
  });
}
test('the street kit hangs in a group that stands still', async () => {
  const { createProps } = await import('../viewer/props.js'), scene = new THREE.Scene(); stillScene(scene);
  const props = createProps({ scene, camera: new THREE.PerspectiveCamera(), on() {}, world: {}, look: { signals: { mesh: new THREE.Mesh(), set() {} } } }); props.visit([]); scene.getObjectByName('street_props').add(new THREE.Mesh()); picture(scene); assert.equal(made(scene), 0);
});
