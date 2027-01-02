import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus } from './world-rig.mjs';
import { readFileSync } from 'node:fs';
import { landIn, netOf, outside, within } from '../viewer/horizon-math.js';

const { createHorizon } = await import('../viewer/horizon.js');

const BOX = { x0: 0, z0: 0, x1: 10, z1: 10 };

test('the faces that reach into the box of a place go, and the others keep their order', () => {
  const at = [[-5, 5], [-1, 5], [-1, 9], [5, 5], [20, 5], [20, 9], [25, 9]].map(([x, z]) => ({ x, z }));
  const index = new Uint16Array([4, 5, 6, 1, 2, 3, 0, 1, 2]);
  assert.deepEqual([...outside(index, 3, i => at[i], BOX)], [4, 5, 6, 0, 1, 2]);
  assert.deepEqual([...outside(index, 3, i => at[i], BOX, { over: true })], [4, 5, 6, 1, 2, 3, 0, 1, 2], 'land goes on under the edge');
  assert.deepEqual([...outside(new Uint16Array([3, 0, 4]), 1, i => at[i], BOX)], [0, 4], 'a lamp is a point');
  assert.equal(outside(index, 3, i => at[i], BOX).constructor, Uint16Array);
});

/** A tile with one face near the origin and one 100 m to the east, moved by `x` metres. */
const mesh = (name, x = 0) => {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([1, 0, 1, 2, 0, 1, 1, 0, 2, 101, 0, 1, 102, 0, 1, 101, 0, 2], 3)); g.setIndex([0, 1, 2, 3, 4, 5]);
  const o = new THREE.Mesh(g, new THREE.MeshBasicMaterial()); o.name = name; o.position.x = x; return o;
};
const tile = (name, ...meshes) => { const root = new THREE.Group(); root.name = name; root.add(...meshes); root.updateMatrixWorld(true); return root; };

test('a place leaves its box out of the far country, and the campus has the lists of the file again', () => {
  const scene = new THREE.Scene(), h = createHorizon(scene), city = mesh('BD_skyline_towers'), whole = city.geometry.index;
  h.add(h.from(tile('skyline', city))); h.leaveOut(BOX);
  assert.deepEqual([...city.geometry.index.array], [3, 4, 5]); h.leaveOut(null); assert.equal(city.geometry.index, whole);
  const lamps = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([5, 0, 5, 50, 0, 5], 3))); h.add(h.from(tile('plain', lamps)));
  h.leaveOut(BOX); assert.deepEqual([...lamps.geometry.index.array], [1], 'a lamp in the place is out'); h.leaveOut(null); assert.equal(lamps.geometry.index, null);
  h.leaveOut(BOX); const late = mesh('BD_plain_walls'); h.add(h.from(tile('plain', late)));
  assert.deepEqual([...late.geometry.index.array], [3, 4, 5], 'one that comes while the place is shown');
});

test('of the context only the far land is taken, and it stays where it lay', () => {
  const scene = new THREE.Scene(), h = createHorizon(scene), land = mesh('BD_farfield_3DEP_ortho', 50), wire = mesh('Contact wire'), root = tile('context', land, wire); root.position.z = 7; root.updateMatrixWorld(true);
  const at = land.matrixWorld.clone(), far = h.from(root); h.add(far); far.updateMatrixWorld(true);
  assert.deepEqual(land.matrixWorld.elements, at.elements); assert.equal(wire.parent, root); assert.equal(far.parent, h.group);
  assert.equal(h.from(tile('c_0_0', mesh('Lawn'))), null); assert.ok(h.in('context.glb') && h.in('lite/plain.glb') && !h.in('n_context.glb'));
  const was = h.clear(); assert.equal(was.parent, null); assert.equal(h.group.children.length, 0);
});

test('the land is found in the published file and in both forms it has, under the names that three.js gives', () => {
  const b = readFileSync(new URL('../models/main/context.glb', import.meta.url)), names = landIn(JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)))); assert.ok(names.length);
  const land = createHorizon(new THREE.Scene()).from(tile('context', ...names.map(n => mesh(n)), mesh('Contact wire'))); assert.equal(land?.children.length, names.length);
  const one = { nodes: [{ name: 'BD_farfield_3DEP_ortho', mesh: 0 }, { name: 'Rail', mesh: 1 }, { name: 'empty' }], meshes: [{ name: 'TS_farfield_hole', primitives: [{}] }, { name: 'Rail', primitives: [{}] }] };
  assert.deepEqual(landIn(one), ['BD_farfield_3DEP_ortho']); one.meshes[0].primitives.push({}); assert.deepEqual(landIn(one), ['TS_farfield_hole', 'TS_farfield_hole_1']);
});

test('the land of a place goes on round its box, with round corners', () => {
  const land = { ...BOX, reach: 5 }; assert.ok(within(land, 5, 5) && within(land, 14, 5) && within(land, 13, 13)); assert.ok(!within(land, 16, 5) && !within(land, 14, 14) && !within(BOX, 11, 5));
});

