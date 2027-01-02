// The rhythm of viewer/scenery.js: what a moving camera asks of the ground, the trees and the shadows. No browser; the world and the look are stand-ins that count.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.fetch = async () => new Response('', { status: 404 }); globalThis.window ??= globalThis; console.warn = () => {};
let clock = 1000; performance.now = () => clock;
const THREE = await import('three'), { createScenery } = await import('../viewer/scenery.js'), { MOST } = await import('../viewer/tuft-math.js');

function page() {
  const on = new Map(), n = { warmed: [], rays: 0, shadows: 0, ground: [], swaps: 0, redraws: 0 }, camera = new THREE.PerspectiveCamera(60, 1.6, 0.1, 5000), scene = new THREE.Scene(), LAWN = { userData: { tp: 'grass' } };
  const world = { profile: 'full', swap: false, ground: () => 100, raycast(o) { n.rays++; const y = world.ground(o.x, o.z); return y === null || y > o.y ? null : { point: new THREE.Vector3(o.x, y, o.z), normal: new THREE.Vector3(0, 1, 0), distance: o.y - y, object: { material: LAWN } }; }, unbuiltOver: () => false, warm: async () => {}, updateLevels() { const s = world.swap; world.swap = false; return s; } };
  const look = { quality: 'medium', warm(list) { n.warmed.push(...list.map(m => m.name)); return Promise.resolve(); }, arrive: async () => {}, lawnGround: m => m, invalidateShadows() { n.shadows++; }, mapChanged(swap) { assert.equal(swap, true); n.swaps++; }, setShadowGround(y) { n.ground.push(y); }, setWoods() {} };
  const app = { scene, camera, world, look, renderer: { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } }, state: { mode: 'walk', ready: true }, bounds: new THREE.Box3(new THREE.Vector3(-500, 80, -500), new THREE.Vector3(500, 180, 500)), season: null, time: { date: new Date() }, hold: { run() {} },
    on(k, f) { on.set(k, [...on.get(k) ?? [], f]); }, emit(k, e) { for (const f of on.get(k) ?? []) f(e); }, invalidate() { n.redraws++; } };
  const scenery = createScenery(app); app.emit('scene:start', { manifest: {}, base: 'x/' });
  /** `seconds` of the page's loop, the camera placed by `at(t)`. */
  const run = (seconds, at) => { for (let i = 0; i < seconds * 60; i++) { clock += 1000 / 60; app.emit('frame', { dt: 1 / 60, time: clock }); if (at) { at(i / 60); app.emit('camera'); } } };
  camera.position.set(0, 101.6, 0); run(1); Object.assign(n, { rays: 0, shadows: 0, ground: [], swaps: 0, redraws: 0 });
  return { app, n, run, scenery, camera, world, grass: () => scene.getObjectByName('grass_tufts') };
}

test('a camera that walks and turns asks for no shadow map; a cut does', () => {
  const p = page(); p.run(3, t => p.camera.position.set(t * 1.4, 101.6, 0)); p.run(3, t => p.camera.rotation.set(0, t, 0)); assert.equal(p.n.shadows, 0);
  p.world.swap = true; p.run(1, t => p.camera.rotation.set(0, t, 0)); assert.equal(p.n.swaps, 1); assert.equal(p.n.shadows, 0, 'look.js knows whether the swap stands in the box');
  p.scenery.refresh(clock); assert.equal(p.n.shadows, 1);
});

test('a level of a square is dressed as one, its trees come from its lists, and the light behind its panes under the name that look.js reads', async () => {
  const p = page(), root = new THREE.Group(), g = new THREE.BufferGeometry(), light = new THREE.BufferAttribute(new Uint8Array(4), 4, true), seen = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3), 3)); g.setAttribute('_room', light);
  root.add(new THREE.Mesh(g)); root.userData.treeLists = {}; p.app.look.decorateApart = async (r, turn, { level }) => seen.push([r, level, r.children[0].geometry.attributes.room]); p.scenery.trees.addLists = lists => seen.push(lists);
  await p.scenery.prepare(root, { file: 'levels/3_0_0.glb' }, job => job(), { level: 3 }); assert.deepEqual(seen, [[root, 3, light], root.userData.treeLists]); assert.equal(g.attributes._room, undefined);
});

test('a level of the skirt wears one material for all its pieces, that of the ground round the campus, when the land has its map', async () => {
  const p = page(), piece = name => Object.assign(new THREE.Mesh(new THREE.BufferGeometry()), { name }), make = () => { const root = new THREE.Group(); root.add(piece('Context_skirt_a'), piece('Context_skirt_b')); return root; };
  const own = new THREE.MeshStandardMaterial(); p.app.look.lawnGround = () => own; p.app.look.decorateApart = p.app.look.setLand = () => {}; const level = make(), before = make(); await p.scenery.prepare(before, { file: 'skirt.glb' }, job => job(), { level: 2 }); assert.notEqual(before.children[0].material, own);
  p.app.emit('scene:start', { manifest: { landcover: { file: 'x' }, tiles: [] }, base: '' }); await p.scenery.prepare(level, { file: 'skirt.glb' }, job => job(), { level: 2 }); assert.deepEqual(level.children.map(o => o.material === own), [true, true]);
});

