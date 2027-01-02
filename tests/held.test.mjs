// Nobody is held by the model: the real walker (viewer/player.js) and the real collision (viewer/world.js) on the station's own stair tile and in pockets made here.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE, campus, glb, plain } from './world-rig.mjs';
import { TILE_SIZE } from '../viewer/schedule.js';

globalThis.matchMedia ??= () => ({ matches: false });
const { createPlayer } = await import('../viewer/player.js'), { HANDRAIL } = await import('../viewer/solids-math.js');
const REST = { moveX: 0, moveZ: 0, rise: 0, lookX: 0, lookY: 0, zoom: 0, run: false, jump: false };
/** Numbers from 0 to 1 that are the same in every run. */
const dice = (n = 7) => () => (n = n * 16807 % 2147483647) / 2147483647;

async function walker(file, at, view = 'first') {
  const name = `t_${Math.round(at[0] / TILE_SIZE)}_${Math.round(-at[2] / TILE_SIZE)}.glb`, put = [];
  const { app, world, close } = await campus({ files: { [name]: file }, tiles: [{ file: name, center: [at[0], at[2]] }], at: { x: at[0], z: at[2] } });
  Object.assign(app, { toast() {}, state: { mode: 'walk', view }, rooms: null, home: { x: at[0], z: at[2] } }); app.on('player:unstuck', p => put.push(p));
  const player = app.player = createPlayer(app), stand = (x, y, z) => player.teleport(x, z, y);
  assert.equal(await stand(...at), true); return { app, world, player, put, close, stand };
}
/** Push for `seconds`, another way every half second, until `done(position)`; returns the seconds it took, or null. */
function wander(player, seconds, done, { run = false, rnd = dice() } = {}) {
  for (let i = 0; i < seconds * 60; i++) { if (i % 30 === 0) player.yaw = rnd() * 2 * Math.PI; player.step(1 / 60, { ...REST, moveZ: 1, run }); if (done(player.position)) return i / 60; }
  return null;
}

// along and across the station's halls (blender/scripted/msustation/stairs.json `frame`), in viewer axes
const hall = (s, u) => [-40.94 + 0.156917 * s - 0.987612 * u, -(981.656 + 0.987612 * s + 0.156917 * u)];
const WEST = [[95, 12.7], [88.2, 12.7], [88.17, 15.4], [94.6, 15.4], [94.6, 12.7], [85, 12.7]], EAST = WEST.map(([s, u]) => [162.98 - s, 0.12 - u]); // the foot, two landings, the top

test('visitors who steer badly go up and down both glazed stairs of the station, walking and running, in both views', async () => {
  const file = plain(readFileSync(new URL('../models/main/sw_msustationmbpg_t_-1_6.glb', import.meta.url))), [x, z] = hall(...WEST[0]), { app, player, put, close, stand } = await walker(file, [x, 107.4, z]), rnd = dice();
  try {
    for (const [side, turns] of [['west', WEST], ['east', EAST]]) for (const up of [true, false]) for (const run of [false, true]) for (const view of ['first', 'third']) for (let n = 0; n < 3; n++) {
      const way = up ? turns : turns.slice().reverse(), [sx, sz] = hall(...way[0]); let k = 1, t = 0, aim = 0; app.state.view = view; put.length = 0; await stand(sx, up ? 107.4 : 117.1, sz);
      for (let i = 0; k < way.length && t < 40; i++, t += 1 / 60) { // the next turn, with an error of up to 20 degrees, looked for anew twice a second
        const [tx, tz] = hall(...way[k]), { x, z } = player.position; if (Math.hypot(tx - x, tz - z) < 0.45) { k++; i = -1; continue; }
        if (i % 30 === 0) aim = Math.atan2(x - tx, z - tz) + (rnd() - 0.5) * 0.7; player.yaw = aim; player.step(1 / 60, { ...REST, moveZ: 1, run });
      }
      const which = `${side}, ${up ? 'up' : 'down'}, ${run ? 'running' : 'walking'}, ${view} person`; assert.equal(k, way.length, `${which}: held at ${player.position.toArray().map(v => v.toFixed(2))}`); assert.equal(put.length, 0, `${which}: put back`);
    }
  } finally { close(); }
});

test('a handrail is no wall, a railing is', () => {
  assert.ok(HANDRAIL.test('SW_metal_msu_station_handrail')); for (const name of ['SW_metal_msu_station_galvanised_rail', 'SW_metal_guard_rail', 'SW_metal_rail_1e1f21', 'SW_metal_deck_guard']) assert.ok(!HANDRAIL.test(name), name);
});

