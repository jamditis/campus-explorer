// A walker meets the trunks: viewer/trunks-math.js on the grown trees, and the real player.js between trees of both places.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { trunkOf, trunkAt, roundTrunks, waysRound, THIN } from '../viewer/trunks-math.js';
import { readFileSync } from 'node:fs';
import { THREE, campus, glb, plain } from './world-rig.mjs';
import { parseRooms } from '../viewer/rooms-math.js';
import { TILE_SIZE } from '../viewer/schedule.js';
import { HABIT, EVERGREENS, AGES, habitOf, grow, whole } from '../viewer/tree-grow-math.js';

globalThis.matchMedia ??= () => ({ matches: false });
const { createPlayer } = await import('../viewer/player.js'), { takeTrees } = await import('../viewer/trees-find.js'), { createTrees } = await import('../trees.js'), REST = { moveX: 0, moveZ: 0, rise: 0, lookX: 0, lookY: 0, zoom: 0, run: false, jump: false };
const BODY = { radius: 0.3, height: 1.75 }, HIGH = { young: 7, grown: 14, old: 22 };
test('the circle is where the drawn trunk is, for every species and age', () => {
  for (const name of Object.keys({ ...HABIT, ...EVERGREENS })) for (const age of Object.keys(AGES)) for (const seed of habitOf(name, age).seeds) for (const h of [HIGH[age], 32]) {
    const tree = { name, age, h, wide: 1, yaw: 0, base: { x: 0, y: 0, z: 0 } }, t = trunkOf(tree); if (!t) { assert.ok(habitOf(name, age).r * h < THIN); continue; }
    const S = habitOf(name, age), axis = whole(grow(name, seed, age)).trunk, at = S.ground + 1 / h, up = axis.y.findIndex(y => y >= at), i = up < 0 ? axis.y.length - 1 : up, j = Math.max(0, i - 1); // one that divides lower: at the fork
    const k = i === j ? 0 : Math.max(0, Math.min(1, (at - axis.y[j]) / (axis.y[i] - axis.y[j]))), off = Math.hypot((axis.x[j] + (axis.x[i] - axis.x[j]) * k) * h - t.x, (axis.z[j] + (axis.z[i] - axis.z[j]) * k) * h - t.z);
    assert.ok(off < 0.12, `${name} ${age} ${seed}, ${h} m: ${off.toFixed(2)} m beside`);
    assert.ok(Math.abs(axis.r[0] * h - t.r) < 0.35 * t.r, `${name} ${age}: ${(axis.r[0] * h).toFixed(3)} against ${t.r.toFixed(3)}`);
  }
});

test('a tree that is turned and widened has its trunk where it is drawn', () => {
  const tree = { name: 'HoneyLocust', age: 'grown', h: 15, wide: 1.4, base: { x: 50, y: 10, z: -20 } }, S = habitOf('HoneyLocust', 'grown'), [u] = S.foot;
  const at = yaw => trunkOf({ ...tree, yaw }), a = at(0), b = at(Math.PI / 2); // a quarter turn to the left round the upright: x goes to -z
  assert.ok(a.x > 50 && a.x < 50 + u * 15 * 1.4 + 1e-9); assert.ok(Math.abs((b.z + 20) + (a.x - 50)) < 1e-9 && Math.abs((b.x - 50) - (a.z + 20)) < 1e-9);
  assert.ok(Math.abs(a.r - S.r * 1.15 * 15 * 1.4) < 1e-9); assert.equal(trunkOf({ ...tree, h: 2.5, age: 'young', wide: 1, yaw: 0 }), null, 'a thin stem');
});

test('the body goes round a trunk, out of its middle, and not between two that are too near', () => {
  const one = { x: 0, z: 0, r: 0.2, low: -1, high: 5 }, at = { x: 0.1, y: 0, z: 0.3 }; assert.ok(roundTrunks([one], at, BODY)); assert.ok(Math.abs(Math.hypot(at.x, at.z) - 0.5) < 1e-3 && at.z > at.x);
  const mid = { x: 0, y: 0, z: 0 }; assert.ok(roundTrunks([one], mid, BODY)); assert.equal(trunkAt([one], mid.x, 0, mid.z, BODY, 1e-3), null);
  assert.ok(roundTrunks([one], { x: 0, y: 6, z: 0 }, BODY), 'over its top'); assert.equal(trunkAt([one], 0, 6, 0, BODY), null);
  const two = [one, { ...one, x: 0.9 }]; assert.equal(roundTrunks(two, { x: 0.45, y: 0, z: 0 }, BODY), false);
  for (const [x, z] of waysRound(one, 0.1, 0, 0.35)) assert.ok(Math.hypot(x, z) > 0.5); assert.ok(waysRound(one, 0.1, 0, 0.35)[0][0] > 0.5);
});

