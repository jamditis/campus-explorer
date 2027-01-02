// The cards that lie outdoors (viewer/cards.json, models/rooms/): each on something that stands in the published tiles of its place.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';
import { FOUND_AT, sightLine } from '../viewer/cards-math.js';
import { ROW, rowProps, solidBoxes } from '../viewer/props-math.js';
import { campusTiles } from './campus-tiles.mjs';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis; globalThis.Image ??= class { set src(_) { this.height = 1; queueMicrotask(() => this.onload?.()); } }; // what the loader asks whether WebP works
const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js');
const read = f => readFileSync(new URL(`../${f}`, import.meta.url)), json = f => JSON.parse(read(f));
const rooms = json('viewer/smallrooms.json').rooms.filter(r => r.card), open = rooms.filter(r => r.open), squares = json('viewer/bloomfield.json').squares;
const UNDER = [[0, 0], [0.04, 0], [-0.04, 0], [0, 0.04], [0, -0.04]]; // metres, under the card: a ray alone can pass between the slats of a bench
const BODY = 0.3; // metres from a walker's middle to a wall (viewer/player.js)
const SEATS = { bench: 0.45, shelter_bus: 0.47 }; // metres from the ground to the seats of the street kit (tools/kit/kinds/furniture.py)

const blank = parser => { parser.loadTextureImage = async () => new THREE.Texture(); return { name: 'blank' }; }; // no picture is read: only shapes count here
/** The files that reach within a tile's width of (x, z), by the place of the room. */
const TILES = { bloomfield: squares.map(s => ({ file: `bloomfield/${s.file}`, center: s.at })), montclair: campusTiles().map(t => ({ ...t, file: `main/${t.file}` })) };
const around = ({ place, card: { at: [x, , z] } }) => Promise.all(TILES[place].filter(t => Math.hypot(t.center[0] - x, t.center[1] - z) < 200).map(t => square(t.file)));

const loaded = new Map();
function square(file) { if (!loaded.has(file)) loaded.set(file, load(file)); return loaded.get(file); }
async function load(file) {
  const b = read(`models/${file}`), { scene } = await new GLTFLoader().register(blank).setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), './');
  scene.updateMatrixWorld(true); scene.traverse(o => { for (const m of [].concat(o.material ?? [])) m.side = THREE.DoubleSide; });
  const list = scene.userData.propList, benches = [];
  for (let i = 0; i < (list?.rows.length ?? 0); i += ROW) { const seat = SEATS[list.kinds[list.rows[i]]], [x, y, z] = list.rows.slice(i + 1, i + 4); if (seat) benches.push([x, y + seat, z]); }
  return { scene, benches };
}

test('what lies under each card outdoors, or behind one that hangs, is there: a seat, a table, a step, a ledge or a board of its place', async () => {
  const wrong = [];
  for (const room of open) {
    const { id, card: { at: [x, y, z], across, up } } = room, heights = [];
    if (up[1] > 0.9) { // it hangs: from a hand's width before its middle to the wall
      const out = new THREE.Vector3(...across).cross(new THREE.Vector3(...up)), mid = new THREE.Vector3(x, y, z).addScaledVector(new THREE.Vector3(...up), 0.06).addScaledVector(out, 0.1);
      const wall = new THREE.Raycaster(mid, out.clone().negate(), 0, 1).intersectObjects((await around(room)).map(s => s.scene), true)[0]?.distance - 0.1;
      if (!(wall > 0 && wall < 0.03)) wrong.push(`${id}: the board is ${wall.toFixed(3)} m behind the card`);
      continue;
    }
    for (const { scene, benches } of await around(room)) {
      for (const [a, b, c] of benches) if (Math.hypot(a - x, c - z) < 1) heights.push(b);
      for (const [e, f] of UNDER) for (const hit of new THREE.Raycaster(new THREE.Vector3(x + e, y + 0.5, z + f), new THREE.Vector3(0, -1, 0), 0, 3).intersectObject(scene, true)) heights.push(hit.point.y);
    }
    const top = Math.max(...heights); if (!(Math.abs(top - y) < 0.03)) wrong.push(`${id}: the card at ${y}, what is under it at ${top.toFixed(3)}`);
  }
  assert.deepEqual(wrong, []);
});