/** Four cubes of `size` metres round (0, 0) that leave a square of `side` metres between them, their tops at `top`. Cubes, for the collision of a mesh takes one scale for all its axes. */
const pen = (side, top, size = side + 1) => [[0, 1], [0, -1], [1, 0], [-1, 0]].map(([a, b], i) => ({ name: `Wall_${i}`, at: [a * (side + size) / 2, top - size / 2, b * (side + size) / 2], size: [size, size, size] }));
const ground = { name: 'Paving', at: [0, -0.5, 0], size: [40, 1, 40] };

test('who is put into a closed pen by a link comes out on open ground, pushing still or to and fro', async () => {
  for (const side of [1, 2.4, 4]) {
    const { player, put, close } = await walker(glb({ parts: [ground, ...pen(side, 3)] }), [0, 0.1, 0]), out = p => Math.max(Math.abs(p.x), Math.abs(p.z)) > side / 2 + 0.2;
    try { const t = wander(player, 20, out); assert.ok(t !== null, `held in a pen of ${side} m`); assert.ok(t < 10, `${t} s`); assert.ok(put.length > 0);
      for (const { x, z } of put) assert.ok(Math.min(Math.abs(x), Math.abs(z)) > side / 2 + 0.5 || Math.max(Math.abs(x), Math.abs(z)) > side * 1.5 + 1, `put into a wall of the pen: ${x}, ${z}`); assert.ok(Math.abs(player.position.y) < 0.05); } finally { close(); }
  }
});

test('who drops into a pit goes back to the edge they came from, though it is higher', async () => {
  const { player, put, close } = await walker(glb({ parts: [ground, ...pen(2.4, 2, 12)] }), [-5, 2.1, 0]); // a deck at 2 m round a pit of 2.4 m
  try {
    player.yaw = -Math.PI / 2; for (let i = 0; i < 300 && player.position.y > 1; i++) player.step(1 / 60, { ...REST, moveZ: 1 }); assert.ok(player.position.y < 1, 'in the pit');
    const t = wander(player, 20, p => p.y > 1.9); assert.ok(t !== null && t < 10, `${t} s`); assert.ok(put.at(-1).x < -1.2 && Math.abs(put.at(-1).z) < 0.5, JSON.stringify(put.at(-1)));
  } finally { close(); }
});

test('who walks about in a small place with a way out stays there', async () => {
  const [, ...three] = pen(2.4, 3), { player, put, close } = await walker(glb({ parts: [ground, ...three] }), [0, 0.1, -0.5]), rnd = dice(3);
  try { // to and fro before the back wall for 20 s
    for (let i = 0; i < 1200; i++) { if (i % 24 === 0) player.yaw = (i % 48 ? 1 : -1) * Math.PI / 2 + (rnd() - 0.5) * 0.2; player.step(1 / 60, { ...REST, moveZ: 1 }); } assert.equal(put.length, 0); assert.ok(Math.abs(player.position.x) < 1.2);
  } finally { close(); }
});

test('a door that opens for a walker is a way out while it is shut', async () => {
  const [door, ...three] = pen(2.4, 3); for (const opens of [true, false]) {
    const { app, player, put, close } = await walker(glb({ parts: [ground, ...three, { ...door, name: 'DOOR_hall_1' }] }), [0, 0.1, 0]); app.doors = { opens: mesh => opens && mesh.name.startsWith('DOOR_') };
    try { for (let i = 0; i < 900; i++) { if (i % 24 === 0) player.yaw = (i % 48 ? 1 : -1) * Math.PI / 2; player.step(1 / 60, { ...REST, moveZ: 1 }); } assert.equal(put.length > 0, !opens); } finally { close(); }
  }
});

test('nobody is put out into a closed building, onto the track, or under a roof that is no public way', async () => {
  const lane = { name: 'SW_Trackbed_bed', at: [-10, -0.45, 0], size: [16, 1, 40] }, hall = { name: 'Roof_hall', at: [0, 4, -12], size: [20, 1, 20] }; // the track to the west, a hall to the north
  for (const passes of [false, true]) {
    const { app, player, put, close } = await walker(glb({ parts: [ground, lane, { ...hall, size: [20, 20, 20], at: [0, 14, -12.5] }, ...pen(1, 3)] }), [0, 0.1, 0]);
    app.rooms = { closed: [{ ring: [[1, -20], [20, -20], [20, 20], [1, 20]], door: [1, 0, 0] }] }; app.landing = { passes: () => passes }; // and a closed building to the east
    try { wander(player, 20, () => put.length > 0); assert.equal(put.length, 1); const [{ x, z }] = put; assert.ok(x > -2 && x < 1, `${x}, ${z}`); if (!passes) assert.ok(z > 0, `${x}, ${z}`); } finally { close(); }
  }
});