test('a view that comes to rest at its full resolution looks at the levels once more', () => {
  const p = page(); let looks = 0; const was = p.world.updateLevels; p.world.updateLevels = () => { looks++; return was(); }; p.app.look.scale = 0.7; p.run(1, t => p.camera.position.set(t, 101.6, 0)); p.run(1); const n = looks; p.run(1); assert.equal(looks, n); p.app.look.scale = 1; p.run(1); assert.equal(looks, n + 1);
});

test('a still camera asks for nothing', () => { const p = page(); p.run(1, () => p.camera.position.set(20, 101.6, 0)); p.run(2); const was = { ...p.n }; p.run(5); assert.equal(p.n.rays, was.rays); assert.equal(p.n.redraws, was.redraws); });

test('far trees that come late, after a lost download, ask for a picture: a still view draws none by itself', async t => {
  const on = new EventTarget(), was = [globalThis.fetch, globalThis.addEventListener, globalThis.removeEventListener], rest = () => new Promise(go => setTimeout(go, 20)); let asked = 0, trees = 0, drawn = 0;
  t.after(() => { [globalThis.fetch, globalThis.addEventListener, globalThis.removeEventListener] = was; }); globalThis.addEventListener = (...a) => on.addEventListener(...a); globalThis.removeEventListener = (...a) => on.removeEventListener(...a);
  const p = page(); p.scenery.trees.addFar = () => { trees++; const n = p.n.redraws; queueMicrotask(() => { drawn = p.n.redraws - n; }); }; // in the same step
  globalThis.fetch = async url => { if (!/far\.bin/.test(url)) return new Response('', { status: 404 }); if (!asked++) throw new TypeError('lost'); return new Response(new Uint8Array(0)); };
  p.app.emit('scene:start', { manifest: { far_trees: 'far.bin', tiles: [] }, base: 'x/' }); p.app.emit('scene:complete', {}); await rest(); assert.deepEqual([asked, trees], [1, 0]);
  on.dispatchEvent(new Event('online')); await rest(); assert.deepEqual([asked, trees, drawn], [2, 1, 1]);
});

test('the grass stands where it stood while one walks, and a step on costs a few hundred rays', () => {
  const p = page(); assert.ok(p.grass().count > 0.9 * MOST); assert.equal(p.grass().visible, true); p.n.rays = 0;
  p.run(5, t => p.camera.position.set(t * 2, 101.6, 0)); assert.ok(p.n.rays > 1000 && p.n.rays < 9000, `${p.n.rays} rays for 10 m`); // 19,200 when each 5 m asked for all of them
  p.camera.position.y = 130; p.run(1, t => p.camera.position.set(10 + t, 130, 0)); assert.equal(p.grass().visible, false, 'too high for tufts');
});

test('a square of a town that takes the place of its plain ground gets its own grass, also under a visitor who stands still', () => {
  const p = page(), { app } = p; app.away = 'bloomfield'; app.emit('away', { place: 'bloomfield' }); p.world.ground = () => 42; p.camera.position.set(80, 43.6, 6800); p.run(1, () => {}); assert.equal(p.grass().instanceMatrix.array[13], 42);
  p.world.ground = () => 41.8; app.emit('ground', { fresh: false }); p.run(2); assert.equal(p.grass().instanceMatrix.array[13], Math.fround(41.8)); const rays = p.n.rays; p.run(3); assert.equal(p.n.rays, rays, 'once');
});

test('the ground or the quality may change while the grass is being laid over several frames, also where the collision of a mesh is still to be built', () => {
  for (const [event, what] of [['ground', { fresh: false }], ['quality', { name: 'medium' }]]) {
    const p = page(), warmed = []; p.world.unbuiltOver = () => true; p.world.warm = async (x, z) => { warmed.push([x, z]); };
    p.world.ground = () => { clock += 0.2; return 100; }; p.camera.position.set(40, 101.6, 0); for (let i = 0; i < 120 && p.n.rays < 10; i++) p.run(1 / 60, () => {}); const rays = p.n.rays; assert.ok(rays >= 10); assert.equal(warmed.length, 0, 'still at it');
    p.app.emit(event, what); p.world.ground = () => 100; p.run(3); assert.ok(p.n.rays > rays); assert.deepEqual(warmed[0], [40, 0], event);
  }
});