test('the net closes what the far land leaves open round a place: none of it in the place or on that land, all of it face up', () => {
  const xs = [-9000, -6000, -3000, 0, 3000, 6000], zs = [-6000, -3000, 0, 3000, 6000, 9000], y = xs.flatMap(() => xs.map(() => 50)), { position, index } = netOf({ xs, zs, y }, { x0: -4000, z0: 2000, x1: 4000, z1: 10000 });
  const at = i => [position[3 * i], position[3 * i + 2]], cells = new Set(); assert.equal(position[1], 44);
  for (let f = 0; f < index.length; f += 3) {
    const [a, b, c] = [0, 1, 2].map(k => at(index[f + k])); assert.ok((b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]) > 0, 'seen from above');
    cells.add([Math.min(a[0], b[0], c[0]), Math.min(a[1], b[1], c[1])].join());
  }
  assert.ok(cells.has('0,0') && cells.has('-9000,6000'), 'by the campus, and in the west'); assert.ok(!cells.has('0,3000'), 'in the place'); assert.ok(!cells.has('3000,3000') && !cells.has('3000,6000'), 'on the land');
});

test('the net comes with the far land and stays, round the campus and round a place', () => {
  const at = [-6000, -3000, -1000, 1000, 3000], net = { xs: at, zs: at, y: at.flatMap(() => at) }, scene = new THREE.Scene(), h = createHorizon(scene), nets = () => h.group.children.filter(o => o.name === 'far_net');
  const cells = () => { const { index, attributes: { position: p } } = nets()[0].geometry, out = new Set(); for (let i = 0; i < index.count; i += 6) out.add(`${p.getX(index.getX(i))},${p.getZ(index.getX(i))}`); return out; };
  assert.ok(!h.open, 'nothing to close yet'); const land = mesh('BD_farfield_3DEP_ortho'); h.add(h.from(tile('context', land))); assert.ok(h.open);
  h.close(net); assert.ok(!h.open); assert.equal(nets().length, 1); assert.equal(nets()[0].material, land.material);
  assert.ok(!cells().has('-1000,-1000') && cells().has('-6000,-1000') && cells().has('-1000,-6000'), 'it keeps out of the campus, and lies west and north of it');
  h.leaveOut({ x0: -3100, z0: 900, x1: 1100, z1: 3100 }); assert.equal(nets().length, 1);
  assert.ok(cells().has('-1000,-1000') && !cells().has('-3000,1000'), 'in a place it lies where the campus stood, and not in the place'); h.leaveOut(null); assert.ok(!cells().has('-1000,-1000'));
  h.clear(); assert.equal(nets().length, 0); h.add(h.from(tile('context', mesh('BD_farfield_3DEP_ortho')))); assert.equal(nets().length, 1, 'the next load has it at once');
});

const HOUSE = glb({ parts: [{ name: 'House', at: [0, 2, 0], size: [4, 4, 4] }] }), PLAIN = glb({ parts: [{ name: 'BD_plain_walls', at: [9000, 2, 0], size: [4, 4, 4] }] });
const FAR_LAND = glb({ parts: [{ name: 'BD_farfield_3DEP_ortho', at: [9000, 0, 0], size: [900, 1, 900] }, { name: 'Contact wire', at: [0, 9, 0], size: [9, 1, 1] }] });
const until = async (f, what) => { for (let i = 0; i < 400; i++) { if (f()) return; await new Promise(r => setTimeout(r, 5)); } assert.fail(what); };

test('the full version of a far file takes the place of the light one', async () => {
  const light = file => ({ file, lite: `lite/${file}`, lite_bytes: 1 }), files = { 'a.glb': HOUSE, 'plain.glb': PLAIN, 'lite/plain.glb': PLAIN, 'context.glb': FAR_LAND, 'lite/context.glb': FAR_LAND };
  const { world, close } = await campus({ profile: 'lite', files, tiles: [{ file: 'a.glb', center: [0, 0] }, light('plain.glb'), light('context.glb')] });
  try {
    const old = [...world.horizon.children]; assert.equal(old.length, 2); await world.loadAll();
    assert.equal(world.horizon.children.length, 2); assert.ok(old.every(o => !o.parent), 'the light ones are gone');
  } finally { close(); }
});

test('a far file that failed comes for the other place when its wait is over', async () => {
  const files = { 'a.glb': HOUSE, 'plain.glb': '' }, { world, close } = await campus({ files, tiles: [{ file: 'a.glb', center: [0, 0] }, { file: 'plain.glb', bytes: PLAIN.length }], wait: false });
  try {
    const far = () => world.tiles.find(t => t.file === 'plain.glb'); await until(() => far()?.state === 'error' && world.tiles[0].root, 'it did not fail');
    files['plain.glb'] = PLAIN; world.holdCampus(true); world.useGuest(); world.bringHorizon(); far().retryAt = 0; world.holdCampus(false); world.holdCampus(true); // the timer runs again
    await until(() => world.horizon.children.length === 1, 'it did not come');
  } finally { close(); }
});

test('a ray finds the far land again, the whole of it, though a place had cut its box out when it came', async () => {
  const files = { 'a.glb': HOUSE, 'context.glb': FAR_LAND }, { world, close } = await campus({ files, tiles: [{ file: 'a.glb', center: [0, 0] }, { file: 'context.glb', bytes: FAR_LAND.length }], wait: false });
  try {
    await until(() => world.tiles.length, 'no manifest'); world.holdCampus(true); world.useGuest({ land: { x0: 8000, z0: -900, x1: 10000, z1: 900 } }); world.bringHorizon();
    await until(() => world.horizon.children.length, 'it did not come: ' + JSON.stringify(world.tiles.map(t => [t.file, t.state, String(t.error)]))); world.clearGuest(); world.holdCampus(false);
    const hit = world.raycast(new THREE.Vector3(9100, 50, 100), new THREE.Vector3(0, -1, 0), 200); assert.ok(hit && Math.abs(hit.point.y - 0.5) < 0.01);
  } finally { close(); }
});
