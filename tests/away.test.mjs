// Another place in the campus's scene (viewer/away.js): what stays on the screen there and on the way back.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { createAway } = await import('../viewer/away.js');

const none = () => {}, V = () => ({ at: [], set(...a) { this.at = a; }, copy() {} });
function page({ trees = {}, props = {} } = {}) {
  const said = [], hud = { map: true, setMap(on) { this.map = on; } }, labels = { visible: true, setVisible(on) { this.visible = on; } };
  globalThis.document = { body: { classList: { add: none, remove: none }, dataset: {} } };
  const heard = {}, app = {
    said, tools: { hud, labels }, places: ['campus'], roomPlaces: [], land: 95, scene: { children: [], add: none, remove: none }, limit: 1, spawn: 2, home: 3, clocks: { add: none, forget: none }, doors: { add: none, forget: none },
    bounds: { min: V(), max: V(), clone: none, copy: none }, look: { visit: none, invalidateShadows: none, forget: none }, world: { holdCampus: none, useGuest: none, addGuest: none, clearGuest: none },
    camera: { position: V(), lookAt: none }, player: { faceToward: none, refresh: none }, setMode: async () => {}, invalidate: none, emit: (name, x) => name === 'ground' && said.push(x.fresh), on: (name, f) => { heard[name] = f; },
  };
  return { app, hud, labels, heard, away: createAway(app, { trees: { visit: none, leave: none, prepare: none, join: none, ...trees }, props: { dress: none, visit: none, missed: () => null, ready: none, ...props } }) };
}
const root = () => new THREE.Group(), spawn = { x: 0, y: 0, z: 0, lookAt: { x: 1, y: 1, z: 0 } }, stop = { x: 0, y: 0, z: 0, face: { x: 1, z: 0 } };
const place = { bounds: { min: [0, 0, 0], max: [1, 1, 1] }, limit: {}, spawn };

test('the map is of the place that is shown: a new one for the place, for each part that comes, and for the campus again; map and names stay as the visitor left them', async () => {
  const { app, hud, labels, away } = page();
  await away.enter({ ...place, id: 'bloomfield', places: ['town'] }, [root()]); assert.ok(hud.map && labels.visible); assert.deepEqual(app.places, ['town']);
  away.add(root()); hud.setMap(false); labels.setVisible(false); away.leave(stop);
  assert.deepEqual(app.said, [true, false, true]); assert.deepEqual([hud.map, labels.visible], [false, false], 'off, as the visitor left them'); assert.deepEqual(app.places, ['campus']);
});

test('a place brings the height of its land and a ceiling over its whole width, and the way back gives those of the campus again', async () => {
  const { app, away } = page(), bounds = { min: [0, 33, 0], max: [1280, 160, 1120] };
  await away.enter({ ...place, bounds, usual: 40, limit: { x0: 5 }, id: 'bloomfield', places: ['town'] }, [root()]); assert.deepEqual([app.land, app.limit], [40, { x0: 5, y1: 33 + 1.25 * 1280 }]);
  assert.ok(app.limit.y1 > 33 + 1.05 * 1280, 'the top view fits under it');
  away.leave(stop); assert.deepEqual([app.land, app.limit], [95, 1]);
});

test('names of the campus that come while the visitor is away do not go over those of the town, and are there on the way back', async () => {
  const { app, away } = page(); away.nameCampus([], []); assert.deepEqual(app.places, []); await away.enter({ ...place, id: 'bloomfield', places: ['town'] }, [root()]);
  away.nameCampus(['hall'], ['room 1']); assert.deepEqual([app.places, app.roomPlaces], [['town'], ['room 1']]); away.leave(stop); assert.deepEqual([app.places, app.roomPlaces], [['hall'], ['room 1']]);
});

test('the street kit that comes after the squares gets its props beside them, once', async () => {
  let kit = false; const lacks = new Set(), dressed = [], shown = [], props = { missed: r => kit && lacks.delete(r) ? Object.assign(new THREE.Group(), { name: 'own' }) : null, dress: r => dressed.push(r.name), visit: r => shown.push(r?.length) };
  const { app, away, heard } = page({ props }), a = root(), b = root(); Object.assign(app.look, { roundApart: none, decorateApart: none }); lacks.add(a).add(b);
  await away.enter({ ...place, id: 'bloomfield', places: [] }, [a, b]); assert.equal(shown.at(-1), 2);
  kit = true; await heard.kit(); assert.deepEqual(dressed, ['own', 'own']); assert.equal(shown.at(-1), 4); const n = shown.length; await heard.kit(); assert.equal(shown.length, n);
  away.leave(stop); await heard.kit(); assert.equal(dressed.length, 2);
});