/** A walker on a real tile, with the trunks of its own trees. `trees`: their records. */
async function among(file, at, own = null) {
  const name = `t_${Math.round(at[0] / TILE_SIZE)}_${Math.round(-at[1] / TILE_SIZE)}.glb`, trees = [], put = [];
  const { app, world, close } = await campus({ files: { [name]: typeof file === 'string' ? plain(readFileSync(new URL(file, import.meta.url))) : file }, tiles: [{ file: name, center: at }], at: { x: at[0], z: at[1] }, prepare: root => trees.push(...takeTrees(root)) });
  const stems = own ?? trees.map(t => trunkOf({ ...t, base: { x: t.base[0], y: t.base[1], z: t.base[2] } })).filter(Boolean); app.trunksNear = (x, z, r) => stems.filter(t => Math.abs(t.x - x) <= r && Math.abs(t.z - z) <= r);
  Object.assign(app, { state: { mode: 'walk', view: 'first' }, rooms: null, home: { x: at[0], z: at[1] } }); app.on('player:unstuck', p => put.push(p)); const player = app.player = createPlayer(app);
  return { app, player, world, trees, stems, put, close };
}
const inOne = (stems, { x, y, z }, slack) => trunkAt(stems, x, y, z, BODY, slack);
for (const [place, file, at] of [['the campus', '../models/main/sw_quadsmcmb_t_-2_-1.glb', [-200, 100]], ['the town', '../models/bloomfield/bloomfield_-2_-3.glb', [-250, 7500]]]) test(`in ${place} a walker who goes straight at a tree, walking or running, is stopped and slides round it`, async () => {
  const { player, world, trees, stems, put, close } = await among(file, at);
  try {
    assert.ok(trees.length > 10 && stems.length > 10, `${trees.length} trees, ${stems.length} trunks`); let met = 0, round = 0;
    for (const [n, t] of stems.entries()) for (const [run, fps, aside] of [[false, 60, 0], [true, 60, 0], [true, 60, 0.05], [true, 12, 0]]) {
      const a = n * 2.4, ux = Math.cos(a), uz = Math.sin(a), y = world.groundAt(t.x + ux * 3, t.z + uz * 3, t.low + 2.2); if (y === null || Math.abs(y - t.low - 1) > 0.8 || await player.teleport(t.x + ux * 3 - uz * aside, t.z + uz * 3 + ux * aside, y) !== true) continue;
      if (Math.hypot(player.position.x - t.x, player.position.z - t.z) < 2.5) continue; player.yaw = Math.atan2(ux, uz); put.length = 0; let near = Infinity, past = false;
      for (let i = 0; i < (run ? 2 : 4) * fps && !past && !put.length; i++) { player.step(1 / fps, { ...REST, moveZ: 1, run }); const { position: p } = player; assert.equal(inOne(stems, p, 0.02), null, `in a trunk at ${p.toArray()}`); near = Math.min(near, Math.hypot(p.x - t.x, p.z - t.z)); past = (p.x - t.x) * ux + (p.z - t.z) * uz < -t.r - 0.3; }
      if (near < t.r + 0.35) { met++; if (past) round++; }
    }
    assert.ok(met > 10, `${met} met`); assert.ok(round > 0.9 * met, `${round} of ${met} went round`);
  } finally { close(); }
});

test('low branches that nobody sees stop no walker: a tree that is a mesh of its own is met at its trunk from every side', async () => {
  const { player, world, stems, close } = await among('../models/main/sw_quadsmbpb_t_-1_1.glb', [-100, -200]), t = stems.find(t => Math.hypot(t.x + 141.39, t.z + 212.55) < 0.5); // the pine beside the bench before Feliciano
  try {
    let met = 0, from = 0;
    for (let n = 0; n < 8; n++) {
      const a = n * Math.PI / 4, ux = Math.cos(a), uz = Math.sin(a), x = t.x + ux * 2.5, z = t.z + uz * 2.5, y = world.groundAt(x, z, t.low + 2.2); if (y === null || await player.teleport(x, z, y) !== true || Math.hypot(player.position.x - x, player.position.z - z) > 0.3) continue;
      from++; player.yaw = Math.atan2(ux, uz); let near = Infinity; for (let i = 0; i < 120; i++) { player.step(1 / 60, { ...REST, moveZ: 1 }); assert.equal(inOne(stems, player.position, 0.02), null, `in the trunk from side ${n}`); near = Math.min(near, Math.hypot(player.position.x - t.x, player.position.z - t.z)); } if (near < t.r + 0.35) met++;
    }
    assert.ok(from >= 6, `${from} sides with room`); assert.equal(met, from);
  } finally { close(); }
});

