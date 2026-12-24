// The tiles stand still: three.js does not bring their matrices up in each picture, and does not walk what is not shown.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus } from './world-rig.mjs';

const { stillScene, stillGroup, freeze, plainOf } = await import('../viewer/still.js');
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
  'lod/t_0_0.glb': glb({ parts: [{ name: 'Wall', at: [10, 2, 0], size: [4, 4, 1] }] }),
  't_1_0.glb': glb({ parts: [{ name: 'Shed', at: [130, 1, 0], size: [3, 3, 3] }] }),
};
const tiles = [{ file: 't_0_0.glb', lod: 'lod/t_0_0.glb', center: [0, 0] }, { file: 't_1_0.glb', center: [130, 0] }];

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
test('the plain meshes of a tile come under one node, the instanced ones stay where trees.js put them', () => {
  const root = new THREE.Group(), wall = new THREE.Mesh(), beds = new THREE.Group(), pair = new THREE.Group();
  const bed = new THREE.InstancedMesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial(), 1); beds.add(bed); pair.add(new THREE.Mesh(), new THREE.Mesh()); root.add(wall, beds, pair);
  const plain = plainOf(root); assert.deepEqual(plain.children, [wall, pair]); assert.deepEqual(root.children, [beds, plain]); assert.equal(bed.parent, beds);
});

test('the campus: no matrix is made for a tile in a picture, and the version not shown is not walked', async () => {
  const { app, world, close } = await campus({ files, tiles });
  try {
    assert.equal(world.lods, 1); const { scene, camera } = app, at = name => scene.getObjectByName(name), near = at('t_0_0'), far = at('lod_t_0_0');
    picture(scene); assert.equal(made(scene), 0); assert.deepEqual(where(near.getObjectByName('Wall')), [10, 2, 0]);
    const seen = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return o.layers.test(camera.layers); };
    const [wall, tree] = ['Wall', 'Tree_oak'].map(n => near.getObjectByName(n)), low = far.getObjectByName('Wall');
    assert.deepEqual([wall, tree, low].map(seen), [true, true, false]); const n = walked(scene);
    camera.position.set(FAR.x, 2, FAR.z); assert.equal(world.updateLods(true), true); assert.deepEqual([wall, tree, low].map(seen), [false, true, true], 'the instances stay: trees.js has them');
    assert.equal(walked(scene), n - 1, 'two meshes out, one in');
    const hit = world.raycast(new THREE.Vector3(10, 30, 0), new THREE.Vector3(0, -1, 0)); assert.equal(hit.object.name, 'Roof', 'a ray still meets the full tile'); assert.ok(Math.abs(hit.point.y - 5.5) < 1e-6);
    let count = 0; scene.traverse(o => { if (o.isMesh) count++; }); assert.equal(count, 5, 'traverse finds both versions: materials and quality go to both');
    camera.position.set(0, 2, 0); assert.equal(world.updateLods(true), true); assert.deepEqual([wall, tree, low].map(seen), [true, true, false]); assert.equal(world.updateLods(true), false);
  } finally { close(); }
});

test('a door and a clock in a still tile go on moving, for the eye and for the walker', async () => {
  const door = { id: 'hall', kind: 'slide', travel: [2, 0, 0] }, clock = { id: 'tower', hand: 'minute', axis: [0, -1, 0], centre: [0, 0, 30] };
  const { handFrom } = await import('../viewer/clocks-math.js'); assert.ok(handFrom(clock), 'the clock of this test is one');
  const own = { 't_0_0.glb': glb({ parts: [{ name: 'DOOR_hall_main_a', at: [0, 1, -3], size: [1, 2, 0.1], extras: { door } }, { name: 'CLOCK_tower_minute', at: [0, 31, 0], size: [0.1, 2, 0.1], extras: { clock } }] }), 'lod/t_0_0.glb': files['lod/t_0_0.glb'] };
  const { app, world, close } = await campus({ files: own, tiles: [{ file: 't_0_0.glb', lod: 'lod/t_0_0.glb', center: [0, 0] }] });
  try {
    Object.assign(app, { player: { placed: true, position: new THREE.Vector3(0, 0, 0) }, time: { date: new Date('2026-12-24T17:00:00Z') }, look: { quality: 'medium', invalidateShadows() {} } });
    const doors = createDoors(app), clocks = createClocks(app), [tile] = world.tiles; app.emit('tile', { tile }); assert.equal(doors.count, 1); assert.equal(clocks.count, 1);
    const leaf = tile.root.getObjectByName('DOOR_hall_main_a'), hand = tile.root.getObjectByName('CLOCK_tower_minute'); picture(app.scene); const shut = where(leaf), noon = where(hand);
    const way = new THREE.Vector3(0, 0, -1), from = new THREE.Vector3(0, 1, 0); assert.ok(world.raycast(from, way, 5), 'shut: in the way');
    for (let i = 0; i < 100; i++) app.emit('frame', { dt: 0.05 });
    picture(app.scene); assert.ok(where(leaf)[0] - shut[0] > 1.9, `${where(leaf)}`); assert.equal(world.raycast(from, way, 5), null, 'open: nothing in the way');
    app.time.date = new Date('2026-12-24T17:20:00Z'); app.emit('sun', {}); picture(app.scene); assert.ok(Math.hypot(...where(hand).map((v, i) => v - noon[i])) > 0.5, `${noon} ${where(hand)}`);
  } finally { close(); }
});