test('a walker can stand near each card outdoors: ground under both feet, room for the body, and the card in reach', async () => {
  const wrong = [], ray = (from, to, far, scenes) => new THREE.Raycaster(new THREE.Vector3(...from), new THREE.Vector3(...to), 0, far).intersectObjects(scenes, true);
  const ways = Array.from({ length: 12 }, (_, i) => [Math.cos(i * Math.PI / 6), Math.sin(i * Math.PI / 6)]);
  for (const room of open) {
    const { id, card: { at: [x, y, z] } } = room, scenes = (await around(room)).map(s => s.scene);
    const stands = (a, c) => {
      const ground = [[0, 0], [BODY, 0], [-BODY, 0], [0, BODY], [0, -BODY]].map(([e, f]) => ray([a + e, y + 0.6, c + f], [0, -1, 0], 2, scenes)[0]?.point.y);
      if (ground.some(h => h === undefined || Math.abs(h - ground[0]) > 0.35)) return false;
      if (Math.hypot(a - x, ground[0] + 1.65 - y, c - z) > FOUND_AT - 0.1) return false;
      return [0.6, 1.2].every(h => ways.every(([e, f]) => !ray([a, ground[0] + h, c], [e, 0, f], BODY, scenes).length));
    };
    if (![0.6, 0.8, 1].some(d => ways.some(([e, f]) => stands(x + e * d, z + f * d)))) wrong.push(id);
  }
  assert.deepEqual(wrong, []);
});

test('each card outdoors can be seen from 4 m, also over the solid box of the bench that it lies on', async () => {
  const wrong = [], { kinds } = json('viewer/kit.json');
  for (const room of open) {
    const { id, card: { at: [x, y, z] } } = room, bodies = []; for (const { scene } of await around(room)) {
      const list = scene.userData.propList; bodies.push(scene); if (!list) continue;
      const { position, index } = solidBoxes(rowProps(list, kinds).filter(p => Math.hypot(p.x - x, p.z - z) < 8), kinds); if (!index.length) continue;
      bodies.push(new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(position, 3)).setIndex(index), new THREE.MeshBasicMaterial())); // one-sided, as props.js has them
    }
    const sees = Array.from({ length: 16 }, (_, i) => i * Math.PI / 8).filter(a => { const { from, dir, far } = sightLine({ x, y, z }, { x: x + 4 * Math.cos(a), y: y + 1.2, z: z + 4 * Math.sin(a) }); return !new THREE.Raycaster(new THREE.Vector3().copy(from), new THREE.Vector3().copy(dir), 0, far).intersectObjects(bodies, true).length; });
    if (sees.length < 4) wrong.push(`${id}: from ${sees.length} of 16 sides`);
  }
  assert.deepEqual(wrong, []);
});

test('the tack of a card that hangs does not cover the line to a walker before it', async () => {
  const wrong = [], hung = rooms.filter(r => r.card.up[1] > 0.9); assert.ok(hung.length);
  for (const { id, file, card: { at, across, up } } of hung) {
    const u = new THREE.Vector3(...up), front = new THREE.Vector3(...across).cross(u), mid = new THREE.Vector3(...at).addScaledVector(u, 0.06), { scene } = await square(`rooms/${file}`);
    for (const rise of [-0.5, 0, 0.25, 0.5]) { const { from, dir, far } = sightLine(mid, mid.clone().addScaledVector(front, 1).add({ x: 0, y: rise, z: 0 }), front); if (new THREE.Raycaster(new THREE.Vector3().copy(from), new THREE.Vector3().copy(dir), 0, far).intersectObject(scene, true).length) wrong.push(`${id}: an eye ${rise} m higher`); }
  }
  assert.deepEqual(wrong, []);
});

test('no card lies in sight of another: they are far apart, or a wall stands between them', async () => {
  const wrong = [], eye = ({ card: { at, across, up } }) => { const u = new THREE.Vector3(...up); return new THREE.Vector3(...at).addScaledVector(u, 0.06).addScaledVector(new THREE.Vector3(...across).cross(u), 0.1); }; // a hand's width before its middle
  for (const [i, a] of rooms.entries()) for (const b of rooms.slice(i + 1)) {
    const d = Math.hypot(a.card.at[0] - b.card.at[0], a.card.at[2] - b.card.at[2]); if (d > 40) continue;
    const from = eye(a), way = eye(b).sub(from), far = way.length(), wall = new THREE.Raycaster(from, way.normalize(), 0, far).intersectObjects((await around(a)).map(s => s.scene), true).find(h => !/glass/i.test(h.object.material.name));
    if (!wall) wrong.push(`${a.id} and ${b.id}: ${d.toFixed(0)} m`);
  }
  assert.deepEqual(wrong, []);
});