test('in another place the grass grows on its own lawn, and no level of the campus is looked at; back home the campus has its grass again', () => {
  const p = page(), { app } = p; let levels = 0; p.world.updateLevels = () => { levels++; return false; };
  app.away = 'bloomfield'; app.emit('away', { place: 'bloomfield' }); assert.equal(p.grass().count, 0, 'none of the campus stays'); p.world.ground = () => 42; p.camera.position.set(80, 43.6, 6800); p.run(1, () => {});
  assert.ok(p.grass().count > 0.9 * MOST); assert.equal(p.grass().instanceMatrix.array[13], 42); assert.equal(levels, 0);
  app.away = null; app.emit('away', { place: null }); p.world.ground = () => 100; p.camera.position.set(0, 101.6, 0); p.run(1, () => {}); assert.equal(p.grass().instanceMatrix.array[13], 100); assert.ok(levels > 0);
});

test('in flight the shadows stand on the ground under the eye, evened out over roofs; on foot and in orbit there is no such height', () => {
  const p = page(); p.app.state.mode = 'fly'; p.app.emit('mode', { mode: 'fly' }); assert.equal(p.n.ground.at(-1), 100);
  p.world.ground = x => (x > 20 && x < 40 ? 125 : 100); p.run(3, t => p.camera.position.set(t * 20, 160, 0)); assert.ok(Math.max(...p.n.ground) > 101 && Math.max(...p.n.ground) < 113, `${Math.max(...p.n.ground)}`); assert.ok(p.n.ground.at(-1) < 102);
  p.world.ground = () => 60; p.run(0.1, () => p.camera.position.set(1500, 160, 0)); p.run(0.5); assert.equal(p.n.ground.at(-1), 60, 'a jump: no way to even out');
  p.world.ground = () => null; p.app.emit('mode', { mode: 'fly' }); assert.equal(p.n.ground.at(-1), 100, 'nothing known: 20 m over the lowest'); p.app.state.mode = 'walk'; p.app.emit('mode', { mode: 'walk' }); assert.equal(p.n.ground.at(-1), null);
});

test('the shader of the grass blades is built when the campus is in and for each new quality, and not where no blade is drawn', () => {
  const p = page(); p.app.state.ready = false; p.app.emit('quality', { name: 'medium' }); assert.deepEqual(p.n.warmed, [], 'the lights are not known yet');
  p.app.emit('scene:ready'); assert.deepEqual(p.n.warmed, ['grass_tufts'], 'app.js sets `ready` only after this listener'); p.app.state.ready = true;
  p.app.emit('quality', { name: 'high' }); assert.equal(p.n.warmed.length, 2);
  p.app.look.quality = 'low'; p.app.emit('quality', { name: 'low' }); p.app.look.quality = 'medium'; p.world.profile = 'lite'; p.app.emit('scene:ready'); assert.equal(p.n.warmed.length, 2);
});

test('the beds follow the date, and those of a campus that is gone are let go', async () => {
  const p = page(), make = async name => { const root = new THREE.Group(), material = Object.assign(new THREE.MeshStandardMaterial(), { name }); root.add(new THREE.Mesh(new THREE.BufferGeometry(), material)); await p.scenery.prepare(root, { file: 'x.glb' }, job => job(), { level: 1 }); return [root, material]; };
  Object.assign(p.app.look, { decorateApart() {}, forget() {} }); Object.assign(p.app, { season: true, time: { date: new Date('2027-01-10T17:00:00Z') } });
  const [dropped, a] = await make('SW_foliage_clump_bedding'), [, b] = await make('SW_foliage_clump_bedding'), [, shrub] = await make('SW_foliage_clump_green'); p.scenery.release(dropped);
  p.app.emit('sun'); assert.deepEqual([a.visible, b.visible, shrub.visible], [true, false, true]);
  p.app.emit('scene:start', { manifest: {}, base: 'x/' }); p.app.time.date = new Date('2027-07-10T17:00:00Z'); p.app.emit('sun'); assert.equal(b.visible, false, 'nobody holds the old campus');
});

test('no grass stands on a street that the land shader draws, also when the street map comes after the grass', () => {
  const p = page(), look = p.app.look; let came = null, asked = 0; const on = () => { const g = p.grass(), m = new THREE.Matrix4(), v = new THREE.Vector3(); let n = 0; for (let i = 0; i < g.count; i++) { g.getMatrixAt(i, m); if (v.setFromMatrixPosition(m).x > 40) n++; } return n; };
  look.readStreets = then => { if (!asked++) came = then; }; look.onStreet = () => false; p.run(1, () => p.camera.position.set(40, 101.6, 0)); p.run(1); assert.ok(on() > 1000);
  look.onStreet = x => x > 40; came(); p.run(2); assert.equal(on(), 0); assert.ok(p.grass().count > 1000, 'the lawn beside it keeps its grass');
});