test('a door that is let open during the look for a way out counts', async () => {
  const [door, ...three] = pen(2.4, 3), real = performance.now; let all = Infinity;
  for (const late of [false, true]) { // first the whole look; then the door is let open when nearly all of it is done
    const { app, player, put, close } = await walker(glb({ parts: [ground, ...three, { ...door, name: 'DOOR_hall_1' }] }), [0, 0.1, 0]); let free = false, asks = 0, changes = 0, clock = 0;
    app.doors = { opens: mesh => { if (mesh.name.startsWith('DOOR_')) asks++; return free && mesh.name.startsWith('DOOR_'); }, get changes() { return changes; } };
    try {
      performance.now = () => (clock += 10); // every step of the look takes a frame of its own
      for (let i = 0; i < 6000 && !put.length; i++) { if (i % 24 === 0) player.yaw = (i % 48 ? 1 : -1) * Math.PI / 2; player.step(1 / 60, { ...REST, moveZ: 1 }); if (late && !free && asks >= all - 1) { free = true; changes++; } }
      if (late) { assert.ok(free); assert.equal(put.length, 0); } else { assert.equal(put.length, 1); all = asks; }
    } finally { performance.now = real; close(); }
  }
});

test('a square of the town that leaves the page during the look for a way out begins it again, and so does its return', async () => {
  const { createLoan, placesIn } = await import('../viewer/loan.js'), [wall, ...three] = pen(2.4, 3), real = performance.now; let all = Infinity;
  const root = parts => { const g = new THREE.Group(); for (const { name, at, size } of parts) { const o = new THREE.Mesh(new THREE.BoxGeometry(...size), new THREE.MeshStandardMaterial()); o.name = name; o.position.set(...at); g.add(o); } g.updateMatrixWorld(true); return g; };
  for (const leaves of [false, true]) { // first the whole look; then the square with one of the walls leaves when nearly all of it is done
    const { app, world, player, put, close } = await walker(glb({ parts: [ground] }), [0, 0.1, 0]), near = root([ground, ...three]), far = root([wall]), loan = createLoan(far, placesIn(far)); let clock = 0;
    const push = (frames, each = () => {}) => { for (let i = 0; i < frames && !put.length; i++) { if (i % 24 === 0) player.yaw = (i % 48 ? 1 : -1) * Math.PI / 2; player.step(1 / 60, { ...REST, moveZ: 1 }); each(i); } };
    try {
      app.away = 'bloomfield'; world.useGuest({ squares: { isReady: () => true, isLoaded: () => true, prioritize() {}, bring: async () => true, end() {} } }); world.addGuest(near); world.addGuest(far); await player.teleport(0, 0, 0.1);
      for (const a of Object.values(far.children[0].geometry.attributes)) a.onUploadCallback(); // the chip has it
      performance.now = () => (clock += 10); // every step of the look takes a frame of its own
      if (!leaves) { push(6000, i => { all = i; }); assert.equal(put.length, 1); continue; }
      push(all + 1500, i => { if (i === all - 2) { world.lendGuest(far); loan.lend(); } }); assert.equal(loan.whole, false); assert.equal(put.length, 0, 'there is a way out where the wall was');
      loan.back(placesIn(root([wall]))); world.addGuest(far); push(6000); assert.equal(put.length, 1, 'the wall is back');
      const [{ x, z }] = put; assert.ok(Math.min(Math.abs(x), Math.abs(z)) > 1.7 || Math.max(Math.abs(x), Math.abs(z)) > 4.6, `put into a wall: ${x}, ${z}`);
    } finally { performance.now = real; close(); }
  }
});

test('who walks or jumps at the edge of Bloomfield station’s platform stays on it', async () => {
  const file = plain(readFileSync(new URL('../models/bloomfield/bloomfield_-2_-4.glb', import.meta.url)));
  for (const view of ['first', 'third']) {
    const { player, put, close, stand } = await walker(file, [-200, 42.4, 7555], view);
    try {
      for (const jump of [false, true]) for (const run of [false, true]) {
        await stand(-200, 42.4, 7555); player.yaw = -Math.PI / 2; // toward the tracks
        for (let i = 0; i < 300; i++) player.step(1 / 60, { ...REST, moveZ: 1, run, jump: jump && i % 60 === 30 });
        const { x, y } = player.position, which = `${jump ? 'jumping' : 'walking'}, ${run ? 'running' : 'slowly'}, ${view} person`;
        assert.ok(y > 42.2, `${which}: down on the line at ${x.toFixed(2)}, ${y.toFixed(2)}`); assert.ok(x > -200.01, `${which}: went nowhere (${x})`);
      }
      assert.equal(put.length, 0, 'never moved by the page');
    } finally { close(); }
  }
});