const paving = { name: 'Paving', at: [0, -0.5, 0], size: [60, 1, 60] }, trunk = (x, z, r = 0.25) => ({ x, z, r, low: -1, high: 5 }), wall = { name: 'Wall', at: [0, 2, -11.5], size: [20, 20, 20] }; // its face at z = -1.5; a cube, for the collision of a mesh takes one scale for all its axes
test('nobody is held: two trunks that are too near, a trunk at a wall, and a place inside a trunk', async () => {
  for (const [which, own, from, to] of [['two trunks', [trunk(-0.4, 0), trunk(0.4, 0)], [0, 3], [0, -1]], ['a trunk at a wall', [trunk(0, -1.3)], [0, 2], [0, -1]]]) {
    const { player, stems, put, close } = await among(glb({ parts: [paving, wall] }), [0, 0], own);
    try {
      await player.teleport(...from, 0); player.yaw = 0; for (let i = 0; i < 120; i++) { player.step(1 / 60, { ...REST, moveZ: 1, run: true }); assert.equal(inOne(stems, player.position, 0.02), null, which); assert.ok(player.position.z > -1.25, which); }
      for (let i = 0; i < 180 && !put.length; i++) player.step(1 / 60, { ...REST, moveZ: -1 }); assert.ok(player.position.z > 3, `${which}: the way back, ${player.position.toArray()}`);
    } finally { close(); }
  }
  for (const [x, z] of [[0, 0], [0.1, 0.05], [0, -1]]) {
    const { player, stems, close } = await among(glb({ parts: [paving, wall] }), [0, 0], [trunk(0, 0, 0.5), trunk(0.9, 0), trunk(0, -1.3)]);
    try { await player.teleport(x, z, 0); player.step(1 / 60, REST); const { position: p } = player; assert.equal(inOne(stems, p, 1e-3), null, `from ${x}, ${z}: ${p.toArray()}`); assert.ok(Math.hypot(p.x - x, p.z - z) < 3 && p.z > -1.21 && Math.abs(p.y) < 0.05, `${p.toArray()}`); } finally { close(); }
  }
});

test('a tree that comes in round a walker who stands does not wait for the next step', async () => {
  const own = [], { app, player, close } = await among(glb({ parts: [paving] }), [0, 0], own);
  try { app.treesChanges = 0; await player.teleport(0, 0, 0); player.step(1 / 60, REST); own.push(trunk(0.2, 0)); app.treesChanges++; player.step(1 / 60, REST); assert.equal(inOne(own, player.position, 1e-3), null); } finally { close(); }
});

test('who leaves a trunk beside a closed building does not get into it', async () => {
  const { app, player, stems, close } = await among(glb({ parts: [paving] }), [0, 0], [trunk(0, 0, 0.5)]);
  try { app.rooms = parseRooms({ closed: [{ id: 'c', building: 'Shut Hall', ring: [[0.3, -8], [20, -8], [20, 8], [0.3, 8]], door: [-3, 0, 0] }] }); await player.teleport(0.1, 0, 0); player.step(1 / 60, REST);
    const { position: p } = player; assert.equal(inOne(stems, p, 1e-3), null); assert.ok(p.x < 0.01, `${p.toArray()}`); } finally { close(); }
});

test('the far trees have trunks too, where their pictures stand, and none while another place is shown', async () => {
  const files = globalThis.fetch; globalThis.fetch = async url => new Response(readFileSync(new URL(url))); globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = () => 0;
  try {
    const look = { setWoods() {}, warm: () => Promise.resolve(), arrive: async () => {} }, scene = new THREE.Scene(), renderer = { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } }, trees = createTrees({ scene, camera: new THREE.PerspectiveCamera(), renderer, look });
    assert.deepEqual(trees.trunksNear(0, 0, 50), []); trees.addFar(Float32Array.from([...Array(40)].flatMap((_, i) => [i * 20, 3, -30, 5, 18]))); for (let i = 0; i < 400 && !scene.getObjectByName('far_trees'); i++) await new Promise(r => setTimeout(r, 5));
    const near = trees.trunksNear(200, -30, 30); assert.equal(near.length, 3); for (const [i, t] of near.entries()) { assert.ok(Math.hypot(t.x - (180 + i * 20), t.z + 30) < 2); assert.ok(t.r >= THIN && t.r < 1 && t.low < 2.5 && t.low > 0 && t.high > 6, "a body on the ground there, at 3.5 m, meets it"); }
    trees.visit([]); assert.deepEqual(trees.trunksNear(200, -30, 30), []);
    const shown = () => scene.children.filter(o => o.name === 'far_trees_cells' && o.visible).length; assert.equal(shown(), 0);
    trees.addFar(Float32Array.from([200, 3, -30, 5, 18]), 'guest'); assert.equal(trees.trunksNear(200, -30, 30).length, 1); assert.equal(shown(), 1); // the other place has woods of its own
    trees.leave(); assert.equal(trees.trunksNear(200, -30, 30).length, 3); assert.equal(shown(), 1);
  } finally { globalThis.fetch = files; }
});
