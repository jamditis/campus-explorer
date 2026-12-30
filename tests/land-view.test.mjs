// The lighter levels of the ground round the campus in the scene (viewer/land-levels.js), with viewer/world.js over tiles made here.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE, glb, campus } from './world-rig.mjs';

const rest = ms => new Promise(r => setTimeout(r, ms)), W = 200, N = 8;
/** Until `what()` holds: as many looks as `ms` has room for, and not the time itself, so that a busy machine, where each turn of the page takes longer, has as many turns. */
const until = async (what, ms = 5000) => { for (let looks = ms / 5; !what(); looks--) { assert.ok(looks > 0, `not in time: ${what}`); await rest(5); } };
/** A strip of N pieces of ground, W metres wide each, to the east; `up`: how high its top lies, so that a ray tells the levels apart. */
const strip = (up, cells = [...Array(N).keys()], more = []) => glb({ parts: [...cells.map(i => ({ name: 'Ground', at: [i * W, up - 0.5, 0], size: [W, 1, W], extras: { land: 800, cell: i } })), ...more] });
const ERR = [0.03, 0.12, 0.5, 2], name = err => `land/context_${err * 100}cm.glb`;
/** The land with its four levels; piece 5 has no 12 cm, only piece 0 has 3 cm. */
function land(more = {}) {
  const has = [[0], [0, 1, 2, 3, 4, 6, 7], [...Array(N).keys()], [...Array(N).keys()]], files = { 'context.glb': strip(0, undefined, [{ name: 'Lake', at: [0, 1, 300], size: [9, 1, 9] }]), 'lite.glb': strip(5) };
  has.forEach((cells, i) => { files[name(ERR[i])] = strip(-ERR[i], cells); });
  const levels = ERR.map((err, i) => ({ file: name(err), bytes: 1000, err, cells: has[i] })), cells = Array.from({ length: N }, (_, i) => [i * W - W / 2, -3, -W / 2, i * W + W / 2, 0, W / 2]);
  return { files, tiles: [{ file: 'context.glb', cells, levels, ...more }] };
}
/** What each piece draws, by the height of its top; never two, never none. */
function drawn({ app, world }) {
  const out = Array.from({ length: N }, () => []), see = new THREE.Layers();
  world.group.traverseVisible(o => { if (o.isMesh && o.userData.cell !== undefined && o.layers.test(see)) out[o.userData.cell].push(+(o.position.y + 0.5).toFixed(2)); });
  assert.ok(out.every(l => l.length === 1), JSON.stringify(out)); return out.map(([y]) => -y || 0).join(' ');
}
const settled = world => !world.levels.waiting.length && !world.levels.loading, go = ({ app }, x, y = 2) => { app.camera.position.set(x, y, 0); app.emit('camera'); };

test('each piece of the land draws the coarsest level that nobody can tell from it, and only the files that some piece asks for come, after every tile', async () => {
  const c = await campus({ ...land(), wait: false }), { world, app, asked } = c; let early = null; app.on('scene:complete', () => { early = asked.filter(f => f.startsWith('land/')).length; });
  try {
    await until(() => early !== null && settled(world)); assert.equal(early, 0);
    // 50 degrees over 800 pixels: 3 cm are half a pixel at 51 m, 12 cm at 206 m, 50 cm at 858 m, 2 m at 3.4 km. Piece 5 has no 12 cm
    assert.equal(drawn(c), '0 0 0.12 0.12 0.12 0.5 0.5 0.5'); assert.deepEqual(asked.filter(f => f.startsWith('land/')).sort(), [name(0.12), name(0.5)]); assert.deepEqual(world.levels.land, [2, 0, 3, 3]);
    go(c, 1400); await until(() => settled(world)); assert.equal(drawn(c), '0.5 0.5 0.5 0.12 0.12 0 0 0'); go(c, 0, 130); await until(() => settled(world)); assert.equal(drawn(c).split(' ')[0], '0.03');
    let lake = 0; world.group.traverse(o => { if (o.name === 'Lake') { lake++; assert.equal(o.layers.mask, 1); } }); assert.equal(lake, 1, 'what is no piece of the ground is drawn always');
  } finally { c.close(); }
});

test('a walker, a ray and the minimap have the tile itself, also where a level is drawn', async () => {
  const c = await campus(land()), { world } = c;
  try {
    await until(() => settled(world)); const was = drawn(c); assert.ok(was.endsWith('0.5')); assert.equal(world.groundAt(1400, 0), 0);
    const back = world.wholeLand(); assert.equal(drawn(c), '0 0 0 0 0 0 0 0'); back(); assert.equal(drawn(c), was);
  } finally { c.close(); }
});

test('a level that does not come leaves the ground as it is, and is asked for again', async () => {
  const set = land(), file = set.files[name(0.5)], was = console.warn; let told = 0; set.files[name(0.5)] = undefined; console.warn = () => { told++; };
  const c = await campus({ ...set, wait: false }), { world } = c;
  try {
    await until(() => told === 1 && world.levels.waiting.length === 1 && drawn(c) === '0 0 0.12 0.12 0.12 0 0.12 0.12'); set.files[name(0.5)] = file; await until(() => settled(world), 7000); assert.ok(drawn(c).endsWith('0.5 0.5 0.5'));
  } finally { console.warn = was; c.close(); }
});

test('the shadow map hears of another level, and the levels leave with their tile', async () => {
  const c = await campus({ ...land(), wait: false }), { app, world } = c; let swaps = 0; app.look.landSwapped = () => { swaps++; };
  try {
    await until(() => world.tiles[0]?.root && settled(world) && world.levels.land.length === 4); assert.ok(swaps >= 1); const n = swaps; app.emit('camera'); assert.equal(swaps, n, 'nothing changed');
    const [tile] = world.tiles, roots = world.group.children.length; assert.equal(roots, 3); tile.root = null; app.emit('camera'); assert.equal(world.group.children.length, 1); assert.deepEqual(world.levels.land, []);
  } finally { c.close(); }
});

test('a phone keeps its light ground and asks for no level; Load full campus brings both', async () => {
  const c = await campus({ ...land({ lite: 'lite.glb', lite_bytes: 1000 }), profile: 'lite' }), { world, asked } = c;
  try {
    await rest(50); assert.equal(asked.filter(f => f.startsWith('land/')).length, 0); assert.equal(world.groundAt(0, 0), 5); assert.deepEqual(world.levels.land, []);
    await world.loadAll(); await until(() => settled(world) && world.levels.land.length === 4); assert.equal(drawn(c), '0 0 0.12 0.12 0.12 0.5 0.5 0.5'); assert.equal(world.groundAt(0, 0), 0);
  } finally { c.close(); }
});