test('props that came after their square go with it, and its trees are not planted twice when it comes again', async () => {
  const lacks = new Set(), joined = [], shown = [], gone = [], props = { missed: r => lacks.delete(r) ? Object.assign(new THREE.Group(), { name: `${r.name}_props` }) : null, visit: r => shown.push(r?.map(x => x.name)) };
  const { app, away, heard } = page({ props, trees: { join: list => joined.push(list.map(r => r.name)) } }), named = name => Object.assign(root(), { name }), a = named('a'), b = named('b');
  Object.assign(app.look, { roundApart: none, decorateApart: none }); app.world.dropGuest = r => gone.push(r.name);
  await away.enter({ ...place, id: 'bloomfield', places: [] }, [a, b]); lacks.add(a).add(b); await heard.kit(); assert.deepEqual(shown.at(-1), ['a', 'b', 'a_props', 'b_props']);
  away.remove(a); assert.deepEqual(gone, ['a', 'a_props']); assert.deepEqual(shown.at(-1), ['b', 'b_props']);
  joined.length = 0; away.add(named('a')); await away.plant(); assert.deepEqual(joined, [[]]); assert.deepEqual(shown.at(-1), ['b', 'b_props', 'a']);
});

test('squares wear one material where their own are equal; it goes with the last of them, and the pictures of the campus stay', async () => {
  const { app, away } = page(), gone = [], watch = (x, name) => { x.addEventListener('dispose', () => gone.push(name)); return x; }, brick = watch(new THREE.Texture(), 'the brick of the campus');
  Object.assign(app.look, { roundApart: async () => {}, decorateApart: async r => r.traverse(o => { if (o.isMesh && o.material.name === 'brick') o.material.map = brick; }), decorate() {} });
  const square = async n => {
    const r = new THREE.Group(), mesh = m => { const o = new THREE.Mesh(new THREE.BoxGeometry(), m); r.add(o); return o; };
    const wall = mesh(watch(new THREE.MeshStandardMaterial({ name: 'brick' }), `brick ${n}`)), sign = mesh(watch(new THREE.MeshStandardMaterial({ name: 'sign', map: watch(new THREE.Texture(), `picture ${n}`) }), `sign ${n}`));
    await away.dress(r); return { r, wall, sign };
  };
  const [a, b, c] = [await square('a'), await square('b'), await square('c')];
  assert.ok(a.wall.material === b.wall.material && b.wall.material === c.wall.material); assert.notEqual(a.sign.material, b.sign.material, 'each has a picture of its own');
  away.drop(a.r); assert.deepEqual(gone.sort(), ['picture a', 'sign a'], 'the two others still wear the brick');
  gone.length = 0; await away.enter({ ...place, id: 'bloomfield', places: [] }, [b.r, c.r]); away.leave(stop); assert.deepEqual(gone.sort(), ['brick a', 'picture b', 'picture c', 'sign b', 'sign c']);
  gone.length = 0; const d = await square('d'); assert.equal(d.wall.material.userData.common, true); assert.notEqual(d.wall.material, a.wall.material, 'the next trip has a new one'); away.drop(d.r); assert.ok(gone.includes('brick d') && !gone.includes('the brick of the campus'));
});

test('the sky, the lights and the clouds of the weather stay there, the campus does not', async () => {
  const { Sky } = await import('three/addons/objects/Sky.js'), { app, away } = page();
  const named = name => Object.assign(new THREE.Group(), { name }), sky = new Sky(), sun = new THREE.DirectionalLight(), rain = named('wx_rain'), campus = named('t_0_0');
  app.scene.children.push(sky, sun, rain, campus);
  await away.enter({ ...place, id: 'bloomfield', places: [] }, [root()]);
  assert.deepEqual([sky, sun, rain, campus].map(o => o.visible), [true, true, true, false]);
  away.leave(stop); assert.ok(campus.visible && sky.visible);
});
